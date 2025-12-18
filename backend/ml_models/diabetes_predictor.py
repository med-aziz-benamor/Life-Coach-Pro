"""
Diabetes Risk Prediction Module
Integrated from diabetes-check-app
Uses XGBoost for classification and KMeans for patient clustering
"""

import pickle
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
import json
import logging

logger = logging.getLogger(__name__)


class DiabetesPredictor:
    """
    Diabetes risk prediction using XGBoost classifier and KMeans clustering.
    Based on the Pima Indians Diabetes Dataset features.
    """
    
    def __init__(self, model_dir: Optional[str] = None):
        """
        Initialize the diabetes predictor.
        
        Args:
            model_dir: Directory containing model files. If None, uses default location.
        """
        if model_dir is None:
            # Navigate up from ml_models to project root, then to data/models/diabetes
            current_file = Path(__file__).resolve()
            project_root = current_file.parent.parent.parent
            model_dir = project_root / 'data' / 'models' / 'diabetes'
        else:
            model_dir = Path(model_dir)
        
        self.model_dir = model_dir
        self.xgboost_model = None
        self.kmeans_model = None
        self.scaler = None
        self.metadata = None
        self.is_loaded = False
        
        # Feature names expected by the model
        self.feature_names = [
            'Pregnancies', 'Glucose', 'BloodPressure', 'SkinThickness',
            'Insulin', 'BMI', 'DiabetesPedigreeFunction', 'Age'
        ]
        
        # Default median values for imputation (from Pima dataset)
        self.default_medians = {
            'Glucose': 117.0,
            'BloodPressure': 72.0,
            'SkinThickness': 23.0,
            'Insulin': 125.0,
            'BMI': 32.0
        }
    
    def load_models(self) -> bool:
        """
        Load trained models from disk.
        
        Returns:
            True if all models loaded successfully, False otherwise
        """
        try:
            xgb_path = self.model_dir / 'xgboost_model.pkl'
            kmeans_path = self.model_dir / 'kmeans_model.pkl'
            scaler_path = self.model_dir / 'scaler.pkl'
            metadata_path = self.model_dir / 'model_metadata.json'
            
            # Use print for debugging (logger might not be configured yet)
            print(f"🔍 [DiabetesPredictor] Loading models from: {self.model_dir}")
            print(f"🔍 [DiabetesPredictor] Model dir absolute: {self.model_dir.absolute()}")
            print(f"🔍 [DiabetesPredictor] Model dir exists: {self.model_dir.exists()}")
            print(f"🔍 [DiabetesPredictor] XGBoost path: {xgb_path}, exists: {xgb_path.exists()}")
            print(f"🔍 [DiabetesPredictor] Working directory: {Path.cwd()}")
            
            # List directory contents for debugging
            if self.model_dir.exists():
                contents = list(self.model_dir.iterdir())
                print(f"🔍 [DiabetesPredictor] Directory contents ({len(contents)} files): {[f.name for f in contents]}")
            else:
                print(f"❌ [DiabetesPredictor] Model directory does NOT exist!")
            
            # Load XGBoost model
            with open(xgb_path, 'rb') as f:
                self.xgboost_model = pickle.load(f)
            logger.info(f"✅ Loaded XGBoost model")
            
            # Load KMeans model
            with open(kmeans_path, 'rb') as f:
                self.kmeans_model = pickle.load(f)
            logger.info(f"✅ Loaded KMeans model")
            
            # Load StandardScaler
            with open(scaler_path, 'rb') as f:
                self.scaler = pickle.load(f)
            logger.info(f"✅ Loaded StandardScaler")
            
            # Load metadata (optional)
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    self.metadata = json.load(f)
                logger.info(f"✅ Loaded model metadata")
                
                # Update medians from metadata if available
                if 'imputation_medians' in self.metadata:
                    self.default_medians.update(self.metadata['imputation_medians'])
            
            self.is_loaded = True
            logger.info("🎉 All diabetes models loaded successfully!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error loading diabetes models: {e}")
            self.is_loaded = False
            return False
    
    def preprocess_input(self, data: Dict[str, Any]) -> np.ndarray:
        """
        Preprocess input data for prediction.
        
        Args:
            data: Dictionary with input features (lowercase snake_case keys)
        
        Returns:
            Preprocessed numpy array ready for prediction
        """
        # Map API field names to model feature names
        field_mapping = {
            'pregnancies': 'Pregnancies',
            'glucose': 'Glucose',
            'blood_pressure': 'BloodPressure',
            'skin_thickness': 'SkinThickness',
            'insulin': 'Insulin',
            'bmi': 'BMI',
            'diabetes_pedigree_function': 'DiabetesPedigreeFunction',
            'age': 'Age'
        }
        
        # Create DataFrame with proper column names
        processed_data = {}
        for api_name, model_name in field_mapping.items():
            value = data.get(api_name, 0)
            processed_data[model_name] = value
        
        df = pd.DataFrame([processed_data])
        
        # Features that cannot biologically be zero - replace with NaN
        zero_features = ['Glucose', 'BloodPressure', 'SkinThickness', 'Insulin', 'BMI']
        
        for feature in zero_features:
            if feature in df.columns:
                df[feature] = df[feature].replace(0, np.nan)
                # Impute with median
                median_value = self.default_medians.get(feature, df[feature].median())
                df[feature].fillna(median_value, inplace=True)
        
        # Ensure correct feature order
        df = df[self.feature_names]
        
        return df.values
    
    def predict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make diabetes risk prediction.
        
        Args:
            data: Input features dictionary with keys:
                - pregnancies: int
                - glucose: float
                - blood_pressure: float
                - skin_thickness: float
                - insulin: float
                - bmi: float
                - diabetes_pedigree_function: float
                - age: int
        
        Returns:
            Dictionary containing:
                - prediction: int (0=No Diabetes, 1=Diabetes)
                - probability: float (0-1)
                - risk_level: str (Low/Moderate/High)
                - cluster: int (0-2)
                - cluster_name: str
                - cluster_description: str
                - confidence: str (Low/Medium/High)
                - interpretation: str
                - recommendations: List[str]
                - feature_contributions: Dict[str, float]
        """
        if not self.is_loaded:
            raise RuntimeError("Models not loaded. Call load_models() first.")
        
        # Preprocess input
        X = self.preprocess_input(data)
        
        # Scale features
        X_scaled = self.scaler.transform(X)
        
        # XGBoost prediction
        prediction = int(self.xgboost_model.predict(X_scaled)[0])
        probability = float(self.xgboost_model.predict_proba(X_scaled)[0][1])
        
        # KMeans clustering
        cluster = int(self.kmeans_model.predict(X_scaled)[0])
        cluster_name, cluster_desc = self._get_cluster_info(cluster)
        
        # Determine risk level
        if probability >= 0.7:
            risk_level = "High"
        elif probability >= 0.4:
            risk_level = "Moderate"
        else:
            risk_level = "Low"
        
        # Calculate confidence
        confidence = self._calculate_confidence(probability)
        
        # Generate interpretation
        interpretation = self._generate_interpretation(risk_level, probability, data)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(data, probability)
        
        # Get feature contributions
        feature_contributions = self._get_feature_contributions()
        
        return {
            'prediction': prediction,
            'probability': round(probability, 4),
            'risk_level': risk_level,
            'cluster': cluster,
            'cluster_name': cluster_name,
            'cluster_description': cluster_desc,
            'confidence': confidence,
            'interpretation': interpretation,
            'recommendations': recommendations,
            'feature_contributions': feature_contributions,
            'inputs_received': data
        }
    
    def _calculate_confidence(self, probability: float) -> str:
        """Calculate prediction confidence based on probability value."""
        certainty = abs(probability - 0.5)
        
        if certainty > 0.35:
            return "High"
        elif certainty > 0.2:
            return "Medium"
        else:
            return "Low"
    
    def _get_cluster_info(self, cluster_id: int) -> Tuple[str, str]:
        """Get cluster name and description from metadata."""
        if self.metadata and 'kmeans' in self.metadata:
            cluster_info_list = self.metadata['kmeans'].get('cluster_info', [])
            for info in cluster_info_list:
                if info['cluster_id'] == cluster_id:
                    return info['name'], info['description']
        
        # Fallback cluster info
        fallback_info = {
            0: ("Low Risk Profile", "Metabolic profile with stable parameters"),
            1: ("Moderate Risk Profile", "Metabolic profile with moderate risk factors"),
            2: ("High Risk Profile", "Metabolic profile requiring attention")
        }
        return fallback_info.get(cluster_id, (f"Cluster {cluster_id}", "Profile information"))
    
    def _generate_interpretation(self, risk_level: str, probability: float, inputs: Dict[str, Any]) -> str:
        """Generate personalized interpretation text."""
        if risk_level == "High":
            risk_text = "Your profile shows a **high risk** of diabetes."
        elif risk_level == "Moderate":
            risk_text = "Your profile shows a **moderate risk** of diabetes."
        else:
            risk_text = "Your profile shows a **low risk** of diabetes."
        
        # Identify contributing factors
        factors = []
        if inputs.get('glucose', 0) > 140:
            factors.append("elevated glucose")
        if inputs.get('bmi', 0) > 30:
            factors.append("high BMI")
        if inputs.get('age', 0) > 45:
            factors.append("age factor")
        if inputs.get('diabetes_pedigree_function', 0) > 0.5:
            factors.append("family history")
        
        if factors:
            contributing_text = f" Contributing factors: {', '.join(factors)}."
        else:
            contributing_text = ""
        
        return f"{risk_text}{contributing_text}"
    
    def _generate_recommendations(self, inputs: Dict[str, Any], probability: float) -> List[str]:
        """Generate specific actionable recommendations."""
        recommendations = []
        
        # High-priority recommendations based on risk
        if probability >= 0.5:
            recommendations.append(
                "🏥 **Medical Consultation**: Schedule an appointment with your healthcare provider "
                "for comprehensive diabetes screening and blood work."
            )
        
        # Glucose-specific recommendations
        glucose = inputs.get('glucose', 0)
        if glucose > 140:
            recommendations.append(
                "📉 **Blood Sugar Management**: Your glucose level is elevated. Monitor your blood "
                "sugar regularly and consider reducing intake of refined sugars and carbohydrates."
            )
        elif glucose > 100:
            recommendations.append(
                "🍎 **Preventive Nutrition**: Maintain stable blood sugar with balanced meals "
                "containing fiber, lean protein, and healthy fats."
            )
        
        # BMI-specific recommendations
        bmi = inputs.get('bmi', 0)
        if bmi > 30:
            recommendations.append(
                "⚖️ **Weight Management**: Your BMI indicates obesity. A 5-10% weight loss can "
                "significantly reduce diabetes risk. Consider consulting a nutritionist."
            )
        elif bmi > 25:
            recommendations.append(
                "🏃 **Physical Activity**: Aim for 150 minutes of moderate exercise per week to "
                "maintain healthy weight and improve insulin sensitivity."
            )
        
        # Blood pressure recommendations
        bp = inputs.get('blood_pressure', 0)
        if bp > 90:
            recommendations.append(
                "💊 **Blood Pressure**: Elevated blood pressure is a risk factor. Monitor regularly "
                "and reduce sodium intake."
            )
        
        # Age-related recommendations
        age = inputs.get('age', 0)
        if age > 45:
            recommendations.append(
                "📅 **Regular Screening**: Annual diabetes screening is recommended for adults over 45, "
                "especially with additional risk factors."
            )
        
        # Family history recommendations
        dpf = inputs.get('diabetes_pedigree_function', 0)
        if dpf > 0.5:
            recommendations.append(
                "👨‍👩‍👧‍👦 **Genetic Risk**: Strong family history of diabetes. Be extra vigilant with "
                "preventive measures and regular monitoring."
            )
        
        # General lifestyle recommendations
        if probability < 0.5:
            recommendations.append(
                "✅ **Maintain Healthy Habits**: Continue with balanced diet, regular exercise, "
                "adequate sleep, and stress management to keep your risk low."
            )
        else:
            recommendations.append(
                "🥗 **Dietary Changes**: Adopt a diabetes-prevention diet rich in vegetables, whole "
                "grains, lean proteins, and healthy fats. Limit processed foods and sugary drinks."
            )
            recommendations.append(
                "💪 **Exercise Program**: Combine aerobic exercise (walking, swimming) with strength "
                "training at least 3-4 times per week."
            )
        
        return recommendations[:6]  # Limit to top 6 recommendations
    
    def _get_feature_contributions(self) -> Dict[str, float]:
        """Get feature importance from model metadata."""
        if not self.metadata or 'xgboost' not in self.metadata:
            return {}
        
        feature_names = self.metadata.get('features', {}).get('names', [])
        feature_importance = self.metadata['xgboost'].get('feature_importance', [])
        
        if not feature_names or not feature_importance:
            return {}
        
        # Map to API field names
        name_mapping = {
            'Pregnancies': 'pregnancies',
            'Glucose': 'glucose',
            'BloodPressure': 'blood_pressure',
            'SkinThickness': 'skin_thickness',
            'Insulin': 'insulin',
            'BMI': 'bmi',
            'DiabetesPedigreeFunction': 'diabetes_pedigree_function',
            'Age': 'age'
        }
        
        contributions = {}
        for model_name, api_name in name_mapping.items():
            if model_name in feature_names:
                idx = feature_names.index(model_name)
                contributions[api_name] = float(feature_importance[idx])
        
        return contributions
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about loaded models.
        
        Returns:
            Dictionary with model metadata
        """
        if not self.is_loaded:
            return {'loaded': False, 'error': 'Models not loaded'}
        
        info = {
            'loaded': True,
            'model_type': 'XGBoost Classifier + KMeans Clustering',
            'features': self.feature_names,
            'n_clusters': getattr(self.kmeans_model, 'n_clusters', None)
        }
        
        if self.metadata:
            info['metadata'] = self.metadata
        
        return info


# Convenience function for quick predictions
def predict_diabetes_risk(
    pregnancies: int,
    glucose: float,
    blood_pressure: float,
    skin_thickness: float,
    insulin: float,
    bmi: float,
    diabetes_pedigree_function: float,
    age: int,
    model_dir: Optional[str] = None
) -> Dict[str, Any]:
    """
    Quick diabetes risk prediction function.
    
    Args:
        pregnancies: Number of pregnancies
        glucose: Plasma glucose concentration (mg/dL)
        blood_pressure: Diastolic blood pressure (mm Hg)
        skin_thickness: Triceps skin fold thickness (mm)
        insulin: 2-Hour serum insulin (mu U/ml)
        bmi: Body mass index
        diabetes_pedigree_function: Diabetes pedigree function score
        age: Age in years
        model_dir: Optional custom model directory
    
    Returns:
        Prediction results dictionary
    """
    predictor = DiabetesPredictor(model_dir)
    predictor.load_models()
    
    data = {
        'pregnancies': pregnancies,
        'glucose': glucose,
        'blood_pressure': blood_pressure,
        'skin_thickness': skin_thickness,
        'insulin': insulin,
        'bmi': bmi,
        'diabetes_pedigree_function': diabetes_pedigree_function,
        'age': age
    }
    
    return predictor.predict(data)
