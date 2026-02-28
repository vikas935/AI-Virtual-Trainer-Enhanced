"""
AI Virtual Personal Trainer - Models Package
"""

from .pose_detector import EnhancedPoseDetector
from .exercise_classifier import ExerciseClassifier
from .workout_recommender import WorkoutRecommender
from .diet_planner import DietPlanner
from .calorie_calculator import CalorieCalculator

__all__ = [
    'EnhancedPoseDetector',
    'ExerciseClassifier',
    'WorkoutRecommender',
    'DietPlanner',
    'CalorieCalculator'
]