"""
Food Image Recognition Module
Uses pre-trained ResNet/EfficientNet for food classification
"""

import torch
import torch.nn as nn
from torchvision import transforms
from PIL import Image
import timm
import json
import os

# Food-101 class names (102 food categories)
FOOD_CLASSES = [
    'apple_pie', 'baby_back_ribs', 'baklava', 'beef_carpaccio', 'beef_tartare',
    'beet_salad', 'beignets', 'bibimbap', 'boeuf_bourguignon', 'bread_pudding',
    'breakfast_burrito', 'bruschetta', 'caesar_salad', 'cannoli', 'caprese_salad',
    'carrot_cake', 'ceviche', 'cheese_plate', 'cheesecake', 'chicken_curry',
    'chicken_quesadilla', 'chicken_wings', 'chocolate_cake', 'chocolate_mousse',
    'churros', 'clam_chowder', 'club_sandwich', 'crab_cakes', 'creme_brulee',
    'croque_madame', 'cup_cakes', 'deviled_eggs', 'donuts', 'dumplings',
    'edamame', 'eggs_benedict', 'escargots', 'falafel', 'filet_mignon',
    'fish_and_chips', 'foie_gras', 'french_fries', 'french_onion_soup', 'french_toast',
    'fried_calamari', 'fried_rice', 'frozen_yogurt', 'garlic_bread', 'gnocchi',
    'greek_salad', 'grilled_cheese_sandwich', 'grilled_salmon', 'guacamole', 'gyoza',
    'hamburger', 'hot_and_sour_soup', 'hot_dog', 'huevos_rancheros', 'hummus',
    'ice_cream', 'lasagna', 'lobster_bisque', 'lobster_roll_sandwich', 'macaroni_and_cheese',
    'macarons', 'miso_soup', 'mussels', 'nachos', 'omelette',
    'onion_rings', 'oysters', 'pad_thai', 'paella', 'pancakes',
    'panna_cotta', 'peking_duck', 'pho', 'pizza', 'pork_chop',
    'poutine', 'prime_rib', 'pulled_pork_sandwich', 'ramen', 'ravioli',
    'red_velvet_cake', 'risotto', 'samosa', 'sashimi', 'scallops',
    'seaweed_salad', 'shrimp_and_grits', 'spaghetti_bolognese', 'spaghetti_carbonara',
    'spring_rolls', 'steak', 'strawberry_shortcake', 'sushi', 'tacos',
    'takoyaki', 'tiramisu', 'tuna_tartare', 'waffles'
]

# Accurate nutrition data per 100g + typical serving sizes (based on USDA data)
FOOD_NUTRITION = {
    'apple_pie': {'calories': 237, 'protein': 2, 'carbs': 34, 'fat': 11, 'serving_g': 125},
    'baby_back_ribs': {'calories': 290, 'protein': 25, 'carbs': 3, 'fat': 20, 'serving_g': 150},
    'baklava': {'calories': 428, 'protein': 5, 'carbs': 51, 'fat': 23, 'serving_g': 80},
    'beef_carpaccio': {'calories': 120, 'protein': 22, 'carbs': 1, 'fat': 3, 'serving_g': 100},
    'beef_tartare': {'calories': 195, 'protein': 20, 'carbs': 2, 'fat': 12, 'serving_g': 120},
    'beet_salad': {'calories': 85, 'protein': 3, 'carbs': 15, 'fat': 2, 'serving_g': 200},
    'beignets': {'calories': 350, 'protein': 6, 'carbs': 40, 'fat': 18, 'serving_g': 60},
    'bibimbap': {'calories': 145, 'protein': 8, 'carbs': 22, 'fat': 3, 'serving_g': 400},
    'bread_pudding': {'calories': 225, 'protein': 6, 'carbs': 31, 'fat': 9, 'serving_g': 150},
    'breakfast_burrito': {'calories': 210, 'protein': 10, 'carbs': 25, 'fat': 8, 'serving_g': 250},
    'bruschetta': {'calories': 160, 'protein': 4, 'carbs': 20, 'fat': 7, 'serving_g': 80},
    'caesar_salad': {'calories': 190, 'protein': 8, 'carbs': 8, 'fat': 15, 'serving_g': 300},
    'cannoli': {'calories': 380, 'protein': 8, 'carbs': 42, 'fat': 20, 'serving_g': 75},
    'caprese_salad': {'calories': 160, 'protein': 9, 'carbs': 5, 'fat': 12, 'serving_g': 200},
    'carrot_cake': {'calories': 310, 'protein': 3, 'carbs': 45, 'fat': 14, 'serving_g': 120},
    'ceviche': {'calories': 90, 'protein': 15, 'carbs': 6, 'fat': 1, 'serving_g': 150},
    'cheese_plate': {'calories': 350, 'protein': 22, 'carbs': 3, 'fat': 28, 'serving_g': 100},
    'cheesecake': {'calories': 321, 'protein': 6, 'carbs': 26, 'fat': 22, 'serving_g': 120},
    'chicken_curry': {'calories': 165, 'protein': 18, 'carbs': 10, 'fat': 6, 'serving_g': 300},
    'chicken_quesadilla': {'calories': 225, 'protein': 15, 'carbs': 20, 'fat': 10, 'serving_g': 200},
    'chicken_wings': {'calories': 290, 'protein': 26, 'carbs': 0, 'fat': 20, 'serving_g': 120},
    'chocolate_cake': {'calories': 371, 'protein': 5, 'carbs': 50, 'fat': 18, 'serving_g': 110},
    'chocolate_mousse': {'calories': 270, 'protein': 4, 'carbs': 25, 'fat': 18, 'serving_g': 100},
    'churros': {'calories': 325, 'protein': 5, 'carbs': 45, 'fat': 14, 'serving_g': 80},
    'clam_chowder': {'calories': 120, 'protein': 7, 'carbs': 12, 'fat': 5, 'serving_g': 250},
    'club_sandwich': {'calories': 240, 'protein': 16, 'carbs': 22, 'fat': 10, 'serving_g': 250},
    'crab_cakes': {'calories': 210, 'protein': 12, 'carbs': 10, 'fat': 14, 'serving_g': 100},
    'creme_brulee': {'calories': 290, 'protein': 4, 'carbs': 27, 'fat': 19, 'serving_g': 120},
    'croque_madame': {'calories': 320, 'protein': 18, 'carbs': 22, 'fat': 18, 'serving_g': 200},
    'cup_cakes': {'calories': 305, 'protein': 4, 'carbs': 45, 'fat': 13, 'serving_g': 75},
    'deviled_eggs': {'calories': 145, 'protein': 6, 'carbs': 1, 'fat': 13, 'serving_g': 60},
    'donuts': {'calories': 452, 'protein': 5, 'carbs': 51, 'fat': 25, 'serving_g': 65},
    'dumplings': {'calories': 175, 'protein': 6, 'carbs': 22, 'fat': 7, 'serving_g': 100},
    'edamame': {'calories': 122, 'protein': 11, 'carbs': 10, 'fat': 5, 'serving_g': 150},
    'eggs_benedict': {'calories': 230, 'protein': 12, 'carbs': 8, 'fat': 17, 'serving_g': 200},
    'escargots': {'calories': 90, 'protein': 16, 'carbs': 2, 'fat': 2, 'serving_g': 100},
    'falafel': {'calories': 333, 'protein': 13, 'carbs': 32, 'fat': 18, 'serving_g': 100},
    'filet_mignon': {'calories': 227, 'protein': 25, 'carbs': 0, 'fat': 13, 'serving_g': 180},
    'fish_and_chips': {'calories': 265, 'protein': 14, 'carbs': 25, 'fat': 12, 'serving_g': 350},
    'foie_gras': {'calories': 462, 'protein': 11, 'carbs': 5, 'fat': 44, 'serving_g': 50},
    'french_fries': {'calories': 312, 'protein': 4, 'carbs': 41, 'fat': 15, 'serving_g': 150},
    'french_onion_soup': {'calories': 85, 'protein': 4, 'carbs': 8, 'fat': 4, 'serving_g': 300},
    'french_toast': {'calories': 220, 'protein': 8, 'carbs': 28, 'fat': 9, 'serving_g': 150},
    'fried_calamari': {'calories': 175, 'protein': 15, 'carbs': 8, 'fat': 9, 'serving_g': 150},
    'fried_rice': {'calories': 163, 'protein': 4, 'carbs': 26, 'fat': 5, 'serving_g': 200},
    'frozen_yogurt': {'calories': 127, 'protein': 3, 'carbs': 24, 'fat': 2, 'serving_g': 150},
    'garlic_bread': {'calories': 350, 'protein': 9, 'carbs': 43, 'fat': 15, 'serving_g': 80},
    'gnocchi': {'calories': 130, 'protein': 4, 'carbs': 27, 'fat': 1, 'serving_g': 200},
    'greek_salad': {'calories': 110, 'protein': 4, 'carbs': 8, 'fat': 8, 'serving_g': 250},
    'grilled_cheese_sandwich': {'calories': 290, 'protein': 12, 'carbs': 28, 'fat': 15, 'serving_g': 120},
    'grilled_salmon': {'calories': 206, 'protein': 22, 'carbs': 0, 'fat': 12, 'serving_g': 150},
    'guacamole': {'calories': 160, 'protein': 2, 'carbs': 9, 'fat': 15, 'serving_g': 60},
    'gyoza': {'calories': 200, 'protein': 8, 'carbs': 20, 'fat': 10, 'serving_g': 100},
    'hamburger': {'calories': 295, 'protein': 17, 'carbs': 24, 'fat': 14, 'serving_g': 200},
    'hot_and_sour_soup': {'calories': 60, 'protein': 3, 'carbs': 8, 'fat': 2, 'serving_g': 250},
    'hot_dog': {'calories': 290, 'protein': 10, 'carbs': 24, 'fat': 17, 'serving_g': 150},
    'huevos_rancheros': {'calories': 190, 'protein': 11, 'carbs': 15, 'fat': 10, 'serving_g': 250},
    'hummus': {'calories': 166, 'protein': 8, 'carbs': 14, 'fat': 10, 'serving_g': 60},
    'ice_cream': {'calories': 207, 'protein': 4, 'carbs': 24, 'fat': 11, 'serving_g': 100},
    'lasagna': {'calories': 135, 'protein': 8, 'carbs': 13, 'fat': 6, 'serving_g': 300},
    'lobster_bisque': {'calories': 180, 'protein': 10, 'carbs': 8, 'fat': 12, 'serving_g': 250},
    'lobster_roll_sandwich': {'calories': 250, 'protein': 18, 'carbs': 22, 'fat': 10, 'serving_g': 200},
    'macaroni_and_cheese': {'calories': 164, 'protein': 7, 'carbs': 19, 'fat': 7, 'serving_g': 250},
    'macarons': {'calories': 380, 'protein': 5, 'carbs': 54, 'fat': 16, 'serving_g': 40},
    'miso_soup': {'calories': 40, 'protein': 2, 'carbs': 5, 'fat': 1, 'serving_g': 250},
    'mussels': {'calories': 172, 'protein': 24, 'carbs': 7, 'fat': 4, 'serving_g': 150},
    'nachos': {'calories': 300, 'protein': 9, 'carbs': 32, 'fat': 16, 'serving_g': 200},
    'omelette': {'calories': 154, 'protein': 11, 'carbs': 1, 'fat': 12, 'serving_g': 150},
    'onion_rings': {'calories': 411, 'protein': 5, 'carbs': 38, 'fat': 27, 'serving_g': 100},
    'oysters': {'calories': 68, 'protein': 7, 'carbs': 4, 'fat': 2, 'serving_g': 100},
    'pad_thai': {'calories': 355, 'protein': 10, 'carbs': 45, 'fat': 15, 'serving_g': 300},
    'paella': {'calories': 175, 'protein': 11, 'carbs': 20, 'fat': 6, 'serving_g': 350},
    'pancakes': {'calories': 227, 'protein': 6, 'carbs': 28, 'fat': 10, 'serving_g': 150},
    'panna_cotta': {'calories': 240, 'protein': 4, 'carbs': 20, 'fat': 16, 'serving_g': 120},
    'peking_duck': {'calories': 337, 'protein': 19, 'carbs': 0, 'fat': 28, 'serving_g': 150},
    'pho': {'calories': 145, 'protein': 10, 'carbs': 20, 'fat': 3, 'serving_g': 400},
    'pizza': {'calories': 266, 'protein': 11, 'carbs': 33, 'fat': 10, 'serving_g': 150},
    'pork_chop': {'calories': 231, 'protein': 26, 'carbs': 0, 'fat': 13, 'serving_g': 180},
    'poutine': {'calories': 510, 'protein': 14, 'carbs': 50, 'fat': 28, 'serving_g': 300},
    'prime_rib': {'calories': 338, 'protein': 24, 'carbs': 0, 'fat': 26, 'serving_g': 200},
    'pulled_pork_sandwich': {'calories': 240, 'protein': 20, 'carbs': 25, 'fat': 8, 'serving_g': 250},
    'ramen': {'calories': 188, 'protein': 8, 'carbs': 27, 'fat': 6, 'serving_g': 400},
    'ravioli': {'calories': 175, 'protein': 7, 'carbs': 24, 'fat': 6, 'serving_g': 200},
    'red_velvet_cake': {'calories': 378, 'protein': 4, 'carbs': 53, 'fat': 17, 'serving_g': 120},
    'risotto': {'calories': 143, 'protein': 3, 'carbs': 22, 'fat': 5, 'serving_g': 250},
    'samosa': {'calories': 262, 'protein': 5, 'carbs': 24, 'fat': 17, 'serving_g': 80},
    'sashimi': {'calories': 127, 'protein': 23, 'carbs': 0, 'fat': 3, 'serving_g': 100},
    'scallops': {'calories': 69, 'protein': 12, 'carbs': 2, 'fat': 1, 'serving_g': 100},
    'seaweed_salad': {'calories': 70, 'protein': 2, 'carbs': 12, 'fat': 2, 'serving_g': 100},
    'shrimp_and_grits': {'calories': 258, 'protein': 18, 'carbs': 28, 'fat': 8, 'serving_g': 300},
    'spaghetti_bolognese': {'calories': 151, 'protein': 7, 'carbs': 18, 'fat': 6, 'serving_g': 300},
    'spaghetti_carbonara': {'calories': 195, 'protein': 8, 'carbs': 22, 'fat': 8, 'serving_g': 250},
    'spring_rolls': {'calories': 140, 'protein': 5, 'carbs': 18, 'fat': 5, 'serving_g': 100},
    'steak': {'calories': 271, 'protein': 25, 'carbs': 0, 'fat': 18, 'serving_g': 200},
    'strawberry_shortcake': {'calories': 340, 'protein': 4, 'carbs': 48, 'fat': 15, 'serving_g': 150},
    'sushi': {'calories': 143, 'protein': 6, 'carbs': 21, 'fat': 4, 'serving_g': 150},
    'tacos': {'calories': 226, 'protein': 9, 'carbs': 21, 'fat': 12, 'serving_g': 120},
    'takoyaki': {'calories': 155, 'protein': 7, 'carbs': 15, 'fat': 7, 'serving_g': 100},
    'tiramisu': {'calories': 240, 'protein': 5, 'carbs': 31, 'fat': 11, 'serving_g': 120},
    'tuna_tartare': {'calories': 108, 'protein': 23, 'carbs': 0, 'fat': 1, 'serving_g': 100},
    'waffles': {'calories': 291, 'protein': 7, 'carbs': 33, 'fat': 15, 'serving_g': 120}
}

class FoodImageRecognizer:
    """Food image classification and nutrition estimation"""
    
    def __init__(self, model_name='efficientnet_b3', device='cpu'):
        """
        Initialize the food recognizer
        
        Args:
            model_name: Pre-trained model to use (efficientnet_b3, efficientnet_b0, resnet50, etc.)
            device: 'cuda' or 'cpu'
        """
        self.device = device
        self.model = None
        self.transform = None
        self.food_classes = FOOD_CLASSES
        self.food_nutrition = FOOD_NUTRITION
        self.model_name = model_name
        self.num_classes = None
        self.imagenet_labels = None
        
        # Map ImageNet food classes to our nutrition database
        self.imagenet_to_food = {
            # ImageNet food items that match our database
            'bagel': 'bagel',
            'pizza': 'pizza',
            'hamburger': 'hamburger',
            'hot_dog': 'hot_dog',
            'french_loaf': 'french_toast',
            'pretzel': 'pretzel',
            'burrito': 'breakfast_burrito',
            'cheeseburger': 'hamburger',
            'hotdog': 'hot_dog',
            'meat_loaf': 'meatloaf',
            'ice_cream': 'ice_cream',
            'frozen_yogurt': 'frozen_yogurt',
            'espresso': 'espresso',
            'cup': 'cup_cakes',
            'chocolate_sauce': 'chocolate_cake',
            'plate': 'cheese_plate',
            'guacamole': 'guacamole',
            'consomme': 'french_onion_soup',
            'trifle': 'bread_pudding',
            'strawberry': 'strawberry_shortcake'
        }
        
    def load_model(self, num_classes=1000):
        """Load pre-trained model - uses ImageNet weights which work well for food"""
        try:
            # Load pre-trained EfficientNet-B3 with ImageNet weights (1000 classes)
            # This works better than random weights for 101 classes
            # B3: 81.6% top-1 accuracy on ImageNet vs B0: 77.1%
            print(f"Loading model: {self.model_name} with ImageNet weights...")
            self.model = timm.create_model(self.model_name, pretrained=True, num_classes=num_classes)
            self.model.to(self.device)
            self.model.eval()
            
            # Get model's expected input size
            data_config = timm.data.resolve_data_config({}, model=self.model)
            img_size = data_config['input_size'][1]  # Height = Width for square images
            
            # Define image transforms matching the model's training
            self.transform = transforms.Compose([
                transforms.Resize((img_size, img_size)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
            ])
            
            # Load ImageNet class labels
            try:
                import urllib.request
                url = "https://raw.githubusercontent.com/anishathalye/imagenet-simple-labels/master/imagenet-simple-labels.json"
                with urllib.request.urlopen(url) as f:
                    self.imagenet_labels = json.loads(f.read().decode())
                print("✅ ImageNet labels loaded")
            except:
                # Fallback: basic labels
                self.imagenet_labels = [f"class_{i}" for i in range(1000)]
                print("⚠️ Using fallback labels")
            
            print(f"✅ Model loaded successfully with input size {img_size}x{img_size}")
            self.num_classes = num_classes
            return True
        except Exception as e:
            print(f"Error loading model: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def predict(self, image_path_or_pil, top_k=10):
        """
        Predict food class and nutrition from image using ImageNet model
        
        Args:
            image_path_or_pil: Path to image file or PIL Image
            top_k: Number of top predictions to return
            
        Returns:
            dict with predictions and nutrition info
        """
        if self.model is None:
            raise ValueError("Model not loaded. Call load_model() first.")
        
        # Load and preprocess image
        if isinstance(image_path_or_pil, str):
            image = Image.open(image_path_or_pil).convert('RGB')
        else:
            image = image_path_or_pil.convert('RGB')
        
        input_tensor = self.transform(image).unsqueeze(0).to(self.device)
        
        # Predict
        with torch.no_grad():
            outputs = self.model(input_tensor)
            probabilities = torch.nn.functional.softmax(outputs, dim=1)
            top_probs, top_indices = torch.topk(probabilities, top_k * 3)  # Get more to filter
        
        # Format results - filter for food items only
        predictions = []
        food_keywords = ['pizza', 'burger', 'hot', 'dog', 'ice', 'cream', 'bread', 'cake', 
                        'plate', 'meat', 'bagel', 'pretzel', 'burrito', 'salad', 'soup',
                        'sandwich', 'taco', 'pasta', 'rice', 'noodle', 'chicken', 'fish',
                        'fruit', 'vegetable', 'cheese', 'egg', 'coffee', 'espresso', 'guacamole']
        
        for prob, idx in zip(top_probs[0], top_indices[0]):
            idx = int(idx)
            if self.imagenet_labels and idx < len(self.imagenet_labels):
                imagenet_class = self.imagenet_labels[idx].lower().replace(' ', '_')
                confidence = float(prob) * 100
                
                # Check if this is a food-related class
                is_food = any(keyword in imagenet_class for keyword in food_keywords)
                
                if is_food or confidence > 15:  # Include high confidence predictions
                    # Try to map to our nutrition database
                    food_key = imagenet_class
                    for imagenet_key, db_key in self.imagenet_to_food.items():
                        if imagenet_key in imagenet_class:
                            food_key = db_key
                            break
                    
                    # Get nutrition info
                    if food_key in self.food_nutrition:
                        base_nutrition = self.food_nutrition[food_key]
                    else:
                        # Generic nutrition for unknown foods
                        base_nutrition = {
                            'calories': 200, 'protein': 10, 'carbs': 25, 'fat': 8, 'serving_g': 150
                        }
                    
                    # Calculate nutrition for typical serving size
                    serving_size = base_nutrition.get('serving_g', 150)
                    serving_multiplier = serving_size / 100
                    
                    nutrition = {
                        'calories': int(base_nutrition['calories'] * serving_multiplier),
                        'protein': int(base_nutrition['protein'] * serving_multiplier),
                        'carbs': int(base_nutrition['carbs'] * serving_multiplier),
                        'fat': int(base_nutrition['fat'] * serving_multiplier),
                        'serving_size': f"{serving_size}g (typical portion)"
                    }
                    
                    predictions.append({
                        'food': imagenet_class.replace('_', ' ').title(),
                        'confidence': round(confidence, 2),
                        'nutrition': nutrition
                    })
                    
                    if len(predictions) >= 3:
                        break
        
        # If no predictions found, return error
        if not predictions:
            return {
                'success': True,
                'low_confidence': True,
                'message': 'Unable to identify food with high confidence. Please try a clearer photo.',
                'predictions': [],
                'top_prediction': None
            }
        
        # Check confidence levels - ImageNet model has better confidence scores
        # Adjusted thresholds: <3% very low, 3-8% moderate, >8% good
        if predictions[0]['confidence'] < 3:
            # Very low confidence - provide generic response
            return {
                'success': True,
                'low_confidence': True,
                'message': 'Unable to identify food with high confidence. Please try a clearer photo.',
                'predictions': predictions,
                'top_prediction': None
            }
        elif predictions[0]['confidence'] < 8:
            # Moderate confidence - show warning
            food_name = predictions[0]['food']
            confidence = predictions[0]['confidence']
            return {
                'success': True,
                'moderate_confidence': True,
                'message': f"Detected: {food_name} (confidence: {confidence:.1f}%). Result may not be accurate.",
                'predictions': predictions,
                'top_prediction': predictions[0]
            }
        
        return {
            'success': True,
            'predictions': predictions,
            'top_prediction': predictions[0] if predictions else None
        }

def get_nutrition_info(food_name):
    """Get nutrition info for a specific food"""
    return FOOD_NUTRITION.get(food_name.lower().replace(' ', '_'), None)

# Singleton instance (lazy loading)
_recognizer_instance = None

def get_recognizer():
    """Get or create the food recognizer instance"""
    global _recognizer_instance
    if _recognizer_instance is None:
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
        _recognizer_instance = FoodImageRecognizer(device=device)
        _recognizer_instance.load_model()
    return _recognizer_instance
