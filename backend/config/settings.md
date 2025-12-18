# Configuration Settings

## Environment Variables

```bash
# Flask Configuration
FLASK_APP=app.py
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-secret-key-here

# Server Configuration
HOST=0.0.0.0
PORT=5001

# Model Paths
MODEL_DIR=../../data/models
DATA_DIR=../../data/raw

# ML Model Files
KMEANS_MODEL=kmeans_segmentation_model.pkl
REGRESSION_MODELS=nutrition_regression_models.pkl
PREPROCESSING_PIPELINE=preprocess_pipeline.joblib
COHERENCE_MODEL=coherence_model.pkl

# Dataset Files
NUTRITION_DATASET=nutrition_dataset_final_12k.csv
FITNESS_DATASET=fitness_coach_dataset.jsonl
CLUSTERS_DATA=clusters_K-Means.csv

# Image Recognition
IMAGE_MODEL=efficientnet_b3
IMAGE_SIZE=300
CONFIDENCE_THRESHOLD_LOW=0.03
CONFIDENCE_THRESHOLD_MODERATE=0.08

# API Settings
MAX_CONTENT_LENGTH=16777216  # 16MB
UPLOAD_FOLDER=uploads/
ALLOWED_EXTENSIONS=jpg,jpeg,png,gif
```

## Model Configuration

### K-Means Clustering
- **Clusters**: 4
- **Features**: 20 (3 numeric + 4 nutrition + 13 one-hot encoded)
- **Purpose**: User segmentation for personalized recommendations

### Regression Models
- **Daily Calorie Target**: Pipeline with 15-feature ColumnTransformer
- **Protein**: Pipeline with 15-feature ColumnTransformer
- **Carbohydrates**: Pipeline with 15-feature ColumnTransformer
- **Fat**: Pipeline with 15-feature ColumnTransformer

### Image Recognition
- **Model**: EfficientNet-B3 (ImageNet pre-trained)
- **Input Size**: 300×300 pixels
- **Classes**: 1000 (ImageNet categories)
- **Accuracy**: 81.6%

## Database Configuration (Future)

```python
# PostgreSQL (Production)
DATABASE_URL=postgresql://user:password@localhost:5432/fitness_coach

# SQLite (Development)
DATABASE_URL=sqlite:///fitness_coach.db
```

## Logging Configuration

```python
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
LOG_FORMAT='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_MAX_BYTES=10485760  # 10MB
LOG_BACKUP_COUNT=5
```

## Security Settings

```python
# CORS Configuration
CORS_ORIGINS=['http://localhost:3000', 'http://127.0.0.1:5001']

# Session Configuration
SESSION_COOKIE_SECURE=True
SESSION_COOKIE_HTTPONLY=True
SESSION_COOKIE_SAMESITE='Lax'

# Rate Limiting
RATELIMIT_ENABLED=True
RATELIMIT_DEFAULT='100/hour'
```

## Performance Settings

```python
# Caching
CACHE_TYPE='simple'
CACHE_DEFAULT_TIMEOUT=300

# Threading
THREADED=True
PROCESSES=1

# Request Timeout
REQUEST_TIMEOUT=30  # seconds
```
