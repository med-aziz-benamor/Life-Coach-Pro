"""
Exercise Recommendation System
Generates personalized workout plans based on user profile
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple

# Exercise database with details
EXERCISE_DATABASE = {
    # Cardio exercises
    'cardio': [
        {
            'name': 'Running',
            'category': 'cardio',
            'intensity': 'high',
            'duration_min': 30,
            'calories_per_min': 10,
            'equipment': 'none',
            'difficulty': 'medium',
            'muscles': ['legs', 'core'],
            'description': 'Outdoor or treadmill running for cardiovascular fitness'
        },
        {
            'name': 'Cycling',
            'category': 'cardio',
            'intensity': 'medium',
            'duration_min': 45,
            'calories_per_min': 8,
            'equipment': 'bike',
            'difficulty': 'easy',
            'muscles': ['legs', 'glutes'],
            'description': 'Stationary or outdoor cycling for endurance'
        },
        {
            'name': 'Jump Rope',
            'category': 'cardio',
            'intensity': 'high',
            'duration_min': 15,
            'calories_per_min': 12,
            'equipment': 'rope',
            'difficulty': 'medium',
            'muscles': ['legs', 'core', 'shoulders'],
            'description': 'High-intensity jump rope for fat burning'
        },
        {
            'name': 'Swimming',
            'category': 'cardio',
            'intensity': 'medium',
            'duration_min': 40,
            'calories_per_min': 9,
            'equipment': 'pool',
            'difficulty': 'medium',
            'muscles': ['full_body'],
            'description': 'Low-impact full-body cardio workout'
        },
        {
            'name': 'Elliptical',
            'category': 'cardio',
            'intensity': 'medium',
            'duration_min': 35,
            'calories_per_min': 7,
            'equipment': 'elliptical',
            'difficulty': 'easy',
            'muscles': ['legs', 'arms'],
            'description': 'Low-impact machine cardio for joint-friendly exercise'
        },
        {
            'name': 'Rowing',
            'category': 'cardio',
            'intensity': 'high',
            'duration_min': 30,
            'calories_per_min': 11,
            'equipment': 'rowing_machine',
            'difficulty': 'medium',
            'muscles': ['full_body'],
            'description': 'Full-body cardio with strength component'
        },
        {
            'name': 'Brisk Walking',
            'category': 'cardio',
            'intensity': 'low',
            'duration_min': 60,
            'calories_per_min': 4,
            'equipment': 'none',
            'difficulty': 'easy',
            'muscles': ['legs'],
            'description': 'Low-impact walking for beginners or recovery'
        },
        {
            'name': 'HIIT Cardio',
            'category': 'cardio',
            'intensity': 'high',
            'duration_min': 20,
            'calories_per_min': 14,
            'equipment': 'none',
            'difficulty': 'hard',
            'muscles': ['full_body'],
            'description': 'High-intensity interval training for maximum fat burn'
        },
    ],
    
    # Strength exercises
    'strength': [
        {
            'name': 'Push-ups',
            'category': 'strength',
            'intensity': 'medium',
            'sets': 3,
            'reps': 15,
            'equipment': 'none',
            'difficulty': 'easy',
            'muscles': ['chest', 'shoulders', 'triceps'],
            'description': 'Bodyweight upper body push exercise'
        },
        {
            'name': 'Squats',
            'category': 'strength',
            'intensity': 'medium',
            'sets': 4,
            'reps': 12,
            'equipment': 'none',
            'difficulty': 'easy',
            'muscles': ['legs', 'glutes', 'core'],
            'description': 'Fundamental lower body compound movement'
        },
        {
            'name': 'Pull-ups',
            'category': 'strength',
            'intensity': 'high',
            'sets': 3,
            'reps': 8,
            'equipment': 'bar',
            'difficulty': 'hard',
            'muscles': ['back', 'biceps'],
            'description': 'Upper body pulling exercise for back development'
        },
        {
            'name': 'Deadlifts',
            'category': 'strength',
            'intensity': 'high',
            'sets': 3,
            'reps': 8,
            'equipment': 'barbell',
            'difficulty': 'medium',
            'muscles': ['back', 'legs', 'glutes'],
            'description': 'Full-body compound lift for overall strength'
        },
        {
            'name': 'Bench Press',
            'category': 'strength',
            'intensity': 'high',
            'sets': 4,
            'reps': 10,
            'equipment': 'barbell',
            'difficulty': 'medium',
            'muscles': ['chest', 'shoulders', 'triceps'],
            'description': 'Primary chest building compound exercise'
        },
        {
            'name': 'Lunges',
            'category': 'strength',
            'intensity': 'medium',
            'sets': 3,
            'reps': 12,
            'equipment': 'none',
            'difficulty': 'easy',
            'muscles': ['legs', 'glutes'],
            'description': 'Unilateral leg exercise for balance and strength'
        },
        {
            'name': 'Plank',
            'category': 'strength',
            'intensity': 'medium',
            'sets': 3,
            'duration_sec': 60,
            'equipment': 'none',
            'difficulty': 'easy',
            'muscles': ['core', 'shoulders'],
            'description': 'Isometric core strengthening exercise'
        },
        {
            'name': 'Dumbbell Rows',
            'category': 'strength',
            'intensity': 'medium',
            'sets': 3,
            'reps': 12,
            'equipment': 'dumbbells',
            'difficulty': 'easy',
            'muscles': ['back', 'biceps'],
            'description': 'Upper back and arm pulling exercise'
        },
        {
            'name': 'Shoulder Press',
            'category': 'strength',
            'intensity': 'medium',
            'sets': 3,
            'reps': 10,
            'equipment': 'dumbbells',
            'difficulty': 'easy',
            'muscles': ['shoulders', 'triceps'],
            'description': 'Overhead pressing for shoulder development'
        },
        {
            'name': 'Leg Press',
            'category': 'strength',
            'intensity': 'high',
            'sets': 4,
            'reps': 15,
            'equipment': 'machine',
            'difficulty': 'easy',
            'muscles': ['legs', 'glutes'],
            'description': 'Machine-based leg compound movement'
        },
    ],
    
    # Flexibility exercises
    'flexibility': [
        {
            'name': 'Yoga Flow',
            'category': 'flexibility',
            'intensity': 'low',
            'duration_min': 30,
            'equipment': 'mat',
            'difficulty': 'easy',
            'muscles': ['full_body'],
            'description': 'Dynamic yoga sequence for flexibility and mindfulness'
        },
        {
            'name': 'Static Stretching',
            'category': 'flexibility',
            'intensity': 'low',
            'duration_min': 15,
            'equipment': 'none',
            'difficulty': 'easy',
            'muscles': ['full_body'],
            'description': 'Hold stretches for 30 seconds each muscle group'
        },
        {
            'name': 'Pilates',
            'category': 'flexibility',
            'intensity': 'medium',
            'duration_min': 40,
            'equipment': 'mat',
            'difficulty': 'medium',
            'muscles': ['core', 'full_body'],
            'description': 'Core-focused flexibility and strength workout'
        },
        {
            'name': 'Dynamic Warm-up',
            'category': 'flexibility',
            'intensity': 'low',
            'duration_min': 10,
            'equipment': 'none',
            'difficulty': 'easy',
            'muscles': ['full_body'],
            'description': 'Movement-based warm-up before workouts'
        },
        {
            'name': 'Foam Rolling',
            'category': 'flexibility',
            'intensity': 'low',
            'duration_min': 15,
            'equipment': 'foam_roller',
            'difficulty': 'easy',
            'muscles': ['full_body'],
            'description': 'Self-myofascial release for muscle recovery'
        },
    ]
}


class ExerciseRecommender:
    """Generate personalized workout plans based on user profile"""
    
    def __init__(self):
        self.exercises = EXERCISE_DATABASE
        
    def calculate_weekly_workout_frequency(self, activity_level: str, goal: str) -> int:
        """Determine optimal workout days per week"""
        base_frequency = {
            'Sedentary': 3,
            'Lightly Active': 4,
            'Moderately Active': 5,
            'Very Active': 6,
            'Extremely Active': 6
        }
        
        frequency = base_frequency.get(activity_level, 4)
        
        # Adjust based on goal
        if goal == 'Weight Loss':
            frequency = min(frequency + 1, 6)
        elif goal == 'Muscle Gain':
            frequency = min(frequency, 5)  # Need rest days for muscle growth
        
        return frequency
    
    def determine_workout_split(self, goal: str, frequency: int) -> Dict[str, List[str]]:
        """Create workout split based on goal and frequency"""
        
        if goal == 'Weight Loss':
            # More cardio focus
            if frequency <= 3:
                return {
                    'Day 1': ['cardio', 'strength'],
                    'Day 2': ['cardio', 'flexibility'],
                    'Day 3': ['strength', 'cardio']
                }
            elif frequency == 4:
                return {
                    'Day 1': ['cardio', 'strength'],
                    'Day 2': ['cardio'],
                    'Day 3': ['strength', 'flexibility'],
                    'Day 4': ['cardio']
                }
            else:
                return {
                    'Day 1': ['cardio', 'strength'],
                    'Day 2': ['cardio'],
                    'Day 3': ['strength'],
                    'Day 4': ['cardio', 'flexibility'],
                    'Day 5': ['strength'],
                    'Day 6': ['cardio']
                }
        
        elif goal == 'Muscle Gain':
            # More strength focus
            if frequency <= 3:
                return {
                    'Day 1': ['strength', 'flexibility'],
                    'Day 2': ['strength', 'cardio'],
                    'Day 3': ['strength', 'flexibility']
                }
            elif frequency == 4:
                return {
                    'Day 1': ['strength'],
                    'Day 2': ['strength', 'cardio'],
                    'Day 3': ['strength'],
                    'Day 4': ['strength', 'flexibility']
                }
            else:
                return {
                    'Day 1': ['strength'],
                    'Day 2': ['strength'],
                    'Day 3': ['cardio', 'flexibility'],
                    'Day 4': ['strength'],
                    'Day 5': ['strength'],
                    'Day 6': ['flexibility']
                }
        
        else:  # Maintain Weight
            # Balanced approach
            if frequency <= 3:
                return {
                    'Day 1': ['strength', 'cardio'],
                    'Day 2': ['cardio', 'flexibility'],
                    'Day 3': ['strength', 'cardio']
                }
            elif frequency == 4:
                return {
                    'Day 1': ['strength', 'cardio'],
                    'Day 2': ['cardio'],
                    'Day 3': ['strength', 'flexibility'],
                    'Day 4': ['cardio', 'strength']
                }
            else:
                return {
                    'Day 1': ['strength', 'cardio'],
                    'Day 2': ['cardio'],
                    'Day 3': ['strength'],
                    'Day 4': ['cardio', 'flexibility'],
                    'Day 5': ['strength'],
                    'Day 6': ['flexibility']
                }
    
    def select_exercises(self, category: str, count: int, difficulty: str, equipment_available: List[str] = None) -> List[Dict]:
        """Select appropriate exercises based on criteria"""
        if equipment_available is None:
            equipment_available = ['none', 'mat']
        
        # Get exercises from category
        available_exercises = self.exercises.get(category, [])
        
        # Filter by equipment and difficulty
        filtered = [
            ex for ex in available_exercises
            if (ex['equipment'] in equipment_available or ex['equipment'] == 'none')
            and (ex['difficulty'] == difficulty or 
                 (difficulty == 'medium' and ex['difficulty'] in ['easy', 'medium']) or
                 (difficulty == 'hard'))
        ]
        
        # If not enough exercises, relax equipment constraint
        if len(filtered) < count:
            filtered = [ex for ex in available_exercises if ex['difficulty'] == difficulty]
        
        # If still not enough, take all available
        if len(filtered) < count:
            filtered = available_exercises
        
        # Randomly select without replacement
        if len(filtered) <= count:
            return filtered
        
        indices = np.random.choice(len(filtered), size=count, replace=False)
        return [filtered[i] for i in indices]
    
    def generate_workout_plan(self, user_profile: Dict) -> Dict:
        """Generate complete personalized workout plan"""
        
        # Extract user info
        age = user_profile.get('age', 30)
        goal = user_profile.get('goal', 'Maintain Weight')
        activity_level = user_profile.get('activity', 'Moderately Active')
        bmi = user_profile.get('bmi', 24.0)
        equipment = user_profile.get('equipment', ['none', 'mat', 'dumbbells'])
        
        # Determine difficulty based on age and BMI
        if age > 60 or bmi > 35 or bmi < 18:
            difficulty = 'easy'
        elif age > 45 or bmi > 30 or activity_level == 'Sedentary':
            difficulty = 'medium'
        else:
            difficulty = 'hard' if activity_level in ['Very Active', 'Extremely Active'] else 'medium'
        
        # Calculate weekly frequency
        frequency = self.calculate_weekly_workout_frequency(activity_level, goal)
        
        # Get workout split
        split = self.determine_workout_split(goal, frequency)
        
        # Generate daily workouts
        weekly_plan = {}
        total_weekly_calories = 0
        
        for day, categories in split.items():
            daily_workout = {
                'day': day,
                'categories': categories,
                'exercises': [],
                'total_duration_min': 0,
                'estimated_calories': 0
            }
            
            for category in categories:
                if category == 'cardio':
                    # Select 1-2 cardio exercises
                    num_exercises = 2 if goal == 'Weight Loss' else 1
                    exercises = self.select_exercises(category, num_exercises, difficulty, equipment)
                    
                    for ex in exercises:
                        duration = ex['duration_min']
                        if difficulty == 'easy':
                            duration = int(duration * 0.7)
                        calories = duration * ex['calories_per_min']
                        
                        daily_workout['exercises'].append({
                            **ex,
                            'actual_duration': duration,
                            'estimated_calories': calories
                        })
                        daily_workout['total_duration_min'] += duration
                        daily_workout['estimated_calories'] += calories
                
                elif category == 'strength':
                    # Select 3-5 strength exercises
                    num_exercises = 5 if goal == 'Muscle Gain' else 4
                    exercises = self.select_exercises(category, num_exercises, difficulty, equipment)
                    
                    for ex in exercises:
                        sets = ex.get('sets', 3)
                        reps = ex.get('reps', 12)
                        
                        if difficulty == 'easy':
                            sets = max(2, sets - 1)
                            reps = max(8, reps - 3)
                        
                        # Estimate duration: 3 min per set (including rest)
                        duration = sets * 3
                        # Strength training: ~5 cal/min
                        calories = duration * 5
                        
                        daily_workout['exercises'].append({
                            **ex,
                            'actual_sets': sets,
                            'actual_reps': reps,
                            'estimated_duration': duration,
                            'estimated_calories': calories
                        })
                        daily_workout['total_duration_min'] += duration
                        daily_workout['estimated_calories'] += calories
                
                elif category == 'flexibility':
                    # Select 1-2 flexibility exercises
                    exercises = self.select_exercises(category, 1, difficulty, equipment)
                    
                    for ex in exercises:
                        duration = ex.get('duration_min', 15)
                        if difficulty == 'easy':
                            duration = int(duration * 0.8)
                        
                        # Flexibility: ~3 cal/min
                        calories = duration * 3
                        
                        daily_workout['exercises'].append({
                            **ex,
                            'actual_duration': duration,
                            'estimated_calories': calories
                        })
                        daily_workout['total_duration_min'] += duration
                        daily_workout['estimated_calories'] += calories
            
            weekly_plan[day] = daily_workout
            total_weekly_calories += daily_workout['estimated_calories']
        
        # Generate summary
        summary = {
            'goal': goal,
            'difficulty': difficulty,
            'frequency_per_week': frequency,
            'total_weekly_duration_min': sum(day['total_duration_min'] for day in weekly_plan.values()),
            'total_weekly_calories': total_weekly_calories,
            'avg_session_duration_min': sum(day['total_duration_min'] for day in weekly_plan.values()) / frequency,
            'avg_daily_calories': total_weekly_calories / frequency,
            'equipment_needed': equipment,
            'weekly_plan': weekly_plan
        }
        
        # Generate recommendations
        recommendations = self._generate_recommendations(user_profile, summary)
        summary['recommendations'] = recommendations
        
        return summary
    
    def _generate_recommendations(self, user_profile: Dict, plan_summary: Dict) -> List[str]:
        """Generate personalized recommendations"""
        recommendations = []
        
        goal = user_profile.get('goal', 'Maintain Weight')
        bmi = user_profile.get('bmi', 24.0)
        age = user_profile.get('age', 30)
        
        # Goal-specific recommendations
        if goal == 'Weight Loss':
            recommendations.append("💡 Combine your workout plan with a calorie deficit of 300-500 cal/day")
            recommendations.append("🏃 Aim for 10,000+ steps daily outside of structured workouts")
            recommendations.append("⏰ Try morning cardio sessions for enhanced fat burning")
        elif goal == 'Muscle Gain':
            recommendations.append("💪 Ensure protein intake of 1.6-2.2g per kg body weight daily")
            recommendations.append("📈 Progressively increase weights every 2-3 weeks")
            recommendations.append("😴 Prioritize 7-9 hours of sleep for muscle recovery")
        else:
            recommendations.append("⚖️ Maintain a balanced diet matching your TDEE")
            recommendations.append("🔄 Vary your workouts to prevent plateaus")
        
        # BMI-specific recommendations
        if bmi > 30:
            recommendations.append("🚶 Start with low-impact exercises to protect joints")
            recommendations.append("📊 Focus on consistency over intensity initially")
        elif bmi < 18.5:
            recommendations.append("🍽️ Ensure adequate calorie intake to support workouts")
            recommendations.append("💪 Focus on strength training to build muscle mass")
        
        # Age-specific recommendations
        if age > 50:
            recommendations.append("🧘 Include flexibility and balance exercises to prevent falls")
            recommendations.append("⚕️ Consult with a physician before starting intense workouts")
        
        # General recommendations
        recommendations.append("💧 Stay hydrated: Drink water before, during, and after workouts")
        recommendations.append("🔥 Always warm up for 5-10 minutes before exercise")
        recommendations.append("🧊 Cool down and stretch after each session")
        recommendations.append("📱 Track your progress weekly to stay motivated")
        
        return recommendations
    
    def get_exercise_alternatives(self, exercise_name: str) -> List[Dict]:
        """Get alternative exercises that target similar muscles"""
        # Find the original exercise
        original = None
        for category_exercises in self.exercises.values():
            for ex in category_exercises:
                if ex['name'] == exercise_name:
                    original = ex
                    break
            if original:
                break
        
        if not original:
            return []
        
        # Find alternatives with overlapping muscles
        alternatives = []
        target_muscles = set(original['muscles'])
        
        for category_exercises in self.exercises.values():
            for ex in category_exercises:
                if ex['name'] == exercise_name:
                    continue
                
                ex_muscles = set(ex['muscles'])
                if ex_muscles & target_muscles:  # If there's overlap
                    alternatives.append({
                        **ex,
                        'muscle_overlap': len(ex_muscles & target_muscles)
                    })
        
        # Sort by muscle overlap
        alternatives.sort(key=lambda x: x['muscle_overlap'], reverse=True)
        return alternatives[:5]


def format_workout_plan_text(plan: Dict) -> str:
    """Format workout plan as readable text"""
    output = []
    output.append("=" * 70)
    output.append("🏋️  PERSONALIZED WORKOUT PLAN")
    output.append("=" * 70)
    output.append(f"\n📊 SUMMARY:")
    output.append(f"   Goal: {plan['goal']}")
    output.append(f"   Difficulty Level: {plan['difficulty'].title()}")
    output.append(f"   Workout Days/Week: {plan['frequency_per_week']}")
    output.append(f"   Total Weekly Duration: {plan['total_weekly_duration_min']} minutes")
    output.append(f"   Total Weekly Calories Burned: {plan['total_weekly_calories']:.0f} cal")
    output.append(f"   Average Session: {plan['avg_session_duration_min']:.0f} min ({plan['avg_daily_calories']:.0f} cal)")
    
    output.append(f"\n\n📅 WEEKLY SCHEDULE:")
    output.append("-" * 70)
    
    for day_name, day_info in plan['weekly_plan'].items():
        output.append(f"\n{day_name.upper()}")
        output.append(f"Duration: {day_info['total_duration_min']} min | Calories: {day_info['estimated_calories']:.0f} cal")
        output.append(f"Focus: {', '.join(day_info['categories']).title()}")
        output.append("")
        
        for i, ex in enumerate(day_info['exercises'], 1):
            output.append(f"  {i}. {ex['name']} ({ex['category'].title()})")
            
            if ex['category'] == 'cardio':
                output.append(f"     ⏱️  Duration: {ex.get('actual_duration', ex['duration_min'])} minutes")
                output.append(f"     🔥 Intensity: {ex['intensity'].title()}")
            elif ex['category'] == 'strength':
                sets = ex.get('actual_sets', ex.get('sets', 3))
                reps = ex.get('actual_reps', ex.get('reps', 12))
                if 'duration_sec' in ex:
                    output.append(f"     📊 Sets: {sets} × {ex['duration_sec']} seconds")
                else:
                    output.append(f"     📊 Sets × Reps: {sets} × {reps}")
            else:  # flexibility
                output.append(f"     ⏱️  Duration: {ex.get('actual_duration', ex['duration_min'])} minutes")
            
            output.append(f"     💪 Muscles: {', '.join(ex['muscles']).title()}")
            output.append(f"     ℹ️  {ex['description']}")
            output.append("")
    
    output.append("\n" + "=" * 70)
    output.append("💡 RECOMMENDATIONS:")
    output.append("=" * 70)
    for rec in plan['recommendations']:
        output.append(f"  {rec}")
    
    output.append("\n" + "=" * 70)
    output.append("✅ Remember: Consistency is key! Start slowly and progress gradually.")
    output.append("=" * 70)
    
    return "\n".join(output)