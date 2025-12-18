"""
Anomaly Detection Module
Detects unhealthy nutrition patterns using Isolation Forest and rule-based analysis
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

class HealthAnomalyDetector:
    """
    Detects anomalies and health concerns in nutrition data
    """
    
    def __init__(self):
        self.scaler = StandardScaler()
        self.model = IsolationForest(
            contamination=0.1,  # Expect ~10% anomalies
            random_state=42,
            n_estimators=100
        )
        self.is_fitted = False
        
        # Health thresholds (evidence-based)
        self.thresholds = {
            'calories_min': 1200,
            'calories_max': 5000,
            'protein_min': 50,  # g/day
            'protein_max': 300,
            'carbs_min': 100,
            'carbs_max': 500,
            'fat_min': 20,
            'fat_max': 150,
            'bmi_min': 16.0,  # Severe underweight
            'bmi_max': 35.0,  # Class 2 obesity
            'bmi_healthy_min': 18.5,
            'bmi_healthy_max': 24.9
        }
    
    def fit(self, df):
        """
        Train the anomaly detector on a dataset
        """
        if df is None or df.empty:
            # Skip training if no data available
            # Model will use rule-based detection only
            return self
        features = self._extract_features(df)
        features_scaled = self.scaler.fit_transform(features)
        self.model.fit(features_scaled)
        self.is_fitted = True
        return self
    
    def _extract_features(self, df):
        """
        Extract relevant features for anomaly detection
        """
        features = df[[
            'Age', 
            'Daily Calorie Target', 
            'Protein', 
            'Carbohydrates', 
            'Fat'
        ]].copy()
        
        # Add BMI if height/weight available
        if 'Height' in df.columns and 'Weight' in df.columns:
            features['BMI'] = df['Weight'] / (df['Height'] / 100) ** 2
        
        # Add derived features
        features['Protein_Ratio'] = features['Protein'] / features['Daily Calorie Target'] * 400
        features['Carbs_Ratio'] = features['Carbohydrates'] / features['Daily Calorie Target'] * 400
        features['Fat_Ratio'] = features['Fat'] / features['Daily Calorie Target'] * 900
        
        return features.fillna(features.mean())
    
    def detect_anomalies(self, profile):
        """
        Detect anomalies in a single user profile
        
        Returns: dict with anomaly info and warnings
        """
        results = {
            'is_anomaly': False,
            'anomaly_score': 0.0,
            'health_score': 100,
            'warnings': [],
            'critical_issues': [],
            'recommendations': [],
            'severity': 'healthy'
        }
        
        # Check if model is fitted
        if self.is_fitted:
            # ML-based anomaly detection
            features = pd.DataFrame([{
                'Age': profile.get('age', 30),
                'Daily Calorie Target': profile.get('calories', 2000),
                'Protein': profile.get('protein', 150),
                'Carbohydrates': profile.get('carbs', 250),
                'Fat': profile.get('fat', 60),
                'BMI': profile.get('bmi', 22),
                'Protein_Ratio': profile.get('protein', 150) / profile.get('calories', 2000) * 400,
                'Carbs_Ratio': profile.get('carbs', 250) / profile.get('calories', 2000) * 400,
                'Fat_Ratio': profile.get('fat', 60) / profile.get('calories', 2000) * 900
            }])
            
            features_scaled = self.scaler.transform(features)
            prediction = self.model.predict(features_scaled)[0]
            score = self.model.score_samples(features_scaled)[0]
            
            results['is_anomaly'] = (prediction == -1)
            results['anomaly_score'] = float(score)
        
        # Rule-based health checks
        health_penalties = []
        
        # 1. Calorie checks
        calories = profile.get('calories', 2000)
        if calories < self.thresholds['calories_min']:
            health_penalties.append(15)
            results['critical_issues'].append({
                'type': 'critical',
                'icon': '🚨',
                'message': f"Dangerously low calories: {calories} cal/day (min: {self.thresholds['calories_min']})",
                'recommendation': 'Increase calorie intake immediately. Consult a healthcare provider.'
            })
        elif calories > self.thresholds['calories_max']:
            health_penalties.append(10)
            results['warnings'].append({
                'type': 'warning',
                'icon': '⚠️',
                'message': f"Very high calories: {calories} cal/day (max recommended: {self.thresholds['calories_max']})",
                'recommendation': 'Consider reducing portion sizes or increasing activity level.'
            })
        
        # 2. Protein checks
        protein = profile.get('protein', 150)
        if protein < self.thresholds['protein_min']:
            health_penalties.append(12)
            results['critical_issues'].append({
                'type': 'critical',
                'icon': '🥩',
                'message': f"Protein deficiency: {protein}g/day (min: {self.thresholds['protein_min']}g)",
                'recommendation': 'Add lean meats, fish, eggs, legumes, or protein supplements.'
            })
        elif protein > self.thresholds['protein_max']:
            health_penalties.append(8)
            results['warnings'].append({
                'type': 'warning',
                'icon': '⚠️',
                'message': f"Excessive protein: {protein}g/day (max safe: {self.thresholds['protein_max']}g)",
                'recommendation': 'High protein may stress kidneys. Ensure adequate hydration.'
            })
        
        # 3. Carbohydrate checks
        carbs = profile.get('carbs', 250)
        if carbs < self.thresholds['carbs_min']:
            health_penalties.append(8)
            results['warnings'].append({
                'type': 'warning',
                'icon': '🌾',
                'message': f"Low carbohydrates: {carbs}g/day (min recommended: {self.thresholds['carbs_min']}g)",
                'recommendation': 'Include whole grains, fruits, and vegetables for energy.'
            })
        elif carbs > self.thresholds['carbs_max']:
            health_penalties.append(7)
            results['warnings'].append({
                'type': 'warning',
                'icon': '⚠️',
                'message': f"High carbohydrates: {carbs}g/day (max recommended: {self.thresholds['carbs_max']}g)",
                'recommendation': 'Focus on complex carbs and reduce simple sugars.'
            })
        
        # 4. Fat checks
        fat = profile.get('fat', 60)
        if fat < self.thresholds['fat_min']:
            health_penalties.append(10)
            results['critical_issues'].append({
                'type': 'critical',
                'icon': '🥑',
                'message': f"Fat deficiency: {fat}g/day (min: {self.thresholds['fat_min']}g)",
                'recommendation': 'Essential fats needed for hormones. Add nuts, avocados, olive oil.'
            })
        elif fat > self.thresholds['fat_max']:
            health_penalties.append(8)
            results['warnings'].append({
                'type': 'warning',
                'icon': '⚠️',
                'message': f"High fat intake: {fat}g/day (max recommended: {self.thresholds['fat_max']}g)",
                'recommendation': 'Reduce saturated fats. Choose healthier fat sources.'
            })
        
        # 5. BMI checks
        bmi = profile.get('bmi', 22)
        if bmi < self.thresholds['bmi_min']:
            health_penalties.append(20)
            results['critical_issues'].append({
                'type': 'critical',
                'icon': '⚖️',
                'message': f"Severe underweight: BMI {bmi:.1f} (healthy: 18.5-24.9)",
                'recommendation': 'Consult healthcare provider. Increase calorie intake gradually.'
            })
        elif bmi < self.thresholds['bmi_healthy_min']:
            health_penalties.append(12)
            results['warnings'].append({
                'type': 'warning',
                'icon': '⚖️',
                'message': f"Underweight: BMI {bmi:.1f} (healthy: 18.5-24.9)",
                'recommendation': 'Increase calorie intake with nutrient-dense foods.'
            })
        elif bmi > self.thresholds['bmi_max']:
            health_penalties.append(20)
            results['critical_issues'].append({
                'type': 'critical',
                'icon': '⚖️',
                'message': f"Class 2 obesity: BMI {bmi:.1f} (healthy: 18.5-24.9)",
                'recommendation': 'Consult healthcare provider. Gradual weight loss recommended.'
            })
        elif bmi > self.thresholds['bmi_healthy_max']:
            health_penalties.append(10)
            results['warnings'].append({
                'type': 'warning',
                'icon': '⚖️',
                'message': f"Overweight: BMI {bmi:.1f} (healthy: 18.5-24.9)",
                'recommendation': 'Consider calorie reduction and increased physical activity.'
            })
        
        # 6. Macro balance checks
        total_cal_from_macros = (protein * 4) + (carbs * 4) + (fat * 9)
        if abs(total_cal_from_macros - calories) > 300:
            health_penalties.append(5)
            results['warnings'].append({
                'type': 'info',
                'icon': '📊',
                'message': f"Macro-calorie mismatch: {total_cal_from_macros:.0f} cal from macros vs {calories} target",
                'recommendation': 'Verify your macro distribution matches calorie target.'
            })
        
        # 7. Protein ratio check (should be 10-35% of calories)
        protein_percent = (protein * 4 / calories * 100) if calories > 0 else 0
        if protein_percent < 10:
            health_penalties.append(6)
            results['warnings'].append({
                'type': 'warning',
                'icon': '📊',
                'message': f"Protein only {protein_percent:.1f}% of calories (recommended: 10-35%)",
                'recommendation': 'Increase protein to support muscle maintenance.'
            })
        elif protein_percent > 35:
            health_penalties.append(5)
            results['warnings'].append({
                'type': 'info',
                'icon': '📊',
                'message': f"Protein is {protein_percent:.1f}% of calories (recommended: 10-35%)",
                'recommendation': 'Very high protein diet. Ensure balanced nutrition.'
            })
        
        # Calculate final health score
        total_penalty = sum(health_penalties)
        results['health_score'] = max(0, 100 - total_penalty)
        
        # Determine severity
        if results['health_score'] >= 85:
            results['severity'] = 'healthy'
        elif results['health_score'] >= 70:
            results['severity'] = 'minor_concerns'
        elif results['health_score'] >= 50:
            results['severity'] = 'moderate_concerns'
        else:
            results['severity'] = 'serious_concerns'
        
        # Add positive recommendations if healthy
        if results['health_score'] >= 90 and not results['critical_issues'] and not results['warnings']:
            results['recommendations'].append({
                'type': 'success',
                'icon': '✅',
                'message': 'Excellent nutrition profile!',
                'recommendation': 'Keep up the great work. Stay consistent with your plan.'
            })
        
        return results
    
    def analyze_dataset(self, df):
        """
        Analyze entire dataset for anomalies
        
        Returns: summary statistics and top anomalies
        """
        if not self.is_fitted:
            self.fit(df)
        
        features = self._extract_features(df)
        features_scaled = self.scaler.transform(features)
        
        predictions = self.model.predict(features_scaled)
        scores = self.model.score_samples(features_scaled)
        
        df_analysis = df.copy()
        df_analysis['anomaly'] = predictions
        df_analysis['anomaly_score'] = scores
        
        anomalies = df_analysis[df_analysis['anomaly'] == -1]
        
        summary = {
            'total_profiles': len(df),
            'num_anomalies': len(anomalies),
            'anomaly_rate': len(anomalies) / len(df) * 100,
            'avg_score_normal': float(scores[predictions == 1].mean()),
            'avg_score_anomaly': float(scores[predictions == -1].mean()) if len(anomalies) > 0 else 0,
            'most_extreme_idx': int(scores.argmin())
        }
        
        # Top 10 most anomalous profiles
        top_anomalies = df_analysis.nsmallest(10, 'anomaly_score')[[
            'Age', 'Gender', 'Daily Calorie Target', 'Protein', 
            'Carbohydrates', 'Fat', 'anomaly_score'
        ]].to_dict('records')
        
        return summary, top_anomalies

def calculate_health_metrics(profile):
    """
    Calculate various health metrics from profile
    """
    metrics = {}
    
    # BMI
    if 'weight' in profile and 'height' in profile:
        height_m = profile['height'] / 100
        metrics['bmi'] = profile['weight'] / (height_m ** 2)
        
        if metrics['bmi'] < 18.5:
            metrics['bmi_category'] = 'Underweight'
        elif metrics['bmi'] < 25:
            metrics['bmi_category'] = 'Normal'
        elif metrics['bmi'] < 30:
            metrics['bmi_category'] = 'Overweight'
        else:
            metrics['bmi_category'] = 'Obese'
    
    # TDEE (Total Daily Energy Expenditure) using Mifflin-St Jeor
    if all(k in profile for k in ['weight', 'height', 'age', 'gender']):
        if profile['gender'].lower() == 'male':
            bmr = 10 * profile['weight'] + 6.25 * profile['height'] - 5 * profile['age'] + 5
        else:
            bmr = 10 * profile['weight'] + 6.25 * profile['height'] - 5 * profile['age'] - 161
        
        activity_multipliers = {
            'Sedentary': 1.2,
            'Lightly Active': 1.375,
            'Moderately Active': 1.55,
            'Very Active': 1.725,
            'Extremely Active': 1.9
        }
        
        activity = profile.get('activity', 'Moderately Active')
        metrics['bmr'] = bmr
        metrics['tdee'] = bmr * activity_multipliers.get(activity, 1.55)
        
        # Calorie deficit/surplus
        target_cal = profile.get('calories', 2000)
        metrics['calorie_difference'] = target_cal - metrics['tdee']
        
        if abs(metrics['calorie_difference']) < 100:
            metrics['calorie_status'] = 'Maintenance'
        elif metrics['calorie_difference'] < 0:
            metrics['calorie_status'] = 'Deficit (Weight Loss)'
        else:
            metrics['calorie_status'] = 'Surplus (Weight Gain)'
    
    # Macro percentages
    if all(k in profile for k in ['protein', 'carbs', 'fat', 'calories']):
        total_cal = profile['calories']
        metrics['protein_percent'] = (profile['protein'] * 4 / total_cal * 100) if total_cal > 0 else 0
        metrics['carbs_percent'] = (profile['carbs'] * 4 / total_cal * 100) if total_cal > 0 else 0
        metrics['fat_percent'] = (profile['fat'] * 9 / total_cal * 100) if total_cal > 0 else 0
    
    # Protein per kg body weight
    if 'protein' in profile and 'weight' in profile:
        metrics['protein_per_kg'] = profile['protein'] / profile['weight']
        
        if metrics['protein_per_kg'] < 0.8:
            metrics['protein_adequacy'] = 'Low'
        elif metrics['protein_per_kg'] < 2.0:
            metrics['protein_adequacy'] = 'Adequate'
        else:
            metrics['protein_adequacy'] = 'High'
    
    return metrics
