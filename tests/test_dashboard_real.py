"""Test dashboard with actual nutrition dataset"""
import pandas as pd
import numpy as np
import sys
sys.path.insert(0, '.')
import dashboard

print("📊 Testing Dashboard with Real Dataset")
print("=" * 70)

# Load actual dataset
df = pd.read_csv('nutrition_dataset_final_12k.csv')
print(f"✅ Loaded dataset: {len(df)} profiles")
print(f"   Columns: {list(df.columns[:8])}...\n")

# Add cluster assignments (mock for testing)
df['Cluster'] = np.random.randint(0, 4, len(df))

# Test each visualization function
tests = [
    ('Cluster Distribution', lambda: dashboard.create_cluster_distribution_chart(df)),
    ('Nutrition Distribution', lambda: dashboard.create_nutrition_distribution_chart(df)),
    ('Age vs Calories', lambda: dashboard.create_age_vs_calories_scatter(df)),
    ('Macro by Goal', lambda: dashboard.create_macro_distribution_by_goal(df)),
    ('BMI Distribution', lambda: dashboard.create_bmi_distribution(df)),
    ('Activity Breakdown', lambda: dashboard.create_activity_level_breakdown(df)),
    ('Gender Comparison', lambda: dashboard.create_gender_comparison(df)),
    ('Goal Distribution', lambda: dashboard.create_goal_distribution(df))
]

for name, func in tests:
    try:
        result = func()
        if result and len(result) > 100:  
            print(f"✅ {name:<28} : SUCCESS ({len(result):,} chars)")
        else:
            print(f"❌ {name:<28} : FAILED (empty)")
    except Exception as e:
        print(f"❌ {name:<28} : ERROR - {str(e)[:45]}")

print("\n" + "=" * 70)
print("🎉 Dashboard Test Complete!")
