# AIVOA: AI-Powered Pharma Complaint Management System

![React](https://img.shields.io/badge/React-61DAFB?logo=react&logoColor=black)
![Redux Toolkit](https://img.shields.io/badge/Redux_Toolkit-764ABC?logo=redux&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langchain&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-F55036)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)

An AI copilot for pharmaceutical (API and FDF) customer complaint intake. Describe a complaint in plain language, edit it with follow-up messages, or drop in a document. The copilot fills out the QA complaint form and runs a risk assessment. You never type into the form directly.

**🔗 Live demo:** https://ai-complaint-intake-assistant.vercel.app
**📘 API docs:** https://ai-complaint-intake-assistant.onrender.com/docs

> The backend runs on a free tier and sleeps when idle, so the **first request can take about a minute** to wake it up. After that, responses are fast.

![App screenshot](docs/screenshot.png)

---

## What it does

| Tool | How you use it | What happens |
|---|---|---|
| **Log complaint** | Type a message such as *"Apollo Pharmacy reported discolored capsules in Amoxicillin capsules 500mg."* | The form fills in and an AI risk assessment appears |
| **Edit complaint** | Send a follow-up such as *"the batch number is BMX24602 and the affected quantity is 48 capsules"* | Only the mentioned fields change; everything else is preserved, and the risk assessment is re-evaluated |
| **Document extraction** | Drag and drop a PDF, DOCX, TXT, or EML file | The form is populated from the document, and you can keep editing with chat |

Each turn also produces:

- **Risk assessment:** severity, recommended next action, likely root cause, and a CAPA suggestion
- **Missing-information alerts** listing required fields that are still empty
- **Complaint summary and duplicate detection** (bonus features)
- **Save to database** with one click

## Architecture

```mermaid
flowchart LR
    A[Message or document] --> B{classify_intent}
    B -->|new_complaint| C[extract_new]
    B -->|document| C
    B -->|edit| D[extract_edit]
    B -->|chit_chat| G[Conversational reply]
    C --> E[merge_state]
    D --> E
    E --> F[risk_assessment]
    F --> H[Updated form + risk + reply]
```

- **Frontend:** React 19 + Redux Toolkit (Vite). Redux holds the single source of truth for the form, risk assessment, and chat log.
- **Backend:** FastAPI. It is **stateless per request**: the frontend sends the current form and risk state with every message, and the backend returns the updated state.
- **AI orchestration:** LangGraph, with one graph handling all three tools:
  - `classify_intent`: routes to `new_complaint`, `edit`, `document`, or `chit_chat`
  - `extract_new`: full extraction from a prompt or uploaded document
  - `extract_edit`: **diff-only** extraction that returns only the fields the user is changing
  - `merge_state`: merges extracted fields onto the current form, overwriting only with non-null values
  - `risk_assessment`: re-reasons over the full merged record every turn
- **LLMs (via Groq):** a small, fast model for extraction and classification, and a larger model for the risk-reasoning step.
- **Database:** PostgreSQL via SQLAlchemy. Complaints are persisted on **Save Complaint**.

### Design decisions

- **Stateless backend with a state-in, state-out contract.** This avoids session-management bugs and is why edits reliably preserve earlier data: the frontend sends everything the form currently knows with every request.
- **A separate `extract_edit` node.** Full extraction re-derives every field from the message alone and returns nulls for anything not mentioned, and a naive merge would overwrite good data with those nulls. `extract_edit` returns only the changed keys, and `merge_state` only overwrites when a non-null value is present.
- **Two models instead of one.** Extraction and classification are narrow, structured tasks where a small model keeps latency low. Risk assessment needs deeper reasoning (root-cause plausibility, severity judgment), so it uses the larger model.

## Tech stack

| Layer | Tools |
|---|---|
| Frontend | React 19, Redux Toolkit, Vite, Axios |
| Backend | FastAPI, Uvicorn, Pydantic |
| AI | LangGraph, LangChain (Groq), Groq-hosted LLMs |
| Database | PostgreSQL, SQLAlchemy |
| Parsing | pypdf and text extraction for PDF, DOCX, TXT, and EML |
| Hosting | Vercel (frontend), Render (backend), Neon (PostgreSQL) |

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/chat` | Send a message plus current form and risk state; returns the updated state |
| `POST` | `/api/upload` | Upload a document; returns the extracted form and risk assessment |
| `POST` | `/api/complaints/save` | Persist the current complaint |
| `GET` | `/api/complaints` | List saved complaints |

Interactive docs are served at `/docs` (Swagger UI).

## Running locally

**Prerequisites:** Python 3.11+, Node 18+, Docker (for Postgres) or your own Postgres instance, and a Groq API key from <https://console.groq.com>.

### 1. Database

```bash
docker compose up -d
```

### 2. Backend

```bash
cd backend
python3 -m venv venv

# macOS / Linux
source venv/bin/activate
# Windows (PowerShell)
venv\Scripts\Activate.ps1

pip install -r requirements.txt
cp .env.example .env        # then paste your real GROQ_API_KEY into .env

uvicorn app.main:app --reload --port 8000
```

Open <http://localhost:8000/docs> to confirm it is running.

Sanity-check the AI pipeline before touching the frontend:

```bash
python3 test_live_groq.py   # real Groq calls: new complaint, then an edit
python3 test_pipeline.py    # offline, mocked LLM: checks routing and merge safety
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>.

### Environment variables

| Where | Variable | Purpose |
|---|---|---|
| Backend | `GROQ_API_KEY` | Groq API key (**backend only; never expose in the frontend**) |
| Backend | `DATABASE_URL` | Postgres connection string (defaults to the local Docker database) |
| Backend | `CORS_ORIGINS` | Comma-separated list of allowed frontend origins, with no trailing slashes |
| Frontend | `VITE_API_BASE` | Backend base URL **including `/api`** (defaults to `http://localhost:8000/api`) |

## Deployment

| Part | Service | Settings |
|---|---|---|
| Frontend | Vercel | Root directory `frontend`, preset Vite, env `VITE_API_BASE=https://<backend>.onrender.com/api` |
| Backend | Render (Web Service) | Root directory `backend`, build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, env `GROQ_API_KEY`, `DATABASE_URL`, `CORS_ORIGINS`, `PYTHON_VERSION=3.11.9` |
| Database | Neon | Copy the connection string into `DATABASE_URL` |

Notes from deploying:

- `VITE_` variables are baked in at build time, so **redeploy the frontend after changing them**.
- `CORS_ORIGINS` must match the frontend URL exactly (no trailing slash), for example `https://ai-complaint-intake-assistant.vercel.app`.
- Neon connection strings that start with `postgres://` are rewritten to `postgresql://`, which SQLAlchemy 2 requires. `psycopg2-binary` is the Postgres driver.

## Demo walkthrough

1. **Log:** type *"Apollo Pharmacy reported discolored capsules in Amoxicillin capsules 500mg."* and watch the form and risk card populate.
2. **Edit:** send *"the batch number is BMX24602 and the affected quantity is 48 capsules"*. Only those two fields update, and the risk assessment re-evaluates.
3. **Document:** drag a file from `sample_documents/` (the Metformin API complaint PDF or the Paracetamol complaint email) onto the upload zone, then follow up with a natural-language edit such as *"sorry, the batch number is CHG260712A and affected quantity is 50 kg in 2 HDP drums"*.

## Project structure

```
├── backend/
│   ├── app/
│   │   ├── main.py              FastAPI app
│   │   ├── db.py                SQLAlchemy engine and session
│   │   ├── graph/
│   │   │   ├── state.py         LangGraph state schema
│   │   │   ├── llm.py           Groq client and JSON-mode helper
│   │   │   ├── nodes.py         Graph nodes (classify, extract, merge, risk)
│   │   │   └── pipeline.py      Graph wiring and conditional routing
│   │   ├── models/
│   │   │   ├── schemas.py       Pydantic request/response contracts
│   │   │   └── db_models.py     SQLAlchemy ORM model
│   │   ├── routers/
│   │   │   ├── chat.py          POST /api/chat
│   │   │   ├── upload.py        POST /api/upload
│   │   │   └── complaints.py    POST /api/complaints/save, GET /api/complaints
│   │   └── utils/document_parser.py   PDF/TXT/DOCX/EML text extraction
│   ├── test_pipeline.py         Offline test (mocked LLM): merge-safety check
│   └── test_live_groq.py        Live test against the real Groq API
├── frontend/
│   └── src/
│       ├── store/               Redux slice and store
│       ├── api/client.js        Axios calls to the backend
│       └── components/
│           ├── ComplaintForm.jsx    AI-filled left panel
│           └── AICopilot.jsx        Upload, chat, and risk assessment (right panel)
├── sample_documents/            Realistic complaint PDF and email for the demo
└── docker-compose.yml           Postgres for local development
```

## Limitations and security notes

- **No OCR.** Text-based PDFs, DOCX, TXT, and EML only; scanned or image-based PDFs are not supported.
- **No authentication or multi-user support.** The public demo has no login, so use it with sample data only and don't enter real patient or customer information.
- **Uploaded documents are untrusted input to an LLM.** A document could contain text that tries to steer the model. The model only fills a draft form and a suggested assessment, and a human QA reviewer is expected to verify everything before saving. AI output can be wrong.
- **API keys live only in backend environment variables.** `.env` is gitignored, and the frontend never sees the Groq key.
- **Free-tier hosting:** cold starts on the first request, and usage limits on the LLM provider.
- Full CAPA workflow management is out of scope.

## Roadmap

- [ ] Authentication and role-based access
- [ ] Rate limiting on the AI endpoints
- [ ] OCR for scanned documents
- [ ] Full CAPA workflow and audit trail
- [ ] Automated tests in CI
