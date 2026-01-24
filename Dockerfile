# AI Fitness Coach Platform - Backend Dockerfile
# Multi-stage build for optimized production image

# ========================================
# Stage 1: Builder
# ========================================
FROM python:3.10-slim as builder

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY backend/requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# ========================================
# Stage 2: Runtime
# ========================================
FROM python:3.10-slim

WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app

# Copy Python dependencies from builder
COPY --from=builder /root/.local /home/appuser/.local

# Copy application code
COPY --chown=appuser:appuser backend/ ./backend/
COPY --chown=appuser:appuser frontend/ ./frontend/
COPY --chown=appuser:appuser download_models.py ./

# Create necessary directories (including data/ for runtime model downloads)
RUN mkdir -p logs uploads backend/database data/models && \
    chown -R appuser:appuser logs uploads backend/database data

# Create a default .env file (HF Spaces uses environment variables from settings)
RUN echo "FLASK_ENV=production" > .env && chown appuser:appuser .env

# Switch to non-root user
USER appuser

# Add local Python packages to PATH
ENV PATH=/home/appuser/.local/bin:$PATH
ENV PYTHONPATH=/app:$PYTHONPATH

# Expose port (7860 for Hugging Face Spaces, 5001 for local)
EXPOSE 7860
EXPOSE 5001

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:7860/').raise_for_status()" || exit 1

# Run application (HF Spaces uses port 7860 by default)
# Download models first, then start the app
CMD python download_models.py && gunicorn -w 4 -b 0.0.0.0:7860 --timeout 120 backend.api.app:app
