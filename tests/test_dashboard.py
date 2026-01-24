"""Quick test script to verify dashboard works without starting full Flask app"""
import sys
import pandas as pd
import numpy as np

# Import dashboard module
import dashboard

print("🧪 Testing Dashboard Module")
print("=" * 60)

# Create sample dataset
np.random.seed(42)
n_samples = 100

df = pd.DataFrame({
    'Age': np.random.randint(18, 65, n_samples),
    'Daily Calorie Target': np.random.randint(1500, 3000, n_samples),
    'Protein': np.random.randint(50, 200, n_samples),
    'Carbohydrates': np.random.randint(100, 400, n_samples),
    'Fat': np.random.randint(30, 100, n_samples),
    'Gender': np.random.choice(['Male', 'Female'], n_samples),
    'Goal': np.random.choice(['Weight Loss', 'Muscle Gain', 'Maintain Weight'], n_samples),
    'Activity Level': np.random.choice(['Sedentary', 'Lightly Active', 'Moderately Active', 'Very Active'], n_samples),
    'BMI': np.random.uniform(18, 35, n_samples),
    'Cluster': np.random.randint(0, 4, n_samples)
})

print(f"✅ Created test dataset: {len(df)} profiles")
print()

# Test each visualization function
tests = [
    ('Cluster Distribution', lambda: dashboard.create_cluster_distribution_chart(df)),
    ('Nutrition Distribution', lambda: dashboard.create_nutrition_distribution_chart(df)),
    ('Age vs Calories', lambda: dashboard.create_age_vs_calories_scatter(df)),
    ('Macro Distribution', lambda: dashboard.create_macro_distribution_by_goal(df)),
    ('BMI Distribution', lambda: dashboard.create_bmi_distribution(df)),
    ('Activity Breakdown', lambda: dashboard.create_activity_level_breakdown(df)),
    ('Gender Comparison', lambda: dashboard.create_gender_comparison(df)),
    ('Goal Distribution', lambda: dashboard.create_goal_distribution(df))
]

for name, func in tests:
    try:
        result = func()
        if result and len(result) > 100:  # Check if JSON is generated
            print(f"✅ {name:<25} : Generated ({len(result)} chars)")
        else:
            print(f"❌ {name:<25} : Failed (empty output)")
    except Exception as e:
        print(f"❌ {name:<25} : Error - {str(e)[:50]}")

print()
print("=" * 60)
print("🎉 Dashboard Module Test Complete!")
