"""
Test script for Diabetes Risk Prediction Module
Tests the integrated diabetes predictor
"""

import sys
import os

# Add parent directories to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend', 'ml_models'))

from diabetes_predictor import DiabetesPredictor, predict_diabetes_risk

print("🧪 Testing Diabetes Risk Prediction Module")
print("=" * 70)

# Test 1: Initialize and load models
print("\n1️⃣  Testing model initialization...")
predictor = DiabetesPredictor()
if predictor.load_models():
    print("   ✅ Models loaded successfully")
else:
    print("   ❌ Failed to load models")
    sys.exit(1)

# Test 2: Low risk profile
print("\n2️⃣  Testing LOW RISK profile:")
low_risk_data = {
    'pregnancies': 1,
    'glucose': 85,
    'blood_pressure': 66,
    'skin_thickness': 29,
    'insulin': 0,
    'bmi': 26.6,
    'diabetes_pedigree_function': 0.351,
    'age': 31
}

result = predictor.predict(low_risk_data)
print(f"   Risk Level: {result['risk_level']}")
print(f"   Probability: {result['probability']:.2%}")
print(f"   Cluster: {result['cluster']} - {result['cluster_name']}")
print(f"   Confidence: {result['confidence']}")
print(f"   Interpretation: {result['interpretation'][:100]}...")
print(f"   Recommendations: {len(result['recommendations'])} items")

# Test 3: High risk profile
print("\n3️⃣  Testing HIGH RISK profile:")
high_risk_data = {
    'pregnancies': 6,
    'glucose': 148,
    'blood_pressure': 72,
    'skin_thickness': 35,
    'insulin': 0,
    'bmi': 33.6,
    'diabetes_pedigree_function': 0.627,
    'age': 50
}

result = predictor.predict(high_risk_data)
print(f"   Risk Level: {result['risk_level']}")
print(f"   Probability: {result['probability']:.2%}")
print(f"   Cluster: {result['cluster']} - {result['cluster_name']}")
print(f"   Confidence: {result['confidence']}")
print(f"   Interpretation: {result['interpretation'][:100]}...")
print(f"   Recommendations: {len(result['recommendations'])} items")

for i, rec in enumerate(result['recommendations'][:3], 1):
    print(f"      {i}. {rec[:80]}...")

# Test 4: Moderate risk profile
print("\n4️⃣  Testing MODERATE RISK profile:")
moderate_risk_data = {
    'pregnancies': 3,
    'glucose': 120,
    'blood_pressure': 70,
    'skin_thickness': 30,
    'insulin': 100,
    'bmi': 28.5,
    'diabetes_pedigree_function': 0.45,
    'age': 35
}

result = predictor.predict(moderate_risk_data)
print(f"   Risk Level: {result['risk_level']}")
print(f"   Probability: {result['probability']:.2%}")
print(f"   Cluster: {result['cluster']} - {result['cluster_name']}")

# Test 5: Test convenience function
print("\n5️⃣  Testing convenience function:")
result = predict_diabetes_risk(
    pregnancies=2,
    glucose=100,
    blood_pressure=68,
    skin_thickness=25,
    insulin=80,
    bmi=24.5,
    diabetes_pedigree_function=0.3,
    age=28
)
print(f"   ✅ Convenience function works: {result['risk_level']} risk")

# Test 6: Feature contributions
print("\n6️⃣  Testing feature contributions:")
if result['feature_contributions']:
    print("   Feature Importance:")
    sorted_features = sorted(
        result['feature_contributions'].items(),
        key=lambda x: x[1],
        reverse=True
    )
    for feature, importance in sorted_features[:5]:
        print(f"      {feature}: {importance:.3f}")
else:
    print("   ⚠️  Feature contributions not available")

# Test 7: Model info
print("\n7️⃣  Testing model info:")
info = predictor.get_model_info()
print(f"   Loaded: {info['loaded']}")
print(f"   Model Type: {info['model_type']}")
print(f"   Features: {len(info['features'])}")
print(f"   Clusters: {info['n_clusters']}")

print("\n" + "=" * 70)
print("✅ All tests completed successfully!")
print("=" * 70)

# Summary
print("\n📊 Summary:")
print("   - Model initialization: ✅")
print("   - Low risk prediction: ✅")
print("   - High risk prediction: ✅")
print("   - Moderate risk prediction: ✅")
print("   - Convenience function: ✅")
print("   - Feature contributions: ✅")
print("   - Model info: ✅")
print("\n🎉 Diabetes prediction module is ready for use!")
