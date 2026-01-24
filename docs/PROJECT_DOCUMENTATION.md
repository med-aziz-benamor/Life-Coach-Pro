# AI Fitness Coach Platform — Comprehensive Project Documentation

Date: 2025-12-18

## Executive Summary

AI Fitness Coach Platform (a.k.a. Life Coach Pro) is a production-oriented web application that delivers personalized fitness and nutrition guidance using classical ML, computer vision, and fine-tuned LLM components. The platform combines:
- Flask backend with SQLAlchemy persistence and modular blueprints
- A rich frontend (HTML/CSS/JS) featuring calculators, dashboards, scanners, and multilingual support
- Trained models for nutrition regression, user clustering, coherence checking, diabetes risk prediction, and workout duration prediction
- Optional LLM chat with LoRA fine-tuning and RAG via FAISS
- Containerization and deployment assets (Dockerfile, docker-compose, Railway, Render, Hugging Face Spaces)

This document consolidates architecture, technologies, endpoints, data models, model integrations, deployment workflows, and maintenance considerations.

---

## Architecture Overview

### High-Level Components
- Backend: Flask app ([backend/api/app.py]), modular blueprints for auth and data routes ([backend/api/routes/*]).
- Persistence: SQLAlchemy ORM models ([backend/database/models.py]) with default SQLite; docker-compose provides Postgres and Redis.
- ML/AI:
  - Nutrition regression + KMeans segmentation + coherence model (joblib/pickle in [data/models]).
  - Diabetes risk predictor (XGBoost + KMeans + StandardScaler) in [data/models/diabetes].
  - Workout duration predictor (RandomForest) in [data/models/workout_duration].
  - Image recognition (EfficientNet/timm) via [backend/ml_models/image_recognition.py].
  - LLM chat (TinyLlama base + LoRA adapter) with optional RAG (FAISS + SentenceTransformers) in [backend/api/deployment].
- Frontend: HTML templates in [frontend/templates], static assets in [frontend/static] (CSS/JS, themes, translations).
- Orchestration: Dockerfile, docker-compose.yml, health checks, optional Nginx reverse proxy.
- Model distribution: Runtime downloads from Hugging Face Hub via [download_models.py].

### Data Flow
1. User interacts with UI pages (calculator, chat, scanner, dashboard). Requests hit Flask routes.
2. Backend validates input, invokes ML pipelines (regression, clustering, coherence, CV, risk models), and returns JSON/HTML.
3. For authenticated features, data is persisted via SQLAlchemy models (nutrition/workout histories, health checks, scans, chat logs).
4. Optional LLM/RAG: Lazy-loaded on first chat use; embeddings + FAISS index support domain knowledge.

---

## Technology Stack

Defined in [backend/requirements.txt]:
- Web: Flask 3.0.0, Werkzeug 3.0.1, Flask-SQLAlchemy 3.1.1, PyJWT 2.10.1
- ML: scikit-learn (>=1.3), pandas (>=2.0), numpy (>=1.24), joblib (>=1.3), xgboost (>=2.0)
- Visualization: plotly (>=5.17)
- LLM: torch (>=2.0), transformers (>=4.36), accelerate (>=1.0), sentence-transformers (>=2.2), faiss-cpu (>=1.7.4), peft (>=0.7), huggingface-hub (>=0.20)
- Vision: timm (>=0.9), Pillow (>=10), torchvision (>=0.15)
- Ops: gunicorn 21.2.0, python-dotenv 1.0.0

Frontend stack:
- HTML5 templates, CSS3 (themes, responsive), JavaScript (ES6+) modules under [frontend/static/js].
- i18n JSON dictionaries in [frontend/static/translations] (en, fr, ar).

Infrastructure & Deployment:
- Docker (multi-stage), docker-compose (Postgres, Redis, Backend, optional Nginx), Railway, Render, Hugging Face Spaces.

---

## Directory Structure (Key)

- backend/
  - api/
    - app.py: Main Flask application, template/static binding, model loading, routes.
    - deployment/: RAG artifacts (FAISS index, nutrition docs, embed model name).
    - routes/
      - auth_routes.py: `/api/auth/*` endpoints (register/login/logout/profile/change-password).
      - data_routes.py: `/api/data/*` endpoints (nutrition/workout histories, stats, health-checks, food-scan, chat).
  - auth/: JWT/session helpers and validators ([backend/auth/auth.py]).
  - database/: SQLAlchemy models and `init_db()` ([backend/database/models.py]).
  - ml_models/: ML modules (diabetes_predictor, workout_duration_predictor, image_recognition, etc.).
- frontend/
  - templates/: Pages (home, calculator, chat, scanner, dashboard, progress, my-dashboard, profile, health_check, workout, my_hub, diabetes, workout_duration, about).
  - static/: CSS, JS, translations.
- data/
  - models/: ML artifacts; fine_tuned/ LoRA adapters; workout_duration/; diabetes/.
- docs/: Documentation.
- Dockerfile, docker-compose.yml, download_models.py, upload_models.py, start.sh.
- tests/: Unit/integration tests across ML modules.

---

## Backend Application Details

### Flask App Configuration ([backend/api/app.py])
- Template dir: `frontend/templates`; Static dir: `frontend/static`.
- Secret key: `app.secret_key = 'ai_fitness_coach_secret_key_2024'` (change in production).
- Database: `SQLALCHEMY_DATABASE_URI = 'sqlite:///ai_fitness_coach.db'` (default). Note: docker-compose sets `DATABASE_URL`, but app.py currently does not read it; to use Postgres, update config to read env var.
- Sessions: Filesystem; `PERMANENT_SESSION_LIFETIME = 86400` (24h).
- Blueprints: `auth_bp`, `data_bp` registered.
- Health & pages: Routes for `/`, `/login`, `/register`, `/calculator`, `/chat`, `/scanner`, `/results`, `/dashboard`, `/my-dashboard`, `/profile`, `/progress`, `/health-check`, `/workout`, `/my-hub`, `/about`, `/diabetes`, `/workout-duration`.

### Model Loading
- On startup: loads `kmeans_segmentation_model.pkl`, `coherence_model.pkl`, `preprocess_pipeline.joblib`, `nutrition_regression_models.pkl` from [data/models].
- Dataset reference: optional `data/raw/nutrition_dataset_final_12k.csv`.
- LLM lazy-loading (`load_llm_models()`):
  - Base: TinyLlama/TinyLlama-1.1B-Chat-v1.0 via `transformers`.
  - LoRA adapter from `data/models/fine_tuned/models/fitness_coach_final`.
  - Embedding model: name read from `backend/api/deployment/embedding_model.txt`.
  - FAISS index: `backend/api/deployment/faiss_index.index`; docs: `nutrition_docs.pkl`.
- Image recognition: initialized via `backend/ml_models/image_recognition.py` (timm/Pillow/torchvision).
- Diabetes predictor: `backend/ml_models/diabetes_predictor.py` with artifacts under `data/models/diabetes`.
- Workout duration predictor: `backend/ml_models/workout_duration_predictor.py`.

### Core Helpers
- `predict_nutrition_plan(user_data)`: returns regression targets (Daily Calories, Protein, Carbs, Fat).
- `get_user_cluster(user_data)`: builds 20-feature vector ([Age, Height, Weight, macro targets, one-hot gender/activity/goal/diet]) → KMeans cluster.
- `validate_coherence(user_data, predictions)`: uses `coherence_model` to assert recommendation consistency.
- `create_nutrition_chart(predictions)`: Plotly pie chart for macro distribution.
- `get_cluster_insights(cluster_id)`: human-readable segment descriptors.

---

## Persistence & Auth

### SQLAlchemy Models ([backend/database/models.py])
- `User`: email/username/password_hash, `is_active`, timestamps; `set_password()`/`check_password()`; relationships to profile and histories.
- `UserProfile`: age/gender/height/weight, activity level, goals, diet type, allergies, diabetes risk, BMI, daily targets; timestamps.
- `NutritionHistory`: per-day macros and meal metadata; cluster assignment.
- `WorkoutHistory`: duration, intensity, calories, equipment, predicted vs actual, notes.
- `HealthCheck`: type (diabetes/anomaly/general), health score, risk level, metrics, recommendations, anomaly flags.
- `FoodScan`: image path, predicted food, confidence, nutrition macros, alternatives.
- `ChatHistory`: user message, bot response, session metadata.
- `init_db(app)`: creates tables with app context (idempotent-ish under multi-worker start).

### Authentication ([backend/auth/auth.py])
- JWT config: `JWT_SECRET` (env), HS256, 24h expiration.
- `create_token(user_id, username)`, `decode_token(token)`, `login_required` decorator supports session or Bearer token.
- `get_current_user()` checks session or JWT.
- `validate_password()` (length, uppercase/lowercase/number), `validate_email()` regex.

---

## API Surface

### Auth Blueprint (`/api/auth/*`) ([backend/api/routes/auth_routes.py])
- POST `/api/auth/register`: create user + profile; returns `token`, `user`, `profile`.
- POST `/api/auth/login`: session + JWT; returns `token`, `user`, `profile`.
- POST `/api/auth/logout`: clear session.
- GET `/api/auth/check`: returns `authenticated`, `user`, `profile` if logged in.
- GET/PUT `/api/auth/profile`: read/update profile fields.
- POST `/api/auth/change-password`: change password with validation.

### Data Blueprint (`/api/data/*`) ([backend/api/routes/data_routes.py])
- Nutrition
  - GET/POST `/api/data/nutrition`: list or save entries.
  - PUT/DELETE `/api/data/nutrition/<id>`: update/delete entry.
  - GET `/api/data/nutrition/stats`: aggregates and daily totals.
- Workout
  - GET/POST `/api/data/workout`: list or save entries.
  - GET `/api/data/workout/stats`: aggregated stats and daily frequency.
- Health
  - GET/POST `/api/data/health-check`: list or save health check results.
- Food Scanner
  - GET/POST `/api/data/food-scan`: list or save scans.
- Chat History
  - GET/POST `/api/data/chat`: list or save conversations.
- Dashboard
  - GET `/api/data/dashboard`: dashboard view model (aggregates/trends).

### App Routes ([backend/api/app.py])
- Pages: `/`, `/login`, `/register`, `/calculator`, `/chat`, `/scanner`, `/results`, `/dashboard`, `/my-dashboard`, `/profile`, `/progress`, `/health-check`, `/workout`, `/my-hub`, `/about`, `/diabetes`, `/workout-duration`.
- JSON APIs:
  - POST `/predict`: nutrition plan + cluster + coherence + chart.
  - POST `/api/chat`: LLM chat (lazy-load models, optional RAG).
  - POST `/api/scan-food`: image → recognition + nutrition estimates.
  - POST `/api/generate-progress`: synthesized progress report.
  - POST `/api/detect-anomalies`: anomaly detector for health metrics.
  - GET `/api/stats`: platform/general stats.
  - POST `/api/generate-workout`: workout plan.
  - POST `/api/unified-analysis`: comprehensive analysis combining components.
  - Diabetes: POST `/api/diabetes/predict`, GET `/api/diabetes/health`, GET `/api/diabetes/info`.
  - Workout Duration: POST `/api/workout-duration/predict`, GET `/api/workout-duration/health`, GET `/api/workout-duration/info`.

---

## ML Models & Pipelines

### Nutrition & Clustering
- Regression targets:
  - `Daily Calorie Target`, `Protein`, `Carbohydrates`, `Fat` (from `nutrition_regression_models.pkl`).
- User segmentation:
  - KMeans (`kmeans_segmentation_model.pkl`), feature vector (20 dims) combining demographics, predicted macros, one-hot categories.
- Coherence:
  - Binary model (`coherence_model.pkl`) validating plan consistency, returns `is_coherent` + probability.
- Preprocessing:
  - `preprocess_pipeline.joblib`: data transformations for regression/coherence.

### Diabetes Predictor ([backend/ml_models/diabetes_predictor.py])
- Models: `xgboost_model.pkl`, `kmeans_model.pkl`, `scaler.pkl` under [data/models/diabetes].
- Features: Pima Indians: Pregnancies, Glucose, BloodPressure, SkinThickness, Insulin, BMI, DiabetesPedigreeFunction, Age.
- Imputation: zero→NaN→median (metadata-driven if available).
- Outputs: prediction (0/1), probability, risk level, cluster & description, confidence, interpretation, recommendations, feature contributions.

### Workout Duration
- Model: `random_forest_model.pkl` and `feature_names.pkl` under [data/models/workout_duration].
- Predicts duration based on workout type/intensity/profile features.

### Image Recognition
- Recognizer: `get_recognizer()` (timm/EfficientNet), Pillow/torchvision; returns food label + confidence.
- Integrates with nutrition macros and alternatives.

### LLM Chat + RAG
- Base model: TinyLlama/TinyLlama-1.1B-Chat-v1.0.
- LoRA adapter: `data/models/fine_tuned/models/fitness_coach_final`.
- Embedding model: read from `backend/api/deployment/embedding_model.txt` (SentenceTransformers).
- Index/docs: `faiss_index.index`, `nutrition_docs.pkl` for domain QA.
- Lazy loading avoids backend cold starts.

### Model Distribution
- Runtime download from Hugging Face Hub via [download_models.py]. Repo `AzizBNA/life-coach-pro-models` with structured paths.
- Critical file verification prints and directory listing for diagnostics.

---

## Frontend Features

- Pages:
  - Home, Calculator, AI Coach (chat), Food Scanner, Dashboard, Progress, Health Check, Workout Planner, My Hub, Diabetes, Workout Duration, About.
- Assets:
  - CSS themes and shared styles ([frontend/static/css]).
  - JS modules per page ([frontend/static/js]): `calculator.js`, `chat.js`, `scanner.js`, `dashboard.js`, `progress_tracker.js`, `workout_duration.js`, etc.
- i18n:
  - Translations in [frontend/static/translations] for `en.json`, `fr.json`, `ar.json`.
- Theming:
  - `themes.css` and supporting `theme.js` for theme toggle/persistence.

---

## Configuration & Environment

- `.env` (created in Docker image) includes `FLASK_ENV=production`.
- docker-compose environment keys:
  - App: `FLASK_ENV`, `DEBUG`, `SECRET_KEY`, `PORT`.
  - DB: `DATABASE_URL` (postgres), `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_PORT`.
  - JWT: `JWT_SECRET_KEY`, `JWT_ACCESS_TOKEN_EXPIRES`, `JWT_REFRESH_TOKEN_EXPIRES`.
  - API Keys: `OPENAI_API_KEY`, `HUGGINGFACE_API_KEY`.
  - Redis: `REDIS_URL`.
  - Features: `ENABLE_CHAT`, `ENABLE_SCANNER`, `ENABLE_HEALTH_CHECK`, `ENABLE_WORKOUT_PLANNER`.
  - AI model meta: `AI_MODEL_PROVIDER`, `AI_MODEL_NAME`, `USE_RAG`.
  - Logging: `LOG_LEVEL`.

Note: To use Postgres at runtime, update `backend/api/app.py` to consume `DATABASE_URL` env var (currently hard-coded to SQLite).

---

## Deployment

### Docker (Production-Ready)
- Multi-stage Dockerfile ([Dockerfile]) installs deps in builder, copies to runtime, runs as non-root `appuser`.
- Healthcheck hits port 7860 (HF Spaces default).
- Command: downloads models then runs `gunicorn -w 4 -b 0.0.0.0:7860 --timeout 120 backend.api.app:app`.

### docker-compose
- Services:
  - `postgres:15-alpine` with init SQL.
  - `redis:7-alpine` AOF enabled.
  - `backend`: built from Dockerfile, binds `PORT`→5001, mounts data/logs/uploads.
  - `nginx`: optional reverse proxy with TLS and static mounting.
- Healthchecks on DB and backend.

### Hugging Face Spaces
- Docker-based deployment (`sdk: docker`) using port 7860; models downloaded at container start.

### Railway/Render
- `railway.toml` and `render.yaml` provide service definitions and build/run commands for PaaS deployment.

---

## Operations & Maintenance

### Logging & Monitoring
- `LOG_LEVEL` env var.
- Health endpoints and gunicorn timeouts.
- Consider adding structured logging and request metrics if needed.

### Security Considerations
- Passwords hashed (Werkzeug), JWT authentication with HS256.
- Session-based and token-based protection (`login_required`).
- Update `SECRET_KEY` and `JWT_SECRET` in production.
- Rate limiting, CSRF, and strict CORS are not present by default—add if exposing public APIs.

### Performance Notes
- LLM lazy-load prevents startup delays; prefer CPU execution unless GPU available.
- Image recognition uses efficient models; resize inputs appropriately.
- Plotly charts are serialized to JSON for front-end rendering.

---

## Testing

- Tests in [tests/]: `test_anomaly_detector.py`, `test_dashboard.py`, `test_dashboard_real.py`, `test_exercise_recommender.py`, `test_progress_tracker.py`, `test_diabetes_predictor.py`, `test_workout_duration_predictor.py`.
- Run:
  ```bash
  cd tests
  pytest -q
  ```
- Focus on ML module correctness and dashboard aggregations.

---

## Development Workflow

1. Create/extend ML module under [backend/ml_models].
2. Expose endpoints in [backend/api/app.py] or blueprints under [backend/api/routes].
3. Add page and JS interactions in [frontend/templates] and [frontend/static/js].
4. Wire persistence via SQLAlchemy models; migrations optional.
5. Add/extend tests in [tests].
6. Update docs here and [README.md].

---

## Known Gaps & Recommendations

- Database configuration: app uses SQLite by default. To leverage Postgres in docker-compose, modify `SQLALCHEMY_DATABASE_URI` to read `DATABASE_URL` env var.
- Caching/Redis: docker-compose includes Redis env, but backend code does not currently integrate Redis—add for sessions, rate-limiting, or caching heavy computations.
- CI/CD: add pipelines for tests, linting, Docker builds, and deploy steps.
- Secrets management: use environment managers (Railway/Render/Spaces secrets) and avoid hard-coded keys.
- Model governance: version ML artifacts in Hugging Face Hub; add integrity checks and provenance metadata.
- Observability: add tracing and metrics for model latency and endpoint throughput.

---

## Quick Start

Local (without containers):
```bash
# Python 3.10+ recommended
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
python backend/api/app.py
# Visit http://127.0.0.1:5001
```

Docker Compose:
```bash
# Build and start services
docker compose up --build -d
# Check health
docker compose ps
# Tail backend logs
docker compose logs backend -f
```

Hugging Face Spaces (Docker):
- Push Docker image per Spaces instructions; ensure port 7860.
- Configure `HF_TOKEN` if repo is private; models auto-downloaded at startup.

---

## Credits

Authors: Mohammed Aziz Ben Amor & Mohamed Fedi Hamrouni

Built with Flask, scikit-learn, XGBoost, PyTorch, timm, transformers, FAISS, Plotly, and modern web tooling.
