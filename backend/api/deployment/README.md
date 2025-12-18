# AI Fitness Coach API - Deployment Guide

## Quick Start

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Start the API server:
```bash
python api.py
```

3. Access the API:
- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

## API Endpoints

### POST /chat
Send a message to the AI Fitness Coach

Request:
```json
{
  "message": "I want to build muscle, what should I eat?",
  "use_rag": true,
  "max_tokens": 150,
  "temperature": 0.7
}
```

Response:
```json
{
  "response": "For muscle building, focus on...",
  "used_rag": true,
  "confidence": 0.95
}
```

## Docker Deployment

```bash
docker build -t ai-fitness-coach .
docker run -p 8000:8000 --gpus all ai-fitness-coach
```

## Cloud Deployment (Recommended)

- **Google Cloud Run**: For serverless deployment
- **AWS SageMaker**: For production ML inference
- **Azure ML**: For enterprise deployment