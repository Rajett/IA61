from environment import Direction, TerrainType, AntPerception
from ant import AntAction, AntStrategy

import math
import random


class NonCooperativeStrategy(AntStrategy):
    """Independent ants with one private local map per ant.

    The simulator creates one strategy object and shares it between all ants, so
    every stateful value is indexed by ``ant_id``.  This strategy deliberately
    ignores pheromone information.
    """

    def __init__(self):
        """Initialize the strategy with last action tracking"""
        self._ants = {}

    def decide_action(self, perception: AntPerception) -> AntAction:
        """Decide an action based on current perception"""
        state = self._state(perception)
        self._apply_last_motion(state)
        self._remember_visible_cells(state, perception)

        current = perception.visible_cells.get((0, 0))
        if not perception.has_food and current == TerrainType.FOOD:
            action = AntAction.PICK_UP_FOOD
        elif perception.has_food and current == TerrainType.COLONY:
            action = AntAction.DROP_FOOD
        elif perception.has_food:
            action = self._go_home(state, perception)
        else:
            action = self._search_food(state, perception)

        self._store_last_motion(state, perception, action)
        return action

    def _state(self, perception):
        ant_id = perception.ant_id
        if ant_id not in self._ants:
            explore_dir = Direction((2 + (ant_id * 3)) % 8)
            self._ants[ant_id] = {
                "x": 0,
                "y": 0,
                "last_action": None,
                "last_delta": (0, 0),
                "last_front_open": False,
                "known_food": set(),
                "known_colony": {(0, 0)},
                "known_walls": set(),
                "visited": {},
                "explore_dir": explore_dir,
                "turn_bias": AntAction.TURN_LEFT
                if ant_id % 2
                else AntAction.TURN_RIGHT,
            }
        return self._ants[ant_id]

    def _apply_last_motion(self, state):
        if state["last_action"] == AntAction.MOVE_FORWARD and state["last_front_open"]:
            dx, dy = state["last_delta"]
            state["x"] += dx
            state["y"] += dy

    def _store_last_motion(self, state, perception, action):
        state["last_action"] = action
        state["last_delta"] = Direction.get_delta(perception.direction)
        state["last_front_open"] = self._front_is_open(perception)

    def _remember_visible_cells(self, state, perception):
        x, y = state["x"], state["y"]
        state["visited"][(x, y)] = state["visited"].get((x, y), 0) + 1

        for (dx, dy), terrain in perception.visible_cells.items():
            pos = (x + dx, y + dy)
            if terrain == TerrainType.WALL:
                state["known_walls"].add(pos)
                state["known_food"].discard(pos)
            elif terrain == TerrainType.FOOD:
                state["known_food"].add(pos)
            elif terrain == TerrainType.COLONY:
                state["known_colony"].add(pos)
            else:
                state["known_food"].discard(pos)

    def _search_food(self, state, perception):
        if perception.can_see_food():
            return self._steer(perception, perception.get_food_direction())

        if state["known_food"]:
            target = min(
                state["known_food"],
                key=lambda p: self._distance((state["x"], state["y"]), p),
            )
            return self._steer(perception, self._direction_to(state, target))

        return self._explore(state, perception)

    def _go_home(self, state, perception):
        if perception.can_see_colony():
            return self._steer(perception, perception.get_colony_direction())

        target = min(
            state["known_colony"],
            key=lambda p: self._distance((state["x"], state["y"]), p),
        )
        return self._steer(perception, self._direction_to(state, target))

    def _explore(self, state, perception):
        front = Direction.get_delta(perception.direction)
        front_pos = (state["x"] + front[0], state["y"] + front[1])

        if not self._front_is_open(perception):
            return state["turn_bias"]

        desired = self._least_visited_visible_direction(state, perception)
        if desired is not None and random.random() < 0.70:
            return self._steer(perception, desired)

        # Keep a broad outward tendency so ants do not orbit the colony forever.
        if state["visited"].get(front_pos, 0) <= 1 and random.random() < 0.85:
            return AntAction.MOVE_FORWARD
        return self._steer(perception, state["explore_dir"].value)

    def _least_visited_visible_direction(self, state, perception):
        candidates = []
        for (dx, dy), terrain in perception.visible_cells.items():
            if (dx, dy) == (0, 0) or terrain == TerrainType.WALL:
                continue
            direction = self._direction_from_delta(dx, dy)
            pos = (state["x"] + dx, state["y"] + dy)
            score = state["visited"].get(pos, 0) + 0.05 * math.hypot(dx, dy)
            candidates.append((score, direction))
        if not candidates:
            return None
        candidates.sort(key=lambda item: item[0])
        return candidates[0][1]

    def _steer(self, perception, desired_direction):
        if desired_direction is None:
            return self._safe_random_turn(perception)

        current = perception.direction.value
        desired = desired_direction.value if isinstance(desired_direction, Direction) else desired_direction
        diff = (desired - current) % 8

        if diff == 0:
            return AntAction.MOVE_FORWARD if self._front_is_open(perception) else self._safe_random_turn(perception)
        if diff <= 4:
            return AntAction.TURN_RIGHT
        return AntAction.TURN_LEFT

    def _safe_random_turn(self, perception):
        if self._front_is_open(perception) and random.random() < 0.35:
            return AntAction.MOVE_FORWARD
        return random.choice([AntAction.TURN_LEFT, AntAction.TURN_RIGHT])

    def _front_is_open(self, perception):
        front = Direction.get_delta(perception.direction)
        terrain = perception.visible_cells.get(front)
        return terrain is not None and terrain != TerrainType.WALL

    def _direction_to(self, state, target):
        return self._direction_from_delta(target[0] - state["x"], target[1] - state["y"])

    def _direction_from_delta(self, dx, dy):
        sx = 1 if dx > 0 else -1 if dx < 0 else 0
        sy = 1 if dy > 0 else -1 if dy < 0 else 0
        for direction in Direction:
            if Direction.get_delta(direction) == (sx, sy):
                return direction.value
        return Direction.NORTH.value

    def _distance(self, a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1])
