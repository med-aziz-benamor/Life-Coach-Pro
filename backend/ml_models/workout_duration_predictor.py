"""
Workout Duration Predictor Module
Predicts workout duration based on fitness profile using RandomForest model
"""

import joblib
import numpy as np
import pandas as pd
from pathlib import Path
import json
import warnings
from typing import Dict, List, Any, Union

# Suppress sklearn feature name warnings
warnings.filterwarnings('ignore', message='X has feature names')


class WorkoutDurationPredictor:
    """
    Predicts workout duration based on user's fitness profile
    """
    
    def __init__(self, model_dir: str = None):
        """
        Initialize the predictor
        
        Args:
            model_dir: Directory containing model files
        """
        if model_dir is None:
            # Default to project structure
            current_file = Path(__file__).resolve()
            project_root = current_file.parent.parent.parent
            model_dir = project_root / 'data' / 'models' / 'workout_duration'
        else:
            model_dir = Path(model_dir)
        
        self.model_dir = model_dir.resolve()
        self.model = None
        self.feature_names = None
        self.metadata = None
        
        # Duration scaling parameters (inverse standardization)
        # Based on dataset analysis: z-score range [-1.55, 2.27]
        # Assuming typical workout durations: 30-120 minutes
        # Mean ≈ 60 minutes, Std ≈ 25 minutes
        self.duration_mean = 60.0  # Average workout duration in minutes
        self.duration_std = 25.0   # Standard deviation in minutes
        
        # Load models
        self.load_models()
    
    def load_models(self):
        """Load the trained RandomForest model and metadata"""
        try:
            # Debug output
            print(f"🔍 [WorkoutDurationPredictor] Loading models from: {self.model_dir}")
            print(f"🔍 [WorkoutDurationPredictor] Model dir absolute: {self.model_dir.absolute()}")
            print(f"🔍 [WorkoutDurationPredictor] Model dir exists: {self.model_dir.exists()}")
            print(f"🔍 [WorkoutDurationPredictor] Working directory: {Path.cwd()}")
            
            # Load model
            model_path = self.model_dir / 'random_forest_model.pkl'
            print(f"🔍 [WorkoutDurationPredictor] Model path exists: {model_path.exists()}")
            if not model_path.exists():
                raise FileNotFoundError(f"Model file not found: {model_path}")
            
            self.model = joblib.load(model_path)
            print(f"✓ Loaded RandomForest model from {model_path}")
            
            # Load feature names
            feature_path = self.model_dir / 'feature_names.pkl'
            if feature_path.exists():
                self.feature_names = joblib.load(feature_path)
                print(f"✓ Loaded {len(self.feature_names)} feature names")
            
            # Load metadata
            metadata_path = self.model_dir / 'model_metadata.json'
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    self.metadata = json.load(f)
                print(f"✓ Loaded model metadata (R² = {self.metadata.get('test_r2_score', 'N/A')})")
            
        except Exception as e:
            print(f"⚠ Error loading models: {e}")
            raise
    
    def validate_input(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and prepare input data
        
        Args:
            data: Dictionary with feature values
            
        Returns:
            Validated and processed data
            
        Raises:
            ValueError: If required fields are missing or invalid
        """
        # Required features
        required_fields = [
            'Sex', 'Age', 'Height', 'Weight', 'Hypertension', 'Diabetes',
            'BMI', 'Level', 'Fitness Goal', 'Fitness Type', 'Exercises',
            'Equipment', 'Recommendation', 'burn_calories'
        ]
        
        # Check for missing fields
        missing = [f for f in required_fields if f not in data]
        if missing:
            raise ValueError(f"Missing required fields: {', '.join(missing)}")
        
        # Validate numeric fields
        numeric_fields = {
            'Age': (1, 120),
            'Height': (50, 250),
            'Weight': (20, 300),
            'BMI': (10, 70),
            'Exercises': (1, 100),
            'burn_calories': (0, 10000)
        }
        
        for field, (min_val, max_val) in numeric_fields.items():
            try:
                value = float(data[field])
                if not (min_val <= value <= max_val):
                    raise ValueError(f"{field} must be between {min_val} and {max_val}")
                data[field] = value
            except (ValueError, TypeError) as e:
                raise ValueError(f"Invalid value for {field}: {data[field]}")
        
        # Validate boolean fields
        boolean_fields = ['Hypertension', 'Diabetes']
        for field in boolean_fields:
            try:
                data[field] = int(bool(data[field]))
            except:
                raise ValueError(f"Invalid value for {field}: {data[field]}")
        
        # Validate categorical fields
        categorical_fields = {
            'Sex': ['Male', 'Female'],
            'Level': ['Beginner', 'Intermediate', 'Expert'],
            'Fitness Goal': ['Weight Loss', 'Muscle Gain', 'Cardio Health', 'General'],
            'Fitness Type': ['Cardio', 'Strength', 'Flexibility', 'HIIT', 'Yoga', 'Sports', 'Cross-Training'],
            'Equipment': ['None', 'Dumbbells', 'Bands', 'Machines', 'Full Gym'],
            'Recommendation': ['Low', 'Moderate', 'High']
        }
        
        for field, valid_values in categorical_fields.items():
            if data[field] not in valid_values:
                raise ValueError(f"Invalid value for {field}: {data[field]}. Must be one of: {', '.join(valid_values)}")
        
        return data
    
    def preprocess_input(self, data: Dict[str, Any]) -> pd.DataFrame:
        """
        Preprocess input data for model prediction
        
        Args:
            data: Validated input dictionary
            
        Returns:
            Preprocessed feature DataFrame with proper encoding and scaling
        """
        # Define encoding mappings (based on training data)
        encodings = {
            'Sex': {'Male': 1, 'Female': 0},
            'Level': {'Beginner': 0, 'Intermediate': 1, 'Expert': 2},
            'Fitness Goal': {
                'Weight Loss': 0,
                'Muscle Gain': 1,
                'Cardio Health': 2,
                'General': 3
            },
            'Fitness Type': {
                'Cardio': 0,
                'Strength': 1,
                'Flexibility': 2,
                'HIIT': 3,
                'Yoga': 4,
                'Sports': 5,
                'Cross-Training': 6
            },
            'Equipment': {
                'None': 0,
                'Dumbbells': 1,
                'Bands': 2,
                'Machines': 3,
                'Full Gym': 4
            },
            'Recommendation': {
                'Low': 0,
                'Moderate': 1,
                'High': 2
            }
        }
        
        # Create a copy to avoid modifying original
        processed_data = data.copy()
        
        # Encode categorical features
        for feature, mapping in encodings.items():
            if feature in processed_data:
                processed_data[feature] = mapping.get(processed_data[feature], 0)
        
        # Create DataFrame with correct feature order
        df = pd.DataFrame([processed_data])
        
        # Reorder columns to match training
        if self.feature_names:
            df = df[self.feature_names]
        
        return df
    
    def _inverse_transform_duration(self, z_score: float) -> float:
        """
        Convert standardized z-score back to actual minutes
        
        Args:
            z_score: Standardized duration value
            
        Returns:
            Actual duration in minutes
        """
        # Inverse standardization: x = z * std + mean
        actual_minutes = z_score * self.duration_std + self.duration_mean
        
        # Clamp to reasonable range (20-150 minutes)
        return max(20.0, min(150.0, actual_minutes))
    
    def predict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict workout duration
        
        Args:
            data: Dictionary with feature values
            
        Returns:
            Dictionary with prediction results
        """
        if self.model is None:
            raise RuntimeError("Model not loaded. Call load_models() first.")
        
        # Validate input
        validated_data = self.validate_input(data)
        
        # Preprocess
        features_df = self.preprocess_input(validated_data)
        
        # Predict (use DataFrame to preserve feature names)
        duration_z_score = self.model.predict(features_df)[0]
        
        # Convert from z-score to actual minutes
        duration_minutes = self._inverse_transform_duration(duration_z_score)
        
        # Get confidence (based on tree predictions variance)
        if hasattr(self.model, 'estimators_'):
            tree_predictions = np.array([tree.predict(features_df)[0] 
                                        for tree in self.model.estimators_])
            std_dev = np.std(tree_predictions)
            
            # Calculate confidence based on prediction variance
            if std_dev < 0.05:
                confidence = "High"
            elif std_dev < 0.15:
                confidence = "Medium"
            else:
                confidence = "Low"
        else:
            confidence = "Medium"
            std_dev = 0.0
        
        # Generate interpretation
        interpretation = self._generate_interpretation(duration_minutes, validated_data)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(duration_minutes, validated_data)
        
        return {
            'success': True,
            'predicted_duration': round(float(duration_minutes), 2),
            'duration_minutes': int(round(float(duration_minutes))),
            'confidence': confidence,
            'std_dev': round(float(std_dev), 4),
            'interpretation': interpretation,
            'recommendations': recommendations,
            'input_features': {
                'age': validated_data['Age'],
                'bmi': round(validated_data['BMI'], 1),
                'fitness_goal': validated_data['Fitness Goal'],
                'level': validated_data['Level'],
                'exercises': validated_data['Exercises'],
                'calories_to_burn': validated_data['burn_calories']
            }
        }
    
    def _generate_interpretation(self, duration_minutes: float, data: Dict[str, Any]) -> str:
        """Generate human-readable interpretation"""
        minutes = int(round(duration_minutes))
        hours = minutes // 60
        mins = minutes % 60
        
        if hours > 0:
            duration_str = f"{hours} hour{'s' if hours > 1 else ''} {mins} minutes"
        else:
            duration_str = f"{mins} minutes"
        
        fitness_goal = data.get('Fitness Goal', 'your goal')
        
        if minutes < 20:
            intensity = "a quick and efficient"
        elif minutes < 45:
            intensity = "a moderate"
        elif minutes < 90:
            intensity = "a comprehensive"
        else:
            intensity = "an intensive"
        
        return (f"Based on your profile, achieving {fitness_goal} will require "
                f"{intensity} workout session of approximately {duration_str}. "
                f"This estimate considers your fitness level, exercise selection, and calorie targets.")
    
    def _generate_recommendations(self, duration_minutes: float, data: Dict[str, Any]) -> List[Dict[str, str]]:
        """Generate personalized recommendations"""
        recommendations = []
        minutes = int(round(duration_minutes))
        
        # Duration-based recommendations
        if minutes < 20:
            recommendations.append({
                'icon': '⚡',
                'category': 'Intensity',
                'message': 'Short workout detected',
                'advice': 'Focus on high-intensity exercises to maximize calorie burn in limited time.'
            })
        elif minutes > 90:
            recommendations.append({
                'icon': '⏱️',
                'category': 'Duration',
                'message': 'Long workout planned',
                'advice': 'Break your workout into segments with rest periods to maintain form and prevent fatigue.'
            })
        
        # BMI-based recommendations
        bmi = data.get('BMI', 0)
        if bmi < 18.5:
            recommendations.append({
                'icon': '💪',
                'category': 'Nutrition',
                'message': 'Underweight BMI',
                'advice': 'Focus on strength training and ensure adequate protein intake to build muscle mass.'
            })
        elif bmi > 25:
            recommendations.append({
                'icon': '🏃',
                'category': 'Cardio',
                'message': 'Weight management focus',
                'advice': 'Combine cardio exercises with strength training for optimal fat burning.'
            })
        
        # Age-based recommendations
        age = data.get('Age', 0)
        if age > 50:
            recommendations.append({
                'icon': '🧘',
                'category': 'Recovery',
                'message': 'Age consideration',
                'advice': 'Include proper warm-up, cool-down, and allow adequate recovery time between sessions.'
            })
        
        # Exercise count recommendations
        exercises = data.get('Exercises', 0)
        if exercises > 10:
            recommendations.append({
                'icon': '📋',
                'category': 'Workout Plan',
                'message': 'Multiple exercises',
                'advice': 'Organize exercises by muscle groups and avoid overtraining the same area consecutively.'
            })
        
        # Calorie burn recommendations
        calories = data.get('burn_calories', 0)
        if calories > 500:
            recommendations.append({
                'icon': '🔥',
                'category': 'Hydration',
                'message': 'High calorie target',
                'advice': 'Stay well hydrated and consider having a small snack before intense workouts.'
            })
        
        return recommendations if recommendations else [{
            'icon': '✓',
            'category': 'General',
            'message': 'Balanced workout plan',
            'advice': 'Your workout parameters look well balanced. Stay consistent and listen to your body.'
        }]
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model metadata and information"""
        if self.metadata:
            return {
                'model_type': self.metadata.get('model_type', 'RandomForestRegressor'),
                'features_count': self.metadata.get('n_features', len(self.feature_names) if self.feature_names else 0),
                'features': self.feature_names if self.feature_names else [],
                'performance': {
                    'r2_score': self.metadata.get('test_r2_score', 0),
                    'rmse': self.metadata.get('test_rmse', 0),
                    'mae': self.metadata.get('test_mae', 0)
                },
                'training_info': {
                    'training_samples': self.metadata.get('training_samples', 0),
                    'test_samples': self.metadata.get('test_samples', 0)
                }
            }
        return {}


# Convenience function for quick predictions
def predict_workout_duration(data: Dict[str, Any], model_dir: str = None) -> Dict[str, Any]:
    """
    Quick prediction function
    
    Args:
        data: Dictionary with feature values
        model_dir: Optional model directory path
        
    Returns:
        Prediction results
    """
    predictor = WorkoutDurationPredictor(model_dir)
    return predictor.predict(data)
