"""
Quick fix: Upload the nutrition dataset to Hugging Face Hub
This resolves the My Hub TypeError

NOTE: If you don't have the dataset file locally, you can skip this step.
The code fix already handles missing datasets gracefully.
"""
import os
from pathlib import Path
from huggingface_hub import HfApi

REPO_ID = "AzizBNA/life-coach-pro-models"

def upload_dataset():
    """Upload nutrition dataset to fix My Hub feature"""
    api = HfApi()
    
    local_path = "data/raw/nutrition_dataset_final_12k.csv"
    hub_path = "datasets/nutrition_dataset_final_12k.csv"
    
    if not os.path.exists(local_path):
        print(f"⚠️  Dataset file not found: {local_path}")
        print("   This is OK - the code now works without it!")
        print("\n✅ The My Hub feature will work with rule-based detection only.")
        print("   No upload needed. Just deploy the code changes.")
        return True  # Not an error - feature works without dataset
    
    file_size = os.path.getsize(local_path) / (1024 * 1024)  # MB
    
    try:
        print(f"🚀 Uploading dataset to {REPO_ID}")
        print(f"📊 File: {local_path} ({file_size:.2f} MB)")
        print(f"⬆️  Uploading...")
        
        api.upload_file(
            path_or_fileobj=local_path,
            path_in_repo=hub_path,
            repo_id=REPO_ID,
            repo_type="model"
        )
        
        print(f"✅ Successfully uploaded!")
        print(f"🔗 View at: https://huggingface.co/{REPO_ID}/blob/main/{hub_path}")
        print("\n✨ After uploading, redeploy your Hugging Face Space to download the new file.")
        return True
        
    except Exception as e:
        print(f"❌ Upload failed: {e}")
        return False


if __name__ == "__main__":
    print("="*60)
    print("Fix My Hub Feature - Upload Nutrition Dataset")
    print("="*60 + "\n")
    
    upload_dataset()
