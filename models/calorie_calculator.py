import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json

class ActivityType(Enum):
    STRENGTH_TRAINING = "strength_training"
    CARDIO = "cardio"
    HIIT = "hiit"
    FLEXIBILITY = "flexibility"
    RECOVERY = "recovery"

@dataclass
class CalorieCalculation:
    """Calorie calculation result"""
    total_calories: float
    exercise_calories: float
    bmr_calories: float
    activity_calories: float
    details: Dict[str, float]

class CalorieCalculator:
    def __init__(self, config: Dict = None):
        """
        Initialize calorie calculator
        
        Args:
            config: Configuration dictionary with MET values and other settings
        """
        self.config = config or {}
        
        # MET (Metabolic Equivalent of Task) values for various activities
        self.met_values = self.config.get('mets', {
            'bicep_curl': 3.5,
            'squat': 5.0,
            'pushup': 4.0,
            'pullup': 4.5,
            'lunges': 4.0,
            'plank': 3.0,
            'crunch': 3.5,
            'leg_raise': 3.5,
            'russian_twist': 4.0,
            'jumping_jacks': 8.0,
            'high_knees': 9.0,
            'mountain_climbers': 10.0,
            'running': 11.5,
            'cycling': 8.0,
            'swimming': 9.8,
            'walking': 3.5,
            'yoga': 2.5,
            'stretching': 2.3
        })
        
        # Weight multiplier for calorie calculation
        self.weight_multiplier = self.config.get('weight_multiplier', 0.0175)
        
        # Activity level multipliers for BMR calculation
        self.activity_multipliers = {
            'sedentary': 1.2,
            'lightly_active': 1.375,
            'moderately_active': 1.55,
            'very_active': 1.725,
            'extra_active': 1.9
        }
    
    def calculate_exercise_calories(self, exercise_type: str, 
                                   weight_kg: float, 
                                   duration_minutes: float,
                                   intensity: float = 1.0,
                                   reps: Optional[int] = None) -> float:
        """
        Calculate calories burned during exercise
        
        Args:
            exercise_type: Type of exercise
            weight_kg: Weight in kilograms
            duration_minutes: Duration in minutes
            intensity: Intensity multiplier (0.5 to 2.0)
            reps: Optional number of repetitions for strength exercises
            
        Returns:
            Calories burned
        """
        # Get MET value for exercise
        met = self.met_values.get(exercise_type.lower(), 3.0)
        
        if reps is not None:
            # Adjust MET based on reps for strength training
            if exercise_type in ['bicep_curl', 'squat', 'pushup', 'pullup', 'lunges']:
                # Strength training MET increases with intensity
                met *= min(1.0 + (reps / 100), 1.5)
        
        # Apply intensity multiplier
        met *= max(0.5, min(2.0, intensity))
        
        # Calculate calories: MET * weight(kg) * time(hours)
        calories = met * weight_kg * (duration_minutes / 60)
        
        return round(calories, 1)
    
    def calculate_bmr(self, weight_kg: float, height_cm: float, 
                     age_years: int, gender: str) -> float:
        """
        Calculate Basal Metabolic Rate (BMR)
        
        Args:
            weight_kg: Weight in kilograms
            height_cm: Height in centimeters
            age_years: Age in years
            gender: 'male' or 'female'
            
        Returns:
            BMR in calories per day
        """
        # Mifflin-St Jeor Equation (most accurate)
        if gender.lower() == 'male':
            bmr = (10 * weight_kg) + (6.25 * height_cm) - (5 * age_years) + 5
        else:
            bmr = (10 * weight_kg) + (6.25 * height_cm) - (5 * age_years) - 161
        
        return round(bmr)
    
    def calculate_tdee(self, bmr: float, activity_level: str, 
                      exercise_calories: float = 0) -> float:
        """
        Calculate Total Daily Energy Expenditure (TDEE)
        
        Args:
            bmr: Basal Metabolic Rate
            activity_level: Activity level (sedentary, lightly_active, etc.)
            exercise_calories: Additional calories from exercise
            
        Returns:
            TDEE in calories per day
        """
        activity_multiplier = self.activity_multipliers.get(
            activity_level.lower(), 1.55
        )
        
        tdee = bmr * activity_multiplier + exercise_calories
        
        return round(tdee)
    
    def calculate_workout_calories(self, workout_data: Dict) -> Dict[str, float]:
        """
        Calculate calories for entire workout session
        
        Args:
            workout_data: Workout data including exercises and durations
            
        Returns:
            Dictionary with calorie calculations
        """
        total_calories = 0
        exercise_details = {}
        
        user_weight = workout_data.get('weight_kg', 70)
        user_gender = workout_data.get('gender', 'male')
        user_age = workout_data.get('age', 30)
        user_height = workout_data.get('height_cm', 170)
        
        for exercise in workout_data.get('exercises', []):
            exercise_type = exercise.get('type', '')
            duration = exercise.get('duration_minutes', 0)
            reps = exercise.get('reps', None)
            sets = exercise.get('sets', 1)
            
            if exercise_type and duration > 0:
                # Calculate calories per set
                calories_per_set = self.calculate_exercise_calories(
                    exercise_type=exercise_type,
                    weight_kg=user_weight,
                    duration_minutes=duration,
                    reps=reps
                )
                
                # Multiply by number of sets
                total_exercise_calories = calories_per_set * sets
                total_calories += total_exercise_calories
                
                exercise_details[exercise_type] = {
                    'calories_per_set': round(calories_per_set, 1),
                    'total_calories': round(total_exercise_calories, 1),
                    'duration_minutes': duration,
                    'reps': reps,
                    'sets': sets
                }
        
        # Calculate BMR for the duration of workout
        workout_hours = workout_data.get('total_duration_minutes', 0) / 60
        bmr = self.calculate_bmr(user_weight, user_height, user_age, user_gender)
        bmr_calories = (bmr / 24) * workout_hours
        
        total_with_bmr = total_calories + bmr_calories
        
        return {
            'exercise_calories': round(total_calories, 1),
            'bmr_calories': round(bmr_calories, 1),
            'total_calories': round(total_with_bmr, 1),
            'exercise_details': exercise_details,
            'calories_per_minute': round(total_with_bmr / workout_data.get('total_duration_minutes', 1), 2)
        }
    
    def calculate_daily_calories(self, user_data: Dict, 
                                workout_data: Optional[Dict] = None) -> CalorieCalculation:
        """
        Calculate total daily calorie expenditure
        
        Args:
            user_data: User data including weight, height, age, gender, activity level
            workout_data: Optional workout data for specific day
            
        Returns:
            Complete calorie calculation
        """
        # Extract user data
        weight = user_data.get('weight_kg', 70)
        height = user_data.get('height_cm', 170)
        age = user_data.get('age', 30)
        gender = user_data.get('gender', 'male')
        activity_level = user_data.get('activity_level', 'moderately_active')
        
        # Calculate BMR
        bmr = self.calculate_bmr(weight, height, age, gender)
        
        # Calculate exercise calories if workout data provided
        exercise_calories = 0
        if workout_data:
            workout_calories = self.calculate_workout_calories(workout_data)
            exercise_calories = workout_calories.get('total_calories', 0)
        
        # Calculate TDEE
        tdee = self.calculate_tdee(bmr, activity_level, exercise_calories)
        
        # Calculate activity calories (excluding exercise)
        activity_multiplier = self.activity_multipliers.get(activity_level, 1.55)
        activity_calories = (bmr * activity_multiplier) - bmr
        
        return CalorieCalculation(
            total_calories=tdee,
            exercise_calories=exercise_calories,
            bmr_calories=bmr,
            activity_calories=activity_calories,
            details={
                'bmr': bmr,
                'activity_multiplier': activity_multiplier,
                'tdee': tdee,
                'weight_kg': weight,
                'height_cm': height,
                'age': age,
                'gender': gender,
                'activity_level': activity_level
            }
        )
    
    def calculate_calorie_deficit_surplus(self, current_weight: float,
                                         target_weight: float,
                                         timeframe_weeks: int) -> Dict:
        """
        Calculate required calorie deficit or surplus for weight goal
        
        Args:
            current_weight: Current weight in kg
            target_weight: Target weight in kg
            timeframe_weeks: Timeframe in weeks
            
        Returns:
            Dictionary with calorie targets
        """
        weight_difference = target_weight - current_weight
        total_calorie_change = weight_difference * 7700  # 7700 calories per kg
        
        weekly_calorie_change = total_calorie_change / timeframe_weeks
        daily_calorie_change = weekly_calorie_change / 7
        
        if weight_difference < 0:
            # Weight loss (deficit)
            return {
                'goal': 'weight_loss',
                'weight_difference_kg': weight_difference,
                'daily_calorie_deficit': abs(round(daily_calorie_change)),
                'weekly_calorie_deficit': abs(round(weekly_calorie_change)),
                'recommended_rate_kg_per_week': abs(round(weight_difference / timeframe_weeks, 2)),
                'notes': 'Aim for 0.5-1kg weight loss per week for sustainable results'
            }
        else:
            # Weight gain (surplus)
            return {
                'goal': 'weight_gain',
                'weight_difference_kg': weight_difference,
                'daily_calorie_surplus': round(daily_calorie_change),
                'weekly_calorie_surplus': round(weekly_calorie_change),
                'recommended_rate_kg_per_week': round(weight_difference / timeframe_weeks, 2),
                'notes': 'Aim for 0.25-0.5kg muscle gain per week for lean gains'
            }
    
    def estimate_body_composition_changes(self, current_data: Dict,
                                         calorie_balance: float,
                                         protein_intake: float,
                                         training_status: str) -> Dict:
        """
        Estimate changes in body composition
        
        Args:
            current_data: Current body composition data
            calorie_balance: Daily calorie balance (+ for surplus, - for deficit)
            protein_intake: Daily protein intake in grams
            training_status: Training status (beginner, intermediate, advanced)
            
        Returns:
            Estimated body composition changes
        """
        current_weight = current_data.get('weight_kg', 70)
        current_bodyfat = current_data.get('bodyfat_percentage', 20)
        
        # Calculate lean body mass and fat mass
        current_fat_mass = current_weight * (current_bodyfat / 100)
        current_lean_mass = current_weight - current_fat_mass
        
        # Training effect on muscle retention/gain
        training_multipliers = {
            'beginner': 0.3,
            'intermediate': 0.2,
            'advanced': 0.1
        }
        
        training_multiplier = training_multipliers.get(training_status, 0.2)
        
        # Protein sufficiency
        optimal_protein = current_weight * 1.6  # 1.6g per kg
        protein_sufficiency = min(protein_intake / optimal_protein, 1.5)
        
        if calorie_balance < 0:
            # Calorie deficit (weight loss)
            weekly_fat_loss = abs(calorie_balance) * 7 / 7700  # kg per week
            
            # Muscle loss depends on protein and training
            weekly_muscle_loss = weekly_fat_loss * 0.25 * (1 - training_multiplier) * (1 - protein_sufficiency)
            
            weekly_weight_loss = weekly_fat_loss + weekly_muscle_loss
            
            new_weight = current_weight - weekly_weight_loss
            new_fat_mass = current_fat_mass - weekly_fat_loss
            new_lean_mass = current_lean_mass - weekly_muscle_loss
            
        else:
            # Calorie surplus (weight gain)
            weekly_weight_gain = calorie_balance * 7 / 7700  # kg per week
            
            # Muscle gain depends on protein and training
            weekly_muscle_gain = weekly_weight_gain * 0.7 * training_multiplier * protein_sufficiency
            weekly_fat_gain = weekly_weight_gain - weekly_muscle_gain
            
            new_weight = current_weight + weekly_weight_gain
            new_fat_mass = current_fat_mass + weekly_fat_gain
            new_lean_mass = current_lean_mass + weekly_muscle_gain
        
        # Calculate new bodyfat percentage
        if new_weight > 0:
            new_bodyfat = (new_fat_mass / new_weight) * 100
        else:
            new_bodyfat = current_bodyfat
        
        return {
            'current': {
                'weight_kg': round(current_weight, 1),
                'bodyfat_percentage': round(current_bodyfat, 1),
                'fat_mass_kg': round(current_fat_mass, 1),
                'lean_mass_kg': round(current_lean_mass, 1)
            },
            'projected': {
                'weight_kg': round(new_weight, 1),
                'bodyfat_percentage': round(new_bodyfat, 1),
                'fat_mass_kg': round(new_fat_mass, 1),
                'lean_mass_kg': round(new_lean_mass, 1)
            },
            'weekly_changes': {
                'weight_change_kg': round(new_weight - current_weight, 2),
                'fat_change_kg': round(new_fat_mass - current_fat_mass, 2),
                'muscle_change_kg': round(new_lean_mass - current_lean_mass, 2)
            }
        }
    
    def calculate_metabolic_adaptation(self, current_tdee: float,
                                      calorie_deficit: float,
                                      weeks_in_deficit: int) -> float:
        """
        Calculate metabolic adaptation during calorie restriction
        
        Args:
            current_tdee: Current Total Daily Energy Expenditure
            calorie_deficit: Daily calorie deficit
            weeks_in_deficit: Number of weeks in calorie deficit
            
        Returns:
            Adapted TDEE after metabolic adaptation
        """
        # Metabolic adaptation reduces TDEE over time in a deficit
        adaptation_rate = 0.05  # 5% reduction per week
        
        adapted_tdee = current_tdee * (1 - (adaptation_rate * min(weeks_in_deficit, 8)))
        
        # Minimum TDEE (cannot go below 80% of original)
        min_tdee = current_tdee * 0.8
        
        return max(adapted_tdee, min_tdee)
    
    def calculate_refeed_calories(self, current_tdee: float,
                                 days_in_deficit: int) -> Dict:
        """
        Calculate refeed day calories to boost metabolism
        
        Args:
            current_tdee: Current TDEE
            days_in_deficit: Number of consecutive days in calorie deficit
            
        Returns:
            Refeed day calorie targets
        """
        if days_in_deficit < 7:
            # No refeed needed
            return {
                'recommended': False,
                'reason': 'Less than 7 days in deficit',
                'calories': current_tdee
            }
        
        # Refeed every 7-14 days of deficit
        refeed_frequency = min(14, max(7, days_in_deficit))
        
        if days_in_deficit % refeed_frequency == 0:
            # Refeed day: Maintenance or slight surplus
            refeed_calories = current_tdee * 1.1  # 10% surplus
            
            return {
                'recommended': True,
                'reason': f'Day {days_in_deficit} in deficit - time for refeed',
                'calories': round(refeed_calories),
                'macronutrient_focus': 'Increase carbohydrates',
                'benefits': 'Boosts metabolism, replenishes glycogen, improves hormones'
            }
        
        return {
            'recommended': False,
            'reason': f'Not a refeed day (day {days_in_deficit} in deficit)',
            'calories': current_tdee * 0.8  # Continue deficit
        }
    
    def calculate_cardio_effectiveness(self, cardio_type: str,
                                      intensity: float,
                                      duration_minutes: float) -> Dict:
        """
        Calculate effectiveness of cardio for fat loss
        
        Args:
            cardio_type: Type of cardio (LISS, MISS, HIIT)
            intensity: Intensity level (0.5 to 2.0)
            duration_minutes: Duration in minutes
            
        Returns:
            Cardio effectiveness metrics
        """
        # MET values for different cardio types
        cardio_mets = {
            'liss': 3.5,  # Low Intensity Steady State
            'miss': 6.0,  # Moderate Intensity Steady State
            'hiit': 10.0  # High Intensity Interval Training
        }
        
        met = cardio_mets.get(cardio_type.lower(), 5.0) * intensity
        
        # Calculate calories burned per minute
        calories_per_minute = met * 3.5  # Approximate
        
        # Calculate EPOC (Excess Post-Exercise Oxygen Consumption)
        epoc_multipliers = {
            'liss': 0.05,
            'miss': 0.10,
            'hiit': 0.25
        }
        
        epoc_multiplier = epoc_multipliers.get(cardio_type.lower(), 0.1)
        epoc_calories = calories_per_minute * duration_minutes * epoc_multiplier
        
        total_calories = calories_per_minute * duration_minutes + epoc_calories
        
        # Fat vs carb oxidation
        if cardio_type.lower() == 'liss':
            fat_oxidation_percentage = 0.6  # 60% fat burning
        elif cardio_type.lower() == 'miss':
            fat_oxidation_percentage = 0.4  # 40% fat burning
        else:  # HIIT
            fat_oxidation_percentage = 0.3  # 30% fat burning during, higher after
        
        fat_calories = total_calories * fat_oxidation_percentage
        
        return {
            'cardio_type': cardio_type.upper(),
            'intensity': intensity,
            'duration_minutes': duration_minutes,
            'total_calories': round(total_calories, 1),
            'fat_calories': round(fat_calories, 1),
            'epoc_calories': round(epoc_calories, 1),
            'calories_per_minute': round(calories_per_minute, 2),
            'fat_oxidation_percentage': round(fat_oxidation_percentage * 100, 1),
            'recommendation': self.get_cardio_recommendation(cardio_type)
        }
    
    def get_cardio_recommendation(self, cardio_type: str) -> str:
        """
        Get recommendation for cardio type
        
        Args:
            cardio_type: Type of cardio
            
        Returns:
            Recommendation string
        """
        recommendations = {
            'liss': "Best for beginners, recovery days, and active recovery. Improves endurance with low joint impact.",
            'miss': "Good for general fitness and fat loss. Balanced approach for most people.",
            'hiit': "Most time-efficient for fat loss. Improves cardiovascular fitness and metabolic rate. Not recommended daily."
        }
        
        return recommendations.get(cardio_type.lower(), "Moderate intensity cardio is recommended for most fitness goals.")
    
    def calculate_protein_timing(self, total_protein: float,
                                workout_schedule: List[Dict]) -> Dict:
        """
        Calculate optimal protein timing throughout the day
        
        Args:
            total_protein: Total daily protein in grams
            workout_schedule: List of workout times
            
        Returns:
            Protein timing schedule
        """
        # Distribute protein across meals
        meals_per_day = 4  # Default
        protein_per_meal = total_protein / meals_per_day
        
        schedule = {}
        
        # Pre-workout (1-2 hours before)
        for workout in workout_schedule:
            workout_time = workout.get('time', '18:00')
            # Add pre-workout meal
            schedule[f"Pre-workout ({workout_time})"] = {
                'protein_g': protein_per_meal * 0.8,  # Slightly less
                'timing': '1-2 hours before workout',
                'recommendation': 'Moderate protein with carbs'
            }
        
        # Post-workout (within 30 minutes)
        for workout in workout_schedule:
            workout_time = workout.get('time', '18:00')
            # Add post-workout meal
            schedule[f"Post-workout"] = {
                'protein_g': protein_per_meal * 1.2,  # Slightly more
                'timing': 'Within 30 minutes after workout',
                'recommendation': 'Fast-digesting protein with carbs'
            }
        
        # Other meals distributed evenly
        remaining_meals = meals_per_day - len(schedule)
        if remaining_meals > 0:
            remaining_protein = total_protein - sum(
                meal['protein_g'] for meal in schedule.values()
            )
            protein_per_remaining_meal = remaining_protein / remaining_meals
            
            for i in range(remaining_meals):
                schedule[f"Meal {i+1}"] = {
                    'protein_g': protein_per_remaining_meal,
                    'timing': 'Every 3-4 hours',
                    'recommendation': 'Balanced meal with protein'
                }
        
        # Bedtime protein (optional)
        schedule["Bedtime"] = {
            'protein_g': total_protein * 0.1,  # 10% of daily
            'timing': '30 minutes before bed',
            'recommendation': 'Slow-digesting protein (casein)',
            'optional': True
        }
        
        return schedule