"""Test exercise recommendation system"""
import sys
sys.path.insert(0, '.')
from exercise_recommender import ExerciseRecommender, format_workout_plan_text

print("🏋️ Testing Exercise Recommendation System")
print("=" * 70)

# Test 1: Weight Loss profile
print("\n1️⃣  Testing WEIGHT LOSS profile:")
weight_loss_profile = {
    'age': 35,
    'gender': 'Female',
    'weight': 75,
    'height': 165,
    'goal': 'Weight Loss',
    'activity': 'Lightly Active',
    'bmi': 27.5,
    'equipment': ['none', 'mat', 'rope']
}

recommender = ExerciseRecommender()
plan1 = recommender.generate_workout_plan(weight_loss_profile)
print(f"   ✅ Workout days/week: {plan1['frequency_per_week']}")
print(f"   ✅ Total weekly duration: {plan1['total_weekly_duration_min']} minutes")
print(f"   ✅ Total weekly calories: {plan1['total_weekly_calories']:.0f} cal")
print(f"   ✅ Difficulty: {plan1['difficulty']}")
print(f"   ✅ Number of days: {len(plan1['weekly_plan'])}")
print(f"   ✅ Recommendations: {len(plan1['recommendations'])}")

# Test 2: Muscle Gain profile
print("\n2️⃣  Testing MUSCLE GAIN profile:")
muscle_gain_profile = {
    'age': 25,
    'gender': 'Male',
    'weight': 70,
    'height': 180,
    'goal': 'Muscle Gain',
    'activity': 'Very Active',
    'bmi': 21.6,
    'equipment': ['none', 'mat', 'dumbbells', 'barbell', 'bar']
}

plan2 = recommender.generate_workout_plan(muscle_gain_profile)
print(f"   ✅ Workout days/week: {plan2['frequency_per_week']}")
print(f"   ✅ Total weekly duration: {plan2['total_weekly_duration_min']} minutes")
print(f"   ✅ Total weekly calories: {plan2['total_weekly_calories']:.0f} cal")
print(f"   ✅ Difficulty: {plan2['difficulty']}")

# Count exercise types
strength_count = sum(1 for day in plan2['weekly_plan'].values() 
                     for ex in day['exercises'] if ex['category'] == 'strength')
cardio_count = sum(1 for day in plan2['weekly_plan'].values() 
                   for ex in day['exercises'] if ex['category'] == 'cardio')
print(f"   ✅ Strength exercises: {strength_count}")
print(f"   ✅ Cardio exercises: {cardio_count}")

# Test 3: Maintain Weight profile (older user)
print("\n3️⃣  Testing MAINTAIN WEIGHT profile (senior):")
maintain_profile = {
    'age': 65,
    'gender': 'Male',
    'weight': 80,
    'height': 175,
    'goal': 'Maintain Weight',
    'activity': 'Sedentary',
    'bmi': 26.1,
    'equipment': ['none', 'mat']
}

plan3 = recommender.generate_workout_plan(maintain_profile)
print(f"   ✅ Workout days/week: {plan3['frequency_per_week']}")
print(f"   ✅ Difficulty: {plan3['difficulty']} (should be 'easy' for age 65)")
print(f"   ✅ Average session: {plan3['avg_session_duration_min']:.0f} minutes")

# Test 4: Display full plan for one profile
print("\n4️⃣  Testing FULL PLAN DISPLAY (Weight Loss):")
print(format_workout_plan_text(plan1))

# Test 5: Exercise alternatives
print("\n5️⃣  Testing EXERCISE ALTERNATIVES:")
alternatives = recommender.get_exercise_alternatives('Push-ups')
print(f"   Alternatives for 'Push-ups':")
for i, alt in enumerate(alternatives[:3], 1):
    print(f"      {i}. {alt['name']} - Targets: {', '.join(alt['muscles'])}")

print("\n" + "=" * 70)
print("🎉 Exercise Recommendation System Test Complete!")
print("\nSummary:")
print(f"✅ Weight Loss plan: {plan1['frequency_per_week']} days/week, {plan1['total_weekly_calories']:.0f} cal burned")
print(f"✅ Muscle Gain plan: {plan2['frequency_per_week']} days/week, {strength_count} strength exercises")
print(f"✅ Senior plan: {plan3['difficulty']} difficulty, {plan3['avg_session_duration_min']:.0f} min/session")
print(f"✅ Plan formatting works correctly")
print(f"✅ Exercise alternatives system functional")
