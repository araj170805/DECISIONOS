# DecisionOS — Ask. Analyse. Predict. Act. Improve.

DecisionOS is an AI-powered business intelligence and decision automation platform connecting normalized operational databases, a LangGraph multi-agent system, demand forecasting, OR-Tools route optimization, human-in-the-loop purchase order approvals, and persistent semantic/preference memory.

---

## Core Architecture

- **Frontend**: Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS v4, Recharts, TanStack React Query, Leaflet/OpenStreetMap, Lucide Icons.
- **Backend**: Python FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, Pandas, NumPy, Scikit-learn, Statsmodels, Google OR-Tools, LangGraph, LangChain (Gemini & OpenAI).
- **Database**: PostgreSQL + `pgvector` (Docker Compose) with automatic local SQLite + NumPy cosine similarity fallback for zero-dependency development/testing.

---

## Environment Configuration

Run the environment setup script (or copy `.env.example` to `.env`):

```powershell
# Windows PowerShell
.\scripts\setup-env.ps1
```

```bash
# macOS / Linux
./scripts/setup-env.sh
```

This creates `.env` (with a freshly generated cryptographic `SECRET_KEY`) and `frontend/.env.local`. Both files are gitignored. Open `.env` to add your `GOOGLE_API_KEY` or `OPENAI_API_KEY`.

| Variable | Mandatory? | Where to Obtain / Notes |
|---|---|---|
| `DATABASE_URL` | **Mandatory** | PostgreSQL (`postgresql+psycopg://...`) or `sqlite:///./decisionos.db` |
| `SECRET_KEY` | **Mandatory** | Generate via `openssl rand -hex 32` |
| `FRONTEND_URL` | **Mandatory** | `http://localhost:3000` |
| `NEXT_PUBLIC_API_URL` | **Mandatory** | `http://localhost:8000` |
| `NEXT_PUBLIC_APP_URL` | **Mandatory** | `http://localhost:3000` |
| `AI_PROVIDER` | Optional | `gemini` (default) or `openai` |
| `GOOGLE_API_KEY` | **At least 1 LLM key** for NL AI Analyst | Google AI Studio (`https://aistudio.google.com/apikey`) |
| `OPENAI_API_KEY` | **At least 1 LLM key** for NL AI Analyst | OpenAI Platform (`https://platform.openai.com/api-keys`) |
| `GOOGLE_MAPS_API_KEY` | Optional | Google Cloud Console; falls back to OpenStreetMap + OSRM |
| `REDIS_URL` | Optional | Redis connection string (`redis://localhost:6379/0`) |
| `LANGSMITH_API_KEY` | Optional | LangSmith observability (`https://smith.langchain.com`) |

---

## Local Setup (Without Docker)

### 1. Backend
```powershell
cd backend
uv venv .venv
uv pip install --python .\.venv\Scripts\python.exe -e ".[dev]"
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
API Swagger docs: `http://localhost:8000/docs`

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Web app: `http://localhost:3000`

### 3. Run Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

---

## Docker Deployment (PostgreSQL + pgvector + Redis + Backend + Frontend)

```bash
cp .env.example .env
# Edit .env with your SECRET_KEY and GOOGLE_API_KEY / OPENAI_API_KEY
docker compose up --build -d
```

- **Render / Railway (Backend)**: Deploy `./backend/Dockerfile`, set `DATABASE_URL` (PostgreSQL with pgvector), `SECRET_KEY`, `FRONTEND_URL`, and `GOOGLE_API_KEY` or `OPENAI_API_KEY`.
- **Vercel (Frontend)**: Deploy `./frontend` with `NEXT_PUBLIC_API_URL` pointing to your deployed FastAPI URL.
