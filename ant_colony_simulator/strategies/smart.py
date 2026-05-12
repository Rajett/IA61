from environment import Direction, TerrainType, AntPerception
from ant import AntAction, AntStrategy

import heapq
import math
import random


class SmartStrategy(AntStrategy):
    """Memory + pheromone strategy for the hidden-information maps."""

    def __init__(self):
        """Initialize the strategy with last action tracking"""
        self._ants = {}

    def decide_action(self, perception: AntPerception) -> AntAction:
        """Decide an action based on current perception"""
        state = self._state(perception)
        self._apply_last_motion(state)
        self._remember_visible_cells(state, perception)

        if perception.has_food and not state["previous_has_food"]:
            state["turnaround_steps"] = 4
            state["return_path"] = list(reversed(state["history"]))
        elif not perception.has_food and state["previous_has_food"]:
            state["turnaround_steps"] = 2
            state["return_path"] = []
            state["history"] = [(state["x"], state["y"])]
        state["previous_has_food"] = perception.has_food

        current = perception.visible_cells.get((0, 0))
        if not perception.has_food and current == TerrainType.FOOD:
            action = AntAction.PICK_UP_FOOD
        elif perception.has_food and current == TerrainType.COLONY:
            action = AntAction.DROP_FOOD
        elif perception.has_food:
            action = self._return_home(state, perception)
        else:
            action = self._seek_food(state, perception)

        self._store_last_motion(state, perception, action)
        return action

    def _state(self, perception):
        ant_id = perception.ant_id
        if ant_id not in self._ants:
            self._ants[ant_id] = {
                "x": 0,
                "y": 0,
                "last_action": None,
                "last_delta": (0, 0),
                "last_front_open": False,
                "known": {},
                "known_food": set(),
                "known_colony": {(0, 0)},
                "known_walls": set(),
                "visited": {},
                "history": [(0, 0)],
                "return_path": [],
                "explore_dir": Direction((2 + ant_id * 3) % 8).value,
                "scout": ant_id % 4 in (0, 1),
                "lane1": -15 if ant_id % 2 else 25,
                "lane3": -35 if ant_id % 3 else 15,
                "turn_bias": AntAction.TURN_LEFT if ant_id % 2 else AntAction.TURN_RIGHT,
                "previous_has_food": perception.has_food,
                "turnaround_steps": 0,
            }
        return self._ants[ant_id]

    def _apply_last_motion(self, state):
        if state["last_action"] == AntAction.MOVE_FORWARD and state["last_front_open"]:
            dx, dy = state["last_delta"]
            state["x"] += dx
            state["y"] += dy
            pos = (state["x"], state["y"])
            if not state["history"] or state["history"][-1] != pos:
                state["history"].append(pos)
                if len(state["history"]) > 1200:
                    state["history"] = state["history"][-900:]

    def _store_last_motion(self, state, perception, action):
        state["last_action"] = action
        state["last_delta"] = Direction.get_delta(perception.direction)
        state["last_front_open"] = self._front_is_open(perception)

    def _remember_visible_cells(self, state, perception):
        x, y = state["x"], state["y"]
        state["visited"][(x, y)] = state["visited"].get((x, y), 0) + 1

        for (dx, dy), terrain in perception.visible_cells.items():
            pos = (x + dx, y + dy)
            state["known"][pos] = terrain
            if terrain == TerrainType.WALL:
                state["known_walls"].add(pos)
                state["known_food"].discard(pos)
            elif terrain == TerrainType.FOOD:
                state["known_food"].add(pos)
            elif terrain == TerrainType.COLONY:
                state["known_colony"].add(pos)
                state["known_food"].discard(pos)
            else:
                state["known_food"].discard(pos)

    def _seek_food(self, state, perception):
        if state["turnaround_steps"] > 0:
            state["turnaround_steps"] -= 1
            return state["turn_bias"]

        if perception.steps_taken % 5 == 0:
            return AntAction.DEPOSIT_HOME_PHEROMONE

        if perception.can_see_food():
            return self._steer(perception, perception.get_food_direction())

        pheromone_dir = self._pheromone_direction(perception, perception.food_pheromone)
        trail_trust = 0.25 if state["scout"] else 0.75
        trail_trust = max(0.15, trail_trust - 0.025 * state["visited"].get((state["x"], state["y"]), 0))
        if pheromone_dir is not None and random.random() < trail_trust:
            return self._steer(perception, pheromone_dir)

        if state["scout"]:
            scout_dir = self._scout_direction(state)
            if scout_dir is not None and random.random() < 0.85:
                return self._steer(perception, scout_dir)

        direction = self._direction_to_known_food(state)
        if direction is not None:
            return self._steer(perception, direction)

        visible_dir = self._least_visited_visible_direction(state, perception)
        if visible_dir is not None and random.random() < 0.75:
            return self._steer(perception, visible_dir)

        explore_chance = 0.85 if state["scout"] else 0.65
        if random.random() < explore_chance:
            return self._steer(perception, state["explore_dir"])
        return self._wander(state, perception)

    def _return_home(self, state, perception):
        if state["turnaround_steps"] > 0:
            state["turnaround_steps"] -= 1
            return state["turn_bias"]

        if perception.steps_taken % 2 == 0:
            return AntAction.DEPOSIT_FOOD_PHEROMONE

        if perception.can_see_colony():
            return self._steer(perception, perception.get_colony_direction())

        breadcrumb_dir = self._breadcrumb_direction(state)
        if breadcrumb_dir is not None:
            return self._steer(perception, breadcrumb_dir)

        pheromone_dir = self._pheromone_direction(perception, perception.home_pheromone)
        if pheromone_dir is not None and random.random() < 0.60:
            return self._steer(perception, pheromone_dir)

        direction = self._direction_to_nearest_colony(
            state,
        )
        if direction is not None:
            return self._steer(perception, direction)

        return self._steer(perception, self._direction_from_delta(-state["x"], -state["y"]))

    def _scout_direction(self, state):
        x = state["x"]
        if x < 35:
            target = (45, state["lane1"])
        elif x < 75:
            target = (85, 5)
        elif x < 110:
            target = (125, state["lane3"])
        else:
            target = (x + 25, state["lane3"])
        return self._direction_from_delta(target[0] - state["x"], target[1] - state["y"])

    def _breadcrumb_direction(self, state):
        current = (state["x"], state["y"])
        while state["return_path"] and state["return_path"][0] == current:
            state["return_path"].pop(0)
        if not state["return_path"]:
            return None
        target = state["return_path"][0]
        if self._distance(current, target) > 3:
            return None
        return self._direction_from_delta(target[0] - current[0], target[1] - current[1])

    def _direction_to_known_food(self, state, use_path=False):
        if not state["known_food"]:
            return None

        current = (state["x"], state["y"])
        targets = sorted(
            state["known_food"],
            key=lambda p: self._distance(current, p),
        )[:6]
        if use_path:
            path_direction = self._path_direction(state, targets)
            if path_direction is not None:
                return path_direction
        target = targets[0]
        return self._direction_from_delta(target[0] - current[0], target[1] - current[1])

    def _direction_to_nearest_colony(self, state, use_path=False):
        current = (state["x"], state["y"])
        targets = sorted(
            state["known_colony"],
            key=lambda p: self._distance(current, p),
        )[:8]
        if use_path:
            direction = self._path_direction(state, targets)
            if direction is not None:
                return direction
        if targets:
            target = targets[0]
            return self._direction_from_delta(target[0] - current[0], target[1] - current[1])
        return self._direction_from_delta(-state["x"], -state["y"])

    def _path_direction(self, state, targets):
        current = (state["x"], state["y"])
        if not targets or current in targets:
            return None

        path = self._a_star(state, current, set(targets))
        if path and len(path) > 1:
            nxt = path[1]
            return self._direction_from_delta(nxt[0] - current[0], nxt[1] - current[1])
        return None

    def _a_star(self, state, start, targets):
        known_positions = set(state["known"].keys()) | set(targets) | {start}
        min_x = min(p[0] for p in known_positions) - 4
        max_x = max(p[0] for p in known_positions) + 4
        min_y = min(p[1] for p in known_positions) - 4
        max_y = max(p[1] for p in known_positions) + 4

        def heuristic(pos):
            return min(max(abs(pos[0] - t[0]), abs(pos[1] - t[1])) for t in targets)

        frontier = [(heuristic(start), 0.0, start)]
        came_from = {start: None}
        cost_so_far = {start: 0.0}
        expanded = 0

        while frontier and expanded < 2500:
            _, current_cost, current = heapq.heappop(frontier)
            expanded += 1

            if current in targets:
                path = [current]
                while came_from[current] is not None:
                    current = came_from[current]
                    path.append(current)
                path.reverse()
                return path

            for direction in Direction:
                dx, dy = Direction.get_delta(direction)
                nxt = (current[0] + dx, current[1] + dy)
                if not (min_x <= nxt[0] <= max_x and min_y <= nxt[1] <= max_y):
                    continue
                if nxt in state["known_walls"]:
                    continue

                terrain = state["known"].get(nxt)
                unknown_penalty = 1.75 if terrain is None else 0.0
                revisit_penalty = 0.02 * state["visited"].get(nxt, 0)
                step_cost = (1.4 if dx and dy else 1.0) + unknown_penalty + revisit_penalty
                new_cost = current_cost + step_cost

                if nxt not in cost_so_far or new_cost < cost_so_far[nxt]:
                    cost_so_far[nxt] = new_cost
                    priority = new_cost + heuristic(nxt)
                    heapq.heappush(frontier, (priority, new_cost, nxt))
                    came_from[nxt] = current
        return None

    def _least_visited_visible_direction(self, state, perception):
        candidates = []
        for (dx, dy), terrain in perception.visible_cells.items():
            if (dx, dy) == (0, 0) or terrain == TerrainType.WALL:
                continue
            pos = (state["x"] + dx, state["y"] + dy)
            score = state["visited"].get(pos, 0) - 0.08 * math.hypot(dx, dy)
            candidates.append((score, self._direction_from_delta(dx, dy)))
        if not candidates:
            return None
        candidates.sort(key=lambda item: item[0])
        return candidates[0][1]

    def _pheromone_direction(self, perception, pheromone_map):
        best_score = 0.0
        vx = 0.0
        vy = 0.0
        for (dx, dy), value in pheromone_map.items():
            if value <= 0:
                continue
            if perception.visible_cells.get((dx, dy)) == TerrainType.WALL:
                continue
            distance = max(1.0, math.hypot(dx, dy))
            score = value / distance
            vx += dx * value / (distance * distance)
            vy += dy * value / (distance * distance)
            best_score = max(best_score, score)

        if best_score < 0.05:
            return None
        return self._direction_from_delta(vx, vy)

    def _wander(self, state, perception):
        if not self._front_is_open(perception):
            return state["turn_bias"]

        roll = random.random()
        if roll < 0.78:
            return AntAction.MOVE_FORWARD
        if roll < 0.89:
            return AntAction.TURN_LEFT
        return AntAction.TURN_RIGHT

    def _steer(self, perception, desired_direction):
        if desired_direction is None:
            return self._wander(self._state(perception), perception)

        desired = desired_direction.value if isinstance(desired_direction, Direction) else desired_direction
        current = perception.direction.value
        diff = (desired - current) % 8

        if diff == 0:
            return AntAction.MOVE_FORWARD if self._front_is_open(perception) else self._wander(self._state(perception), perception)
        if diff <= 4:
            return AntAction.TURN_RIGHT
        return AntAction.TURN_LEFT

    def _front_is_open(self, perception):
        front = Direction.get_delta(perception.direction)
        terrain = perception.visible_cells.get(front)
        return terrain is not None and terrain != TerrainType.WALL

    def _direction_from_delta(self, dx, dy):
        sx = 1 if dx > 0 else -1 if dx < 0 else 0
        sy = 1 if dy > 0 else -1 if dy < 0 else 0
        for direction in Direction:
            if Direction.get_delta(direction) == (sx, sy):
                return direction.value
        return None

    def _distance(self, a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1])
