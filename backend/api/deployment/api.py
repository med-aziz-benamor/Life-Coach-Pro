
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
from peft import PeftModel
from sentence_transformers import SentenceTransformer
import faiss
import pickle
import numpy as np
import joblib
import os

app = FastAPI(
    title="Life Coach Pro API",
    description="Advanced AI-powered personalized fitness coaching",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables for models
llm_pipeline = None
embedding_model = None
vector_index = None
nutrition_docs = None
coherence_model = None

@app.on_event("startup")
async def load_models():
    """Load all models on startup"""
    global llm_pipeline, embedding_model, vector_index, nutrition_docs, coherence_model

    print("Loading models...")

    # Load LLM
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained("./models/fitness_coach_final")
    model = AutoModelForCausalLM.from_pretrained(
        "./models/fitness_coach_final",
        device_map="auto",
        torch_dtype=torch.float16 if device == "cuda" else torch.float32
    )
    llm_pipeline = pipeline(
        "text-generation",
        model=model,
        tokenizer=tokenizer,
        device=0 if device == "cuda" else -1 # Specify device for pipeline if GPU is available
    )

    # Load embedding model
    with open("./deployment/embedding_model.txt", 'r') as f:
        embed_name = f.read().strip()
    embedding_model = SentenceTransformer(embed_name, device=device)

    # Load FAISS index
    vector_index = faiss.read_index("./deployment/faiss_index.index")
    # No need for gpu_to_cpu or cpu_to_gpu since it's handled by device_map in model loading
    # and we specifically installed faiss-cpu to avoid GPU-specific faiss errors.

    # Load documents
    with open("./deployment/nutrition_docs.pkl", 'rb') as f:
        nutrition_docs = pickle.load(f)

    # Load coherence model (optional)
    try:
        coherence_model = joblib.load("./deployment/coherence_model.pkl")
    except Exception as e:
        print(f"⚠️ Could not load coherence model: {e}. Proceeding without it.")
        coherence_model = None

    print("✅ All models loaded!")

class ChatRequest(BaseModel):
    message: str = Field(..., description="User message/query")
    use_rag: bool = Field(True, description="Use RAG for context")
    max_tokens: int = Field(150, ge=50, le=500, description="Max response length")
    temperature: float = Field(0.7, ge=0.1, le=2.0, description="Generation temperature")

class ChatResponse(BaseModel):
    response: str
    used_rag: bool
    confidence: Optional[float] = None

@app.get("/")
def root():
    return {
        "service": "Life Coach Pro API",
        "version": "2.0.0",
        "status": "online",
        "endpoints": {
            "chat": "/chat",
            "health": "/health"
        }
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint with RAG"""
    try:
        # Retrieve context if RAG enabled
        if request.use_rag:
            query_emb = embedding_model.encode([request.message], convert_to_numpy=True).astype('float32')
            distances, indices = vector_index.search(query_emb, 3)

            context = "\n\n".join([
                f"Similar Profile:\n{nutrition_docs[idx]['content'][:200]}..."
                for idx in indices[0]
            ])

            prompt = f"""You are an expert Life Coach Pro.

{context}

User: {request.message}

Assistant:"""
        else:
            prompt = f"User: {request.message}\n\nAssistant:"

        # Generate response
        output = llm_pipeline(
            prompt,
            max_new_tokens=request.max_tokens,
            do_sample=True,
            temperature=request.temperature,
            top_p=0.9,
            repetition_penalty=1.1
        )[0]['generated_text']

        response = output.split("Assistant:")[-1].strip()

        return ChatResponse(
            response=response,
            used_rag=request.use_rag,
            confidence=0.95
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "models_loaded": llm_pipeline is not None,
        "gpu_available": torch.cuda.is_available()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
