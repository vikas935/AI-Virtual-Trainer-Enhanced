"""
AI Virtual Personal Trainer - Utilities Package
"""

from .angle_calculator import calculate_angle, calculate_distance, calculate_slope
from .form_analyzer import FormAnalyzer
from .counter import SmartRepCounter
from .feedback_generator import RealTimeFeedback
from .calories_burned import CaloriesCalculator
from .progress_tracker import ProgressTracker

__all__ = [
    'calculate_angle',
    'calculate_distance',
    'calculate_slope',
    'FormAnalyzer',
    'SmartRepCounter',
    'RealTimeFeedback',
    'CaloriesCalculator',
    'ProgressTracker'
]