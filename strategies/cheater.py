#!/usr/bin/env python3
"""
Q3: Cheater Strategy - has access to complete Environment
Omniscient navigation to show absolute best-case performance
"""

from ant import AntAction, AntStrategy
from environment import Direction, TerrainType
import heapq
import math

class CheaterStrategy(AntStrategy):
    """Strategy with full environment knowledge - omniscient"""
    
    def __init__(self):
        self._ants = {}
        self._env = None
    
    def set_environment(self, environment):
        """Receive full environment reference (cheating!)"""
        self._env = environment
    
    def decide_action(self, perception):
        """Omniscient decision with full map knowledge"""
        state = self._state(perception)
        
        # If no environment set, fallback to safe default
        if self._env is None:
            return AntAction.MOVE_FORWARD
        
        # Know exact ant position from environment
        if perception.ant_id in self._env.ants:
            ant_pos = self._env.ants[perception.ant_id]
            state["x"] = ant_pos[0]
            state["y"] = ant_pos[1]
        
        # Check current cell
        current = perception.visible_cells.get((0, 0))
        if not perception.has_food and current == TerrainType.FOOD:
            return AntAction.PICK_UP_FOOD
        elif perception.has_food and current == TerrainType.COLONY:
            return AntAction.DROP_FOOD
        elif perception.has_food:
            # Return home directly (cheating - know colony position)
            colony_pos = self._env.colony_positions[0] if self._env.colony_positions else (0, 0)
            return self._steer_to(perception, state, colony_pos)
        else:
            # Go to nearest food (cheating - know all food positions)
            if self._env.food_positions:
                nearest_food = min(
                    self._env.food_positions,
                    key=lambda f: math.hypot(state["x"] - f[0], state["y"] - f[1])
                )
                return self._steer_to(perception, state, nearest_food)
            return AntAction.MOVE_FORWARD
    
    def _steer_to(self, perception, state, target):
        """Steer towards target position"""
        dx = target[0] - state["x"]
        dy = target[1] - state["y"]
        
        if dx == 0 and dy == 0:
            return AntAction.MOVE_FORWARD
        
        # Find best direction towards target
        sx = 1 if dx > 0 else -1 if dx < 0 else 0
        sy = 1 if dy > 0 else -1 if dy < 0 else 0
        
        target_dir = None
        for direction in Direction:
            if Direction.get_delta(direction) == (sx, sy):
                target_dir = direction
                break
        
        if target_dir is None:
            return AntAction.MOVE_FORWARD
        
        # Check if we can move forward
        front = Direction.get_delta(perception.direction)
        terrain = perception.visible_cells.get(front)
        if terrain == TerrainType.WALL:
            return AntAction.TURN_RIGHT
        
        target_value = target_dir.value
        current_value = perception.direction.value
        diff = (target_value - current_value) % 8
        
        if diff == 0:
            return AntAction.MOVE_FORWARD
        elif diff <= 4:
            return AntAction.TURN_RIGHT
        else:
            return AntAction.TURN_LEFT
    
    def _state(self, perception):
        ant_id = perception.ant_id
        if ant_id not in self._ants:
            self._ants[ant_id] = {
                "x": 0,
                "y": 0,
            }
        return self._ants[ant_id]
