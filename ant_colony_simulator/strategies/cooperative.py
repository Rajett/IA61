from environment import Direction, TerrainType, AntPerception
from ant import AntAction, AntStrategy

import math
import random


class CooperativeStrategy(AntStrategy):
    """Pheromone-based strategy without storing map locations."""

    def __init__(self):
        """Initialize the strategy with last action tracking"""
        self._turn_bias = {}
        self._previous_has_food = {}
        self._turnaround_steps = {}
        self._explore_dir = {}

    def decide_action(self, perception: AntPerception) -> AntAction:
        """Decide an action based on current perception"""
        self._turn_bias.setdefault(
            perception.ant_id,
            AntAction.TURN_LEFT if perception.ant_id % 2 else AntAction.TURN_RIGHT,
        )
        self._previous_has_food.setdefault(perception.ant_id, perception.has_food)
        self._turnaround_steps.setdefault(perception.ant_id, 0)
        exploration_dirs = [
            Direction.SOUTHEAST.value,
            Direction.EAST.value,
            Direction.SOUTH.value,
            Direction.SOUTHEAST.value,
            Direction.SOUTHEAST.value,
            Direction.NORTHEAST.value,
        ]
        self._explore_dir.setdefault(
            perception.ant_id, exploration_dirs[perception.ant_id % len(exploration_dirs)]
        )

        if perception.has_food and not self._previous_has_food[perception.ant_id]:
            self._turnaround_steps[perception.ant_id] = 4
        elif not perception.has_food and self._previous_has_food[perception.ant_id]:
            self._turnaround_steps[perception.ant_id] = 3
        self._previous_has_food[perception.ant_id] = perception.has_food

        current = perception.visible_cells.get((0, 0))
        if not perception.has_food and current == TerrainType.FOOD:
            return AntAction.PICK_UP_FOOD
        if perception.has_food and current == TerrainType.COLONY:
            return AntAction.DROP_FOOD

        if perception.has_food:
            if self._turnaround_steps[perception.ant_id] > 0:
                self._turnaround_steps[perception.ant_id] -= 1
                return self._turn_bias[perception.ant_id]
            if perception.steps_taken % 3 == 0:
                return AntAction.DEPOSIT_FOOD_PHEROMONE
            if perception.can_see_colony():
                return self._steer(perception, perception.get_colony_direction())
            pheromone_dir = self._strongest_pheromone_direction(
                perception, perception.home_pheromone
            )
            if pheromone_dir is not None:
                return self._steer(perception, pheromone_dir)
            return AntAction.MOVE_FORWARD if self._front_is_open(perception) else self._wander(perception)

        if self._turnaround_steps[perception.ant_id] > 0:
            self._turnaround_steps[perception.ant_id] -= 1
            return self._turn_bias[perception.ant_id]
        if perception.steps_taken % 5 == 0:
            return AntAction.DEPOSIT_HOME_PHEROMONE
        if perception.can_see_food():
            return self._steer(perception, perception.get_food_direction())

        pheromone_dir = self._strongest_pheromone_direction(
            perception, perception.food_pheromone
        )
        if pheromone_dir is not None:
            return self._steer(perception, pheromone_dir)
        if random.random() < 0.75:
            return self._steer(perception, self._explore_dir[perception.ant_id])
        return self._wander(perception)

    def _strongest_pheromone_direction(self, perception, pheromone_map):
        best_score = 0.0
        best_direction = None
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
            if score > best_score:
                best_score = score
                best_direction = self._direction_from_delta(dx, dy)
        if best_score < 0.05:
            return None
        vector_direction = self._direction_from_delta(vx, vy)
        if vector_direction is not None:
            return vector_direction
        return best_direction

    def _wander(self, perception):
        if not self._front_is_open(perception):
            return self._turn_bias[perception.ant_id]

        # Mostly keep momentum, with enough random turns for exploration.
        roll = random.random()
        if roll < 0.72:
            return AntAction.MOVE_FORWARD
        if roll < 0.86:
            return AntAction.TURN_LEFT
        return AntAction.TURN_RIGHT

    def _steer(self, perception, desired_direction):
        if desired_direction is None:
            return self._wander(perception)

        desired = desired_direction.value if isinstance(desired_direction, Direction) else desired_direction
        current = perception.direction.value
        diff = (desired - current) % 8

        if diff == 0:
            return AntAction.MOVE_FORWARD if self._front_is_open(perception) else self._wander(perception)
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
