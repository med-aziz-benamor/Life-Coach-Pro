"""
Upload model files to Hugging Face Hub
Run this script after: huggingface-cli login
"""
import os
from pathlib import Path
from huggingface_hub import HfApi

REPO_ID = "AzizBNA/life-coach-pro-models"

# Map local paths to HF Hub paths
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


def upload_models():
    """Upload models to Hugging Face Hub"""
    api = HfApi()
    
    print(f"🚀 Uploading models to {REPO_ID}")
    print(f"📊 Total files to upload: {len(MODEL_FILES)}\n")
    
    uploaded = 0
    skipped = 0
    errors = []
    
    for local_path, hub_path in MODEL_FILES.items():
        if not os.path.exists(local_path):
            print(f"⚠️  Skipping (not found): {local_path}")
            skipped += 1
            continue
        
        file_size = os.path.getsize(local_path) / (1024 * 1024)  # MB
        
        try:
            print(f"⬆️  Uploading: {local_path} ({file_size:.2f} MB)")
            api.upload_file(
                path_or_fileobj=local_path,
                path_in_repo=hub_path,
                repo_id=REPO_ID,
                repo_type="model"
            )
            uploaded += 1
            print(f"   ✅ Uploaded to: {hub_path}\n")
            
        except Exception as e:
            error_msg = f"{local_path}: {str(e)}"
            errors.append(error_msg)
            print(f"   ❌ Error: {e}\n")
    
    # Summary
    print("\n" + "="*60)
    print(f"📊 Upload Summary:")
    print(f"   ✅ Uploaded: {uploaded}")
    print(f"   ⚠️  Skipped: {skipped}")
    print(f"   ❌ Errors: {len(errors)}")
    print("="*60)
    
    if errors:
        print("\n❌ Errors encountered:")
        for error in errors:
            print(f"   - {error}")
    
    if uploaded > 0:
        print(f"\n✅ Successfully uploaded {uploaded} model files!")
        print(f"🔗 View at: https://huggingface.co/{REPO_ID}")
    
    return uploaded, skipped, len(errors)


if __name__ == "__main__":
    print("Make sure you've run: huggingface-cli login\n")
    upload_models()
