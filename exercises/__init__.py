"""
Exercises package - Contains all exercise implementations.
"""

from .base_exercise import BaseExercise, ExerciseState
from .squat import Squat
from .shoulder_raise import ShoulderRaise
from .leg_lift import LegLift
from .lunge import Lunge
from .pushup import Pushup
from .plank import Plank

__all__ = ['BaseExercise', 'ExerciseState', 'Squat', 'ShoulderRaise', 'LegLift', 'Lunge', 'Pushup', 'Plank']
