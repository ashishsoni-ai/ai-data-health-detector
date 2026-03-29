# OpsLens AI — Data Health Dashboard v2

> ML-powered CSV audit engine. FastAPI + React. Isolation Forest anomaly detection. One-click export.

---

## Quickstart

### 1. Backend setup

```bash
cd backend
pip install -r requirements.txt

# Set your Groq key — frontend NEVER sees this
cp .env.example .env
# Edit .env and set GROQ_API_KEY=gsk_...

uvicorn main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 2. Frontend setup

```bash
cd frontend
npm install
npm run dev
# Opens at http://localhost:5173
```

Users just drop a CSV and click Run — no API key input in the UI.

---

## Project Structure

```
opslens/
├── backend/
│   ├── main.py                  # FastAPI app + CORS + router wiring
│   ├── config.py                # Settings from .env via pydantic-settings
│   ├── .env.example             # Copy to .env, add GROQ_API_KEY
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── models/
│   │   └── schemas.py           # Pydantic v2 — lenient on LLM input
│   ├── routers/
│   │   ├── health.py            # GET /api/health
│   │   ├── analyze.py           # POST /api/v1/analyze  (no api_key param)
│   │   └── export.py            # GET /api/v1/export/{cleaned|flagged|anomalies}
│   └── services/
│       ├── ml_service.py        # Isolation Forest + pre-analysis (async, thread pool)
│       ├── llm_service.py       # Groq — key from config, not request
│       └── session_store.py     # 15-min in-memory session for exports
│
├── frontend/
│   └── src/
│       ├── App.jsx              # Screen state machine
│       ├── utils/api.js         # fetch client — no credentials
│       └── components/
│           ├── UploadScreen.jsx # No API key field — just file drop
│           ├── LoadingScreen.jsx
│           ├── Dashboard.jsx
│           ├── Charts.jsx
│           ├── IssuesTable.jsx
│           ├── AnomalyStrip.jsx
│           └── ColumnProfiles.jsx
│
├── docker-compose.yml
└── README.md
```

---

## API

### `POST /api/v1/analyze`
Multipart form — only `file` field (CSV). API key is backend-only.

### `GET /api/v1/export/cleaned?session_id=…`
Removes duplicates + placeholders.

### `GET /api/v1/export/flagged?session_id=…`
Rows with missing/stale/placeholder values.

### `GET /api/v1/export/anomalies?session_id=…`
Rows flagged by Isolation Forest with `_anomaly_score` column.

---

## Docker

```bash
# Add GROQ_API_KEY to backend/.env first
docker-compose up --build
```

---

## Why no API key in frontend?

The Groq key lives **only** in `backend/.env`. Sending credentials from a browser exposes them in network traffic and JS bundles. The backend acts as a secure proxy — users get the full AI analysis with zero credential exposure.

## Production checklist

- [ ] Replace in-memory session store with Redis
- [ ] Tighten CORS `allow_origins` to your domain
- [ ] Add rate limiting (slowapi)
- [ ] Add auth middleware if multi-tenant
- [ ] Store exports in S3 with presigned URLs
