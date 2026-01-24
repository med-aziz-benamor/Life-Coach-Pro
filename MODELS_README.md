# Large Model Files - Excluded from Git

The following files are excluded from the repository due to size constraints on Hugging Face Spaces:

## Excluded Files:
- `data/models/` - All trained model files
- `backend/api/deployment/faiss_index.index` (18MB)
- `backend/api/deployment/nutrition_docs.pkl`
- `data/models/workout_duration/random_forest_model.pkl`
- `data/models/fine_tuned/` - LoRA adapter models

## How to Use in Deployment:

These files will be automatically created/downloaded when the app starts, or you can:

1. Upload models to Hugging Face Model Hub
2. Download at runtime using the `download_models.sh` script
3. Use smaller model alternatives

## For Local Development:

Models are already present in your local copy and will work normally.
