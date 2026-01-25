"""
Life Coach Pro - Web Application
Flask backend with ML model integration
"""

from flask import Flask, render_template, request, jsonify, session
import joblib
import pandas as pd
import numpy as np
import os
import json
import sys
import uuid
from datetime import datetime
import plotly
import plotly.graph_objs as go
import plotly.express as px
from werkzeug.utils import secure_filename
from PIL import Image
import io
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

# Database and authentication imports
from backend.database import db, init_db
from backend.api.routes.auth_routes import auth_bp
from backend.api.routes.data_routes import data_bp
from backend.futc.orchestrator import get_orchestrator
from backend.api.routes.futc_routes import futc_bp
from backend.api.routes.monitor_routes import monitor_bp

# LLM imports (lazy loading to avoid startup delay)
LLM_AVAILABLE = False
llm_pipeline = None
embedding_model = None
vector_index = None
nutrition_docs = None

# Image recognition imports
IMAGE_RECOGNITION_AVAILABLE = False
food_recognizer = None

try:
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
    from peft import PeftModel
    from sentence_transformers import SentenceTransformer
    import faiss
    import pickle
    LLM_AVAILABLE = True
    print("✅ LLM libraries available")
except ImportError as e:
    print(f"⚠️  LLM libraries not available: {e}")
    print("   Chat feature will be disabled")

try:
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ml_models'))
    from image_recognition import get_recognizer
    IMAGE_RECOGNITION_AVAILABLE = True
    print("✅ Image recognition available")
except ImportError as e:
    print(f"⚠️  Image recognition not available: {e}")
    print("   Food scanner feature will be disabled")

# Diabetes prediction imports
DIABETES_PREDICTOR_AVAILABLE = False
diabetes_predictor = None

try:
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ml_models'))
    from diabetes_predictor import DiabetesPredictor
    diabetes_predictor = DiabetesPredictor()
    if diabetes_predictor.load_models():
        DIABETES_PREDICTOR_AVAILABLE = True
        print("✅ Diabetes prediction models available")
    else:
        print("⚠️  Diabetes models found but failed to load")
except ImportError as e:
    print(f"⚠️  Diabetes prediction not available: {e}")
    print("   Diabetes risk feature will be disabled")

# Workout duration prediction imports
WORKOUT_DURATION_PREDICTOR_AVAILABLE = False
workout_duration_predictor = None

try:
    from workout_duration_predictor import WorkoutDurationPredictor
    workout_duration_predictor = WorkoutDurationPredictor()
    WORKOUT_DURATION_PREDICTOR_AVAILABLE = True
    print("✅ Workout duration prediction model available")
except Exception as e:
    print(f"⚠️  Workout duration prediction not available: {e}")
    print("   Workout duration feature will be disabled")

# Configure Flask paths for new structure
template_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'frontend', 'templates')
static_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'frontend', 'static')

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)

# Flask configuration
app.secret_key = 'ai_fitness_coach_secret_key_2024'  # Change in production!
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ai_fitness_coach.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SESSION_TYPE'] = 'filesystem'
app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 24 hours

# Initialize database
init_db(app)

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(data_bp)
app.register_blueprint(futc_bp)
app.register_blueprint(monitor_bp)
print("✅ FUTC routes registered at /api/futc/*")
print("✅ Agent Monitor dashboard registered at /agent-monitor")

# ============================================
# Load ML Models on Startup
# ============================================

print("🚀 Loading ML models...")

MODEL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'models'))
DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'raw'))

print(f"📂 Model directory: {MODEL_DIR}")

try:
    # Load all trained models
    kmeans_model = joblib.load(os.path.join(MODEL_DIR, 'kmeans_segmentation_model.pkl'))
    coherence_model = joblib.load(os.path.join(MODEL_DIR, 'coherence_model.pkl'))
    preprocess_pipeline = joblib.load(os.path.join(MODEL_DIR, 'preprocess_pipeline.joblib'))
    regression_models = joblib.load(os.path.join(MODEL_DIR, 'nutrition_regression_models.pkl'))
    
    print("✅ All models loaded successfully!")
    print(f"   - K-Means Clusters: {kmeans_model.n_clusters}")
    print(f"   - Regression Targets: {list(regression_models.keys())}")
    
    MODELS_LOADED = True
except Exception as e:
    print(f"⚠️  Error loading models: {e}")
    print("   Web app will run in demo mode without predictions")
    MODELS_LOADED = False

# Load dataset for reference
try:
    df_nutrition = pd.read_csv(os.path.join(DATA_DIR, 'nutrition_dataset_final_12k.csv'))
    print(f"✅ Dataset loaded: {len(df_nutrition)} profiles")
except Exception as e:
    print(f"⚠️  Could not load dataset: {e}")
    df_nutrition = None

# ============================================
# Load LLM Models (Lazy Loading)
# ============================================

def load_llm_models():
    """Load LLM models on first chat request"""
    global llm_pipeline, embedding_model, vector_index, nutrition_docs
    
    if not LLM_AVAILABLE:
        return False
    
    if llm_pipeline is not None:
        return True  # Already loaded
    
    try:
        print("🤖 Loading LLM models for chat...")
        
        # Determine device
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"   Using device: {device}")
        
        # Load fine-tuned LoRA model from fine_tuned directory
        adapter_path = os.path.join(MODEL_DIR, 'fine_tuned', 'models', 'fitness_coach_final')
        
        if not os.path.exists(adapter_path):
            print(f"   ⚠️ Model not found at {adapter_path}")
            return False
        
        # Load base model
        base_model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        print(f"   Loading base model: {base_model_name}")
        
        tokenizer = AutoTokenizer.from_pretrained(base_model_name)
        base_model = AutoModelForCausalLM.from_pretrained(
            base_model_name,
            device_map="auto" if device == "cuda" else None,
            torch_dtype=torch.float16 if device == "cuda" else torch.float32,
            low_cpu_mem_usage=True
        )
        
        # Load LoRA adapter
        print(f"   Loading LoRA adapter from: {adapter_path}")
        model = PeftModel.from_pretrained(base_model, adapter_path)
        
        if device == "cpu":
            model = model.to(device)
        
        llm_pipeline = pipeline(
            "text-generation",
            model=model,
            tokenizer=tokenizer,
            device=0 if device == "cuda" else -1
        )
        
        # Load embedding model
        deployment_path = os.path.join(os.path.dirname(__file__), 'deployment')
        embed_file = os.path.join(deployment_path, 'embedding_model.txt')
        
        if os.path.exists(embed_file):
            with open(embed_file, 'r') as f:
                embed_name = f.read().strip()
            embedding_model = SentenceTransformer(embed_name, device=device)
            
            # Load FAISS index
            index_file = os.path.join(deployment_path, 'faiss_index.index')
            if os.path.exists(index_file):
                vector_index = faiss.read_index(index_file)
            
            # Load nutrition docs
            docs_file = os.path.join(deployment_path, 'nutrition_docs.pkl')
            if os.path.exists(docs_file):
                with open(docs_file, 'rb') as f:
                    nutrition_docs = pickle.load(f)
        
        print("✅ LLM models loaded successfully!")
        return True
        
    except Exception as e:
        print(f"⚠️  Error loading LLM models: {e}")
        return False

# ============================================
# Helper Functions
# ============================================

def predict_nutrition_plan(user_data):
    """
    Predict nutrition targets using regression models
    """
    if not MODELS_LOADED:
        return None
    
    try:
        # Create DataFrame with user input
        input_df = pd.DataFrame([user_data])
        
        # Get predictions from all regression models
        predictions = {}
        for target_name, model in regression_models.items():
            pred_value = model.predict(input_df)[0]
            predictions[target_name] = round(float(pred_value), 2)
        
        return predictions
    except Exception as e:
        print(f"Error in prediction: {e}")
        return None

def get_user_cluster(user_data):
    """
    Segment user into cluster using proper 20-feature vector
    """
    if not MODELS_LOADED:
        return None
    
    try:
        # Create proper 20-feature vector for KMeans
        numeric_features = np.array([[user_data['Age'], user_data['Height'], user_data['Weight']]])
        
        # One-hot encode categorical features
        gender_encoded = [1.0, 0.0] if user_data['Gender'] == 'Female' else [0.0, 1.0]
        
        activity_map = {'Sedentary': [1, 0, 0, 0], 'Lightly Active': [0, 1, 0, 0], 
                       'Moderately Active': [0, 0, 1, 0], 'Very Active': [0, 0, 0, 1]}
        activity_encoded = activity_map.get(user_data.get('Activity Level', 'Moderately Active'), [0, 0, 1, 0])
        
        goal_map = {'Weight Loss': [1, 0, 0, 0], 'Maintenance': [0, 1, 0, 0], 
                   'Muscle Gain': [0, 0, 1, 0], 'Weight Maintenance': [0, 0, 0, 1]}
        goal_encoded = goal_map.get(user_data.get('Fitness Goal', 'Maintenance'), [0, 1, 0, 0])
        
        dietary_map = {'Omnivore': [1, 0, 0], 'Vegetarian': [0, 1, 0], 'Vegan': [0, 0, 1]}
        dietary_encoded = dietary_map.get(user_data.get('Dietary Preference', 'Omnivore'), [1, 0, 0])
        
        # Get nutrition predictions - regression models have internal preprocessing
        input_df = pd.DataFrame([user_data])
        
        nutrition_values = [
            float(regression_models['Daily Calorie Target'].predict(input_df)[0]),
            float(regression_models['Protein'].predict(input_df)[0]),
            float(regression_models['Carbohydrates'].predict(input_df)[0]),
            float(regression_models['Fat'].predict(input_df)[0])
        ]
        
        # Combine: [Age, Height, Weight, Calories, Protein, Carbs, Fat, Gender(2), Activity(4), Goal(4), Dietary(3)]
        X_clustering = np.hstack([
            numeric_features.flatten(),
            nutrition_values,
            gender_encoded,
            activity_encoded,
            goal_encoded,
            dietary_encoded
        ]).reshape(1, -1)
        
        cluster_id = kmeans_model.predict(X_clustering)[0]
        return int(cluster_id)
    except Exception as e:
        print(f"Error in clustering: {e}")
        import traceback
        traceback.print_exc()
        return None

def validate_coherence(user_data, predictions):
    """
    Check if nutrition plan is coherent
    """
    if not MODELS_LOADED:
        return None
    
    try:
        # Combine user data with predictions
        full_data = user_data.copy()
        full_data.update(predictions)
        
        input_df = pd.DataFrame([full_data])
        prediction = coherence_model.predict(input_df)[0]
        probability = coherence_model.predict_proba(input_df)[0, 1]
        
        return {
            'is_coherent': bool(prediction == 1),
            'confidence': round(float(probability * 100), 2)
        }
    except Exception as e:
        print(f"Error in coherence check: {e}")
        return None

def create_nutrition_chart(predictions):
    """
    Create interactive Plotly chart for macros
    """
    if not predictions:
        return None
    
    # Macronutrient breakdown
    protein_cals = predictions.get('Protein', 0) * 4
    carbs_cals = predictions.get('Carbohydrates', 0) * 4
    fat_cals = predictions.get('Fat', 0) * 9
    
    fig = go.Figure(data=[go.Pie(
        labels=['Protein', 'Carbohydrates', 'Fat'],
        values=[protein_cals, carbs_cals, fat_cals],
        hole=.3,
        marker_colors=['#FF6B6B', '#4ECDC4', '#FFE66D']
    )])
    
    fig.update_layout(
        title_text="Macronutrient Distribution",
        showlegend=True,
        height=400,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def get_cluster_insights(cluster_id):
    """
    Get insights about the user's cluster
    """
    cluster_descriptions = {
        0: {
            'name': 'High Performance Athletes',
            'description': 'High calorie needs, intense training regimen',
            'icon': '🏋️',
            'color': '#FF6B6B'
        },
        1: {
            'name': 'Weight Loss Focused',
            'description': 'Calorie deficit, balanced macros',
            'icon': '📉',
            'color': '#4ECDC4'
        },
        2: {
            'name': 'Maintenance & Health',
            'description': 'Moderate activity, balanced nutrition',
            'icon': '⚖️',
            'color': '#95E1D3'
        },
        3: {
            'name': 'Muscle Building',
            'description': 'High protein, calorie surplus',
            'icon': '💪',
            'color': '#FFE66D'
        }
    }
    
    return cluster_descriptions.get(cluster_id, {
        'name': 'General Fitness',
        'description': 'Balanced approach to health',
        'icon': '✨',
        'color': '#A8E6CF'
    })

# ============================================
# Routes
# ============================================

@app.route('/')
def index():
    """
    Home page
    """
    return render_template('index.html', models_loaded=MODELS_LOADED)

@app.route('/login')
def login():
    """
    Login page
    """
    return render_template('login.html')

@app.route('/register')
def register():
    """
    Registration page
    """
    return render_template('register.html')

@app.route('/calculator')
def calculator():
    """
    Nutrition calculator page
    """
    return render_template('calculator.html')

@app.route('/chat')
def chat():
    """
    AI Coach chat page
    """
    return render_template('chat.html', llm_available=LLM_AVAILABLE)

@app.route('/scanner')
def scanner():
    """
    Food scanner page
    """
    return render_template('scanner.html', image_recognition_available=IMAGE_RECOGNITION_AVAILABLE)

@app.route('/predict', methods=['POST'])
def predict():
    """
    Main prediction endpoint
    """
    try:
        # Get form data
        data = request.form.to_dict()
        
        # Convert to appropriate types - match dataset column names
        # Only include user input features (no meal suggestions for clustering)
        user_data = {
            'Age': int(data.get('age', 25)),
            'Gender': data.get('gender', 'Male'),
            'Height': float(data.get('height', 170)),
            'Weight': float(data.get('weight', 70)),
            'Activity Level': data.get('activity_level', 'Moderately Active'),
            'Fitness Goal': data.get('fitness_goal', 'Maintenance'),
            'Dietary Preference': data.get('dietary_preference', 'Omnivore')
        }
        
        # Transform data to DataFrame
        df_input = pd.DataFrame([user_data])
        
        # Preprocess and predict
        if not MODELS_LOADED:
            return jsonify({'error': 'Models not loaded'}), 500
        
        try:
            # Calculate BMR and TDEE for better initial estimates
            age = user_data['Age']
            weight = user_data['Weight']
            height = user_data['Height']
            gender = user_data['Gender']
            
            # Harris-Benedict BMR calculation
            if gender == 'Male':
                bmr = 10 * weight + 6.25 * height - 5 * age + 5
            else:
                bmr = 10 * weight + 6.25 * height - 5 * age - 161
            
            # Activity multipliers
            activity_multipliers = {
                'Sedentary': 1.2,
                'Lightly Active': 1.375,
                'Moderately Active': 1.55,
                'Very Active': 1.725
            }
            activity_mult = activity_multipliers.get(user_data['Activity Level'], 1.55)
            tdee = bmr * activity_mult
            
            # Adjust for fitness goal
            goal = user_data['Fitness Goal']
            if goal in ['Weight Loss', 'Fat Loss']:
                target_calories = tdee - 500  # Deficit for weight loss
            elif goal in ['Muscle Gain', 'Bulking']:
                target_calories = tdee + 300  # Surplus for muscle gain
            else:
                target_calories = tdee  # Maintenance
            
            # Calculate macros based on goal
            if goal in ['Muscle Gain', 'Bulking']:
                protein_per_kg = 2.0  # High protein for muscle building
                carb_ratio = 0.45
                fat_ratio = 0.25
            elif goal in ['Weight Loss', 'Fat Loss']:
                protein_per_kg = 2.2  # Higher protein to preserve muscle
                carb_ratio = 0.35
                fat_ratio = 0.30
            else:
                protein_per_kg = 1.6
                carb_ratio = 0.50
                fat_ratio = 0.25
            
            initial_protein = weight * protein_per_kg
            initial_carbs = (target_calories * carb_ratio) / 4  # 4 cal/g
            initial_fat = (target_calories * fat_ratio) / 9  # 9 cal/g
            
            # The regression models are Pipelines with their own preprocessing
            # They expect raw data with 15 columns (7 basic + 4 nutrition + 4 meals)
            user_data_full = {
                **user_data,
                # Initial estimates for nutrition (will be refined by model)
                'Daily Calorie Target': target_calories,
                'Protein': initial_protein,
                'Carbohydrates': initial_carbs,
                'Fat': initial_fat,
                # Placeholder meal suggestions
                'Breakfast Suggestion': 'Oatmeal with berries',
                'Lunch Suggestion': 'Grilled chicken salad',
                'Dinner Suggestion': 'Salmon with vegetables',
                'Snack Suggestion': 'Greek yogurt'
            }
            
            # Transform data to DataFrame (RAW data for regression models)
            df_full = pd.DataFrame([user_data_full])
            
            # Predict nutrition values using regression models (they have internal preprocessing)
            predictions = {
                'Daily Calorie Target': float(regression_models['Daily Calorie Target'].predict(df_full)[0]),
                'Protein': float(regression_models['Protein'].predict(df_full)[0]),
                'Carbohydrates': float(regression_models['Carbohydrates'].predict(df_full)[0]),
                'Fat': float(regression_models['Fat'].predict(df_full)[0])
            }
            
            # For clustering, we need to create a 20-feature vector
            # Extract only the basic numeric and categorical features
            numeric_features = ['Age', 'Height', 'Weight']
            categorical_features = ['Gender', 'Activity Level', 'Fitness Goal', 'Dietary Preference']
            
            categories = [
                ['Male', 'Female'],
                ['Sedentary', 'Lightly Active', 'Moderately Active', 'Very Active'],
                ['Weight Loss', 'Maintenance', 'Muscle Gain', 'Weight Maintenance'],
                ['Omnivore', 'Vegetarian', 'Vegan']
            ]
            
            # Create preprocessing for clustering (generates 20 features)
            preprocessor_cluster = ColumnTransformer(
                transformers=[
                    ('num', 'passthrough', numeric_features),
                    ('cat', OneHotEncoder(categories=categories, drop=None, sparse_output=False, handle_unknown='ignore'), categorical_features)
                ]
            )
            
            X_basic = preprocessor_cluster.fit_transform(df_input)
            
            # Combine: [Age, Height, Weight, Calories, Protein, Carbs, Fat, Gender_F, Gender_M, ...]
            X_clustering = np.hstack([
                X_basic[:, :3],  # Age, Height, Weight (3 features)
                np.array([[predictions['Daily Calorie Target'], predictions['Protein'], 
                          predictions['Carbohydrates'], predictions['Fat']]]),  # Nutrition (4 features)
                X_basic[:, 3:]  # Encoded categorical features (13 features)
            ])
            
            # Predict cluster
            cluster = int(kmeans_model.predict(X_clustering)[0])
            
            # Get cluster info
            if df_nutrition is not None:
                cluster_data = df_nutrition[df_nutrition['Cluster'] == cluster] if 'Cluster' in df_nutrition.columns else None
                cluster_info = {
                    'cluster_id': cluster,
                    'size': len(cluster_data) if cluster_data is not None else 0,
                    'description': f'Cluster {cluster}'
                }
            else:
                cluster_info = {'cluster_id': cluster}
            
            # Create visualization
            chart_json = create_nutrition_chart(predictions)
            
            # Save to session
            session['last_prediction'] = {
                'user_data': user_data,
                'predictions': predictions,
                'cluster': cluster_info,
                'timestamp': datetime.now().isoformat()
            }
            
            return jsonify({
                'success': True,
                'predictions': predictions,
                'cluster': cluster_info,
                'chart': chart_json
            })
        except Exception as pred_error:
            print(f"Error in prediction: {pred_error}")
            import traceback
            traceback.print_exc()
            return jsonify({'error': f'Prediction failed: {str(pred_error)}'}), 500
        
    except Exception as e:
        print(f"Error in prediction: {e}")
        return jsonify({'error': str(e)}), 500

def format_chat_response(text):
    """
    Convert markdown-style text to HTML for better UI rendering
    """
    import re
    
    # Replace **bold** with <strong>
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    
    # Replace bullet points with proper list items
    lines = text.split('\n')
    formatted_lines = []
    in_list = False
    
    for line in lines:
        # Check for bullet points (• or *)
        if line.strip().startswith(('•', '*', '-')) and len(line.strip()) > 1:
            if not in_list:
                formatted_lines.append('<ul class="chat-list">')
                in_list = True
            # Remove bullet and wrap in <li>
            item_text = line.strip()[1:].strip()
            formatted_lines.append(f'<li>{item_text}</li>')
        else:
            if in_list:
                formatted_lines.append('</ul>')
                in_list = False
            
            # Handle section headers (lines ending with :)
            if line.strip().endswith(':') and len(line.strip()) > 2:
                formatted_lines.append(f'<div class="chat-section-header">{line.strip()}</div>')
            elif line.strip():
                formatted_lines.append(f'<p>{line.strip()}</p>')
            else:
                formatted_lines.append('<br>')
    
    if in_list:
        formatted_lines.append('</ul>')
    
    # Replace emojis at start of headers with styled emoji spans
    result = '\n'.join(formatted_lines)
    result = re.sub(r'<div class="chat-section-header">([🎯💪🥩🌱⚡💡🥤📊🔥✨]+)\s*(.+?)</div>', 
                    r'<div class="chat-section-header"><span class="emoji">\1</span> \2</div>', result)
    
    return result

@app.route('/api/chat', methods=['POST'])
def chat_api():
    """
    AI Coach chat endpoint with context-aware rule-based responses
    """
    try:
        data = request.get_json()
        message = data.get('message', '').strip().lower()
        
        if not message:
            return jsonify({'error': 'Message is required'}), 400
        
        # FUTC: Check and consume credits
        user_uuid = data.get('user_uuid')
        if user_uuid:
            futc = get_orchestrator()
            
            # Determine complexity based on query length
            action_type = 'ChatbotQueryComplex' if len(message) > 100 else 'ChatbotQuerySimple'
            
            credit_check = futc.check_and_consume_credits(
                user_uuid=user_uuid,
                action_type=action_type,
                metadata={'query_length': len(message), 'message': message[:50]}
            )
            
            if not credit_check['approved']:
                return jsonify({
                    'error': 'insufficient_credits',
                    'message': 'Not enough credits to process this request',
                    'balance': credit_check['balance'],
                    'trust_level': credit_check['trust_level'],
                    'required': credit_check.get('required', 1),
                    'checkout_config': credit_check.get('checkout_config', {})
                }), 402  # Payment Required status code
        
        # Get user from session or token (optional authentication)
        from backend.auth import get_current_user
        current_user = get_current_user()
        user_id = current_user.get('user_id') if current_user else None
        session_id = data.get('session_id', str(uuid.uuid4()))
        
        # Context detection
        is_vegan = any(word in message for word in ['vegan', 'plant-based', 'plant based', 'vegetarian'])
        is_weight_loss = any(word in message for word in ['lose weight', 'weight loss', 'fat loss', 'slim', 'diet'])
        is_muscle_gain = any(word in message for word in ['muscle', 'bulk', 'gain', 'build', 'strength'])
        is_protein = any(word in message for word in ['protein'])
        is_energy = any(word in message for word in ['energy', 'fuel', 'carb'])
        
        response_text = ""
        
        # VEGAN + MUSCLE BUILDING
        if is_vegan and is_muscle_gain:
            response_text = """Perfect! Building muscle on a vegan diet is absolutely achievable! Here's your plant-based muscle-building guide:

**🌱 Vegan Protein Sources (High-Quality):**
• **Legumes:** Lentils (18g/cup), chickpeas (15g/cup), black beans (15g/cup)
• **Soy products:** Tofu (20g per 200g), tempeh (31g per cup), edamame (17g/cup)
• **Seitan:** 25g protein per 100g - excellent for muscle building!
• **Quinoa:** Complete protein with all 9 essential amino acids (8g/cup)
• **Nuts & seeds:** Hemp seeds (10g/3 tbsp), pumpkin seeds, almonds, peanut butter
• **Plant-based protein powder:** Pea, rice, or blended vegan protein (20-25g/scoop)

**💪 Daily Protein Target for Muscle Growth:**
• Aim for **1.6-2.2g per kg body weight**
• Example: 80kg male needs 128-176g protein daily

**⚡ Sample Muscle-Building Meal Plan:**
• **Breakfast:** Oatmeal with protein powder, peanut butter, banana
• **Lunch:** Quinoa bowl with chickpeas, tofu, vegetables
• **Snack:** Hummus with whole grain crackers
• **Dinner:** Lentil curry with brown rice, seitan stir-fry
• **Post-workout:** Plant protein shake with berries

**🏋️ Training Tips:**
• Progressive overload with weights
• Focus on compound movements
• 8-12 reps for hypertrophy
• Eat in a slight calorie surplus (+300-500 calories)

**💊 Consider Supplements:**
• Vegan protein powder
• Creatine monohydrate (5g/day)
• Vitamin B12 (essential for vegans!)
• Omega-3 (from algae)

You've got this! 🌱💪"""
        
        # VEGAN + WEIGHT LOSS
        elif is_vegan and is_weight_loss:
            response_text = """Great! Losing weight on a vegan diet is very effective! Here's your plant-based weight loss guide:

**🌱 Vegan Weight Loss Strategy:**

**High-Volume, Low-Calorie Foods:**
• **Vegetables:** Broccoli, spinach, kale, cauliflower, zucchini (fill half your plate!)
• **Fruits:** Berries, apples, oranges, watermelon
• **Legumes:** Keep you full longer (lentils, chickpeas, black beans)
• **Whole grains:** Brown rice, quinoa, oats (moderate portions)

**🥗 Daily Meal Structure:**
• **Breakfast:** Oatmeal with berries + chia seeds
• **Lunch:** Large salad with chickpeas, quinoa, tahini dressing
• **Snack:** Apple with almond butter, or veggies with hummus
• **Dinner:** Lentil soup, tofu vegetable stir-fry with brown rice

**✅ Protein for Satiety (keeps you full):**
• Tofu, tempeh, lentils, beans
• Aim for **1.2-1.6g per kg body weight** to preserve muscle
• Use vegan protein powder if needed

**🎯 Weight Loss Tips:**
• **Calorie deficit:** 300-500 calories below maintenance
• Drink 8-10 glasses of water daily
• Limit processed vegan foods (chips, cookies, mock meats)
• Focus on whole, unprocessed foods
• Track your portions (nuts and oils are calorie-dense!)

**⚠️ Watch Out For:**
• Vegan junk food (high calories, low nutrition)
• Too many nuts/nut butters (healthy but calorie-dense)
• Excess oil in cooking

**💊 Important Supplements:**
• Vitamin B12 (essential!)
• Vitamin D
• Omega-3 (algae-based)

Use our **Nutrition Calculator** for your personalized calorie target! 🌱✨"""
        
        # VEGAN + PROTEIN QUERY
        elif is_vegan and is_protein:
            response_text = """Excellent question! Here are the **best vegan protein sources** for you:

**🌱 Complete Proteins (all essential amino acids):**
• **Quinoa:** 8g per cup - perfect grain alternative
• **Soy products:** Tofu (20g/200g), tempeh (31g/cup), edamame (17g/cup)
• **Buckwheat:** 6g per cup
• **Hemp seeds:** 10g per 3 tablespoons
• **Chia seeds:** 5g per 2 tablespoons

**💪 High-Protein Legumes:**
• **Lentils:** 18g per cup (red, green, black varieties)
• **Chickpeas:** 15g per cup (great for hummus, curries, salads)
• **Black beans:** 15g per cup
• **Kidney beans:** 13g per cup
• **Split peas:** 16g per cup

**🥜 Nuts & Seeds:**
• Peanut butter: 8g per 2 tablespoons
• Almonds: 6g per ¼ cup
• Pumpkin seeds: 9g per ¼ cup
• Sunflower seeds: 6g per ¼ cup

**🍞 Other Sources:**
• **Seitan:** 25g per 100g - highest plant protein!
• **Nutritional yeast:** 8g per 2 tablespoons (plus B vitamins!)
• **Whole grain bread:** 4-5g per slice
• **Vegan protein powder:** 20-25g per scoop (pea, rice, hemp blend)

**🎯 Daily Target:**
• General health: 0.8-1g per kg body weight
• Active lifestyle: 1.2-1.6g per kg
• Muscle building: 1.6-2.2g per kg

**💡 Pro Tip:** Combine different plant proteins throughout the day to get all essential amino acids! 🌱"""
        
        # WEIGHT LOSS (non-vegan)
        elif is_weight_loss:
            response_text = """To lose weight effectively, you need to create a calorie deficit. Here are key strategies:

**📊 Calculate Your Numbers:**
• Use our **Nutrition Calculator** for your maintenance calories
• Create a deficit of **300-500 calories per day**
• Expected result: 0.5-1 kg weight loss per week (sustainable!)

**🍽️ Nutrition Strategy:**
• **Protein:** 1.6-2.0g per kg body weight (preserves muscle, increases satiety)
• **Focus on whole foods:** Lean proteins, vegetables, fruits, whole grains
• **Fiber-rich foods:** Keep you full longer (vegetables, oats, legumes)
• **Limit processed foods:** High calories, low satiety

**🥗 Sample Day:**
• **Breakfast:** Greek yogurt + berries + oats
• **Lunch:** Grilled chicken salad with quinoa
• **Snack:** Apple with almond butter
• **Dinner:** Salmon with roasted vegetables and sweet potato

**🏋️ Exercise:**
• **Strength training:** 3-4x/week (preserves muscle during weight loss)
• **Cardio:** 2-3x/week (HIIT or steady-state)
• **Daily movement:** 8,000-10,000 steps

**💧 Hydration:**
• Drink at least 8 glasses of water daily
• Sometimes thirst feels like hunger!

**⚠️ Avoid Common Mistakes:**
• Don't cut calories too drastically (slows metabolism)
• Don't skip meals (leads to overeating later)
• Don't eliminate entire food groups

**🎯 Remember:**
Consistency is more important than perfection! Small sustainable changes lead to lasting results. 🌟"""
        
        # MUSCLE BUILDING (non-vegan)
        elif is_muscle_gain:
            response_text = """Let's build some muscle! Here's your comprehensive guide:

**💪 Training Fundamentals:**
• **Strength training:** 4-5x per week
• **Progressive overload:** Gradually increase weight each week
• **Focus on compound movements:** Squats, deadlifts, bench press, pull-ups
• **Rep range:** 8-12 reps for hypertrophy (muscle growth)
• **Rest:** 48-72 hours between working the same muscle group

**🍖 Nutrition for Muscle Growth:**

**Protein (Most Important!):**
• **Target:** 1.6-2.2g per kg body weight
• **Best sources:** Chicken breast, lean beef, fish (salmon, tuna), eggs, Greek yogurt
• **Timing:** Spread throughout the day (every 3-4 hours)

**Calories:**
• Eat in a **calorie surplus** (+300-500 calories above maintenance)
• Use our calculator to find your target!

**Carbohydrates:**
• **Target:** 4-6g per kg body weight
• **Sources:** Rice, oats, quinoa, sweet potatoes, fruits
• **Timing:** Before and after workouts for energy and recovery

**Healthy Fats:**
• **Target:** 0.8-1g per kg body weight
• **Sources:** Avocados, nuts, olive oil, fatty fish

**📅 Sample Meal Plan:**
• **Meal 1:** Oats + protein powder + banana + peanut butter
• **Meal 2:** Chicken breast + brown rice + broccoli
• **Pre-workout:** Rice cakes with honey
• **Post-workout:** Protein shake + banana
• **Meal 3:** Salmon + sweet potato + asparagus
• **Meal 4:** Greek yogurt + berries + almonds

**💊 Effective Supplements:**
• **Creatine monohydrate:** 5g daily (proven to work!)
• **Protein powder:** Convenient protein source
• **Caffeine:** Pre-workout energy boost

**😴 Recovery:**
• Sleep 7-9 hours per night (muscle growth happens during sleep!)
• Rest days are crucial

**🎯 Consistency is key!** Track your workouts, progressively lift heavier, and eat enough protein. Results take 8-12 weeks! 💪🔥"""
        
        # PROTEIN QUERY (general)
        elif is_protein:
            response_text = """Great question about protein! Here's what you need to know:

**🎯 Protein Requirements:**
• **General health:** 0.8-1g per kg body weight
• **Active lifestyle:** 1.2-1.6g per kg body weight
• **Muscle building:** 1.6-2.2g per kg body weight
• **Weight loss:** 1.8-2.2g per kg body weight (helps preserve muscle)

**🥩 Best Protein Sources:**

**Animal-Based (Complete Proteins):**
• **Chicken breast:** 31g per 100g (lean, versatile)
• **Lean beef:** 26g per 100g (rich in iron, zinc)
• **Fish:** Salmon (25g/100g), tuna (30g/100g), cod (20g/100g)
• **Eggs:** 6g per egg (perfect amino acid profile)
• **Greek yogurt:** 10g per 100g
• **Cottage cheese:** 11g per 100g

**Plant-Based:**
• **Legumes:** Lentils (18g/cup), chickpeas (15g/cup), black beans (15g/cup)
• **Tofu:** 20g per 200g
• **Tempeh:** 31g per cup
• **Seitan:** 25g per 100g
• **Quinoa:** 8g per cup (complete protein!)
• **Edamame:** 17g per cup

**💡 Pro Tips:**
• **Spread intake throughout the day** (every 3-4 hours for optimal muscle protein synthesis)
• **Aim for 20-40g per meal** for muscle building
• **Post-workout protein within 2 hours** (30-40g)
• **Combine plant proteins** if vegan to get all essential amino acids

**🥤 Protein Supplements (Optional):**
• Whey protein: Fast-absorbing, complete protein
• Plant-based protein: Pea, rice, or blended powders
• Use supplements for convenience, not as a replacement for whole foods!

Need a personalized plan? Use our **Nutrition Calculator**! 💪"""
        
        # Carbohydrates / Energy queries
        elif is_energy or any(word in message for word in ['carbs', 'carbohydrates']):
            response_text = """Carbohydrates are your body's primary energy source! Here's the breakdown:

**🌾 Good Carbohydrates:**
• **Whole grains:** Oats, brown rice, quinoa, whole wheat bread
• **Fruits:** Berries, apples, bananas, oranges
• **Vegetables:** Sweet potatoes, squash, beets
• **Legumes:** Beans, lentils, chickpeas

**⏰ Timing for Best Performance:**
• **Pre-workout:** Complex carbs 2-3 hours before (oats, rice)
• **Post-workout:** Fast carbs within 30 minutes (fruit, rice cakes)
• **Throughout day:** Steady energy with complex carbs

**🎯 Daily Amount:**
• **Sedentary:** 2-3g per kg body weight
• **Active individuals:** 3-5g per kg body weight
• **Very active/athletes:** 5-8g per kg body weight

**⚡ Energy-Boosting Foods:**
• **Quick energy:** Banana, dates, rice cakes with honey
• **Sustained energy:** Oatmeal, sweet potato, brown rice
• **Pre-workout:** Whole grain toast with peanut butter

**💡 Pro Tip:** Choose complex carbs over simple sugars for sustained energy without crashes! 🌟"""
        
        # Fats queries
        elif any(word in message for word in ['fat', 'healthy fats', 'omega', 'oil']):
            response_text = """Healthy fats are essential for hormone production and nutrient absorption!

**🥑 Healthy Fat Sources:**
• **Avocados:** Rich in monounsaturated fats
• **Nuts:** Almonds, walnuts, cashews, pecans
• **Seeds:** Chia seeds, flaxseeds, pumpkin seeds
• **Oils:** Olive oil, avocado oil, coconut oil (cooking)
• **Fatty fish:** Salmon, mackerel, sardines (omega-3!)
• **Dark chocolate:** 70%+ cocoa (antioxidants + healthy fats)

**🎯 Daily Intake:**
• **20-35% of total calories** should come from fats
• Prioritize **unsaturated fats** (plant-based, fish)
• Limit **saturated fats** (red meat, butter)
• **Avoid trans fats** (processed foods)

**💪 Benefits:**
• Supports brain health and cognitive function
• Reduces inflammation
• Helps absorb vitamins A, D, E, K
• Hormone production (testosterone, estrogen)
• Keeps you feeling full longer

**⚠️ Watch Portions:**
• Fats are calorie-dense (9 calories per gram)
• 1 tablespoon oil = 120 calories
• Small handful of nuts = 160-200 calories

**🌱 Vegan Options:**
• Nuts, seeds, avocados
• Olive oil, coconut oil
• Nut butters
• Algae-based omega-3 supplements"""
        
        # Exercise / Workout queries
        elif any(word in message for word in ['exercise', 'workout', 'training', 'gym', 'fitness']):
            response_text = """Let's talk about effective training! Here's a balanced approach:

**🏋️ Strength Training (3-4x/week):**
• **Compound movements:** Squats, deadlifts, bench press, rows, pull-ups
• **Progressive overload:** Gradually increase weight each week
• **Rep ranges:**
  - Strength: 3-6 reps (heavy weight)
  - Hypertrophy (muscle growth): 8-12 reps
  - Endurance: 15+ reps (lighter weight)
• **Rest:** 48-72 hours between working the same muscle groups

**🏃 Cardio (2-3x/week):**
• **HIIT:** 20-30 minutes for fat burning & conditioning
• **LISS (steady-state):** 30-45 minutes for endurance & recovery
• **Mix both for best results!**

**📅 Sample Weekly Split:**
• **Day 1:** Upper body (push)
• **Day 2:** Lower body
• **Day 3:** Cardio or rest
• **Day 4:** Upper body (pull)
• **Day 5:** Lower body
• **Day 6:** Cardio/HIIT
• **Day 7:** Rest

**😴 Recovery (Crucial!):**
• 7-9 hours of sleep per night
• Rest days allow muscle growth
• Proper nutrition post-workout
• Stretching and mobility work

**💡 Beginner Tips:**
• Start with bodyweight exercises
• Focus on **form over weight**
• Be consistent (3+ months for visible results)
• Progress gradually to avoid injury

**🎯 Remember:** Muscles are built in the gym, revealed in the kitchen! 💪"""
        
        # Meal planning queries
        elif any(word in message for word in ['meal', 'diet', 'eat', 'food', 'nutrition', 'plan']):
            response_text = """Smart meal planning is key to success! Here's a comprehensive guide:

**🍽️ Balanced Plate Method:**
• **1/2 plate:** Vegetables and fruits (fiber, vitamins, low calories)
• **1/4 plate:** Lean protein (chicken, fish, tofu, legumes)
• **1/4 plate:** Whole grains (brown rice, quinoa, oats)
• **+ Healthy fats in moderation** (olive oil, avocado, nuts)

**⏰ Meal Timing:**
• Eat every **3-4 hours** to maintain energy
• **Don't skip breakfast** - kickstarts metabolism
• **Pre-workout:** Meal 2-3 hours before training
• **Post-workout:** Protein + carbs within 1-2 hours

**📦 Meal Prep Tips (Save Time!):**
• **Sunday prep:** Cook for the week ahead
• **Batch cook proteins:** Grill chicken, cook ground turkey
• **Prep vegetables:** Wash, chop, store in containers
• **Cook grains in bulk:** Rice, quinoa store well
• **Use containers:** Portion control made easy

**🥗 Sample Daily Plan:**
• **Breakfast (7am):** Oatmeal + protein powder + berries + almonds
• **Snack (10am):** Greek yogurt + apple
• **Lunch (1pm):** Grilled chicken + quinoa + roasted vegetables
• **Snack (4pm):** Hummus + carrots + whole grain crackers
• **Dinner (7pm):** Salmon + sweet potato + broccoli
• **Optional (9pm):** Cottage cheese or casein protein

**💡 Pro Tips:**
• Prep on weekends to save time during the week
• Use spices and herbs for flavor (not just salt!)
• Drink water with every meal
• Plan for treats (80/20 rule: 80% healthy, 20% enjoyment)

Use our **Nutrition Calculator** for personalized macro targets! 📊"""
        
        # Hydration queries
        elif any(word in message for word in ['water', 'hydrat', 'drink', 'fluid']):
            response_text = """Hydration is crucial for performance, recovery, and health!

**💧 Daily Water Intake:**
• **Minimum:** 2-3 liters (8-12 cups) for general health
• **Active individuals:** 3-4 liters
• **During exercise:** +500-1000ml per hour of training
• **Hot weather:** Increase intake by 20-30%

**✅ Signs of Good Hydration:**
• Light yellow urine (straw-colored)
• Consistent energy levels
• No excessive thirst
• Good skin elasticity
• Regular bathroom visits (5-8 times/day)

**⚠️ Signs of Dehydration:**
• Dark yellow or amber urine
• Fatigue and low energy
• Headaches
• Dizziness
• Dry mouth and lips

**💡 Hydration Tips:**
• Start your day with a glass of water (rehydrate after sleep)
• Drink **before feeling thirsty** (thirst = already dehydrated)
• Carry a water bottle everywhere
• Set reminders on your phone
• Drink water before, during, and after workouts

**🥤 What Counts as Hydration:**
• ✅ Water (best choice!)
• ✅ Herbal tea (unsweetened)
• ✅ Water-rich foods (watermelon, cucumber, oranges)
• ⚠️ Coffee/tea (mild diuretic, but still counts)
• ❌ Sugary drinks (soda, juice) - avoid!

**⚡ Electrolytes (For Intense/Long Workouts):**
• Add electrolytes if exercising >60 minutes or sweating heavily
• Natural sources: Coconut water, bananas (potassium)
• Sports drinks (use sparingly, high in sugar)
• Electrolyte tablets (zero-calorie option)

Stay hydrated, stay healthy! 💦"""
        
        # Supplements queries
        elif any(word in message for word in ['supplement', 'vitamin', 'creatine', 'bcaa', 'pill']):
            response_text = """Supplements can support your goals, but **food comes first!** Here's what works:

**✅ Evidence-Based Supplements:**

**1. Protein Powder** 💪
• Whey (animal) or plant-based (pea, rice blend)
• Convenient way to hit protein targets
• 20-30g per serving
• Use post-workout or as a meal supplement

**2. Creatine Monohydrate** 🏋️
• **MOST researched & effective supplement!**
• Improves strength, power, and muscle growth
• **Dosage:** 5g per day (every day)
• Safe for long-term use
• Helps with high-intensity training

**3. Vitamin D** ☀️
• Especially important if you live in areas with limited sunlight
• Supports immune function, bone health, mood
• **Dosage:** 1000-2000 IU daily (or as tested by doctor)

**4. Omega-3 (Fish Oil or Algae)** 🐟
• Reduces inflammation, supports heart & brain health
• **Dosage:** 1-2g EPA+DHA per day
• Vegans: Use algae-based omega-3

**5. Multivitamin** 💊
• Insurance policy for nutrient gaps
• Not a replacement for a balanced diet
• Choose quality brands

**⚠️ Less Essential (Nice to Have):**
• **Caffeine:** Pre-workout energy (200-400mg)
• **Beta-Alanine:** May improve endurance (3-5g/day)
• **BCAAs:** Not necessary if eating enough protein!
• **Fat burners:** Don't waste money - focus on diet & exercise!

**🌱 Essential for Vegans:**
• **Vitamin B12** (critical! - 1000mcg/day)
• **Iron** (if deficient - get blood tested)
• **Vitamin D3**
• **Omega-3 (algae-based)**
• **Zinc** (if needed)

**💡 Remember:**
• Supplements **supplement**, they don't replace good nutrition
• Get blood work done to identify deficiencies
• Quality matters - choose reputable brands
• Consult a healthcare provider before starting

**🎯 Priority Order:**
1. Solid nutrition plan
2. Consistent training
3. Adequate sleep
4. **Then** consider supplements!"""
        
        # Default response
        else:
            response_text = """I'm your Life Coach Pro! I can help you with:

• **Nutrition advice** - calories, macros, meal planning
• **Weight management** - losing fat, gaining muscle
• **Training guidance** - workout programs, exercise tips
• **Healthy lifestyle** - hydration, sleep, recovery

Try asking me about:
- "How do I lose weight?" or "I want to lose weight"
- "What are good sources of protein?"
- "How do I build muscle?" or "I need to gain muscle"
- "What should I eat before a workout?"
- "I'm vegan and want to build muscle"
- "Best foods for energy"

Or use our **Nutrition Calculator** for personalized recommendations based on your profile! 📊"""
        
        # Format response with HTML for better UI
        formatted_response = format_chat_response(response_text)
        
        # Save chat history if user is logged in
        if user_id:
            try:
                from database.models import ChatHistory
                chat_entry = ChatHistory(
                    user_id=user_id,
                    session_id=session_id,
                    user_message=data.get('message', '').strip(),
                    bot_response=response_text
                )
                db.session.add(chat_entry)
                db.session.commit()
            except Exception as save_error:
                print(f"Failed to save chat history: {save_error}")
                # Continue even if save fails
        
        return jsonify({
            'response': formatted_response,
            'used_rag': False,
            'model_status': 'rule-based',
            'session_id': session_id,
            'saved': user_id is not None
        })
        
    except Exception as e:
        print(f"Chat error: {e}")
        return jsonify({
            'response': f"I encountered an error: {str(e)}. Please try again or use the nutrition calculator.",
            'error': str(e)
        }), 500

@app.route('/api/scan-food', methods=['POST'])
def scan_food():
    """
    Food image recognition endpoint
    """
    try:
        # Check if image recognition is available
        if not IMAGE_RECOGNITION_AVAILABLE:
            return jsonify({
                'success': False,
                'error': 'Image recognition is not available. Please install required packages.'
            }), 503
        
        # Check if file was uploaded
        if 'image' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No image file provided'
            }), 400
        
        file = request.files['image']
        
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'No image selected'
            }), 400
        
        # Validate file type
        allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
        file_ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        
        if file_ext not in allowed_extensions:
            return jsonify({
                'success': False,
                'error': 'Invalid file type. Please upload an image (PNG, JPG, JPEG)'
            }), 400
        
        # Load image
        image_bytes = file.read()
        image = Image.open(io.BytesIO(image_bytes))
        
        # Get or initialize recognizer
        global food_recognizer
        if food_recognizer is None:
            print("🔍 Loading food recognition model...")
            food_recognizer = get_recognizer()
        
        # Predict
        results = food_recognizer.predict(image, top_k=3)
        
        # Get user from session or token (optional authentication)
        from backend.auth.auth import get_current_user
        current_user = get_current_user()
        user_id = current_user.get('user_id') if current_user else None
        
        # Save scan history if user is logged in and prediction was successful
        if user_id and results.get('success'):
            try:
                from database.models import FoodScan
                
                # Save image to disk (optional, or store as base64)
                import hashlib
                from datetime import datetime
                image_hash = hashlib.md5(image_bytes).hexdigest()
                image_filename = f"scan_{image_hash}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{file_ext}"
                
                # Extract nutrition data from results
                prediction = results.get('predictions', [{}])[0]
                nutrition = prediction.get('nutrition', {})
                
                scan_entry = FoodScan(
                    user_id=user_id,
                    image_path=image_filename,
                    predicted_food=prediction.get('food', 'Unknown'),
                    confidence=prediction.get('confidence', 0.0),
                    calories=nutrition.get('calories', 0.0),
                    protein=nutrition.get('protein', 0.0),
                    carbs=nutrition.get('carbs', 0.0),
                    fat=nutrition.get('fat', 0.0),
                    alternatives=results.get('predictions', [])
                )
                db.session.add(scan_entry)
                db.session.commit()
                
                results['saved'] = True
            except Exception as save_error:
                print(f"Failed to save food scan: {save_error}")
                results['saved'] = False
        else:
            results['saved'] = False
        
        return jsonify(results)
        
    except Exception as e:
        print(f"Food scan error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f"Failed to analyze image: {str(e)}"
        }), 500

@app.route('/results')
def results():
    """
    Results page with detailed breakdown
    """
    prediction_data = session.get('last_prediction')
    
    if not prediction_data:
        return render_template('error.html', message='No prediction data found. Please use the calculator first.')
    
    return render_template('results.html', data=prediction_data)

@app.route('/dashboard')
def dashboard():
    """
    Interactive analytics dashboard with Plotly visualizations
    """
    if df_nutrition is None or not MODELS_LOADED:
        return render_template('error.html', message='Dataset or models not loaded')
    
    try:
        # Import dashboard module
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
        import dashboard as dash_module
        
        # Prepare dataset with cluster assignments
        df_with_clusters = df_nutrition.copy()
        if 'Cluster' not in df_with_clusters.columns:
            # Create proper 20-feature vectors for clustering (same as calculator)
            numeric_features = ['Age', 'Height', 'Weight']
            categorical_features = ['Gender', 'Activity Level', 'Fitness Goal', 'Dietary Preference']
            
            categories = [
                ['Male', 'Female'],
                ['Sedentary', 'Lightly Active', 'Moderately Active', 'Very Active'],
                ['Weight Loss', 'Maintenance', 'Muscle Gain', 'Weight Maintenance'],
                ['Omnivore', 'Vegetarian', 'Vegan']
            ]
            
            # Create preprocessing for clustering (generates 20 features)
            preprocessor_cluster = ColumnTransformer(
                transformers=[
                    ('num', 'passthrough', numeric_features),
                    ('cat', OneHotEncoder(categories=categories, drop=None, sparse_output=False, handle_unknown='ignore'), categorical_features)
                ]
            )
            
            X_basic = preprocessor_cluster.fit_transform(df_with_clusters[numeric_features + categorical_features])
            
            # Combine: [Age, Height, Weight, Calories, Protein, Carbs, Fat, Gender_F, Gender_M, ...]
            X_clustering = np.hstack([
                X_basic[:, :3],  # Age, Height, Weight (3 features)
                df_with_clusters[['Daily Calorie Target', 'Protein', 'Carbohydrates', 'Fat']].values,  # Nutrition (4 features)
                X_basic[:, 3:]   # One-hot encoded categoricals (13 features)
            ])
            
            # Now predict clusters with proper 20-feature vectors
            df_with_clusters['Cluster'] = kmeans_model.predict(X_clustering)
        
        # Generate all visualizations
        charts = {
            'cluster_dist': dash_module.create_cluster_distribution_chart(df_with_clusters, kmeans_model),
            'nutrition_dist': dash_module.create_nutrition_distribution_chart(df_with_clusters),
            'age_calories': dash_module.create_age_vs_calories_scatter(df_with_clusters),
            'macro_by_goal': dash_module.create_macro_distribution_by_goal(df_with_clusters),
            'bmi_dist': dash_module.create_bmi_distribution(df_with_clusters),
            'activity_breakdown': dash_module.create_activity_level_breakdown(df_with_clusters),
            'gender_comparison': dash_module.create_gender_comparison(df_with_clusters),
            'goal_dist': dash_module.create_goal_distribution(df_with_clusters)
        }
        
        # Summary statistics
        stats = {
            'total_profiles': len(df_with_clusters),
            'avg_age': round(df_with_clusters['Age'].mean(), 1),
            'avg_calories': round(df_with_clusters['Daily Calorie Target'].mean(), 0),
            'avg_protein': round(df_with_clusters['Protein'].mean(), 1),
            'avg_carbs': round(df_with_clusters['Carbohydrates'].mean(), 1),
            'avg_fat': round(df_with_clusters['Fat'].mean(), 1),
            'male_users': len(df_with_clusters[df_with_clusters['Gender'] == 'Male']),
            'female_users': len(df_with_clusters[df_with_clusters['Gender'] == 'Female']),
            'num_clusters': kmeans_model.n_clusters
        }
        
        return render_template('dashboard.html', charts=charts, stats=stats)
        
    except Exception as e:
        print(f"Dashboard error: {e}")
        import traceback
        traceback.print_exc()
        return render_template('error.html', message=f'Dashboard generation failed: {str(e)}')

@app.route('/my-dashboard')
def my_dashboard():
    """
    Personal user dashboard with real data from database
    Requires authentication
    """
    return render_template('my-dashboard.html')

@app.route('/profile')
def profile():
    """
    User profile management page
    Requires authentication
    """
    return render_template('profile.html')

@app.route('/progress')
def progress():
    """
    Progress tracker page with time-series analysis and predictions
    """
    return render_template('progress.html')

@app.route('/api/generate-progress', methods=['POST'])
def generate_progress():
    """
    Generate simulated progress data for a user profile
    """
    try:
        data = request.json
        
        # Import progress tracker module
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
        import progress_tracker as pt
        
        # User profile from request
        user_profile = {
            'age': data.get('age', 30),
            'gender': data.get('gender', 'Male'),
            'weight': data.get('weight', 70),
            'height': data.get('height', 170),
            'goal': data.get('goal', 'Maintain Weight'),
            'activity': data.get('activity', 'Moderately Active'),
            'calories': data.get('calories', 2000),
            'protein': data.get('protein', 150),
            'carbs': data.get('carbs', 250),
            'fat': data.get('fat', 60)
        }
        
        # Generate progress data
        num_days = int(data.get('days', 90))
        df_progress = pt.generate_user_progress_data(user_profile, num_days)
        
        # Create visualizations
        charts = {
            'weight_progress': pt.create_weight_progress_chart(df_progress, user_profile['goal']),
            'calories_progress': pt.create_calories_progress_chart(df_progress, user_profile['calories']),
            'macros_area': pt.create_macros_stacked_area_chart(df_progress),
            'adherence_heatmap': pt.create_adherence_heatmap(df_progress)
        }
        
        # Calculate trends
        trends = {
            'weight': pt.calculate_trends(df_progress, 'Weight'),
            'calories': pt.calculate_trends(df_progress, 'Calories'),
            'protein': pt.calculate_trends(df_progress, 'Protein')
        }
        
        # Get insights
        insights = pt.get_progress_insights(df_progress, user_profile['goal'])
        
        # Summary stats
        stats = {
            'total_days': len(df_progress),
            'start_weight': round(df_progress['Weight'].iloc[0], 1),
            'current_weight': round(df_progress['Weight'].iloc[-1], 1),
            'weight_change': round(df_progress['Weight'].iloc[-1] - df_progress['Weight'].iloc[0], 1),
            'avg_calories': round(df_progress['Calories'].mean(), 0),
            'avg_adherence': round(df_progress['Adherence'].mean(), 1),
            'best_day': df_progress.loc[df_progress['Adherence'].idxmax(), 'Date'].strftime('%Y-%m-%d'),
            'best_adherence': round(df_progress['Adherence'].max(), 1)
        }
        
        return jsonify({
            'success': True,
            'charts': charts,
            'trends': trends,
            'insights': insights,
            'stats': stats
        })
        
    except Exception as e:
        print(f"Progress generation error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/health-check')
def health_check():
    """
    Health anomaly detection page
    """
    return render_template('health_check.html')

@app.route('/api/detect-anomalies', methods=['POST'])
def detect_anomalies():
    """
    Detect health anomalies in user profile
    """
    try:
        data = request.json
        
        # Import anomaly detector
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
        from anomaly_detector import HealthAnomalyDetector, calculate_health_metrics
        
        # Initialize and train detector on full dataset
        detector = HealthAnomalyDetector()
        if df_nutrition is not None and MODELS_LOADED:
            detector.fit(df_nutrition)
        
        # User profile
        profile = {
            'age': data.get('age', 30),
            'gender': data.get('gender', 'Male'),
            'weight': data.get('weight', 70),
            'height': data.get('height', 170),
            'activity': data.get('activity', 'Moderately Active'),
            'goal': data.get('goal', 'Maintain Weight'),
            'calories': data.get('calories', 2000),
            'protein': data.get('protein', 150),
            'carbs': data.get('carbs', 250),
            'fat': data.get('fat', 60)
        }
        
        # Calculate BMI
        profile['bmi'] = profile['weight'] / (profile['height'] / 100) ** 2
        
        # Detect anomalies
        anomaly_results = detector.detect_anomalies(profile)
        
        # Calculate health metrics
        health_metrics = calculate_health_metrics(profile)
        
        # Convert numpy booleans to Python booleans for JSON serialization
        def convert_numpy_types(obj):
            if isinstance(obj, dict):
                return {k: convert_numpy_types(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_numpy_types(item) for item in obj]
            elif isinstance(obj, np.bool_):
                return bool(obj)
            elif isinstance(obj, (np.integer, np.floating)):
                return float(obj)
            return obj
        
        # Combine results and convert numpy types
        response = {
            'success': True,
            'anomaly_detection': convert_numpy_types(anomaly_results),
            'health_metrics': convert_numpy_types(health_metrics),
            'profile': convert_numpy_types(profile)
        }
        
        return jsonify(response)
        
    except Exception as e:
        print(f"Anomaly detection error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/stats')
def api_stats():
    """
    API endpoint for dataset statistics
    """
    if df_nutrition is None:
        return jsonify({'error': 'Dataset not loaded'}), 500
    
    stats = {
        'total_profiles': int(len(df_nutrition)),
        'avg_age': float(df_nutrition['Age'].mean()),
        'avg_calories': float(df_nutrition['Daily Calorie Target'].mean()),
        'avg_protein': float(df_nutrition['Protein'].mean()),
        'fitness_goals': df_nutrition['Fitness Goal'].value_counts().to_dict(),
        'activity_levels': df_nutrition['Activity Level'].value_counts().to_dict()
    }
    
    return jsonify(stats)

@app.route('/workout')
def workout():
    """
    Workout planner page
    """
    return render_template('workout.html')

@app.route('/api/generate-workout', methods=['POST'])
def api_generate_workout():
    """
    API endpoint to generate personalized workout plan
    """
    try:
        # Import exercise recommender
        import sys
        sys.path.insert(0, '..')
        from exercise_recommender import ExerciseRecommender
        
        # Get user data from request
        data = request.json
        
        # Extract user profile
        user_profile = {
            'age': int(data.get('age', 30)),
            'gender': data.get('gender', 'Male'),
            'weight': float(data.get('weight', 70)),
            'height': float(data.get('height', 170)),
            'goal': data.get('goal', 'Maintain Weight'),
            'activity': data.get('activity', 'Moderately Active'),
            'bmi': float(data.get('bmi', 24.0)),
            'equipment': data.get('equipment', ['none', 'mat', 'dumbbells'])
        }
        
        # Generate workout plan
        recommender = ExerciseRecommender()
        workout_plan = recommender.generate_workout_plan(user_profile)
        
        return jsonify({
            'success': True,
            'plan': workout_plan
        })
        
    except Exception as e:
        print(f"Workout generation error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/my-hub')
def my_hub():
    """
    Unified Multi-Modal Hub - combines all features
    """
    return render_template('my_hub.html')

@app.route('/api/unified-analysis', methods=['POST'])
def api_unified_analysis():
    """
    Comprehensive analysis combining all features
    """
    try:
        # Check if models are loaded
        if not MODELS_LOADED:
            return jsonify({
                'success': False,
                'error': 'ML models not available. Please try again later.'
            }), 503
        
        # Import all modules
        import sys
        sys.path.insert(0, '..')
        from backend.ml_models.anomaly_detector import HealthAnomalyDetector, calculate_health_metrics
        from backend.ml_models.exercise_recommender import ExerciseRecommender
        
        # Get user data
        data = request.json
        
        # Extract user profile
        user_profile = {
            'age': int(data.get('age', 30)),
            'gender': data.get('gender', 'Male'),
            'weight': float(data.get('weight', 70)),
            'height': float(data.get('height', 170)),
            'goal': data.get('goal', 'Maintain Weight'),
            'activity': data.get('activity', 'Moderately Active'),
            'calories': float(data.get('calories', 2000)),
            'protein': float(data.get('protein', 150)),
            'carbs': float(data.get('carbs', 250)),
            'fat': float(data.get('fat', 65))
        }
        
        # Calculate BMI
        height_m = user_profile['height'] / 100
        bmi = user_profile['weight'] / (height_m ** 2)
        user_profile['bmi'] = bmi
        
        # 1. Nutrition Analysis (Calculator)
        nutrition_profile = {
            'Age': user_profile['age'],
            'Gender': user_profile['gender'],
            'Weight': user_profile['weight'],
            'Height': user_profile['height'],
            'Activity Level': user_profile['activity'],
            'Fitness Goal': user_profile['goal'],
            'Dietary Preference': 'Omnivore',  # Default value
            # Add dummy target columns (required by preprocessing pipeline)
            'Daily Calorie Target': 2000,
            'Protein': 150,
            'Carbohydrates': 250,
            'Fat': 60,
            'Breakfast Suggestion': 'Oatmeal',
            'Lunch Suggestion': 'Salad',
            'Dinner Suggestion': 'Chicken',
            'Snack Suggestion': 'Yogurt'
        }
        
        # Regression models have their own internal preprocessing (15 features)
        # Pass raw DataFrame - each model will preprocess internally
        nutrition_df = pd.DataFrame([nutrition_profile])
        predictions = {
            'Daily Calorie Target': float(regression_models['Daily Calorie Target'].predict(nutrition_df)[0]),
            'Protein': float(regression_models['Protein'].predict(nutrition_df)[0]),
            'Carbohydrates': float(regression_models['Carbohydrates'].predict(nutrition_df)[0]),
            'Fat': float(regression_models['Fat'].predict(nutrition_df)[0])
        }
        
        # Create proper 20-feature vector for KMeans clustering
        numeric_features = np.array([[user_profile['age'], user_profile['height'], user_profile['weight']]])
        
        # One-hot encode categorical features
        gender_encoded = [1.0, 0.0] if user_profile['gender'] == 'Female' else [0.0, 1.0]
        
        activity_map = {'Sedentary': [1, 0, 0, 0], 'Lightly Active': [0, 1, 0, 0], 
                       'Moderately Active': [0, 0, 1, 0], 'Very Active': [0, 0, 0, 1]}
        activity_encoded = activity_map.get(user_profile['activity'], [0, 0, 1, 0])
        
        goal_map = {'Weight Loss': [1, 0, 0, 0], 'Maintenance': [0, 1, 0, 0], 
                   'Muscle Gain': [0, 0, 1, 0], 'Weight Maintenance': [0, 0, 0, 1]}
        goal_encoded = goal_map.get(user_profile['goal'], [0, 1, 0, 0])
        
        dietary_encoded = [1, 0, 0]  # Default: Omnivore
        
        # Combine all features: [Age, Height, Weight, Calories, Protein, Carbs, Fat, Gender(2), Activity(4), Goal(4), Dietary(3)]
        X_clustering = np.hstack([
            numeric_features.flatten(),
            [predictions['Daily Calorie Target'], predictions['Protein'], 
             predictions['Carbohydrates'], predictions['Fat']],
            gender_encoded,
            activity_encoded,
            goal_encoded,
            dietary_encoded
        ]).reshape(1, -1)
        
        cluster = int(kmeans_model.predict(X_clustering)[0])
        
        # 2. Health Analysis (Anomaly Detection)
        detector = HealthAnomalyDetector()
        # Only fit if dataset is available
        if df_nutrition is not None:
            detector.fit(df_nutrition)
        health_analysis = detector.detect_anomalies(user_profile)
        health_metrics = calculate_health_metrics(user_profile)
        
        # 3. Workout Plan (Exercise Recommendations)
        equipment = data.get('equipment', ['none', 'mat'])
        user_profile['equipment'] = equipment
        recommender = ExerciseRecommender()
        workout_plan = recommender.generate_workout_plan(user_profile)
        
        # 4. Cross-Feature Insights
        insights = generate_unified_insights(
            user_profile, predictions, health_analysis, 
            health_metrics, workout_plan
        )
        
        # 5. Smart Recommendations
        recommendations = generate_smart_recommendations(
            user_profile, predictions, health_analysis,
            health_metrics, workout_plan, cluster
        )
        
        # Convert numpy types for JSON serialization
        def convert_numpy_types(obj):
            if isinstance(obj, dict):
                return {k: convert_numpy_types(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_numpy_types(item) for item in obj]
            elif isinstance(obj, np.bool_):
                return bool(obj)
            elif isinstance(obj, (np.integer, np.floating)):
                return float(obj)
            return obj
        
        response = {
            'success': True,
            'profile': convert_numpy_types(user_profile),
            'nutrition': {
                'cluster': int(cluster),
                'recommendations': convert_numpy_types(predictions)
            },
            'health': {
                'analysis': convert_numpy_types(health_analysis),
                'metrics': convert_numpy_types(health_metrics)
            },
            'workout': {
                'summary': {
                    'frequency': workout_plan['frequency_per_week'],
                    'duration': workout_plan['total_weekly_duration_min'],
                    'calories': workout_plan['total_weekly_calories'],
                    'difficulty': workout_plan['difficulty']
                },
                'plan': convert_numpy_types(workout_plan)
            },
            'insights': convert_numpy_types(insights),
            'recommendations': convert_numpy_types(recommendations)
        }
        
        return jsonify(response)
        
    except Exception as e:
        print(f"Unified analysis error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

def generate_unified_insights(profile, nutrition, health, metrics, workout):
    """Generate cross-feature insights"""
    insights = []
    
    # Calorie balance insight
    recommended_cal = nutrition['Daily Calorie Target']
    actual_cal = profile['calories']
    cal_diff = actual_cal - recommended_cal
    
    if abs(cal_diff) > 300:
        if cal_diff > 0:
            insights.append({
                'type': 'warning',
                'category': 'nutrition',
                'title': 'Calorie Surplus Detected',
                'message': f"You're consuming {abs(cal_diff):.0f} cal/day more than recommended. Your workout burns {workout['avg_daily_calories']:.0f} cal/session.",
                'action': 'Increase workout frequency or reduce calorie intake'
            })
        else:
            insights.append({
                'type': 'warning',
                'category': 'nutrition',
                'title': 'Calorie Deficit Detected',
                'message': f"You're consuming {abs(cal_diff):.0f} cal/day less than recommended. Make sure you're fueling your {workout['frequency_per_week']} workouts/week.",
                'action': 'Consider increasing calorie intake to support training'
            })
    
    # Protein adequacy insight
    protein_per_kg = metrics.get('protein_per_kg', 0)
    if profile['goal'] == 'Muscle Gain' and protein_per_kg < 1.6:
        insights.append({
            'type': 'critical',
            'category': 'nutrition',
            'title': 'Insufficient Protein for Muscle Gain',
            'message': f"You're consuming {protein_per_kg:.1f}g/kg. For muscle gain, aim for 1.6-2.2g/kg ({profile['weight'] * 1.6:.0f}-{profile['weight'] * 2.2:.0f}g).",
            'action': 'Increase protein intake to support your strength training'
        })
    
    # Health-Workout alignment
    if health['severity'] in ['moderate_concerns', 'serious_concerns'] and workout['difficulty'] == 'hard':
        insights.append({
            'type': 'warning',
            'category': 'health',
            'title': 'Health-Workout Mismatch',
            'message': f"Your health score is {health['health_score']}/100, but your workout is rated '{workout['difficulty']}' difficulty.",
            'action': 'Consider reducing workout intensity until health improves'
        })
    
    # BMI-Activity insight
    bmi = profile['bmi']
    if bmi > 30 and workout['total_weekly_duration_min'] > 300:
        insights.append({
            'type': 'info',
            'category': 'fitness',
            'title': 'Gradual Progression Recommended',
            'message': f"With BMI of {bmi:.1f}, your {workout['total_weekly_duration_min']} min/week workout plan is ambitious.",
            'action': 'Start with 50-70% of planned duration and progress gradually'
        })
    
    # Positive reinforcement
    if health['health_score'] >= 85 and health['severity'] == 'healthy':
        insights.append({
            'type': 'success',
            'category': 'overall',
            'title': 'Excellent Health Profile!',
            'message': f"Health score: {health['health_score']}/100. Your nutrition and fitness plan are well-aligned.",
            'action': 'Maintain consistency and track progress weekly'
        })
    
    return insights

def generate_smart_recommendations(profile, nutrition, health, metrics, workout, cluster):
    """Generate smart cross-feature recommendations"""
    recommendations = []
    
    # Cluster-based recommendation
    cluster_profiles = {
        0: "Balanced Lifestyle",
        1: "Performance Focused",
        2: "Health Conscious",
        3: "Active Weight Manager"
    }
    
    recommendations.append({
        'category': 'profile',
        'title': f"You're in the '{cluster_profiles.get(cluster, 'Unique')}' Group",
        'items': [
            f"Similar users consume {nutrition['Daily Calorie Target']:.0f} cal/day",
            f"Typical macro split: {nutrition['Protein']:.0f}g protein, {nutrition['Carbohydrates']:.0f}g carbs, {nutrition['Fat']:.0f}g fat",
            f"Most train {workout['frequency_per_week']} days per week"
        ]
    })
    
    # Nutrition recommendations
    nutrition_items = []
    if profile['goal'] == 'Weight Loss':
        nutrition_items.append(f"Maintain calorie deficit: Target {nutrition['Daily Calorie Target']:.0f} cal/day")
        nutrition_items.append(f"High protein: {nutrition['Protein']:.0f}g/day preserves muscle during weight loss")
        nutrition_items.append("Meal timing: Eat protein within 2 hours of strength training")
    elif profile['goal'] == 'Muscle Gain':
        nutrition_items.append(f"Calorie surplus: Aim for {nutrition['Daily Calorie Target'] + 300:.0f} cal/day")
        nutrition_items.append(f"Protein priority: {nutrition['Protein']:.0f}g/day distributed across 4-5 meals")
        nutrition_items.append("Post-workout: Combine protein with carbs for optimal recovery")
    else:
        nutrition_items.append(f"Maintenance: {nutrition['Daily Calorie Target']:.0f} cal/day")
        nutrition_items.append("Balanced macros: 30% protein, 40% carbs, 30% fat")
        nutrition_items.append("Consistency: Track meals 5-6 days/week for best results")
    
    recommendations.append({
        'category': 'nutrition',
        'title': 'Personalized Nutrition Strategy',
        'items': nutrition_items
    })
    
    # Workout recommendations
    workout_items = [
        f"{workout['frequency_per_week']} workouts/week, {workout['avg_session_duration_min']:.0f} min/session",
        f"Weekly calorie burn: {workout['total_weekly_calories']:.0f} cal",
        f"Difficulty: {workout['difficulty'].title()} - appropriate for your profile"
    ]
    
    recommendations.append({
        'category': 'fitness',
        'title': 'Exercise Plan Highlights',
        'items': workout_items
    })
    
    # Health monitoring
    health_items = []
    if health['health_score'] < 70:
        health_items.append(f"Health score: {health['health_score']}/100 - needs attention")
        health_items.append("Schedule health check within 1-2 weeks")
        health_items.append("Monitor critical alerts daily")
    else:
        health_items.append(f"Health score: {health['health_score']}/100 - on track!")
        health_items.append("Weekly health check-ins recommended")
        health_items.append("Continue current nutrition and fitness habits")
    
    health_items.append(f"BMI: {metrics.get('bmi', 0):.1f} ({metrics.get('bmi_category', 'N/A')})")
    health_items.append(f"TDEE: {metrics.get('tdee', 0):.0f} cal/day")
    
    recommendations.append({
        'category': 'health',
        'title': 'Health Monitoring Plan',
        'items': health_items
    })
    
    # Integration tips
    integration_items = [
        "Use Food Scanner to track meals accurately",
        "Check Dashboard weekly to monitor nutrition trends",
        "Update Progress Tracker after each workout",
        "Run Health Check bi-weekly to catch issues early",
        "Adjust workout plan every 4-6 weeks for progression"
    ]
    
    recommendations.append({
        'category': 'integration',
        'title': 'How to Use This Platform',
        'items': integration_items
    })
    
    return recommendations

@app.route('/about')
def about():
    """
    About page
    """
    return render_template('about.html')

# ============================================
# Diabetes Risk Prediction Routes
# ============================================

@app.route('/diabetes')
def diabetes():
    """
    Diabetes risk prediction page
    """
    return render_template('diabetes.html')

@app.route('/workout-duration')
def workout_duration():
    """
    Workout duration prediction page
    """
    return render_template('workout_duration.html')

@app.route('/api/diabetes/predict', methods=['POST'])
def diabetes_predict():
    """
    Diabetes risk prediction API endpoint
    
    Request body:
    {
        "pregnancies": int,
        "glucose": float,
        "blood_pressure": float,
        "skin_thickness": float,
        "insulin": float,
        "bmi": float,
        "diabetes_pedigree_function": float,
        "age": int
    }
    
    Returns:
    {
        "success": bool,
        "prediction": int,
        "probability": float,
        "risk_level": str,
        "cluster": int,
        "cluster_name": str,
        "cluster_description": str,
        "confidence": str,
        "interpretation": str,
        "recommendations": list,
        "feature_contributions": dict
    }
    """
    try:
        if not DIABETES_PREDICTOR_AVAILABLE:
            return jsonify({
                'success': False,
                'error': 'Diabetes prediction models not available',
                'message': 'The diabetes risk prediction feature is currently unavailable. Please try again later.'
            }), 503
        
        # Get JSON data
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided',
                'message': 'Please provide patient data for prediction'
            }), 400
        
        # Validate required fields
        required_fields = [
            'pregnancies', 'glucose', 'blood_pressure', 'skin_thickness',
            'insulin', 'bmi', 'diabetes_pedigree_function', 'age'
        ]
        
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            return jsonify({
                'success': False,
                'error': 'Missing required fields',
                'missing_fields': missing_fields,
                'message': f'Please provide: {", ".join(missing_fields)}'
            }), 400
        
        # Validate data types and ranges
        try:
            data['pregnancies'] = int(data['pregnancies'])
            data['glucose'] = float(data['glucose'])
            data['blood_pressure'] = float(data['blood_pressure'])
            data['skin_thickness'] = float(data['skin_thickness'])
            data['insulin'] = float(data['insulin'])
            data['bmi'] = float(data['bmi'])
            data['diabetes_pedigree_function'] = float(data['diabetes_pedigree_function'])
            data['age'] = int(data['age'])
            
            # Basic validation
            if data['age'] < 1 or data['age'] > 120:
                raise ValueError("Age must be between 1 and 120")
            if data['pregnancies'] < 0:
                raise ValueError("Pregnancies cannot be negative")
            if data['glucose'] < 0 or data['glucose'] > 300:
                raise ValueError("Glucose must be between 0 and 300")
            if data['bmi'] < 0 or data['bmi'] > 70:
                raise ValueError("BMI must be between 0 and 70")
                
        except (ValueError, TypeError) as e:
            return jsonify({
                'success': False,
                'error': 'Invalid data format',
                'message': str(e)
            }), 400
        
        # Make prediction
        result = diabetes_predictor.predict(data)
        
        # Add success flag
        result['success'] = True
        
        # Get user from session or token (optional authentication)
        from backend.auth.auth import get_current_user
        current_user = get_current_user()
        user_id = current_user.get('user_id') if current_user else None
        
        # Save health check if user is logged in
        if user_id:
            try:
                from database.models import HealthCheck
                
                # Calculate health score (0-100, inverse of risk)
                probability = result.get('probability', 0.0)
                health_score = round((1 - probability) * 100, 1)
                
                health_check = HealthCheck(
                    user_id=user_id,
                    check_type='diabetes',
                    health_score=health_score,
                    risk_level=result.get('risk_level', 'Unknown'),
                    metrics={
                        'pregnancies': data['pregnancies'],
                        'glucose': data['glucose'],
                        'blood_pressure': data['blood_pressure'],
                        'skin_thickness': data['skin_thickness'],
                        'insulin': data['insulin'],
                        'bmi': data['bmi'],
                        'diabetes_pedigree_function': data['diabetes_pedigree_function'],
                        'age': data['age'],
                        'prediction': result.get('prediction'),
                        'probability': probability,
                        'cluster': result.get('cluster'),
                        'cluster_name': result.get('cluster_name')
                    },
                    recommendations=result.get('recommendations', [])
                )
                db.session.add(health_check)
                db.session.commit()
                
                result['saved'] = True
            except Exception as save_error:
                print(f"Failed to save health check: {save_error}")
                result['saved'] = False
        else:
            result['saved'] = False
        
        return jsonify(result), 200
        
    except Exception as e:
        import traceback
        print(f"❌ Error in diabetes prediction: {e}")
        print(traceback.format_exc())
        return jsonify({
            'success': False,
            'error': 'Prediction failed',
            'message': str(e)
        }), 500

@app.route('/api/diabetes/health', methods=['GET'])
def diabetes_health():
    """
    Health check endpoint for diabetes prediction service
    """
    return jsonify({
        'status': 'healthy' if DIABETES_PREDICTOR_AVAILABLE else 'unavailable',
        'service': 'diabetes-prediction',
        'models_loaded': DIABETES_PREDICTOR_AVAILABLE,
        'version': '1.0.0',
        'features': [
            'XGBoost Classification',
            'KMeans Clustering',
            'Risk Level Assessment',
            'Personalized Recommendations'
        ] if DIABETES_PREDICTOR_AVAILABLE else []
    }), 200 if DIABETES_PREDICTOR_AVAILABLE else 503

@app.route('/api/diabetes/info', methods=['GET'])
def diabetes_info():
    """
    Get information about the diabetes prediction models
    """
    if not DIABETES_PREDICTOR_AVAILABLE:
        return jsonify({
            'success': False,
            'error': 'Models not available'
        }), 503
    
    model_info = diabetes_predictor.get_model_info()
    return jsonify({
        'success': True,
        **model_info
    }), 200

# ============================================
# Workout Duration Prediction API
# ============================================

@app.route('/api/workout-duration/predict', methods=['POST'])
def workout_duration_predict():
    """
    Workout duration prediction API endpoint
    
    Request body:
    {
        "Sex": str ("Male" or "Female"),
        "Age": int,
        "Height": float,
        "Weight": float,
        "Hypertension": bool,
        "Diabetes": bool,
        "BMI": float,
        "Level": str ("Beginner", "Intermediate", "Expert"),
        "Fitness Goal": str ("Muscle Gain", "Weight Loss", "Improve Cardiovascular Health", "General Fitness"),
        "Fitness Type": str ("Cardio", "Strength", "Flexibility", "HIIT", "Yoga", "Sports", "Cross-Training"),
        "Exercises": int,
        "Equipment": str ("None", "Dumbbells", "Resistance Bands", "Cardio Machines", "Full Gym"),
        "Recommendation": str ("Low Impact", "Moderate", "High Intensity"),
        "burn_calories": float
    }
    
    Returns:
    {
        "success": bool,
        "predicted_duration": float,
        "confidence_level": str,
        "interpretation": str,
        "recommendations": list,
        "model_metadata": dict
    }
    """
    try:
        if not WORKOUT_DURATION_PREDICTOR_AVAILABLE:
            return jsonify({
                'success': False,
                'error': 'Workout duration prediction model not available',
                'message': 'The workout duration prediction feature is currently unavailable. Please try again later.'
            }), 503
        
        # Get JSON data
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided',
                'message': 'Please provide workout parameters for prediction'
            }), 400
        
        # Validate required fields
        required_fields = [
            'Sex', 'Age', 'Height', 'Weight', 'Hypertension', 'Diabetes',
            'BMI', 'Level', 'Fitness Goal', 'Fitness Type', 'Exercises',
            'Equipment', 'Recommendation', 'burn_calories'
        ]
        
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            return jsonify({
                'success': False,
                'error': 'Missing required fields',
                'missing_fields': missing_fields,
                'message': f'Please provide: {", ".join(missing_fields)}'
            }), 400
        
        # Make prediction
        result = workout_duration_predictor.predict(data)
        
        # Add success flag
        result['success'] = True
        
        # Get user from session or token (optional authentication)
        from backend.auth.auth import get_current_user
        current_user = get_current_user()
        user_id = current_user.get('user_id') if current_user else None
        
        # Save workout if user is logged in
        if user_id:
            try:
                from database.models import WorkoutHistory
                
                predicted_duration = result.get('predicted_duration', 0.0)
                
                workout_entry = WorkoutHistory(
                    user_id=user_id,
                    workout_type=data.get('Fitness Type', 'Unknown'),
                    duration=predicted_duration,
                    intensity=data.get('Level', 'Unknown'),
                    equipment={
                        'equipment': data.get('Equipment'),
                        'exercises': data.get('Exercises'),
                        'recommendation': data.get('Recommendation')
                    },
                    predicted_duration=predicted_duration,
                    calories_burned=data.get('burn_calories', 0.0)
                )
                db.session.add(workout_entry)
                db.session.commit()
                
                result['saved'] = True
            except Exception as save_error:
                print(f"Failed to save workout: {save_error}")
                result['saved'] = False
        else:
            result['saved'] = False
        
        return jsonify(result), 200
        
    except ValueError as e:
        return jsonify({
            'success': False,
            'error': 'Invalid input',
            'message': str(e)
        }), 400
    except Exception as e:
        import traceback
        print(f"❌ Error in workout duration prediction: {e}")
        print(traceback.format_exc())
        return jsonify({
            'success': False,
            'error': 'Prediction failed',
            'message': str(e)
        }), 500

@app.route('/api/workout-duration/health', methods=['GET'])
def workout_duration_health():
    """
    Health check endpoint for workout duration prediction service
    """
    return jsonify({
        'status': 'healthy' if WORKOUT_DURATION_PREDICTOR_AVAILABLE else 'unavailable',
        'service': 'workout-duration-prediction',
        'models_loaded': WORKOUT_DURATION_PREDICTOR_AVAILABLE,
        'version': '1.0.0',
        'features': [
            'RandomForest Regression',
            'Duration Prediction',
            'Confidence Assessment',
            'Personalized Recommendations'
        ] if WORKOUT_DURATION_PREDICTOR_AVAILABLE else []
    }), 200 if WORKOUT_DURATION_PREDICTOR_AVAILABLE else 503

@app.route('/api/workout-duration/info', methods=['GET'])
def workout_duration_info():
    """
    Get information about the workout duration prediction model
    """
    if not WORKOUT_DURATION_PREDICTOR_AVAILABLE:
        return jsonify({
            'success': False,
            'error': 'Model not available'
        }), 503
    
    model_info = workout_duration_predictor.get_model_info()
    return jsonify({
        'success': True,
        **model_info
    }), 200

# ============================================
# Error Handlers
# ============================================

@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', message='Page not found'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('error.html', message='Internal server error'), 500

# ============================================
# Main
# ============================================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🏋️ LIFE COACH PRO - WEB APP")
    print("="*60)
    print("📊 Models Loaded:", "✅ Yes" if MODELS_LOADED else "❌ No")
    print("🌐 Starting server...")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5001)
