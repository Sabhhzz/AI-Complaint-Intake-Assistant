# AIVOA — AI-Powered Customer Complaint Management System

Pharmaceutical (API & FDF) customer complaint intake, powered by an AI copilot that
fills the complaint form and runs a risk assessment from natural language, edits, or
uploaded documents — you never type into the left-hand form directly.

## Architecture

- **Frontend:** React 19 + Redux Toolkit (Vite). Redux holds the single source of
  truth for the form + risk assessment + chat log.
- **Backend:** FastAPI. Stateless per request — the frontend sends the *current*
  form/risk state along with every message, and the backend returns the *updated*
  state. This is what makes edits reliably preserve unrelated fields.
- **AI Agent Framework:** LangGraph. One graph handles all three tools:
  - `classify_intent` → routes to `new_complaint`, `edit`, `document`, or `chit_chat`
  - `extract_new` — full extraction from a prompt or uploaded document
  - `extract_edit` — **diff-only** extraction: returns *only* the fields the user is
    changing, so a shallow merge never blanks out existing data
  - `merge_state` — merges extracted fields onto the current form
  - `risk_assessment` — re-reasons over the full merged record every turn
    (severity, next action, root cause, CAPA suggestion)
- **LLMs (via Groq):** `gemma2-9b-it` for fast extraction/classification,
  `llama-3.3-70b-versatile` for the risk-reasoning step.
- **DB:** Postgres via SQLAlchemy — complaints are persisted on "Save Complaint".

## Prerequisites

- Python 3.11+
- Node 18+
- Docker (for Postgres) — or your own local Postgres instance
- A Groq API key from https://console.groq.com (API Keys → Create)

## Setup

### 1. Database
```bash
docker compose up -d
```

### 2. Backend
```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and paste your real GROQ_API_KEY

uvicorn app.main:app --reload --port 8000
```
Visit http://localhost:8000/docs to confirm it's running.

**Sanity check the AI pipeline before touching the frontend:**
```bash
python3 test_live_groq.py
```
This runs a real "new complaint" extraction + a real "edit" through Groq and prints
the resulting form state — confirm the edit preserves the fields from the first call.

(`test_pipeline.py` in the same folder is an offline test with mocked LLM calls, useful
for checking the routing/merge logic without spending API calls.)

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```
Visit http://localhost:5173

## Demo flow (matches the reference video)

1. **Log Complaint Tool** — type into the chat box:
   > Apollo Pharmacy reported discolored capsules in Amoxicillin capsules 500mg.

   The form on the left populates, and the AI Risk Assessment card appears on the right.

2. **Edit Complaint Tool** — follow up with:
   > the batch number is BMX24602 and the affected quantity is 48 capsules

   Only those two fields update; everything else (product name, customer, description)
   stays intact, and the risk assessment re-evaluates.

3. **Document Extraction Tool** — drag-and-drop a sample file from
   `sample_documents/` (either the Metformin API complaint PDF or the Paracetamol
   complaint email) onto the upload zone. The form populates from the document, and you
   can immediately follow up with another natural-language edit, e.g.:
   > sorry, the batch number is CHG260712A and affected quantity is 50 kg in 2 HDP drums

## Project structure
```
aivoa/
├── backend/
│   ├── app/
│   │   ├── main.py              FastAPI app
│   │   ├── db.py                 SQLAlchemy engine/session
│   │   ├── graph/
│   │   │   ├── state.py          LangGraph state schema
│   │   │   ├── llm.py            Groq client + JSON-mode helper
│   │   │   ├── nodes.py          All graph nodes (classify/extract/merge/risk)
│   │   │   └── pipeline.py       Graph wiring + conditional routing
│   │   ├── models/
│   │   │   ├── schemas.py        Pydantic request/response contracts
│   │   │   └── db_models.py      SQLAlchemy ORM model
│   │   ├── routers/
│   │   │   ├── chat.py           POST /api/chat
│   │   │   ├── upload.py         POST /api/upload
│   │   │   └── complaints.py     POST /api/complaints/save, GET /api/complaints
│   │   └── utils/document_parser.py   PDF/txt/docx/eml text extraction
│   ├── test_pipeline.py          Offline test (mocked LLM) — merge-safety check
│   └── test_live_groq.py         Live test against real Groq API
├── frontend/
│   └── src/
│       ├── store/                Redux slice + store
│       ├── api/client.js         axios calls to backend
│       └── components/
│           ├── ComplaintForm.jsx AI-filled left panel
│           └── AICopilot.jsx     Upload + chat + risk assessment (right panel)
├── sample_documents/              Realistic complaint PDF + email for the demo
└── docker-compose.yml             Postgres for local dev
```

## Design notes for the interview

- **Why stateless backend + state-in/state-out contract?** Avoids session-management
  bugs entirely under a tight deadline, and it's exactly why edits reliably preserve
  prior fields — the frontend literally sends back everything the form currently knows
  on every request.
- **Why a separate `extract_edit` node instead of reusing `extract_new`?** Full
  extraction re-derives every field from the message alone, which would return nulls
  for anything not mentioned in a short edit — and a naive merge would then overwrite
  good data with those nulls. `extract_edit` is prompted to return *only* the changed
  keys, and `merge_state` only overwrites when a non-null value is present.
- **Why gemma2-9b-it vs llama-3.3-70b-versatile split?** Extraction/classification are
  narrow, fast, structured-output tasks where a smaller model is enough and keeps
  latency low. Risk assessment needs more reasoning depth (root cause plausibility,
  severity judgment), so it uses the larger model.

## Known limitations (by design, given scope)

- No OCR for scanned/image-based PDFs — text-based PDFs, DOCX, and plain text/email
  only, per the assignment's "production-grade OCR not required" note.
- No auth/multi-user support.
- No duplicate-complaint detection or full CAPA workflow — flagged as bonus scope.
