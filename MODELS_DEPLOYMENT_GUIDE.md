# 📦 Deploying Models to Hugging Face Hub

## Step 1: Create a Model Repository on Hugging Face

1. Go to https://huggingface.co/new
2. Click "Create a Model"
3. Repository name: `life-coach-pro-models`
4. Set to **Private** (recommended for your models)
5. Click "Create Model Repository"

Your repository URL will be: `https://huggingface.co/AzizBNA/life-coach-pro-models`

## Step 2: Install HF CLI and Login

```bash
# Install huggingface-hub
pip install huggingface-hub

# Login to Hugging Face (you'll need your access token)
huggingface-cli login
```

Get your access token from: https://huggingface.co/settings/tokens

## Step 3: Upload Models

We'll organize the models in a clean structure on HF Hub:

```bash
cd "/Users/azizbna/Documents/4 ArcTic13/ML Appliqué/3eme_Validation_ML_Test_org/Mohammed_Aziz_Ben_Amor & Mohamed_Fedi_Hamrouni/AI_Fitness_Coach_Platform"

# Create a temporary directory for organized models
mkdir -p hf_models/{deployment,models,fine_tuned,workout,diabetes}

# Copy backend deployment models
cp backend/api/deployment/nutrition_docs.pkl hf_models/deployment/
cp backend/api/deployment/kmeans_segmentation_model.pkl hf_models/deployment/
cp backend/api/deployment/coherence_model.pkl hf_models/deployment/
cp backend/api/deployment/preprocess_pipeline.joblib hf_models/deployment/
cp backend/api/deployment/faiss_index.index hf_models/deployment/

# Copy data models
cp data/models/feature_names.joblib hf_models/models/
cp data/models/feature_names_reduced.joblib hf_models/models/
cp data/models/preprocess_pipeline.joblib hf_models/models/
cp data/models/nutrition_regression_models.pkl hf_models/models/
cp data/models/kmeans_segmentation_model.pkl hf_models/models/
cp data/models/coherence_model.pkl hf_models/models/

# Copy fine-tuned models
cp data/models/fine_tuned/fitness_coach_final/adapter_model.safetensors hf_models/fine_tuned/
cp data/models/fine_tuned/preprocess_pipeline.joblib hf_models/fine_tuned/
cp data/models/fine_tuned/nutrition_regression_models.pkl hf_models/fine_tuned/
cp data/models/fine_tuned/kmeans_segmentation_model.pkl hf_models/fine_tuned/
cp data/models/fine_tuned/coherence_model.pkl hf_models/fine_tuned/

# Copy workout models
cp data/models/workout_duration/random_forest_model.pkl hf_models/workout/
cp data/models/workout_duration/feature_names.pkl hf_models/workout/

# Copy diabetes models
cp data/models/diabetes/scaler.pkl hf_models/diabetes/
cp data/models/diabetes/kmeans_model.pkl hf_models/diabetes/
cp data/models/diabetes/xgboost_model.pkl hf_models/diabetes/
```

## Step 4: Upload to Hugging Face Hub

```bash
# Upload all models at once
huggingface-cli upload AzizBNA/life-coach-pro-models ./hf_models --repo-type=model
```

Or upload using Python:

```python
from huggingface_hub import HfApi
api = HfApi()

# Upload the entire folder
api.upload_folder(
    folder_path="./hf_models",
    repo_id="AzizBNA/life-coach-pro-models",
    repo_type="model"
)
```

## Step 5: Commit and Push Updated Code

```bash
git add download_models.py backend/requirements.txt Dockerfile
git commit -m "Add model downloading from HF Hub at startup"
git push hf hf-deploy:main
```

## Step 6: Verify Deployment

After the Space rebuilds:
1. Check the build logs - you should see "🔄 Checking and downloading models..."
2. Models will download on first run (may take a few minutes)
3. Subsequent starts will be faster (models are cached)

## Alternative: Quick Upload Script

Run this Python script to upload models automatically:

```python
from huggingface_hub import HfApi
import os

api = HfApi()
repo_id = "AzizBNA/life-coach-pro-models"

# Upload each file
files_to_upload = {
    "backend/api/deployment/faiss_index.index": "deployment/faiss_index.index",
    # Add more files as needed...
}

for local_path, hub_path in files_to_upload.items():
    if os.path.exists(local_path):
        print(f"Uploading {local_path}...")
        api.upload_file(
            path_or_fileobj=local_path,
            path_in_repo=hub_path,
            repo_id=repo_id,
            repo_type="model"
        )
```

## Notes

- **First deployment** will take longer as models download
- **Subsequent restarts** use cached models (fast)
- Models are stored in `.cache/` directory in the Space
- If a model file is missing, the app will log a warning but continue running
- You can make the model repo public later if you want to share
