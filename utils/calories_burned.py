import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json
from datetime import datetime, timedelta

class IntensityLevel(Enum):
    VERY_LIGHT = "very_light"
    LIGHT = "light"
    MODERATE = "moderate"
    VIGOROUS = "vigorous"
    VERY_VIGOROUS = "very_vigorous"

@dataclass
class CalorieData:
    """Calorie data structure"""
    timestamp: str
    exercise: str
    duration_minutes: float
    calories_burned: float
    intensity: IntensityLevel
    met_value: float
    user_weight_kg: float
    heart_rate: Optional[float] = None
    additional_metrics: Optional[Dict] = None

class CaloriesCalculator:
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize calories calculator
        
        Args:
            config_path: Path to configuration file
        """
        self.config = self.load_config(config_path)
        
        # MET (Metabolic Equivalent of Task) database
        self.met_database = self.load_met_database()
        
        # User metabolic data
        self.user_data = {}
        
        # Calculation history
        self.calorie_history: List[CalorieData] = []
        self.max_history = 1000
        
        # Heart rate zones (for HR-based calculations)
        self.heart_rate_zones = {
            'zone_1': (0.50, 0.60),  # Very light
            'zone_2': (0.60, 0.70),  # Light
            'zone_3': (0.70, 0.80),  # Moderate
            'zone_4': (0.80, 0.90),  # Vigorous
            'zone_5': (0.90, 1.00)   # Very vigorous
        }
    
    def load_config(self, config_path: Optional[str]) -> Dict:
        """Load configuration from file"""
        if config_path:
            try:
                with open(config_path, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def load_met_database(self) -> Dict:
        """Load MET database"""
        # Comprehensive MET values for various activities
        # Source: Compendium of Physical Activities
        return {
            # Strength Training
            'weight_lifting_general': 3.5,
            'weight_lifting_vigorous': 6.0,
            'circuit_training': 8.0,
            'calisthenics': 3.8,
            'power_lifting': 6.0,
            'bodybuilding': 6.0,
            
            # Common Exercises
            'bicep_curl': 3.0,
            'tricep_extension': 3.0,
            'shoulder_press': 3.5,
            'bench_press': 3.5,
            'squat': 5.0,
            'deadlift': 6.0,
            'lunges': 4.0,
            'pushup': 3.8,
            'pullup': 4.0,
            'dips': 3.5,
            'plank': 2.8,
            'crunch': 2.5,
            'leg_raise': 3.0,
            'russian_twist': 3.5,
            
            # Cardio Exercises
            'jumping_jacks': 8.0,
            'high_knees': 9.0,
            'mountain_climbers': 8.0,
            'burpees': 10.0,
            'jump_rope_slow': 8.8,
            'jump_rope_fast': 12.3,
            'running_5mph': 8.0,
            'running_6mph': 9.8,
            'running_7mph': 11.0,
            'cycling_stationary_light': 4.8,
            'cycling_stationary_moderate': 7.0,
            'cycling_stationary_vigorous': 10.0,
            'rowing_stationary_light': 4.8,
            'rowing_stationary_vigorous': 12.0,
            
            # Sports
            'basketball': 8.0,
            'soccer': 7.0,
            'tennis': 7.3,
            'swimming_laps_light': 5.8,
            'swimming_laps_vigorous': 9.8,
            
            # Daily Activities
            'walking_2.5mph': 2.9,
            'walking_3.5mph': 3.6,
            'walking_4.5mph': 5.0,
            'cleaning': 3.5,
            'gardening': 4.0,
            'yard_work': 5.0
        }
    
    def set_user_data(self, user_data: Dict):
        """
        Set user data for calculations
        
        Args:
            user_data: Dictionary with user information
        """
        required_fields = ['weight_kg', 'height_cm', 'age', 'gender']
        
        for field in required_fields:
            if field not in user_data:
                raise ValueError(f"Missing required field: {field}")
        
        self.user_data = user_data.copy()
        
        # Calculate additional metrics
        self.user_data['bmr'] = self.calculate_bmr()
        self.user_data['vo2_max'] = self.estimate_vo2_max()
        
        # Calculate heart rate zones
        if 'resting_heart_rate' in user_data:
            self.calculate_heart_rate_zones()
    
    def calculate_bmr(self) -> float:
        """Calculate Basal Metabolic Rate"""
        weight = self.user_data.get('weight_kg', 70)
        height = self.user_data.get('height_cm', 170)
        age = self.user_data.get('age', 30)
        gender = self.user_data.get('gender', 'male').lower()
        
        # Mifflin-St Jeor Equation (most accurate)
        if gender == 'male':
            bmr = (10 * weight) + (6.25 * height) - (5 * age) + 5
        else:
            bmr = (10 * weight) + (6.25 * height) - (5 * age) - 161
        
        return round(bmr)
    
    def estimate_vo2_max(self) -> float:
        """Estimate VO2 Max based on user data"""
        age = self.user_data.get('age', 30)
        gender = self.user_data.get('gender', 'male').lower()
        
        # Simple estimation based on age and gender
        if gender == 'male':
            base_vo2 = 45 - (age - 20) * 0.4
        else:
            base_vo2 = 38 - (age - 20) * 0.3
        
        # Adjust based on activity level if available
        activity_level = self.user_data.get('activity_level', 'moderate')
        activity_multipliers = {
            'sedentary': 0.9,
            'light': 0.95,
            'moderate': 1.0,
            'active': 1.05,
            'very_active': 1.1
        }
        
        multiplier = activity_multipliers.get(activity_level, 1.0)
        vo2_max = base_vo2 * multiplier
        
        return round(vo2_max, 1)
    
    def calculate_heart_rate_zones(self):
        """Calculate heart rate zones"""
        age = self.user_data.get('age', 30)
        resting_hr = self.user_data.get('resting_heart_rate', 70)
        
        # Calculate max HR using Tanaka formula (most accurate)
        max_hr = 208 - (0.7 * age)
        
        # Calculate heart rate reserve
        hr_reserve = max_hr - resting_hr
        
        # Calculate zones based on HR reserve
        self.user_data['heart_rate_zones'] = {
            'zone_1': {
                'name': 'Very Light',
                'min': resting_hr + hr_reserve * 0.50,
                'max': resting_hr + hr_reserve * 0.60,
                'intensity': IntensityLevel.VERY_LIGHT
            },
            'zone_2': {
                'name': 'Light',
                'min': resting_hr + hr_reserve * 0.60,
                'max': resting_hr + hr_reserve * 0.70,
                'intensity': IntensityLevel.LIGHT
            },
            'zone_3': {
                'name': 'Moderate',
                'min': resting_hr + hr_reserve * 0.70,
                'max': resting_hr + hr_reserve * 0.80,
                'intensity': IntensityLevel.MODERATE
            },
            'zone_4': {
                'name': 'Vigorous',
                'min': resting_hr + hr_reserve * 0.80,
                'max': resting_hr + hr_reserve * 0.90,
                'intensity': IntensityLevel.VIGOROUS
            },
            'zone_5': {
                'name': 'Very Vigorous',
                'min': resting_hr + hr_reserve * 0.90,
                'max': max_hr,
                'intensity': IntensityLevel.VERY_VIGOROUS
            }
        }
    
    def calculate_by_met(self, exercise_type: str, 
                        duration_minutes: float,
                        intensity_multiplier: float = 1.0) -> CalorieData:
        """
        Calculate calories using MET method
        
        Args:
            exercise_type: Type of exercise
            duration_minutes: Duration in minutes
            intensity_multiplier: Intensity multiplier (0.5 to 2.0)
            
        Returns:
            CalorieData object
        """
        # Get user weight
        weight_kg = self.user_data.get('weight_kg', 70)
        
        # Get MET value for exercise
        met_value = self.met_database.get(exercise_type.lower(), 3.0)
        
        # Apply intensity multiplier
        met_value *= max(0.5, min(2.0, intensity_multiplier))
        
        # Calculate calories: MET * weight(kg) * time(hours)
        calories = met_value * weight_kg * (duration_minutes / 60)
        
        # Determine intensity level
        intensity = self.determine_intensity_level(met_value)
        
        # Create calorie data
        calorie_data = CalorieData(
            timestamp=datetime.now().isoformat(),
            exercise=exercise_type,
            duration_minutes=duration_minutes,
            calories_burned=round(calories, 1),
            intensity=intensity,
            met_value=round(met_value, 1),
            user_weight_kg=weight_kg
        )
        
        # Store in history
        self.store_calorie_data(calorie_data)
        
        return calorie_data
    
    def calculate_by_heart_rate(self, heart_rate: float,
                               duration_minutes: float,
                               exercise_type: str = "generic") -> CalorieData:
        """
        Calculate calories using heart rate method
        
        Args:
            heart_rate: Average heart rate during exercise
            duration_minutes: Duration in minutes
            exercise_type: Type of exercise
            
        Returns:
            CalorieData object
        """
        # Get user data
        weight_kg = self.user_data.get('weight_kg', 70)
        age = self.user_data.get('age', 30)
        gender = self.user_data.get('gender', 'male').lower()
        vo2_max = self.user_data.get('vo2_max', 40)
        
        # Calculate calories using heart rate method
        # Formula: Calories = (Age * 0.2017) + (Weight * 0.1988) + 
        #          (HR * 0.6309) - 55.0969) * Time / 4.184
        
        calories = (
            (age * 0.2017) +
            (weight_kg * 0.1988) +
            (heart_rate * 0.6309) - 55.0969
        ) * (duration_minutes / 4.184)
        
        # Adjust based on VO2 Max (higher VO2 max = more efficient)
        efficiency_factor = 40 / vo2_max  # Normalize to 40 ml/kg/min
        calories *= efficiency_factor
        
        # Estimate MET value from heart rate
        resting_hr = self.user_data.get('resting_heart_rate', 70)
        max_hr = 208 - (0.7 * age)
        
        if max_hr > resting_hr:
            hr_percentage = (heart_rate - resting_hr) / (max_hr - resting_hr)
            met_value = 1 + (hr_percentage * 10)  # Rough estimate
        else:
            met_value = 5.0  # Default
        
        # Determine intensity level
        intensity = self.determine_intensity_from_hr(heart_rate)
        
        # Create calorie data
        calorie_data = CalorieData(
            timestamp=datetime.now().isoformat(),
            exercise=exercise_type,
            duration_minutes=duration_minutes,
            calories_burned=round(max(calories, 0), 1),
            intensity=intensity,
            met_value=round(met_value, 1),
            user_weight_kg=weight_kg,
            heart_rate=heart_rate,
            additional_metrics={
                'hr_based': True,
                'vo2_max_used': vo2_max,
                'hr_zone': self.get_hr_zone(heart_rate)
            }
        )
        
        # Store in history
        self.store_calorie_data(calorie_data)
        
        return calorie_data
    
    def calculate_by_vo2(self, vo2_ml_per_kg_min: float,
                        duration_minutes: float,
                        exercise_type: str = "generic") -> CalorieData:
        """
        Calculate calories using VO2 method (most accurate)
        
        Args:
            vo2_ml_per_kg_min: VO2 in ml/kg/min
            duration_minutes: Duration in minutes
            exercise_type: Type of exercise
            
        Returns:
            CalorieData object
        """
        # Get user weight
        weight_kg = self.user_data.get('weight_kg', 70)
        
        # Convert VO2 to MET (1 MET = 3.5 ml/kg/min)
        met_value = vo2_ml_per_kg_min / 3.5
        
        # Calculate calories: 1 L O2 = 5 kcal
        # VO2 in L/min = (ml/kg/min * kg) / 1000
        vo2_l_per_min = (vo2_ml_per_kg_min * weight_kg) / 1000
        
        # Calories = VO2 (L/min) * 5 kcal/L * time(min)
        calories = vo2_l_per_min * 5 * duration_minutes
        
        # Determine intensity level
        intensity = self.determine_intensity_level(met_value)
        
        # Create calorie data
        calorie_data = CalorieData(
            timestamp=datetime.now().isoformat(),
            exercise=exercise_type,
            duration_minutes=duration_minutes,
            calories_burned=round(calories, 1),
            intensity=intensity,
            met_value=round(met_value, 1),
            user_weight_kg=weight_kg,
            additional_metrics={
                'vo2_ml_per_kg_min': vo2_ml_per_kg_min,
                'vo2_based': True
            }
        )
        
        # Store in history
        self.store_calorie_data(calorie_data)
        
        return calorie_data
    
    def calculate_workout_calories(self, workout_data: Dict) -> Dict:
        """
        Calculate calories for complete workout
        
        Args:
            workout_data: Workout data including exercises and durations
            
        Returns:
            Dictionary with calorie calculations
        """
        total_calories = 0
        exercise_details = []
        
        weight_kg = self.user_data.get('weight_kg', 70)
        
        for exercise in workout_data.get('exercises', []):
            exercise_type = exercise.get('type', '')
            duration = exercise.get('duration_minutes', 0)
            intensity = exercise.get('intensity', 1.0)
            reps = exercise.get('reps', None)
            sets = exercise.get('sets', 1)
            
            if exercise_type and duration > 0:
                # Calculate calories for this exercise
                calorie_data = self.calculate_by_met(
                    exercise_type=exercise_type,
                    duration_minutes=duration * sets,  # Total time for all sets
                    intensity_multiplier=intensity
                )
                
                total_calories += calorie_data.calories_burned
                
                exercise_details.append({
                    'exercise': exercise_type,
                    'duration_minutes': duration * sets,
                    'calories': round(calorie_data.calories_burned, 1),
                    'intensity': calorie_data.intensity.value,
                    'met_value': calorie_data.met_value,
                    'reps': reps,
                    'sets': sets
                })
        
        # Calculate EPOC (Excess Post-Exercise Oxygen Consumption)
        epoc_calories = self.calculate_epoc(total_calories, workout_data)
        
        total_with_epoc = total_calories + epoc_calories
        
        # Calculate workout intensity
        workout_intensity = self.calculate_workout_intensity(exercise_details)
        
        return {
            'total_calories': round(total_calories, 1),
            'epoc_calories': round(epoc_calories, 1),
            'total_with_epoc': round(total_with_epoc, 1),
            'calories_per_minute': round(total_calories / workout_data.get('total_duration_minutes', 1), 2),
            'workout_intensity': workout_intensity.value,
            'exercise_details': exercise_details,
            'user_weight_kg': weight_kg,
            'timestamp': datetime.now().isoformat()
        }
    
    def calculate_epoc(self, workout_calories: float,
                      workout_data: Dict) -> float:
        """
        Calculate EPOC (Excess Post-Exercise Oxygen Consumption)
        
        Args:
            workout_calories: Calories burned during workout
            workout_data: Workout data
            
        Returns:
            Estimated EPOC calories
        """
        # EPOC depends on workout intensity and duration
        total_duration = workout_data.get('total_duration_minutes', 30)
        avg_intensity = workout_data.get('avg_intensity', 1.0)
        
        # Higher intensity = more EPOC
        intensity_factor = min(avg_intensity, 2.0) / 2.0
        
        # Duration factor (longer workouts have more EPOC)
        duration_factor = min(total_duration / 60, 1.0)  # Normalize to 60 minutes
        
        # Calculate EPOC as percentage of workout calories
        # Typical EPOC range: 6-15% of workout calories
        epoc_percentage = 0.06 + (intensity_factor * 0.09)
        
        # Adjust for duration
        epoc_percentage *= duration_factor
        
        epoc_calories = workout_calories * epoc_percentage
        
        return round(epoc_calories, 1)
    
    def calculate_workout_intensity(self, exercise_details: List[Dict]) -> IntensityLevel:
        """
        Calculate overall workout intensity
        
        Args:
            exercise_details: List of exercise details
            
        Returns:
            Workout intensity level
        """
        if not exercise_details:
            return IntensityLevel.LIGHT
        
        # Calculate weighted average MET
        total_duration = sum(ex['duration_minutes'] for ex in exercise_details)
        
        if total_duration == 0:
            return IntensityLevel.LIGHT
        
        weighted_met = sum(
            ex['met_value'] * ex['duration_minutes'] 
            for ex in exercise_details
        ) / total_duration
        
        return self.determine_intensity_level(weighted_met)
    
    def determine_intensity_level(self, met_value: float) -> IntensityLevel:
        """
        Determine intensity level from MET value
        
        Args:
            met_value: MET value
            
        Returns:
            Intensity level
        """
        if met_value < 3.0:
            return IntensityLevel.VERY_LIGHT
        elif met_value < 6.0:
            return IntensityLevel.LIGHT
        elif met_value < 8.0:
            return IntensityLevel.MODERATE
        elif met_value < 10.0:
            return IntensityLevel.VIGOROUS
        else:
            return IntensityLevel.VERY_VIGOROUS
    
    def determine_intensity_from_hr(self, heart_rate: float) -> IntensityLevel:
        """
        Determine intensity level from heart rate
        
        Args:
            heart_rate: Heart rate in BPM
            
        Returns:
            Intensity level
        """
        age = self.user_data.get('age', 30)
        resting_hr = self.user_data.get('resting_heart_rate', 70)
        
        # Calculate max HR
        max_hr = 208 - (0.7 * age)
        
        # Calculate percentage of HR reserve
        if max_hr > resting_hr:
            hr_percentage = (heart_rate - resting_hr) / (max_hr - resting_hr)
        else:
            hr_percentage = 0.5  # Default
        
        if hr_percentage < 0.5:
            return IntensityLevel.VERY_LIGHT
        elif hr_percentage < 0.6:
            return IntensityLevel.LIGHT
        elif hr_percentage < 0.7:
            return IntensityLevel.MODERATE
        elif hr_percentage < 0.8:
            return IntensityLevel.VIGOROUS
        else:
            return IntensityLevel.VERY_VIGOROUS
    
    def get_hr_zone(self, heart_rate: float) -> str:
        """
        Get heart rate zone
        
        Args:
            heart_rate: Heart rate in BPM
            
        Returns:
            Heart rate zone name
        """
        zones = self.user_data.get('heart_rate_zones', {})
        
        for zone_name, zone_data in zones.items():
            if zone_data['min'] <= heart_rate <= zone_data['max']:
                return zone_data['name']
        
        return "Unknown"
    
    def store_calorie_data(self, calorie_data: CalorieData):
        """
        Store calorie data in history
        
        Args:
            calorie_data: CalorieData object
        """
        self.calorie_history.append(calorie_data)
        
        # Limit history size
        if len(self.calorie_history) > self.max_history:
            self.calorie_history = self.calorie_history[-self.max_history:]
    
    def get_daily_calories(self, date: Optional[str] = None) -> Dict:
        """
        Get calorie summary for a specific day
        
        Args:
            date: Date in YYYY-MM-DD format (default: today)
            
        Returns:
            Daily calorie summary
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        # Filter calorie data for the specified date
        daily_data = [
            data for data in self.calorie_history
            if data.timestamp.startswith(date)
        ]
        
        if not daily_data:
            return {
                'date': date,
                'total_calories': 0,
                'exercise_count': 0,
                'total_duration': 0,
                'avg_intensity': 'none',
                'exercises': []
            }
        
        # Calculate totals
        total_calories = sum(data.calories_burned for data in daily_data)
        total_duration = sum(data.duration_minutes for data in daily_data)
        
        # Calculate average intensity
        intensity_values = {
            IntensityLevel.VERY_LIGHT: 1,
            IntensityLevel.LIGHT: 2,
            IntensityLevel.MODERATE: 3,
            IntensityLevel.VIGOROUS: 4,
            IntensityLevel.VERY_VIGOROUS: 5
        }
        
        avg_intensity_value = np.mean([
            intensity_values[data.intensity] for data in daily_data
        ])
        
        # Convert back to intensity level
        intensity_mapping = {
            1: 'very_light',
            2: 'light',
            3: 'moderate',
            4: 'vigorous',
            5: 'very_vigorous'
        }
        
        avg_intensity = intensity_mapping.get(round(avg_intensity_value), 'moderate')
        
        # Get unique exercises
        exercises = {}
        for data in daily_data:
            if data.exercise not in exercises:
                exercises[data.exercise] = {
                    'count': 0,
                    'total_calories': 0,
                    'total_duration': 0
                }
            
            exercises[data.exercise]['count'] += 1
            exercises[data.exercise]['total_calories'] += data.calories_burned
            exercises[data.exercise]['total_duration'] += data.duration_minutes
        
        return {
            'date': date,
            'total_calories': round(total_calories, 1),
            'exercise_count': len(daily_data),
            'total_duration': round(total_duration, 1),
            'avg_intensity': avg_intensity,
            'calories_per_hour': round(total_calories / (total_duration / 60), 1) if total_duration > 0 else 0,
            'exercises': [
                {
                    'name': ex_name,
                    'count': ex_data['count'],
                    'calories': round(ex_data['total_calories'], 1),
                    'duration': round(ex_data['total_duration'], 1)
                }
                for ex_name, ex_data in exercises.items()
            ]
        }
    
    def get_weekly_summary(self, weeks_back: int = 0) -> Dict:
        """
        Get weekly calorie summary
        
        Args:
            weeks_back: Number of weeks back from current week
            
        Returns:
            Weekly summary
        """
        end_date = datetime.now() - timedelta(weeks=weeks_back)
        start_date = end_date - timedelta(days=7)
        
        # Filter data for the week
        weekly_data = [
            data for data in self.calorie_history
            if start_date <= datetime.fromisoformat(data.timestamp.replace('Z', '+00:00')) <= end_date
        ]
        
        if not weekly_data:
            return {
                'week_start': start_date.strftime('%Y-%m-%d'),
                'week_end': end_date.strftime('%Y-%m-%d'),
                'total_calories': 0,
                'avg_daily_calories': 0,
                'workout_days': 0,
                'total_duration': 0,
                'trend': 'no_data'
            }
        
        # Group by day
        daily_totals = {}
        for data in weekly_data:
            date = data.timestamp.split('T')[0]
            if date not in daily_totals:
                daily_totals[date] = {
                    'calories': 0,
                    'duration': 0,
                    'exercises': set()
                }
            
            daily_totals[date]['calories'] += data.calories_burned
            daily_totals[date]['duration'] += data.duration_minutes
            daily_totals[date]['exercises'].add(data.exercise)
        
        # Calculate weekly totals
        total_calories = sum(day['calories'] for day in daily_totals.values())
        total_duration = sum(day['duration'] for day in daily_totals.values())
        workout_days = len(daily_totals)
        
        # Calculate trend (compare to previous week if available)
        trend = 'stable'
        if weeks_back == 0 and len(self.calorie_history) > 7:
            # Get previous week data
            prev_week_end = start_date
            prev_week_start = prev_week_end - timedelta(days=7)
            
            prev_week_data = [
                data for data in self.calorie_history
                if prev_week_start <= datetime.fromisoformat(data.timestamp.replace('Z', '+00:00')) < prev_week_end
            ]
            
            if prev_week_data:
                prev_week_calories = sum(data.calories_burned for data in prev_week_data)
                
                if total_calories > prev_week_calories * 1.1:
                    trend = 'increasing'
                elif total_calories < prev_week_calories * 0.9:
                    trend = 'decreasing'
        
        return {
            'week_start': start_date.strftime('%Y-%m-%d'),
            'week_end': end_date.strftime('%Y-%m-%d'),
            'total_calories': round(total_calories, 1),
            'avg_daily_calories': round(total_calories / 7, 1),
            'workout_days': workout_days,
            'total_duration': round(total_duration, 1),
            'avg_daily_duration': round(total_duration / 7, 1),
            'most_common_exercise': self.get_most_common_exercise(weekly_data),
            'highest_calorie_day': max(daily_totals.items(), key=lambda x: x[1]['calories'])[0] if daily_totals else None,
            'trend': trend,
            'daily_breakdown': {
                date: {
                    'calories': round(day['calories'], 1),
                    'duration': round(day['duration'], 1),
                    'exercise_count': len(day['exercises'])
                }
                for date, day in daily_totals.items()
            }
        }
    
    def get_most_common_exercise(self, data_list: List[CalorieData]) -> str:
        """Get most common exercise from data list"""
        if not data_list:
            return "None"
        
        exercise_counts = {}
        for data in data_list:
            exercise_counts[data.exercise] = exercise_counts.get(data.exercise, 0) + 1
        
        return max(exercise_counts.items(), key=lambda x: x[1])[0]
    
    def estimate_weight_loss(self, daily_calorie_deficit: float,
                            current_weight: float) -> Dict:
        """
        Estimate weight loss from calorie deficit
        
        Args:
            daily_calorie_deficit: Daily calorie deficit
            current_weight: Current weight in kg
            
        Returns:
            Weight loss estimation
        """
        # 7700 calories = 1 kg of fat
        weekly_weight_loss = (daily_calorie_deficit * 7) / 7700
        monthly_weight_loss = weekly_weight_loss * 4
        
        # Estimate timeline for common weight loss goals
        goals = {
            '1kg': 7700 / daily_calorie_deficit if daily_calorie_deficit > 0 else 0,
            '5kg': (7700 * 5) / daily_calorie_deficit if daily_calorie_deficit > 0 else 0,
            '10kg': (7700 * 10) / daily_calorie_deficit if daily_calorie_deficit > 0 else 0
        }
        
        # Safe weight loss rate: 0.5-1kg per week
        safe_rate = weekly_weight_loss <= 1.0
        
        return {
            'current_weight_kg': current_weight,
            'daily_calorie_deficit': daily_calorie_deficit,
            'weekly_weight_loss_kg': round(weekly_weight_loss, 2),
            'monthly_weight_loss_kg': round(monthly_weight_loss, 2),
            'projected_weight_1month': round(current_weight - monthly_weight_loss, 1),
            'projected_weight_3months': round(current_weight - (monthly_weight_loss * 3), 1),
            'days_to_goals': {
                goal: round(days, 1) for goal, days in goals.items()
            },
            'safe_rate': safe_rate,
            'recommendation': "Aim for 0.5-1kg per week for sustainable weight loss" if safe_rate else "Consider reducing deficit for healthier weight loss"
        }
    
    def calculate_tdee(self, include_exercise: bool = True) -> float:
        """
        Calculate Total Daily Energy Expenditure
        
        Args:
            include_exercise: Whether to include exercise calories
            
        Returns:
            TDEE in calories
        """
        bmr = self.user_data.get('bmr', self.calculate_bmr())
        
        # Activity multiplier based on lifestyle
        activity_level = self.user_data.get('activity_level', 'moderate')
        activity_multipliers = {
            'sedentary': 1.2,
            'lightly_active': 1.375,
            'moderately_active': 1.55,
            'very_active': 1.725,
            'extra_active': 1.9
        }
        
        multiplier = activity_multipliers.get(activity_level, 1.55)
        
        tdee = bmr * multiplier
        
        # Add exercise calories if requested
        if include_exercise:
            # Get today's exercise calories
            today_summary = self.get_daily_calories()
            tdee += today_summary['total_calories']
        
        return round(tdee)
    
    def generate_calorie_report(self, period_days: int = 7) -> Dict:
        """
        Generate comprehensive calorie report
        
        Args:
            period_days: Number of days to include in report
            
        Returns:
            Comprehensive calorie report
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=period_days)
        
        # Filter data for the period
        period_data = [
            data for data in self.calorie_history
            if start_date <= datetime.fromisoformat(data.timestamp.replace('Z', '+00:00')) <= end_date
        ]
        
        if not period_data:
            return {
                'period_start': start_date.strftime('%Y-%m-%d'),
                'period_end': end_date.strftime('%Y-%m-%d'),
                'total_calories': 0,
                'message': 'No data available for this period'
            }
        
        # Calculate statistics
        total_calories = sum(data.calories_burned for data in period_data)
        total_duration = sum(data.duration_minutes for data in period_data)
        
        # Intensity distribution
        intensity_counts = {}
        for data in period_data:
            intensity = data.intensity.value
            intensity_counts[intensity] = intensity_counts.get(intensity, 0) + 1
        
        # Exercise distribution
        exercise_calories = {}
        for data in period_data:
            exercise = data.exercise
            exercise_calories[exercise] = exercise_calories.get(exercise, 0) + data.calories_burned
        
        # Time of day analysis
        time_slots = {
            'morning': 0,
            'afternoon': 0,
            'evening': 0,
            'night': 0
        }
        
        for data in period_data:
            hour = datetime.fromisoformat(data.timestamp.replace('Z', '+00:00')).hour
            
            if 5 <= hour < 12:
                time_slots['morning'] += data.calories_burned
            elif 12 <= hour < 17:
                time_slots['afternoon'] += data.calories_burned
            elif 17 <= hour < 22:
                time_slots['evening'] += data.calories_burned
            else:
                time_slots['night'] += data.calories_burned
        
        # Calculate efficiency (calories per minute)
        efficiency = total_calories / total_duration if total_duration > 0 else 0
        
        # Generate insights
        insights = []
        
        if efficiency > 10:
            insights.append("High calorie burn efficiency - intense workouts!")
        elif efficiency < 5:
            insights.append("Consider increasing workout intensity for better calorie burn.")
        
        if time_slots['evening'] > time_slots['morning'] * 2:
            insights.append("Most workouts in evening - consider morning workouts for metabolism boost.")
        
        # Most effective exercise
        if exercise_calories:
            best_exercise = max(exercise_calories.items(), key=lambda x: x[1])[0]
            insights.append(f"Most effective exercise: {best_exercise}")
        
        return {
            'period_start': start_date.strftime('%Y-%m-%d'),
            'period_end': end_date.strftime('%Y-%m-%d'),
            'total_calories': round(total_calories, 1),
            'total_duration_hours': round(total_duration / 60, 1),
            'avg_daily_calories': round(total_calories / period_days, 1),
            'calories_per_hour': round(total_calories / (total_duration / 60), 1) if total_duration > 0 else 0,
            'efficiency_cal_per_min': round(efficiency, 2),
            'intensity_distribution': intensity_counts,
            'exercise_distribution': {
                ex: round(cals, 1) for ex, cals in exercise_calories.items()
            },
            'time_distribution': {
                slot: round(cals, 1) for slot, cals in time_slots.items()
            },
            'insights': insights,
            'recommendations': self.generate_recommendations(period_data)
        }
    
    def generate_recommendations(self, period_data: List[CalorieData]) -> List[str]:
        """
        Generate personalized recommendations
        
        Args:
            period_data: List of calorie data
            
        Returns:
            List of recommendations
        """
        recommendations = []
        
        if not period_data:
            recommendations.append("Start tracking your workouts to get personalized recommendations.")
            return recommendations
        
        # Check for variety
        unique_exercises = len(set(data.exercise for data in period_data))
        if unique_exercises < 3:
            recommendations.append("Add more exercise variety for balanced fitness development.")
        
        # Check intensity distribution
        intensities = [data.intensity.value for data in period_data]
        if 'very_vigorous' not in intensities:
            recommendations.append("Consider adding high-intensity workouts for maximum calorie burn.")
        
        # Check duration
        total_duration = sum(data.duration_minutes for data in period_data)
        avg_daily_duration = total_duration / 7  # Assume weekly analysis
        
        if avg_daily_duration < 30:
            recommendations.append("Aim for at least 30 minutes of exercise daily.")
        elif avg_daily_duration > 120:
            recommendations.append("Ensure adequate recovery with longer workout durations.")
        
        # Check consistency
        dates = set(data.timestamp.split('T')[0] for data in period_data)
        if len(dates) < 3:
            recommendations.append("Improve consistency - aim for at least 3 workouts per week.")
        
        return recommendations