import json
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import random

class FitnessGoal(Enum):
    WEIGHT_LOSS = "weight_loss"
    MUSCLE_GAIN = "muscle_gain"
    STRENGTH = "strength"
    ENDURANCE = "endurance"
    GENERAL_FITNESS = "general_fitness"
    TONING = "toning"

class FitnessLevel(Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    ATHLETE = "athlete"

@dataclass
class UserProfile:
    """User profile data"""
    age: int
    weight: float  # kg
    height: float  # cm
    gender: str
    fitness_goal: FitnessGoal
    fitness_level: FitnessLevel
    available_equipment: List[str]
    available_time: int  # minutes per day
    workout_days: int   # days per week
    injuries: List[str]
    preferences: Dict[str, any]

@dataclass
class Exercise:
    """Exercise data structure"""
    id: str
    name: str
    category: str
    difficulty: str
    equipment: List[str]
    muscles_worked: List[str]
    calories_per_minute: float
    reps_range: Dict[str, List[int]]
    sets_range: Dict[str, List[int]]

@dataclass
class WorkoutSession:
    """Individual workout session"""
    date: datetime
    exercises: List[Dict]
    duration: int  # minutes
    total_calories: float
    intensity: str
    notes: Optional[str] = None

@dataclass
class WorkoutPlan:
    """Complete workout plan"""
    name: str
    goal: FitnessGoal
    level: FitnessLevel
    duration_weeks: int
    weekly_schedule: Dict[str, WorkoutSession]
    progression_rate: float

class WorkoutRecommender:
    def __init__(self, exercises_data: Dict, workout_plans_data: Dict):
        """
        Initialize workout recommender
        
        Args:
            exercises_data: Exercises JSON data
            workout_plans_data: Workout plans JSON data
        """
        self.exercises = self.load_exercises(exercises_data)
        self.workout_plans = self.load_workout_plans(workout_plans_data)
        
        # Exercise categories
        self.categories = {
            'strength': ['bicep_curl', 'squat', 'pushup', 'pullup', 'lunges'],
            'cardio': ['jumping_jacks', 'high_knees', 'mountain_climbers'],
            'core': ['plank', 'crunch', 'leg_raise', 'russian_twist'],
            'flexibility': ['hamstring_stretch', 'quad_stretch']
        }
        
        # Muscle group mapping
        self.muscle_groups = {
            'chest': ['pushup', 'bench_press'],
            'back': ['pullup', 'lat_pulldown'],
            'legs': ['squat', 'lunges', 'leg_press'],
            'shoulders': ['shoulder_press', 'lateral_raise'],
            'arms': ['bicep_curl', 'tricep_extension'],
            'core': ['plank', 'crunch', 'russian_twist']
        }
    
    def load_exercises(self, exercises_data: Dict) -> Dict[str, Exercise]:
        """Load exercises from JSON data"""
        exercises = {}
        
        for category, category_exercises in exercises_data.get('exercises', {}).items():
            for exercise_data in category_exercises:
                exercise = Exercise(
                    id=exercise_data.get('id', ''),
                    name=exercise_data.get('name', ''),
                    category=category,
                    difficulty=exercise_data.get('difficulty', 'beginner'),
                    equipment=exercise_data.get('equipment', []),
                    muscles_worked=exercise_data.get('muscles_worked', []),
                    calories_per_minute=exercise_data.get('calories_per_minute', 5.0),
                    reps_range=exercise_data.get('reps_range', {}),
                    sets_range=exercise_data.get('sets_range', {})
                )
                exercises[exercise.id] = exercise
        
        return exercises
    
    def load_workout_plans(self, workout_plans_data: Dict) -> Dict[str, WorkoutPlan]:
        """Load workout plans from JSON data"""
        plans = {}
        
        for plan_name, plan_data in workout_plans_data.get('plans', {}).items():
            try:
                goal = FitnessGoal(plan_data.get('goal', 'general_fitness'))
                level = FitnessLevel(plan_data.get('level', 'beginner'))
                
                plan = WorkoutPlan(
                    name=plan_data.get('name', plan_name),
                    goal=goal,
                    level=level,
                    duration_weeks=plan_data.get('duration_weeks', 8),
                    weekly_schedule=plan_data.get('weekly_schedule', {}),
                    progression_rate=plan_data.get('progression_rate', 0.1)
                )
                plans[plan_name] = plan
            except ValueError as e:
                print(f"Error loading plan {plan_name}: {e}")
                continue
        
        return plans
    
    def recommend_workout_plan(self, user_profile: UserProfile) -> Dict:
        """
        Recommend a workout plan based on user profile
        
        Args:
            user_profile: User profile data
            
        Returns:
            Recommended workout plan
        """
        # Calculate user's daily calorie needs
        daily_calories = self.calculate_daily_calories(user_profile)
        
        # Determine appropriate workout intensity
        intensity = self.determine_intensity(user_profile)
        
        # Select appropriate plan template
        plan_template = self.select_plan_template(user_profile)
        
        # Customize plan based on user preferences and equipment
        customized_plan = self.customize_plan(plan_template, user_profile)
        
        # Generate weekly schedule
        weekly_schedule = self.generate_weekly_schedule(customized_plan, user_profile)
        
        # Calculate progression plan
        progression_plan = self.calculate_progression(customized_plan, user_profile)
        
        return {
            'plan_name': customized_plan['name'],
            'goal': user_profile.fitness_goal.value,
            'level': user_profile.fitness_level.value,
            'duration_weeks': customized_plan.get('duration_weeks', 8),
            'weekly_schedule': weekly_schedule,
            'progression_plan': progression_plan,
            'estimated_calories_per_week': daily_calories * 7,
            'recommended_intensity': intensity,
            'notes': self.generate_workout_notes(user_profile)
        }
    
    def calculate_daily_calories(self, user_profile: UserProfile) -> float:
        """
        Calculate daily calorie needs based on user profile
        
        Args:
            user_profile: User profile data
            
        Returns:
            Daily calorie needs
        """
        # Mifflin-St Jeor Equation for BMR
        if user_profile.gender.lower() == 'male':
            bmr = (10 * user_profile.weight) + (6.25 * user_profile.height) - (5 * user_profile.age) + 5
        else:
            bmr = (10 * user_profile.weight) + (6.25 * user_profile.height) - (5 * user_profile.age) - 161
        
        # Activity multipliers
        activity_multipliers = {
            FitnessLevel.BEGINNER: 1.2,
            FitnessLevel.INTERMEDIATE: 1.375,
            FitnessLevel.ADVANCED: 1.55,
            FitnessLevel.ATHLETE: 1.725
        }
        
        activity_multiplier = activity_multipliers.get(user_profile.fitness_level, 1.2)
        
        # Goal adjustments
        goal_adjustments = {
            FitnessGoal.WEIGHT_LOSS: 0.8,
            FitnessGoal.MUSCLE_GAIN: 1.1,
            FitnessGoal.STRENGTH: 1.05,
            FitnessGoal.ENDURANCE: 1.0,
            FitnessGoal.GENERAL_FITNESS: 1.0,
            FitnessGoal.TONING: 0.9
        }
        
        goal_adjustment = goal_adjustments.get(user_profile.fitness_goal, 1.0)
        
        daily_calories = bmr * activity_multiplier * goal_adjustment
        
        return round(daily_calories)
    
    def determine_intensity(self, user_profile: UserProfile) -> str:
        """
        Determine workout intensity based on user profile
        
        Args:
            user_profile: User profile data
            
        Returns:
            Workout intensity level
        """
        if user_profile.fitness_level == FitnessLevel.BEGINNER:
            return 'low'
        elif user_profile.fitness_level == FitnessLevel.INTERMEDIATE:
            return 'moderate'
        elif user_profile.fitness_level == FitnessLevel.ADVANCED:
            return 'high'
        else:
            return 'very_high'
    
    def select_plan_template(self, user_profile: UserProfile) -> Dict:
        """
        Select appropriate workout plan template
        
        Args:
            user_profile: User profile data
            
        Returns:
            Selected plan template
        """
        # Filter plans by goal and level
        matching_plans = []
        
        for plan_name, plan in self.workout_plans.items():
            if (plan.goal == user_profile.fitness_goal and 
                plan.level == user_profile.fitness_level):
                matching_plans.append((plan_name, plan))
        
        if not matching_plans:
            # Fallback to general fitness plan
            for plan_name, plan in self.workout_plans.items():
                if plan.goal == FitnessGoal.GENERAL_FITNESS:
                    matching_plans.append((plan_name, plan))
        
        if matching_plans:
            # Select plan with closest duration to user's availability
            selected_plan = min(
                matching_plans,
                key=lambda x: abs(x[1].duration_weeks - 8)  # Default to 8 weeks
            )[1]
            
            return {
                'name': selected_plan.name,
                'goal': selected_plan.goal.value,
                'level': selected_plan.level.value,
                'duration_weeks': selected_plan.duration_weeks,
                'base_schedule': selected_plan.weekly_schedule,
                'progression_rate': selected_plan.progression_rate
            }
        
        # Default plan if no match found
        return self.create_default_plan(user_profile)
    
    def create_default_plan(self, user_profile: UserProfile) -> Dict:
        """
        Create default workout plan
        
        Args:
            user_profile: User profile data
            
        Returns:
            Default workout plan
        """
        # Basic full-body workout for beginners
        default_exercises = [
            {'id': 'squat_001', 'sets': 3, 'reps': 10},
            {'id': 'pushup_001', 'sets': 3, 'reps': 10},
            {'id': 'bicep_curl_001', 'sets': 3, 'reps': 12},
            {'id': 'plank_001', 'sets': 3, 'duration': 30}
        ]
        
        return {
            'name': 'Full Body Beginner',
            'goal': user_profile.fitness_goal.value,
            'level': 'beginner',
            'duration_weeks': 8,
            'base_schedule': {
                'monday': default_exercises,
                'wednesday': default_exercises,
                'friday': default_exercises
            },
            'progression_rate': 0.1
        }
    
    def customize_plan(self, plan_template: Dict, user_profile: UserProfile) -> Dict:
        """
        Customize plan based on user equipment and preferences
        
        Args:
            plan_template: Base plan template
            user_profile: User profile data
            
        Returns:
            Customized plan
        """
        customized_plan = plan_template.copy()
        
        # Filter exercises based on available equipment
        available_equipment = set(user_profile.available_equipment)
        
        # Adjust exercises for each day
        for day, exercises in plan_template.get('base_schedule', {}).items():
            customized_exercises = []
            
            for exercise_spec in exercises:
                exercise_id = exercise_spec.get('id', '')
                
                if exercise_id in self.exercises:
                    exercise = self.exercises[exercise_id]
                    
                    # Check if exercise requires equipment user doesn't have
                    required_equipment = set(exercise.equipment)
                    
                    if required_equipment and 'bodyweight' not in exercise.equipment:
                        if not required_equipment.intersection(available_equipment):
                            # Find alternative exercise
                            alternative = self.find_alternative_exercise(
                                exercise, available_equipment
                            )
                            if alternative:
                                exercise_spec['id'] = alternative.id
                                exercise_spec['name'] = alternative.name
                    
                    customized_exercises.append(exercise_spec)
            
            customized_plan['base_schedule'][day] = customized_exercises
        
        # Adjust for injuries
        if user_profile.injuries:
            customized_plan = self.adjust_for_injuries(customized_plan, user_profile.injuries)
        
        # Adjust for time availability
        if user_profile.available_time > 0:
            customized_plan = self.adjust_for_time(
                customized_plan, user_profile.available_time
            )
        
        return customized_plan
    
    def find_alternative_exercise(self, original_exercise: Exercise, 
                                 available_equipment: set) -> Optional[Exercise]:
        """
        Find alternative exercise based on available equipment
        
        Args:
            original_exercise: Original exercise
            available_equipment: Available equipment
            
        Returns:
            Alternative exercise or None
        """
        # Find exercises that work similar muscle groups
        target_muscles = original_exercise.muscles_worked
        
        for exercise_id, exercise in self.exercises.items():
            if exercise_id == original_exercise.id:
                continue
            
            # Check muscle group overlap
            muscle_overlap = set(exercise.muscles_worked).intersection(target_muscles)
            
            if muscle_overlap:
                # Check equipment requirements
                required_equipment = set(exercise.equipment)
                
                if (not required_equipment or 
                    'bodyweight' in exercise.equipment or
                    required_equipment.intersection(available_equipment)):
                    return exercise
        
        return None
    
    def adjust_for_injuries(self, plan: Dict, injuries: List[str]) -> Dict:
        """
        Adjust plan for user injuries
        
        Args:
            plan: Workout plan
            injuries: List of injuries
            
        Returns:
            Adjusted plan
        """
        # Map injuries to exercises to avoid
        injury_mapping = {
            'knee': ['squat', 'lunges', 'jumping_jacks'],
            'shoulder': ['pushup', 'pullup', 'shoulder_press'],
            'back': ['deadlift', 'bent_over_row'],
            'wrist': ['pushup', 'plank'],
            'ankle': ['jumping_jacks', 'lunges']
        }
        
        exercises_to_avoid = []
        for injury in injuries:
            injury_lower = injury.lower()
            for key, exercises in injury_mapping.items():
                if key in injury_lower:
                    exercises_to_avoid.extend(exercises)
        
        exercises_to_avoid = set(exercises_to_avoid)
        
        # Remove or replace problematic exercises
        for day, exercises in plan.get('base_schedule', {}).items():
            safe_exercises = []
            
            for exercise_spec in exercises:
                exercise_id = exercise_spec.get('id', '')
                exercise_name = self.exercises.get(exercise_id, Exercise('', '', '', '', [], [], 0.0, {}, {})).name.lower()
                
                should_avoid = any(
                    avoid_exercise in exercise_name 
                    for avoid_exercise in exercises_to_avoid
                )
                
                if not should_avoid:
                    safe_exercises.append(exercise_spec)
                else:
                    # Find safe alternative
                    original_exercise = self.exercises.get(exercise_id)
                    if original_exercise:
                        # Find alternative that doesn't trigger injuries
                        for alt_exercise_id, alt_exercise in self.exercises.items():
                            if alt_exercise_id == exercise_id:
                                continue
                            
                            alt_exercise_name_lower = alt_exercise.name.lower()
                            safe_alternative = not any(
                                avoid_exercise in alt_exercise_name_lower
                                for avoid_exercise in exercises_to_avoid
                            )
                            
                            if safe_alternative:
                                # Check muscle group similarity
                                muscle_overlap = set(alt_exercise.muscles_worked).intersection(
                                    set(original_exercise.muscles_worked)
                                )
                                
                                if muscle_overlap:
                                    exercise_spec['id'] = alt_exercise_id
                                    exercise_spec['name'] = alt_exercise.name
                                    safe_exercises.append(exercise_spec)
                                    break
            
            plan['base_schedule'][day] = safe_exercises
        
        return plan
    
    def adjust_for_time(self, plan: Dict, available_time: int) -> Dict:
        """
        Adjust plan based on available time
        
        Args:
            plan: Workout plan
            available_time: Available minutes per session
            
        Returns:
            Time-adjusted plan
        """
        estimated_time_per_exercise = 5  # minutes per exercise including rest
        
        for day, exercises in plan.get('base_schedule', {}).items():
            total_exercises = len(exercises)
            estimated_total_time = total_exercises * estimated_time_per_exercise
            
            if estimated_total_time > available_time:
                # Reduce number of exercises
                exercises_to_keep = max(1, available_time // estimated_time_per_exercise)
                
                # Keep compound exercises (work multiple muscle groups)
                compound_exercises = []
                isolation_exercises = []
                
                for exercise_spec in exercises:
                    exercise_id = exercise_spec.get('id', '')
                    exercise = self.exercises.get(exercise_id)
                    
                    if exercise and len(exercise.muscles_worked) >= 3:
                        compound_exercises.append(exercise_spec)
                    else:
                        isolation_exercises.append(exercise_spec)
                
                # Prioritize compound exercises
                kept_exercises = compound_exercises[:exercises_to_keep]
                if len(kept_exercises) < exercises_to_keep:
                    # Add some isolation exercises if needed
                    remaining_slots = exercises_to_keep - len(kept_exercises)
                    kept_exercises.extend(isolation_exercises[:remaining_slots])
                
                plan['base_schedule'][day] = kept_exercises
        
        return plan
    
    def generate_weekly_schedule(self, plan: Dict, user_profile: UserProfile) -> Dict[str, List]:
        """
        Generate detailed weekly schedule
        
        Args:
            plan: Workout plan
            user_profile: User profile data
            
        Returns:
            Weekly schedule with exercise details
        """
        weekly_schedule = {}
        
        for day, exercises in plan.get('base_schedule', {}).items():
            day_schedule = []
            
            for exercise_spec in exercises:
                exercise_id = exercise_spec.get('id', '')
                exercise = self.exercises.get(exercise_id)
                
                if exercise:
                    # Determine sets and reps based on fitness level
                    sets_range = exercise.sets_range.get(user_profile.fitness_level.value, [2, 3])
                    reps_range = exercise.reps_range.get(user_profile.fitness_level.value, [8, 12])
                    
                    # Adjust based on goal
                    if user_profile.fitness_goal == FitnessGoal.STRENGTH:
                        sets = max(sets_range)
                        reps = min(reps_range)
                    elif user_profile.fitness_goal == FitnessGoal.ENDURANCE:
                        sets = min(sets_range)
                        reps = max(reps_range)
                    else:  # General fitness
                        sets = sum(sets_range) // 2
                        reps = sum(reps_range) // 2
                    
                    exercise_details = {
                        'name': exercise.name,
                        'category': exercise.category,
                        'difficulty': exercise.difficulty,
                        'sets': sets,
                        'reps': reps,
                        'estimated_time_minutes': 3,  # Base time per set
                        'rest_between_sets': 60,  # Seconds
                        'muscles_worked': exercise.muscles_worked,
                        'instructions': f"Perform {sets} sets of {reps} reps",
                        'calories_per_set': exercise.calories_per_minute * 0.5  # Estimate
                    }
                    
                    day_schedule.append(exercise_details)
            
            weekly_schedule[day] = day_schedule
        
        return weekly_schedule
    
    def calculate_progression(self, plan: Dict, user_profile: UserProfile) -> List[Dict]:
        """
        Calculate progression plan
        
        Args:
            plan: Workout plan
            user_profile: User profile data
            
        Returns:
            Progression plan for each week
        """
        progression_rate = plan.get('progression_rate', 0.1)
        duration_weeks = plan.get('duration_weeks', 8)
        
        progression_plan = []
        
        for week in range(1, duration_weeks + 1):
            week_plan = {
                'week': week,
                'intensity_increase': round(progression_rate * week, 2),
                'notes': [],
                'adjustments': {}
            }
            
            # Increase volume every 2 weeks
            if week % 2 == 0:
                week_plan['adjustments']['volume_increase'] = '10%'
                week_plan['notes'].append(f"Week {week}: Increase weight or reps by 10%")
            
            # Deload week every 4 weeks
            if week % 4 == 0:
                week_plan['adjustments']['deload'] = True
                week_plan['notes'].append(f"Week {week}: Deload week - reduce intensity by 30%")
            
            # Add new exercises every 3 weeks for variety
            if week % 3 == 0 and week > 3:
                week_plan['adjustments']['new_exercise'] = True
                week_plan['notes'].append(f"Week {week}: Introduce one new exercise")
            
            progression_plan.append(week_plan)
        
        return progression_plan
    
    def generate_workout_notes(self, user_profile: UserProfile) -> List[str]:
        """
        Generate workout notes and tips
        
        Args:
            user_profile: User profile data
            
        Returns:
            List of notes and tips
        """
        notes = []
        
        # General tips based on fitness level
        if user_profile.fitness_level == FitnessLevel.BEGINNER:
            notes.extend([
                "Focus on proper form over heavy weights",
                "Start with 2-3 workouts per week",
                "Allow at least 48 hours between strength workouts",
                "Don't skip warm-up and cool-down"
            ])
        elif user_profile.fitness_level == FitnessLevel.INTERMEDIATE:
            notes.extend([
                "Gradually increase weight or reps each week",
                "Incorporate progressive overload",
                "Consider split routines (upper/lower body)",
                "Track your progress consistently"
            ])
        else:
            notes.extend([
                "Implement periodization in your training",
                "Focus on weak points",
                "Consider advanced techniques (drop sets, supersets)",
                "Prioritize recovery and nutrition"
            ])
        
        # Goal-specific tips
        if user_profile.fitness_goal == FitnessGoal.WEIGHT_LOSS:
            notes.extend([
                "Include cardio sessions 3-5 times per week",
                "Monitor calorie intake",
                "High-intensity interval training (HIIT) is effective",
                "Stay consistent with your workouts"
            ])
        elif user_profile.fitness_goal == FitnessGoal.MUSCLE_GAIN:
            notes.extend([
                "Focus on compound movements",
                "Eat in a calorie surplus with adequate protein",
                "Get sufficient sleep (7-9 hours)",
                "Train each muscle group 2-3 times per week"
            ])
        elif user_profile.fitness_goal == FitnessGoal.STRENGTH:
            notes.extend([
                "Lower reps (3-6) with heavier weights",
                "Longer rest periods between sets (2-3 minutes)",
                "Focus on core lifts (squat, deadlift, bench press)",
                "Prioritize recovery between heavy sessions"
            ])
        
        # Equipment-specific tips
        if 'bodyweight' in user_profile.available_equipment:
            notes.append("Bodyweight exercises: Focus on progression (e.g., incline to regular pushups)")
        
        if 'dumbbells' in user_profile.available_equipment:
            notes.append("Dumbbells allow for unilateral training - address muscle imbalances")
        
        return notes
    
    def generate_workout_for_today(self, user_profile: UserProfile, 
                                  day_of_week: str = None) -> Dict:
        """
        Generate today's workout
        
        Args:
            user_profile: User profile data
            day_of_week: Optional specific day
            
        Returns:
            Today's workout plan
        """
        if day_of_week is None:
            # Get current day
            day_of_week = datetime.now().strftime('%A').lower()
        
        # Get full plan
        full_plan = self.recommend_workout_plan(user_profile)
        
        # Get today's workout from schedule
        weekly_schedule = full_plan.get('weekly_schedule', {})
        
        if day_of_week in weekly_schedule:
            today_workout = weekly_schedule[day_of_week]
        else:
            # If no workout scheduled for today, suggest active recovery
            today_workout = self.generate_active_recovery_workout(user_profile)
        
        # Calculate estimated calories and duration
        total_calories = sum(
            exercise.get('calories_per_set', 0) * exercise.get('sets', 0)
            for exercise in today_workout
        )
        
        total_duration = len(today_workout) * 3 * 5  # Rough estimate
        
        return {
            'day': day_of_week,
            'exercises': today_workout,
            'estimated_duration_minutes': total_duration,
            'estimated_calories_burned': total_calories,
            'intensity': full_plan.get('recommended_intensity', 'moderate'),
            'notes': full_plan.get('notes', [])
        }
    
    def generate_active_recovery_workout(self, user_profile: UserProfile) -> List[Dict]:
        """
        Generate active recovery workout
        
        Args:
            user_profile: User profile data
            
        Returns:
            Active recovery workout
        """
        recovery_exercises = [
            {
                'name': 'Light Walking',
                'category': 'cardio',
                'duration_minutes': 20,
                'intensity': 'low',
                'instructions': 'Walk at a comfortable pace',
                'calories': 100
            },
            {
                'name': 'Dynamic Stretching',
                'category': 'flexibility',
                'duration_minutes': 10,
                'intensity': 'low',
                'instructions': 'Perform leg swings, arm circles, torso twists',
                'calories': 30
            },
            {
                'name': 'Foam Rolling',
                'category': 'recovery',
                'duration_minutes': 10,
                'intensity': 'low',
                'instructions': 'Roll major muscle groups for 30 seconds each',
                'calories': 20
            }
        ]
        
        return recovery_exercises