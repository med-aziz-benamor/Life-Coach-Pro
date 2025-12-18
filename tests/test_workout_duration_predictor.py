"""
Unit tests for the workout duration predictor module
"""

import pytest
import sys
from pathlib import Path

# Add backend/ml_models to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'backend' / 'ml_models'))

from workout_duration_predictor import WorkoutDurationPredictor, predict_workout_duration


@pytest.fixture
def predictor():
    """Create a WorkoutDurationPredictor instance for testing"""
    return WorkoutDurationPredictor()


@pytest.fixture
def valid_input_data():
    """Sample valid input data for testing"""
    return {
        'Sex': 'Male',
        'Age': 25,
        'Height': 175.0,
        'Weight': 75.0,
        'Hypertension': False,
        'Diabetes': False,
        'BMI': 24.5,
        'Level': 'Intermediate',
        'Fitness Goal': 'Muscle Gain',
        'Fitness Type': 'Strength',
        'Exercises': 6,
        'Equipment': 'Full Gym',
        'Recommendation': 'Moderate',
        'burn_calories': 350.0
    }


class TestModelLoading:
    """Test model loading functionality"""
    
    def test_model_loaded(self, predictor):
        """Test that model is loaded successfully"""
        assert predictor.model is not None
        assert predictor.feature_names is not None
        assert predictor.model_metadata is not None
    
    def test_feature_names_loaded(self, predictor):
        """Test that feature names are loaded correctly"""
        expected_features = [
            'Sex', 'Age', 'Height', 'Weight', 'Hypertension', 'Diabetes',
            'BMI', 'Level', 'Fitness Goal', 'Fitness Type', 'Exercises',
            'Equipment', 'Recommendation', 'burn_calories'
        ]
        assert len(predictor.feature_names) == 14
        for feature in expected_features:
            assert feature in predictor.feature_names
    
    def test_model_metadata_structure(self, predictor):
        """Test that model metadata has expected structure"""
        metadata = predictor.model_metadata
        assert 'model_type' in metadata
        assert 'performance_metrics' in metadata
        assert 'best_hyperparameters' in metadata


class TestInputValidation:
    """Test input validation functionality"""
    
    def test_valid_input(self, predictor, valid_input_data):
        """Test that valid input passes validation"""
        # Should not raise any exception
        predictor.validate_input(valid_input_data)
    
    def test_missing_field(self, predictor, valid_input_data):
        """Test that missing required field raises ValueError"""
        invalid_data = valid_input_data.copy()
        del invalid_data['Age']
        
        with pytest.raises(ValueError, match="Missing required field"):
            predictor.validate_input(invalid_data)
    
    def test_invalid_age_low(self, predictor, valid_input_data):
        """Test that age below 18 raises ValueError"""
        invalid_data = valid_input_data.copy()
        invalid_data['Age'] = 10
        
        with pytest.raises(ValueError, match="Age must be between"):
            predictor.validate_input(invalid_data)
    
    def test_invalid_age_high(self, predictor, valid_input_data):
        """Test that age above 100 raises ValueError"""
        invalid_data = valid_input_data.copy()
        invalid_data['Age'] = 150
        
        with pytest.raises(ValueError, match="Age must be between"):
            predictor.validate_input(invalid_data)
    
    def test_invalid_height(self, predictor, valid_input_data):
        """Test that invalid height raises ValueError"""
        invalid_data = valid_input_data.copy()
        invalid_data['Height'] = 100.0
        
        with pytest.raises(ValueError, match="Height must be between"):
            predictor.validate_input(invalid_data)
    
    def test_invalid_weight(self, predictor, valid_input_data):
        """Test that invalid weight raises ValueError"""
        invalid_data = valid_input_data.copy()
        invalid_data['Weight'] = 20.0
        
        with pytest.raises(ValueError, match="Weight must be between"):
            predictor.validate_input(invalid_data)
    
    def test_invalid_bmi(self, predictor, valid_input_data):
        """Test that invalid BMI raises ValueError"""
        invalid_data = valid_input_data.copy()
        invalid_data['BMI'] = 5.0
        
        with pytest.raises(ValueError, match="BMI must be between"):
            predictor.validate_input(invalid_data)
    
    def test_invalid_exercises(self, predictor, valid_input_data):
        """Test that invalid number of exercises raises ValueError"""
        invalid_data = valid_input_data.copy()
        invalid_data['Exercises'] = 0
        
        with pytest.raises(ValueError, match="Exercises must be between"):
            predictor.validate_input(invalid_data)
    
    def test_invalid_calories(self, predictor, valid_input_data):
        """Test that invalid calories raises ValueError"""
        invalid_data = valid_input_data.copy()
        invalid_data['burn_calories'] = 30.0
        
        with pytest.raises(ValueError, match="burn_calories must be between"):
            predictor.validate_input(invalid_data)
    
    def test_invalid_sex(self, predictor, valid_input_data):
        """Test that invalid sex value raises ValueError"""
        invalid_data = valid_input_data.copy()
        invalid_data['Sex'] = 'Other'
        
        with pytest.raises(ValueError, match="Sex must be"):
            predictor.validate_input(invalid_data)
    
    def test_invalid_level(self, predictor, valid_input_data):
        """Test that invalid level raises ValueError"""
        invalid_data = valid_input_data.copy()
        invalid_data['Level'] = 'Advanced'
        
        with pytest.raises(ValueError, match="Level must be"):
            predictor.validate_input(invalid_data)


class TestPrediction:
    """Test prediction functionality"""
    
    def test_basic_prediction(self, predictor, valid_input_data):
        """Test that prediction returns expected structure"""
        result = predictor.predict(valid_input_data)
        
        assert 'predicted_duration' in result
        assert 'confidence_level' in result
        assert 'interpretation' in result
        assert 'recommendations' in result
        assert 'model_metadata' in result
    
    def test_prediction_duration_positive(self, predictor, valid_input_data):
        """Test that predicted duration is positive"""
        result = predictor.predict(valid_input_data)
        assert result['predicted_duration'] > 0
    
    def test_prediction_confidence_levels(self, predictor, valid_input_data):
        """Test that confidence level is valid"""
        result = predictor.predict(valid_input_data)
        assert result['confidence_level'] in ['High', 'Medium', 'Low']
    
    def test_prediction_recommendations_list(self, predictor, valid_input_data):
        """Test that recommendations is a list"""
        result = predictor.predict(valid_input_data)
        assert isinstance(result['recommendations'], list)
    
    def test_beginner_prediction(self, predictor, valid_input_data):
        """Test prediction for beginner level"""
        input_data = valid_input_data.copy()
        input_data['Level'] = 'Beginner'
        input_data['Exercises'] = 3
        
        result = predictor.predict(input_data)
        assert result['predicted_duration'] > 0
    
    def test_expert_prediction(self, predictor, valid_input_data):
        """Test prediction for expert level"""
        input_data = valid_input_data.copy()
        input_data['Level'] = 'Expert'
        input_data['Exercises'] = 10
        input_data['burn_calories'] = 600.0
        
        result = predictor.predict(input_data)
        assert result['predicted_duration'] > 0
    
    def test_weight_loss_goal(self, predictor, valid_input_data):
        """Test prediction for weight loss goal"""
        input_data = valid_input_data.copy()
        input_data['Fitness Goal'] = 'Weight Loss'
        input_data['Fitness Type'] = 'Cardio'
        
        result = predictor.predict(input_data)
        assert result['predicted_duration'] > 0
    
    def test_high_intensity_workout(self, predictor, valid_input_data):
        """Test prediction for high intensity workout"""
        input_data = valid_input_data.copy()
        input_data['Recommendation'] = 'High Intensity'
        input_data['Fitness Type'] = 'HIIT'
        input_data['burn_calories'] = 700.0
        
        result = predictor.predict(input_data)
        assert result['predicted_duration'] > 0


class TestRecommendations:
    """Test recommendation generation"""
    
    def test_recommendations_for_overweight(self, predictor, valid_input_data):
        """Test recommendations for overweight BMI"""
        input_data = valid_input_data.copy()
        input_data['BMI'] = 28.0
        
        result = predictor.predict(input_data)
        recommendations = ' '.join(result['recommendations'])
        # Should mention weight management or intensity
        assert len(result['recommendations']) > 0
    
    def test_recommendations_for_underweight(self, predictor, valid_input_data):
        """Test recommendations for underweight BMI"""
        input_data = valid_input_data.copy()
        input_data['BMI'] = 17.0
        
        result = predictor.predict(input_data)
        recommendations = ' '.join(result['recommendations'])
        # Should mention muscle building or nutrition
        assert len(result['recommendations']) > 0
    
    def test_recommendations_for_high_age(self, predictor, valid_input_data):
        """Test recommendations for older age"""
        input_data = valid_input_data.copy()
        input_data['Age'] = 65
        
        result = predictor.predict(input_data)
        # Should have recommendations about recovery or intensity
        assert len(result['recommendations']) > 0


class TestUtilityFunctions:
    """Test utility functions"""
    
    def test_get_model_info(self, predictor):
        """Test get_model_info returns metadata"""
        info = predictor.get_model_info()
        assert 'model_type' in info
        assert 'performance_metrics' in info
    
    def test_convenience_function(self, valid_input_data):
        """Test the convenience predict_workout_duration function"""
        result = predict_workout_duration(valid_input_data)
        assert 'predicted_duration' in result
        assert 'confidence_level' in result


class TestEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_minimum_values(self, predictor):
        """Test with minimum valid values"""
        input_data = {
            'Sex': 'Female',
            'Age': 18,
            'Height': 140.0,
            'Weight': 40.0,
            'Hypertension': False,
            'Diabetes': False,
            'BMI': 10.0,
            'Level': 'Beginner',
            'Fitness Goal': 'General Fitness',
            'Fitness Type': 'Yoga',
            'Exercises': 1,
            'Equipment': 'None',
            'Recommendation': 'Low Impact',
            'burn_calories': 50.0
        }
        
        result = predictor.predict(input_data)
        assert result['predicted_duration'] > 0
    
    def test_maximum_values(self, predictor):
        """Test with maximum valid values"""
        input_data = {
            'Sex': 'Male',
            'Age': 100,
            'Height': 220.0,
            'Weight': 200.0,
            'Hypertension': True,
            'Diabetes': True,
            'BMI': 50.0,
            'Level': 'Expert',
            'Fitness Goal': 'Improve Cardiovascular Health',
            'Fitness Type': 'Cross-Training',
            'Exercises': 20,
            'Equipment': 'Full Gym',
            'Recommendation': 'High Intensity',
            'burn_calories': 1500.0
        }
        
        result = predictor.predict(input_data)
        assert result['predicted_duration'] > 0
    
    def test_with_health_conditions(self, predictor, valid_input_data):
        """Test with both health conditions present"""
        input_data = valid_input_data.copy()
        input_data['Hypertension'] = True
        input_data['Diabetes'] = True
        
        result = predictor.predict(input_data)
        assert result['predicted_duration'] > 0
        # Should have recommendations about health considerations
        assert len(result['recommendations']) > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
