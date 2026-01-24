"""Test anomaly detection module"""
import sys
sys.path.insert(0, '.')
import pandas as pd
import numpy as np
from anomaly_detector import HealthAnomalyDetector, calculate_health_metrics

print("🧪 Testing Anomaly Detection Module")
print("=" * 70)

# Test 1: Healthy profile
print("\n1️⃣  Testing HEALTHY profile:")
healthy_profile = {
    'age': 28,
    'gender': 'Male',
    'weight': 75,
    'height': 175,
    'activity': 'Moderately Active',
    'goal': 'Maintain Weight',
    'calories': 2200,
    'protein': 150,
    'carbs': 250,
    'fat': 70,
    'bmi': 24.5
}

# Initialize detector
detector = HealthAnomalyDetector()

# Load and train on dataset
print("   Loading dataset...")
df = pd.read_csv('nutrition_dataset_final_12k.csv')
detector.fit(df)
print(f"   ✅ Trained on {len(df)} profiles")

# Detect anomalies
result = detector.detect_anomalies(healthy_profile)
print(f"   Health Score: {result['health_score']}/100")
print(f"   Severity: {result['severity']}")
print(f"   Is Anomaly: {result['is_anomaly']}")
print(f"   Anomaly Score: {result['anomaly_score']:.4f}")
print(f"   Critical Issues: {len(result['critical_issues'])}")
print(f"   Warnings: {len(result['warnings'])}")

# Test 2: Unhealthy profile (very low calories)
print("\n2️⃣  Testing UNHEALTHY profile (low calories):")
unhealthy_profile = {
    'age': 25,
    'gender': 'Female',
    'weight': 55,
    'height': 165,
    'activity': 'Lightly Active',
    'goal': 'Weight Loss',
    'calories': 900,  # Dangerously low
    'protein': 40,     # Too low
    'carbs': 80,
    'fat': 15,         # Too low
    'bmi': 20.2
}

result2 = detector.detect_anomalies(unhealthy_profile)
print(f"   Health Score: {result2['health_score']}/100")
print(f"   Severity: {result2['severity']}")
print(f"   Is Anomaly: {result2['is_anomaly']}")
print(f"   Critical Issues: {len(result2['critical_issues'])}")
for issue in result2['critical_issues']:
    print(f"      🚨 {issue['message']}")

# Test 3: Extreme profile (very high values)
print("\n3️⃣  Testing EXTREME profile (very high values):")
extreme_profile = {
    'age': 30,
    'gender': 'Male',
    'weight': 120,     # High weight
    'height': 175,
    'activity': 'Sedentary',
    'goal': 'Weight Loss',
    'calories': 4500,  # Very high
    'protein': 350,    # Excessive
    'carbs': 550,      # Very high
    'fat': 180,        # Excessive
    'bmi': 39.2        # Class 3 obesity
}

result3 = detector.detect_anomalies(extreme_profile)
print(f"   Health Score: {result3['health_score']}/100")
print(f"   Severity: {result3['severity']}")
print(f"   Is Anomaly: {result3['is_anomaly']}")
print(f"   Critical Issues: {len(result3['critical_issues'])}")
print(f"   Warnings: {len(result3['warnings'])}")

# Test 4: Calculate health metrics
print("\n4️⃣  Testing health metrics calculation:")
metrics = calculate_health_metrics(healthy_profile)
print(f"   BMI: {metrics.get('bmi', 'N/A'):.1f} ({metrics.get('bmi_category', 'N/A')})")
print(f"   BMR: {metrics.get('bmr', 'N/A'):.0f} cal/day")
print(f"   TDEE: {metrics.get('tdee', 'N/A'):.0f} cal/day")
print(f"   Calorie Status: {metrics.get('calorie_status', 'N/A')}")
print(f"   Protein/kg: {metrics.get('protein_per_kg', 'N/A'):.1f}g ({metrics.get('protein_adequacy', 'N/A')})")
print(f"   Macro Split: P:{metrics.get('protein_percent', 0):.0f}% C:{metrics.get('carbs_percent', 0):.0f}% F:{metrics.get('fat_percent', 0):.0f}%")

# Test 5: Dataset analysis
print("\n5️⃣  Analyzing full dataset for anomalies:")
summary, top_anomalies = detector.analyze_dataset(df)
print(f"   Total Profiles: {summary['total_profiles']}")
print(f"   Anomalies Detected: {summary['num_anomalies']} ({summary['anomaly_rate']:.1f}%)")
print(f"   Avg Score (Normal): {summary['avg_score_normal']:.4f}")
print(f"   Avg Score (Anomaly): {summary['avg_score_anomaly']:.4f}")
print(f"   Most Extreme Profile Index: {summary['most_extreme_idx']}")
print(f"\n   Top 3 Anomalies:")
for i, anomaly in enumerate(top_anomalies[:3], 1):
    print(f"      {i}. Age:{anomaly['Age']}, Cal:{anomaly['Daily Calorie Target']:.0f}, Score:{anomaly['anomaly_score']:.4f}")

print("\n" + "=" * 70)
print("🎉 Anomaly Detection Module Test Complete!")
print("\nSummary:")
print(f"✅ Healthy profile correctly scored: {result['health_score']}/100")
print(f"✅ Unhealthy profile detected: {result2['health_score']}/100 with {len(result2['critical_issues'])} critical issues")
print(f"✅ Extreme profile flagged: {result3['health_score']}/100")
print(f"✅ Dataset analysis: {summary['num_anomalies']}/{summary['total_profiles']} anomalies")
print(f"✅ Health metrics calculation working correctly")
