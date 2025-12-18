"""
Download ML models from Hugging Face Hub at runtime
This script downloads necessary model files when the app starts
"""
import os
from pathlib import Path
from huggingface_hub import hf_hub_download

# Model repository on Hugging Face (you'll create this)
REPO_ID = "AzizBNA/life-coach-pro-models"

# Define all model files to download
MODEL_FILES = {
    # Backend API deployment models
    "backend/api/deployment/nutrition_docs.pkl": "deployment/nutrition_docs.pkl",
    "backend/api/deployment/kmeans_segmentation_model.pkl": "deployment/kmeans_segmentation_model.pkl",
    "backend/api/deployment/coherence_model.pkl": "deployment/coherence_model.pkl",
    "backend/api/deployment/preprocess_pipeline.joblib": "deployment/preprocess_pipeline.joblib",
    "backend/api/deployment/faiss_index.index": "deployment/faiss_index.index",
    
    # Data models
    "data/models/feature_names.joblib": "models/feature_names.joblib",
    "data/models/feature_names_reduced.joblib": "models/feature_names_reduced.joblib",
    "data/models/preprocess_pipeline.joblib": "models/preprocess_pipeline.joblib",
    "data/models/nutrition_regression_models.pkl": "models/nutrition_regression_models.pkl",
    "data/models/kmeans_segmentation_model.pkl": "models/kmeans_segmentation_model.pkl",
    "data/models/coherence_model.pkl": "models/coherence_model.pkl",
    
    # Fine-tuned models
    "data/models/fine_tuned/fitness_coach_final/adapter_model.safetensors": "fine_tuned/adapter_model.safetensors",
    "data/models/fine_tuned/preprocess_pipeline.joblib": "fine_tuned/preprocess_pipeline.joblib",
    "data/models/fine_tuned/nutrition_regression_models.pkl": "fine_tuned/nutrition_regression_models.pkl",
    "data/models/fine_tuned/kmeans_segmentation_model.pkl": "fine_tuned/kmeans_segmentation_model.pkl",
    "data/models/fine_tuned/coherence_model.pkl": "fine_tuned/coherence_model.pkl",
    
    # Workout models
    "data/models/workout_duration/random_forest_model.pkl": "workout/random_forest_model.pkl",
    "data/models/workout_duration/feature_names.pkl": "workout/feature_names.pkl",
    
    # Diabetes models
    "data/models/diabetes/scaler.pkl": "diabetes/scaler.pkl",
    "data/models/diabetes/kmeans_model.pkl": "diabetes/kmeans_model.pkl",
    "data/models/diabetes/xgboost_model.pkl": "diabetes/xgboost_model.pkl",
    
    # Dataset (for anomaly detection training)
    "data/raw/nutrition_dataset_final_12k.csv": "datasets/nutrition_dataset_final_12k.csv",
}


def download_models():
    """Download all required models from HF Hub"""
    print("🔄 Checking and downloading models from Hugging Face Hub...")
    
    # Ensure we're in the app root directory
    app_root = Path(__file__).parent.absolute()
    os.chdir(app_root)
    print(f"📂 Working directory: {os.getcwd()}")
    
    # Get token from environment (for private repos)
    token = os.environ.get("HF_TOKEN")
    if token:
        print("✅ Using authentication token")
    
    downloaded = 0
    skipped = 0
    
    for local_path, hub_path in MODEL_FILES.items():
        # Create directory if it doesn't exist
        local_file = Path(local_path)
        local_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Skip if file already exists
        if local_file.exists():
            print(f"✓ Already exists: {local_path}")
            skipped += 1
            continue
        
        try:
            # Download from HF Hub (downloads to cache first)
            print(f"⬇️  Downloading: {hub_path} -> {local_path}")
            downloaded_path = hf_hub_download(
                repo_id=REPO_ID,
                filename=hub_path,
                token=token
            )
            
            # Copy from cache to target location
            import shutil
            shutil.copy2(downloaded_path, local_file)
            downloaded += 1
            print(f"✅ Downloaded and copied to: {local_path}")
            
        except Exception as e:
            print(f"⚠️  Warning: Could not download {hub_path}: {e}")
            print(f"   The app will continue but this feature may not work.")
    
    print(f"\n📊 Summary: {downloaded} downloaded, {skipped} skipped")
    print("✅ Model download complete!\n")
    
    # Verify critical files exist
    print("🔍 Verifying downloaded files...")
    critical_files = [
        "data/models/diabetes/xgboost_model.pkl",
        "data/models/diabetes/kmeans_model.pkl",
        "data/models/diabetes/scaler.pkl",
        "data/models/workout_duration/random_forest_model.pkl"
    ]
    
    for file_path in critical_files:
        full_path = Path(file_path)
        abs_path = full_path.absolute()
        if full_path.exists():
            print(f"  ✅ {file_path} (absolute: {abs_path})")
        else:
            print(f"  ❌ {file_path} NOT FOUND (checked: {abs_path})")
    
    # List what's actually in the directories
    print("\n📁 Actual directory contents:")
    dirs_to_check = ["data/models/diabetes", "data/models/workout_duration"]
    for dir_path in dirs_to_check:
        p = Path(dir_path)
        if p.exists():
            files = list(p.iterdir())
            print(f"  {dir_path}: {len(files)} files")
            for f in files:
                print(f"    - {f.name}")
        else:
            print(f"  {dir_path}: DIRECTORY NOT FOUND")


if __name__ == "__main__":
    download_models()
