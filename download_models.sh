#!/bin/bash
# Download ML models from cloud storage on deployment

echo "📦 Downloading ML models..."

# Create models directory if it doesn't exist
mkdir -p data/models

# Option 1: Download from Google Drive (you'll need to upload your models there)
# gdown --id YOUR_FILE_ID -O data/models/model.pkl

# Option 2: Download from Hugging Face
# huggingface-cli download your-username/your-model-repo --local-dir data/models/

# Option 3: Download from S3/DigitalOcean Spaces
# aws s3 cp s3://your-bucket/models/ data/models/ --recursive

echo "✅ Models downloaded successfully"
