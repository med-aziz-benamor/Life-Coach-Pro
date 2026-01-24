---
title: Life Coach Pro
emoji: 🏋️
colorFrom: blue
colorTo: purple
sdk: docker
pinned: false
license: mit
---

# 🏋️ Life Coach Pro Platform

## Professional AI-Powered Fitness & Nutrition Platform

A comprehensive, production-ready AI fitness coaching platform leveraging machine learning, computer vision, and fine-tuned language models to provide personalized health and fitness recommendations.

---

## 📁 Project Structure

```
AI_Fitness_Coach_Platform/
├── backend/                    # Backend services and APIs
│   ├── api/                   # Flask API application
│   │   ├── app.py            # Main Flask application
│   │   └── deployment/       # Deployment configurations
│   ├── ml_models/            # Machine learning modules
│   │   ├── anomaly_detector.py
│   │   ├── exercise_recommender.py
│   │   ├── image_recognition.py
│   │   ├── progress_tracker.py
│   │   └── dashboard.py
│   ├── utils/                # Utility functions
│   ├── config/               # Configuration files
│   └── requirements.txt      # Python dependencies
│
├── frontend/                  # Frontend web application
│   ├── static/               # Static assets
│   │   ├── css/             # Stylesheets
│   │   ├── js/              # JavaScript files
│   │   └── images/          # Image assets
│   └── templates/            # HTML templates
│       ├── index.html
│       ├── calculator.html
│       ├── chat.html
│       ├── scanner.html
│       ├── dashboard.html
│       ├── progress.html
│       ├── health_check.html
│       ├── workout.html
│       ├── my_hub.html
│       └── about.html
│
├── data/                      # Data storage
│   ├── raw/                  # Raw datasets
│   │   ├── nutrition_dataset_final_12k.csv
│   │   └── fitness_coach_dataset.jsonl
│   ├── processed/            # Processed data
│   │   └── clusters_K-Means.csv
│   └── models/               # Trained models
│       ├── *.pkl            # Scikit-learn models
│       ├── *.joblib         # Joblib serialized models
│       └── fine_tuned/      # Fine-tuned LLM models
│
├── notebooks/                 # Jupyter notebooks
│   ├── AI_Fitness_Coach_Pro(1).ipynb
│   ├── NoteBook_FineTuning.ipynb
│   └── nutrition_project.ipynb
│
├── tests/                     # Unit and integration tests
│   ├── test_anomaly_detector.py
│   ├── test_dashboard.py
│   ├── test_exercise_recommender.py
│   └── test_progress_tracker.py
│
├── scripts/                   # Utility scripts
│   └── check_datasets.py
│
├── docs/                      # Documentation
│   ├── README.md
│   ├── PROJECT_SUMMARY.md
│   ├── ROADMAP.md
│   ├── CHAT_INTEGRATION.md
│   ├── DASHBOARD_IMPLEMENTATION.md
│   ├── MODEL_INTEGRATION.md
│   ├── COLAB_SETUP.md
│   ├── COLAB_FIXES.md
│   └── COLAB_RUN_GUIDE.md
│
└── README.md                  # This file
```

---

## ✨ Features

### 🤖 AI-Powered Capabilities
- **Nutrition Calculator**: ML-based calorie and macro recommendations
- **AI Chat Coach**: Rule-based conversational fitness assistant
- **Food Scanner**: Computer vision food recognition (EfficientNet-B3 ImageNet)
- **Diabetes Risk Prediction**: XGBoost-based diabetes risk assessment with patient clustering
- **Smart Dashboard**: K-Means clustering for user segmentation
- **Progress Tracking**: Personalized fitness journey monitoring
- **Health Analysis**: Comprehensive health profile evaluation
- **Workout Planning**: Custom workout recommendations
- **My Hub**: Unified health and fitness insights

### 📊 Machine Learning Models
- **K-Means Clustering** (4 clusters, 20 features)
- **Regression Models** (Calorie, Protein, Carbs, Fat prediction)
- **Anomaly Detection** (Health profile validation)
- **Coherence Model** (Recommendation validation)
- **Image Recognition** (EfficientNet-B3, 81.6% accuracy)
- **Diabetes Prediction** (XGBoost + KMeans clustering, Pima Indians dataset)

### 💻 Technology Stack
- **Backend**: Flask 3.0.0, Python 3.14
- **ML/AI**: scikit-learn 1.8.0, PyTorch, timm
- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Data**: Pandas, NumPy
- **Vision**: OpenCV, PIL, EfficientNet-B3

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Virtual environment (recommended)
- 4GB+ RAM
- GPU optional (for faster food recognition)

### Installation

1. **Clone/Navigate to project**
```bash
cd AI_Fitness_Coach_Platform
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r backend/requirements.txt
```

4. **Run the application**
```bash
cd backend/api
python app.py
```

5. **Access the platform**
```
http://127.0.0.1:5001
```

---

## 📊 Dataset Information

### Nutrition Dataset
- **File**: `data/raw/nutrition_dataset_final_12k.csv`
- **Records**: 11,998 nutrition profiles
- **Features**: Age, Gender, Weight, Height, Activity Level, Fitness Goal, Dietary Preference, Nutritional values

### Clusters
- **File**: `data/processed/clusters_K-Means.csv`
- **Segments**: 4 user clusters for personalized recommendations

---

## 🧪 Testing

Run the test suite:
```bash
cd tests
python -m pytest test_*.py
```

Individual test files:
- `test_anomaly_detector.py` - Anomaly detection tests
- `test_dashboard.py` - Dashboard functionality tests
- `test_exercise_recommender.py` - Exercise recommendation tests
- `test_progress_tracker.py` - Progress tracking tests

---

## 📖 API Documentation

### Main Endpoints

#### Nutrition Calculator
```
POST /predict
Body: {age, gender, weight, height, activity_level, fitness_goal, dietary_preference}
Returns: Nutritional recommendations and cluster assignment
```

#### Food Scanner
```
POST /recognize
Body: {image: base64}
Returns: Food recognition results with confidence scores
```

#### Dashboard
```
POST /dashboard
Body: User profile data
Returns: Personalized dashboard with insights
```

#### My Hub (Unified Analysis)
```
POST /api/unified-analysis
Body: Complete user profile
Returns: Comprehensive health analysis, predictions, and recommendations
```

---

## 🎨 Frontend Pages

1. **Home** (`/`) - Landing page with feature overview
2. **Calculator** (`/calculator`) - Nutrition calculator interface
3. **AI Coach** (`/chat`) - Interactive chat coaching
4. **Food Scanner** (`/scanner`) - Image-based food recognition
5. **Dashboard** (`/dashboard`) - Analytics and insights
6. **Progress** (`/progress`) - Fitness journey tracking
7. **Health Check** (`/health-check`) - Comprehensive health analysis
8. **Workout** (`/workout`) - Workout planning and recommendations
9. **My Hub** (`/my-hub`) - Unified personal fitness hub
10. **About** (`/about`) - Platform information

---

## 🔧 Configuration

### Model Paths
Models are loaded from `data/models/`:
- `kmeans_segmentation_model.pkl` - User clustering
- `nutrition_regression_models.pkl` - Nutritional predictions
- `preprocess_pipeline.joblib` - Data preprocessing
- `coherence_model.pkl` - Recommendation validation

### Fine-Tuned Models
Located in `data/models/fine_tuned/fitness_coach_*/`
- LoRA adapters for specialized fitness coaching
- Tokenizer configurations
- Model checkpoints

---

## 📈 Performance Metrics

| Component | Metric | Value |
|-----------|--------|-------|
| K-Means | Clusters | 4 |
| Dataset | Profiles | 11,998 |
| Food Recognition | Accuracy | 81.6% |
| API Response | Avg Time | <500ms |
| Image Processing | Size | 300×300px |

---

## 🛠️ Development

### Project Philosophy
- **Modular Architecture**: Separated concerns (backend, frontend, data, models)
- **Clean Code**: Well-documented, maintainable codebase
- **Scalability**: Ready for production deployment
- **Testing**: Comprehensive test coverage
- **Documentation**: Extensive docs and inline comments

### Adding New Features
1. Create module in appropriate `backend/ml_models/` or `backend/utils/`
2. Add API endpoint in `backend/api/app.py`
3. Create frontend interface in `frontend/templates/`
4. Add tests in `tests/`
5. Update documentation in `docs/`

---

## 🐛 Troubleshooting

### Common Issues

**Port 5001 already in use**
```bash
lsof -ti:5001 | xargs kill -9
```

**Model loading errors**
- Ensure all `.pkl` and `.joblib` files are in `data/models/`
- Check scikit-learn version compatibility (1.8.0 recommended)

**Image recognition not working**
- Verify PyTorch and timm are installed
- Check image format (JPEG/PNG supported)

---

## 📝 License

MIT License - See LICENSE file for details

---

## 👥 Authors

**Mohammed Aziz Ben Amor & Mohamed Fedi Hamrouni**

---

## 📞 Support

For issues, questions, or contributions:
- Create an issue in the repository
- Check `docs/` for detailed documentation
- Review `notebooks/` for implementation examples

---

## 🎯 Roadmap

See `docs/ROADMAP.md` for:
- Upcoming features
- Performance improvements
- Integration plans
- Deployment strategies

---

**Built with ❤️ for health and fitness enthusiasts**
