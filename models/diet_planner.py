import json
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import random
from datetime import datetime, timedelta

class DietGoal(Enum):
    WEIGHT_LOSS = "weight_loss"
    MUSCLE_GAIN = "muscle_gain"
    MAINTENANCE = "maintenance"
    PERFORMANCE = "performance"
    HEALTH = "health"

class DietaryRestriction(Enum):
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    GLUTEN_FREE = "gluten_free"
    DAIRY_FREE = "dairy_free"
    NUT_FREE = "nut_free"
    KETO = "keto"
    PALEO = "paleo"

@dataclass
class NutritionalRequirements:
    """Nutritional requirements for a user"""
    calories: float
    protein_g: float
    carbs_g: float
    fats_g: float
    fiber_g: float
    water_ml: float

@dataclass
class Meal:
    """Individual meal"""
    name: str
    time: str
    calories: float
    protein_g: float
    carbs_g: float
    fats_g: float
    ingredients: List[str]
    preparation: str
    category: str  # breakfast, lunch, dinner, snack

@dataclass
class DailyMealPlan:
    """Complete daily meal plan"""
    date: datetime
    meals: List[Meal]
    total_nutrition: NutritionalRequirements
    notes: List[str]

class DietPlanner:
    def __init__(self, diet_plans_data: Dict):
        """
        Initialize diet planner
        
        Args:
            diet_plans_data: Diet plans JSON data
        """
        self.diet_plans = self.load_diet_plans(diet_plans_data)
        self.food_items = self.load_food_items(diet_plans_data)
        
        # Macronutrient ratios by goal
        self.macro_ratios = {
            DietGoal.WEIGHT_LOSS: {'protein': 0.35, 'carbs': 0.40, 'fats': 0.25},
            DietGoal.MUSCLE_GAIN: {'protein': 0.35, 'carbs': 0.45, 'fats': 0.20},
            DietGoal.MAINTENANCE: {'protein': 0.30, 'carbs': 0.45, 'fats': 0.25},
            DietGoal.PERFORMANCE: {'protein': 0.30, 'carbs': 0.50, 'fats': 0.20},
            DietGoal.HEALTH: {'protein': 0.25, 'carbs': 0.45, 'fats': 0.30}
        }
        
        # Calorie adjustments
        self.calorie_adjustments = {
            DietGoal.WEIGHT_LOSS: 0.8,  # 20% deficit
            DietGoal.MUSCLE_GAIN: 1.1,  # 10% surplus
            DietGoal.MAINTENANCE: 1.0,
            DietGoal.PERFORMANCE: 1.05,
            DietGoal.HEALTH: 1.0
        }
    
    def load_diet_plans(self, diet_plans_data: Dict) -> Dict:
        """Load diet plans from JSON data"""
        return diet_plans_data.get('diet_templates', {})
    
    def load_food_items(self, diet_plans_data: Dict) -> Dict:
        """Load food items from JSON data"""
        return diet_plans_data.get('food_items', {})
    
    def calculate_requirements(self, user_data: Dict) -> NutritionalRequirements:
        """
        Calculate nutritional requirements
        
        Args:
            user_data: User data including age, weight, height, gender, activity level, goal
            
        Returns:
            Nutritional requirements
        """
        # Extract user data
        age = user_data.get('age', 25)
        weight = user_data.get('weight', 70)  # kg
        height = user_data.get('height', 170)  # cm
        gender = user_data.get('gender', 'male').lower()
        activity_level = user_data.get('activity_level', 'moderately_active')
        goal = DietGoal(user_data.get('goal', 'maintenance'))
        
        # Calculate BMR (Mifflin-St Jeor Equation)
        if gender == 'male':
            bmr = (10 * weight) + (6.25 * height) - (5 * age) + 5
        else:
            bmr = (10 * weight) + (6.25 * height) - (5 * age) - 161
        
        # Activity multipliers
        activity_multipliers = {
            'sedentary': 1.2,
            'lightly_active': 1.375,
            'moderately_active': 1.55,
            'very_active': 1.725,
            'extra_active': 1.9
        }
        
        activity_multiplier = activity_multipliers.get(activity_level, 1.55)
        
        # TDEE (Total Daily Energy Expenditure)
        tdee = bmr * activity_multiplier
        
        # Apply goal adjustment
        calorie_adjustment = self.calorie_adjustments.get(goal, 1.0)
        target_calories = tdee * calorie_adjustment
        
        # Get macronutrient ratios
        macro_ratio = self.macro_ratios.get(goal, self.macro_ratios[DietGoal.MAINTENANCE])
        
        # Calculate macronutrients (grams)
        protein_calories = target_calories * macro_ratio['protein']
        carbs_calories = target_calories * macro_ratio['carbs']
        fats_calories = target_calories * macro_ratio['fats']
        
        protein_g = protein_calories / 4  # 4 calories per gram
        carbs_g = carbs_calories / 4      # 4 calories per gram
        fats_g = fats_calories / 9        # 9 calories per gram
        
        # Calculate fiber (14g per 1000 calories)
        fiber_g = (target_calories / 1000) * 14
        
        # Calculate water (30-35 ml per kg of body weight)
        water_ml = weight * 35
        
        return NutritionalRequirements(
            calories=round(target_calories),
            protein_g=round(protein_g),
            carbs_g=round(carbs_g),
            fats_g=round(fats_g),
            fiber_g=round(fiber_g),
            water_ml=round(water_ml)
        )
    
    def generate_meal_plan(self, user_profile: Dict, 
                          requirements: NutritionalRequirements,
                          days: int = 7) -> List[DailyMealPlan]:
        """
        Generate meal plan
        
        Args:
            user_profile: User profile data
            requirements: Nutritional requirements
            days: Number of days to plan
            
        Returns:
            List of daily meal plans
        """
        meal_plans = []
        
        for day in range(days):
            date = datetime.now() + timedelta(days=day)
            
            # Get template based on user goal
            goal = DietGoal(user_profile.get('goal', 'maintenance'))
            template = self.get_diet_template(goal)
            
            if not template:
                template = self.create_default_template(goal, requirements)
            
            # Customize template for user
            customized_meals = self.customize_meals(template, user_profile, requirements)
            
            # Distribute nutrition across meals
            daily_meals = self.distribute_nutrition(customized_meals, requirements, user_profile)
            
            # Calculate total nutrition
            total_nutrition = self.calculate_daily_nutrition(daily_meals)
            
            # Generate notes
            notes = self.generate_diet_notes(user_profile, requirements)
            
            meal_plan = DailyMealPlan(
                date=date,
                meals=daily_meals,
                total_nutrition=total_nutrition,
                notes=notes
            )
            
            meal_plans.append(meal_plan)
        
        return meal_plans
    
    def get_diet_template(self, goal: DietGoal) -> Optional[Dict]:
        """
        Get diet template for specific goal
        
        Args:
            goal: Diet goal
            
        Returns:
            Diet template or None
        """
        goal_str = goal.value
        
        if goal_str in self.diet_plans:
            return self.diet_plans[goal_str]
        
        return None
    
    def create_default_template(self, goal: DietGoal, 
                               requirements: NutritionalRequirements) -> Dict:
        """
        Create default diet template
        
        Args:
            goal: Diet goal
            requirements: Nutritional requirements
            
        Returns:
            Default diet template
        """
        # Base template structure
        template = {
            'name': f'{goal.value.replace("_", " ").title()} Plan',
            'goal': goal.value,
            'meals_per_day': 3,
            'sample_meal_plan': {
                'breakfast': {
                    'calories_percentage': 0.25,
                    'protein_percentage': 0.25,
                    'carbs_percentage': 0.25,
                    'fats_percentage': 0.25
                },
                'lunch': {
                    'calories_percentage': 0.35,
                    'protein_percentage': 0.35,
                    'carbs_percentage': 0.35,
                    'fats_percentage': 0.35
                },
                'dinner': {
                    'calories_percentage': 0.30,
                    'protein_percentage': 0.30,
                    'carbs_percentage': 0.30,
                    'fats_percentage': 0.30
                },
                'snacks': {
                    'calories_percentage': 0.10,
                    'protein_percentage': 0.10,
                    'carbs_percentage': 0.10,
                    'fats_percentage': 0.10
                }
            }
        }
        
        return template
    
    def customize_meals(self, template: Dict, user_profile: Dict,
                       requirements: NutritionalRequirements) -> Dict:
        """
        Customize meals based on user preferences
        
        Args:
            template: Diet template
            user_profile: User profile data
            requirements: Nutritional requirements
            
        Returns:
            Customized meals
        """
        customized = template.copy()
        
        # Adjust for dietary restrictions
        restrictions = user_profile.get('dietary_restrictions', [])
        allergies = user_profile.get('allergies', [])
        preferences = user_profile.get('food_preferences', {})
        
        # Adjust meals based on restrictions
        if restrictions:
            customized = self.adjust_for_restrictions(customized, restrictions)
        
        # Adjust for allergies
        if allergies:
            customized = self.adjust_for_allergies(customized, allergies)
        
        # Adjust based on preferences
        if preferences:
            customized = self.adjust_for_preferences(customized, preferences)
        
        # Adjust meal frequency
        meals_per_day = user_profile.get('meals_per_day', 3)
        if meals_per_day != template.get('meals_per_day', 3):
            customized = self.adjust_meal_frequency(customized, meals_per_day, requirements)
        
        return customized
    
    def adjust_for_restrictions(self, template: Dict, 
                               restrictions: List[str]) -> Dict:
        """
        Adjust meals for dietary restrictions
        
        Args:
            template: Diet template
            restrictions: List of dietary restrictions
            
        Returns:
            Adjusted template
        """
        adjusted = template.copy()
        
        # Food substitutions based on restrictions
        substitutions = {
            'vegetarian': {
                'meat': ['tofu', 'tempeh', 'lentils', 'chickpeas', 'beans'],
                'chicken': ['tofu', 'seitan', 'lentils'],
                'beef': ['mushrooms', 'lentils', 'beans'],
                'fish': ['tofu', 'tempeh', 'algae_supplements']
            },
            'vegan': {
                'meat': ['tofu', 'tempeh', 'lentils', 'chickpeas'],
                'dairy': ['almond_milk', 'soy_milk', 'coconut_yogurt'],
                'eggs': ['flax_egg', 'chia_egg', 'commercial_egg_replacer'],
                'honey': ['maple_syrup', 'agave_nectar']
            },
            'gluten_free': {
                'wheat': ['rice', 'quinoa', 'buckwheat', 'corn'],
                'bread': ['gluten_free_bread', 'rice_cakes'],
                'pasta': ['rice_pasta', 'quinoa_pasta', 'zucchini_noodles']
            },
            'dairy_free': {
                'milk': ['almond_milk', 'soy_milk', 'oat_milk', 'coconut_milk'],
                'cheese': ['nutritional_yeast', 'vegan_cheese', 'cashew_cheese'],
                'yogurt': ['coconut_yogurt', 'almond_yogurt']
            }
        }
        
        # Apply substitutions
        if 'sample_meal_plan' in adjusted:
            for meal_type, meal_data in adjusted['sample_meal_plan'].items():
                if 'food_items' in meal_data:
                    food_items = meal_data['food_items']
                    for restriction in restrictions:
                        if restriction in substitutions:
                            for original, alternatives in substitutions[restriction].items():
                                food_items = [
                                    item.replace(original, random.choice(alternatives))
                                    if original in item else item
                                    for item in food_items
                                ]
                    meal_data['food_items'] = food_items
        
        return adjusted
    
    def adjust_for_allergies(self, template: Dict, allergies: List[str]) -> Dict:
        """
        Adjust meals for allergies
        
        Args:
            template: Diet template
            allergies: List of allergies
            
        Returns:
            Adjusted template
        """
        adjusted = template.copy()
        
        # Common allergens and alternatives
        allergen_alternatives = {
            'nuts': ['seeds', 'roasted_chickpeas', 'soy_nuts'],
            'peanuts': ['sunflower_seeds', 'pumpkin_seeds'],
            'shellfish': ['tofu', 'tempeh', 'mushrooms'],
            'soy': ['lentils', 'chickpeas', 'other_legumes'],
            'eggs': ['flax_egg', 'chia_egg', 'applesauce'],
            'wheat': ['rice', 'quinoa', 'oats', 'corn']
        }
        
        if 'sample_meal_plan' in adjusted:
            for meal_type, meal_data in adjusted['sample_meal_plan'].items():
                if 'food_items' in meal_data:
                    food_items = meal_data['food_items']
                    for allergy in allergies:
                        allergy_lower = allergy.lower()
                        for allergen, alternatives in allergen_alternatives.items():
                            if allergen in allergy_lower:
                                # Remove or replace allergenic foods
                                safe_items = []
                                for item in food_items:
                                    if allergen not in item.lower():
                                        safe_items.append(item)
                                    else:
                                        # Replace with alternative
                                        safe_items.append(random.choice(alternatives))
                                food_items = safe_items
                    meal_data['food_items'] = food_items
        
        return adjusted
    
    def adjust_for_preferences(self, template: Dict, preferences: Dict) -> Dict:
        """
        Adjust meals based on food preferences
        
        Args:
            template: Diet template
            preferences: Food preferences
            
        Returns:
            Adjusted template
        """
        adjusted = template.copy()
        
        # Apply preferences
        liked_foods = preferences.get('liked', [])
        disliked_foods = preferences.get('disliked', [])
        
        if 'sample_meal_plan' in adjusted:
            for meal_type, meal_data in adjusted['sample_meal_plan'].items():
                if 'food_items' in meal_data:
                    food_items = meal_data['food_items']
                    
                    # Remove disliked foods
                    for disliked in disliked_foods:
                        food_items = [item for item in food_items if disliked.lower() not in item.lower()]
                    
                    # Add preferred foods if meal is light
                    if liked_foods and len(food_items) < 3:
                        additional_items = random.sample(liked_foods, 
                                                        min(2, len(liked_foods)))
                        food_items.extend(additional_items)
                    
                    meal_data['food_items'] = food_items
        
        return adjusted
    
    def adjust_meal_frequency(self, template: Dict, 
                             meals_per_day: int,
                             requirements: NutritionalRequirements) -> Dict:
        """
        Adjust meal frequency
        
        Args:
            template: Diet template
            meals_per_day: Desired meals per day
            requirements: Nutritional requirements
            
        Returns:
            Adjusted template
        """
        adjusted = template.copy()
        
        current_meals = adjusted.get('meals_per_day', 3)
        
        if meals_per_day == current_meals:
            return adjusted
        
        # Calculate nutrition per meal
        calories_per_meal = requirements.calories / meals_per_day
        protein_per_meal = requirements.protein_g / meals_per_day
        carbs_per_meal = requirements.carbs_g / meals_per_day
        fats_per_meal = requirements.fats_g / meals_per_day
        
        # Create new meal distribution
        meal_distribution = {}
        
        if meals_per_day == 3:
            meal_distribution = {
                'breakfast': {'percentage': 0.30, 'time': '8:00 AM'},
                'lunch': {'percentage': 0.40, 'time': '1:00 PM'},
                'dinner': {'percentage': 0.30, 'time': '7:00 PM'}
            }
        elif meals_per_day == 4:
            meal_distribution = {
                'breakfast': {'percentage': 0.25, 'time': '8:00 AM'},
                'lunch': {'percentage': 0.30, 'time': '12:30 PM'},
                'snack': {'percentage': 0.20, 'time': '4:00 PM'},
                'dinner': {'percentage': 0.25, 'time': '7:30 PM'}
            }
        elif meals_per_day == 5:
            meal_distribution = {
                'breakfast': {'percentage': 0.20, 'time': '8:00 AM'},
                'mid_morning': {'percentage': 0.15, 'time': '11:00 AM'},
                'lunch': {'percentage': 0.25, 'time': '1:00 PM'},
                'afternoon': {'percentage': 0.15, 'time': '4:00 PM'},
                'dinner': {'percentage': 0.25, 'time': '7:00 PM'}
            }
        elif meals_per_day == 6:
            meal_distribution = {
                'breakfast': {'percentage': 0.18, 'time': '8:00 AM'},
                'mid_morning': {'percentage': 0.12, 'time': '10:30 AM'},
                'lunch': {'percentage': 0.22, 'time': '1:00 PM'},
                'afternoon': {'percentage': 0.12, 'time': '3:30 PM'},
                'evening': {'percentage': 0.18, 'time': '6:00 PM'},
                'bedtime': {'percentage': 0.18, 'time': '9:00 PM'}
            }
        
        adjusted['meals_per_day'] = meals_per_day
        adjusted['meal_distribution'] = meal_distribution
        
        return adjusted
    
    def distribute_nutrition(self, template: Dict, 
                            requirements: NutritionalRequirements,
                            user_profile: Dict) -> List[Meal]:
        """
        Distribute nutrition across meals
        
        Args:
            template: Diet template
            requirements: Nutritional requirements
            user_profile: User profile data
            
        Returns:
            List of meals with nutrition
        """
        meals = []
        
        meal_distribution = template.get('meal_distribution', {})
        if not meal_distribution:
            # Default distribution
            meal_distribution = {
                'breakfast': {'percentage': 0.25, 'time': '8:00 AM'},
                'lunch': {'percentage': 0.35, 'time': '1:00 PM'},
                'dinner': {'percentage': 0.30, 'time': '7:00 PM'},
                'snack': {'percentage': 0.10, 'time': '4:00 PM'}
            }
        
        # Sample meals database
        sample_meals = self.get_sample_meals(user_profile)
        
        for meal_name, meal_info in meal_distribution.items():
            percentage = meal_info.get('percentage', 0.25)
            time = meal_info.get('time', '12:00 PM')
            
            # Calculate meal nutrition
            meal_calories = requirements.calories * percentage
            meal_protein = requirements.protein_g * percentage
            meal_carbs = requirements.carbs_g * percentage
            meal_fats = requirements.fats_g * percentage
            
            # Select appropriate meal
            meal_data = self.select_meal(
                meal_name, meal_calories, sample_meals, user_profile
            )
            
            # Create meal object
            meal = Meal(
                name=meal_data.get('name', f'{meal_name.title()}'),
                time=time,
                calories=round(meal_calories),
                protein_g=round(meal_protein),
                carbs_g=round(meal_carbs),
                fats_g=round(meal_fats),
                ingredients=meal_data.get('ingredients', []),
                preparation=meal_data.get('preparation', ''),
                category=meal_name
            )
            
            meals.append(meal)
        
        return meals
    
    def get_sample_meals(self, user_profile: Dict) -> Dict:
        """
        Get sample meals based on user profile
        
        Args:
            user_profile: User profile data
            
        Returns:
            Sample meals database
        """
        # Base meal database
        meals_db = {
            'breakfast': [
                {
                    'name': 'Protein Oatmeal',
                    'calories': 400,
                    'protein_g': 25,
                    'carbs_g': 60,
                    'fats_g': 10,
                    'ingredients': ['oats', 'protein powder', 'berries', 'almond milk'],
                    'preparation': 'Cook oats with almond milk, mix in protein powder, top with berries'
                },
                {
                    'name': 'Vegetable Omelette',
                    'calories': 350,
                    'protein_g': 30,
                    'carbs_g': 15,
                    'fats_g': 20,
                    'ingredients': ['eggs', 'spinach', 'bell peppers', 'onion', 'feta cheese'],
                    'preparation': 'Whisk eggs, add chopped vegetables, cook in pan, add cheese'
                }
            ],
            'lunch': [
                {
                    'name': 'Grilled Chicken Salad',
                    'calories': 500,
                    'protein_g': 40,
                    'carbs_g': 30,
                    'fats_g': 25,
                    'ingredients': ['chicken breast', 'mixed greens', 'avocado', 'tomatoes', 'olive oil'],
                    'preparation': 'Grill chicken, mix with greens and vegetables, dress with olive oil'
                },
                {
                    'name': 'Quinoa Bowl',
                    'calories': 450,
                    'protein_g': 25,
                    'carbs_g': 60,
                    'fats_g': 15,
                    'ingredients': ['quinoa', 'chickpeas', 'roasted vegetables', 'tahini'],
                    'preparation': 'Cook quinoa, mix with chickpeas and vegetables, drizzle with tahini'
                }
            ],
            'dinner': [
                {
                    'name': 'Baked Salmon',
                    'calories': 550,
                    'protein_g': 45,
                    'carbs_g': 40,
                    'fats_g': 25,
                    'ingredients': ['salmon fillet', 'sweet potato', 'broccoli', 'lemon', 'garlic'],
                    'preparation': 'Bake salmon with lemon and garlic, roast sweet potato and broccoli'
                },
                {
                    'name': 'Lean Beef Stir-fry',
                    'calories': 500,
                    'protein_g': 40,
                    'carbs_g': 45,
                    'fats_g': 20,
                    'ingredients': ['lean beef', 'brown rice', 'mixed vegetables', 'soy sauce', 'ginger'],
                    'preparation': 'Stir-fry beef with vegetables, serve with brown rice'
                }
            ],
            'snack': [
                {
                    'name': 'Greek Yogurt with Nuts',
                    'calories': 200,
                    'protein_g': 15,
                    'carbs_g': 15,
                    'fats_g': 10,
                    'ingredients': ['greek yogurt', 'almonds', 'berries'],
                    'preparation': 'Mix yogurt with berries, top with almonds'
                },
                {
                    'name': 'Apple with Peanut Butter',
                    'calories': 250,
                    'protein_g': 8,
                    'carbs_g': 30,
                    'fats_g': 12,
                    'ingredients': ['apple', 'peanut butter'],
                    'preparation': 'Slice apple and serve with peanut butter'
                }
            ]
        }
        
        # Adjust for dietary restrictions
        restrictions = user_profile.get('dietary_restrictions', [])
        
        if 'vegetarian' in restrictions or 'vegan' in restrictions:
            # Replace meat-based meals
            meals_db['lunch'] = [
                meal for meal in meals_db['lunch'] 
                if 'chicken' not in meal['name'].lower()
            ]
            meals_db['dinner'] = [
                meal for meal in meals_db['dinner'] 
                if 'salmon' not in meal['name'].lower() and 'beef' not in meal['name'].lower()
            ]
            
            # Add vegetarian options
            meals_db['lunch'].append({
                'name': 'Lentil Salad',
                'calories': 450,
                'protein_g': 25,
                'carbs_g': 65,
                'fats_g': 12,
                'ingredients': ['lentils', 'mixed greens', 'cucumber', 'tomatoes', 'lemon dressing'],
                'preparation': 'Mix cooked lentils with vegetables, dress with lemon'
            })
            
            meals_db['dinner'].append({
                'name': 'Tofu Stir-fry',
                'calories': 480,
                'protein_g': 30,
                'carbs_g': 50,
                'fats_g': 18,
                'ingredients': ['tofu', 'vegetables', 'brown rice', 'soy sauce'],
                'preparation': 'Stir-fry tofu with vegetables, serve with rice'
            })
        
        return meals_db
    
    def select_meal(self, meal_type: str, target_calories: float,
                   sample_meals: Dict, user_profile: Dict) -> Dict:
        """
        Select appropriate meal
        
        Args:
            meal_type: Type of meal (breakfast, lunch, etc.)
            target_calories: Target calories for meal
            sample_meals: Sample meals database
            user_profile: User profile data
            
        Returns:
            Selected meal data
        """
        if meal_type in sample_meals:
            available_meals = sample_meals[meal_type]
            
            # Filter meals within calorie range (±20%)
            filtered_meals = [
                meal for meal in available_meals
                if target_calories * 0.8 <= meal['calories'] <= target_calories * 1.2
            ]
            
            if filtered_meals:
                # Select meal based on user preferences
                preferences = user_profile.get('food_preferences', {})
                liked_foods = preferences.get('liked', [])
                
                if liked_foods:
                    # Prioritize meals with liked ingredients
                    for meal in filtered_meals:
                        ingredients_lower = [ing.lower() for ing in meal['ingredients']]
                        liked_lower = [food.lower() for food in liked_foods]
                        
                        common = set(ingredients_lower).intersection(set(liked_lower))
                        if common:
                            return meal
                
                # Return random meal if no preference match
                return random.choice(filtered_meals)
        
        # Default meal if no match
        return {
            'name': f'Healthy {meal_type.title()}',
            'calories': target_calories,
            'protein_g': target_calories * 0.25 / 4,
            'carbs_g': target_calories * 0.5 / 4,
            'fats_g': target_calories * 0.25 / 9,
            'ingredients': ['Mixed vegetables', 'Lean protein', 'Healthy fats'],
            'preparation': 'Prepare according to your preferences'
        }
    
    def calculate_daily_nutrition(self, meals: List[Meal]) -> NutritionalRequirements:
        """
        Calculate total daily nutrition from meals
        
        Args:
            meals: List of meals
            
        Returns:
            Total nutritional requirements
        """
        total_calories = sum(meal.calories for meal in meals)
        total_protein = sum(meal.protein_g for meal in meals)
        total_carbs = sum(meal.carbs_g for meal in meals)
        total_fats = sum(meal.fats_g for meal in meals)
        
        # Estimate fiber (not tracked per meal)
        fiber_g = (total_calories / 1000) * 14
        
        # Estimate water
        water_ml = 2000  # Base recommendation
        
        return NutritionalRequirements(
            calories=round(total_calories),
            protein_g=round(total_protein),
            carbs_g=round(total_carbs),
            fats_g=round(total_fats),
            fiber_g=round(fiber_g),
            water_ml=round(water_ml)
        )
    
    def generate_diet_notes(self, user_profile: Dict, 
                           requirements: NutritionalRequirements) -> List[str]:
        """
        Generate diet notes and tips
        
        Args:
            user_profile: User profile data
            requirements: Nutritional requirements
            
        Returns:
            List of diet notes
        """
        notes = []
        
        goal = DietGoal(user_profile.get('goal', 'maintenance'))
        
        # General nutrition tips
        notes.extend([
            f"Target calories: {requirements.calories} per day",
            f"Protein: {requirements.protein_g}g per day",
            f"Carbs: {requirements.carbs_g}g per day",
            f"Fats: {requirements.fats_g}g per day",
            f"Hydration: Drink {requirements.water_ml}ml of water daily"
        ])
        
        # Goal-specific tips
        if goal == DietGoal.WEIGHT_LOSS:
            notes.extend([
                "Create a calorie deficit of 300-500 calories per day",
                "Focus on high-volume, low-calorie foods",
                "Include protein with every meal to stay full",
                "Limit processed foods and sugary drinks",
                "Practice mindful eating"
            ])
        elif goal == DietGoal.MUSCLE_GAIN:
            notes.extend([
                "Eat in a calorie surplus of 200-500 calories per day",
                "Consume 1.6-2.2g of protein per kg of body weight",
                "Eat every 3-4 hours to support muscle growth",
                "Include carbs around workouts for energy",
                "Don't neglect healthy fats for hormone production"
            ])
        elif goal == DietGoal.PERFORMANCE:
            notes.extend([
                "Time carbs around workouts for energy",
                "Stay well-hydrated, especially during exercise",
                "Include electrolytes for intense training",
                "Focus on nutrient timing",
                "Consider intra-workout nutrition for long sessions"
            ])
        
        # Meal timing tips
        meals_per_day = user_profile.get('meals_per_day', 3)
        if meals_per_day == 3:
            notes.append("Three meals per day: Focus on balanced plates with protein, carbs, and fats")
        elif meals_per_day >= 4:
            notes.append(f"{meals_per_day} meals per day: Helps maintain energy levels and control hunger")
        
        # Supplement suggestions
        notes.append("Consider supplements: Multivitamin, Omega-3, Vitamin D")
        
        return notes
    
    def generate_shopping_list(self, meal_plans: List[DailyMealPlan], 
                              days: int = 7) -> Dict[str, List]:
        """
        Generate shopping list from meal plans
        
        Args:
            meal_plans: List of daily meal plans
            days: Number of days
            
        Returns:
            Shopping list organized by category
        """
        shopping_list = {
            'proteins': [],
            'vegetables': [],
            'fruits': [],
            'grains': [],
            'dairy': [],
            'pantry': [],
            'other': []
        }
        
        # Collect ingredients from all meals
        all_ingredients = []
        for plan in meal_plans[:days]:
            for meal in plan.meals:
                all_ingredients.extend(meal.ingredients)
        
        # Categorize ingredients
        ingredient_categories = {
            'proteins': ['chicken', 'beef', 'fish', 'salmon', 'tofu', 'tempeh', 
                        'lentils', 'chickpeas', 'beans', 'eggs', 'yogurt'],
            'vegetables': ['spinach', 'broccoli', 'bell peppers', 'tomatoes', 
                          'onion', 'carrots', 'cucumber', 'lettuce', 'kale'],
            'fruits': ['berries', 'apple', 'banana', 'orange', 'avocado'],
            'grains': ['oats', 'quinoa', 'rice', 'bread', 'pasta'],
            'dairy': ['milk', 'cheese', 'yogurt', 'butter'],
            'pantry': ['oil', 'vinegar', 'spices', 'herbs', 'salt', 'pepper']
        }
        
        for ingredient in all_ingredients:
            ingredient_lower = ingredient.lower()
            categorized = False
            
            for category, keywords in ingredient_categories.items():
                for keyword in keywords:
                    if keyword in ingredient_lower:
                        if ingredient not in shopping_list[category]:
                            shopping_list[category].append(ingredient)
                        categorized = True
                        break
                if categorized:
                    break
            
            if not categorized:
                if ingredient not in shopping_list['other']:
                    shopping_list['other'].append(ingredient)
        
        return shopping_list
    
    def track_nutrition(self, consumed_meals: List[Meal],
                       target_requirements: NutritionalRequirements) -> Dict:
        """
        Track nutrition against targets
        
        Args:
            consumed_meals: List of consumed meals
            target_requirements: Target nutritional requirements
            
        Returns:
            Nutrition tracking results
        """
        actual_nutrition = self.calculate_daily_nutrition(consumed_meals)
        
        # Calculate differences
        calorie_diff = actual_nutrition.calories - target_requirements.calories
        protein_diff = actual_nutrition.protein_g - target_requirements.protein_g
        carbs_diff = actual_nutrition.carbs_g - target_requirements.carbs_g
        fats_diff = actual_nutrition.fats_g - target_requirements.fats_g
        
        # Calculate percentages
        calorie_percentage = (actual_nutrition.calories / target_requirements.calories) * 100
        protein_percentage = (actual_nutrition.protein_g / target_requirements.protein_g) * 100
        carbs_percentage = (actual_nutrition.carbs_g / target_requirements.carbs_g) * 100
        fats_percentage = (actual_nutrition.fats_g / target_requirements.fats_g) * 100
        
        # Generate feedback
        feedback = []
        
        if abs(calorie_diff) > 200:
            if calorie_diff > 0:
                feedback.append(f"Over calorie target by {calorie_diff} calories")
            else:
                feedback.append(f"Under calorie target by {-calorie_diff} calories")
        
        if protein_percentage < 90:
            feedback.append(f"Protein intake low: {actual_nutrition.protein_g}g vs target {target_requirements.protein_g}g")
        elif protein_percentage > 110:
            feedback.append(f"Protein intake high: {actual_nutrition.protein_g}g vs target {target_requirements.protein_g}g")
        
        return {
            'actual': {
                'calories': actual_nutrition.calories,
                'protein_g': actual_nutrition.protein_g,
                'carbs_g': actual_nutrition.carbs_g,
                'fats_g': actual_nutrition.fats_g
            },
            'target': {
                'calories': target_requirements.calories,
                'protein_g': target_requirements.protein_g,
                'carbs_g': target_requirements.carbs_g,
                'fats_g': target_requirements.fats_g
            },
            'differences': {
                'calories': calorie_diff,
                'protein_g': protein_diff,
                'carbs_g': carbs_diff,
                'fats_g': fats_diff
            },
            'percentages': {
                'calories': calorie_percentage,
                'protein': protein_percentage,
                'carbs': carbs_percentage,
                'fats': fats_percentage
            },
            'feedback': feedback,
            'rating': self.calculate_nutrition_rating(actual_nutrition, target_requirements)
        }
    
    def calculate_nutrition_rating(self, actual: NutritionalRequirements,
                                  target: NutritionalRequirements) -> float:
        """
        Calculate nutrition rating (0-10)
        
        Args:
            actual: Actual nutrition
            target: Target nutrition
            
        Returns:
            Rating score
        """
        scores = []
        
        # Calorie score (most important)
        calorie_diff_percentage = abs(actual.calories - target.calories) / target.calories
        calorie_score = max(0, 10 - (calorie_diff_percentage * 20))
        scores.append(calorie_score * 0.4)
        
        # Protein score
        protein_diff_percentage = abs(actual.protein_g - target.protein_g) / target.protein_g
        protein_score = max(0, 10 - (protein_diff_percentage * 20))
        scores.append(protein_score * 0.3)
        
        # Macronutrient balance score
        actual_ratios = {
            'protein': actual.protein_g * 4 / actual.calories if actual.calories > 0 else 0,
            'carbs': actual.carbs_g * 4 / actual.calories if actual.calories > 0 else 0,
            'fats': actual.fats_g * 9 / actual.calories if actual.calories > 0 else 0
        }
        
        target_ratios = {
            'protein': target.protein_g * 4 / target.calories if target.calories > 0 else 0,
            'carbs': target.carbs_g * 4 / target.calories if target.calories > 0 else 0,
            'fats': target.fats_g * 9 / target.calories if target.calories > 0 else 0
        }
        
        ratio_score = 10
        for macro in ['protein', 'carbs', 'fats']:
            ratio_diff = abs(actual_ratios[macro] - target_ratios[macro])
            ratio_score -= ratio_diff * 20
        
        scores.append(max(0, ratio_score) * 0.3)
        
        return round(sum(scores), 1)