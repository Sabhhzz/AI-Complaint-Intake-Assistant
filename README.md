# AIVOA — AI-Powered Customer Complaint Management System

Pharmaceutical (API & FDF) customer complaint intake, powered by an AI copilot that
fills the complaint form and runs a risk assessment from natural language, edits, or
uploaded documents — you never type into the left-hand form directly.

## Architecture

- **Frontend:** React 19 + Redux Toolkit (Vite). Redux holds the single source of
  truth for the form + risk assessment + chat log.
- **Backend:** FastAPI. Stateless per request — the frontend sends the _current_
  form/risk state along with every message, and the backend returns the _updated_
  state. This is what makes edits reliably preserve unrelated fields.
- **AI Agent Framework:** LangGraph. One graph handles all three tools:
  - `classify_intent` → routes to `new_complaint`, `edit`, `document`, or `chit_chat`
  - `extract_new` — full extraction from a prompt or uploaded document
  - `extract_edit` — **diff-only** extraction: returns _only_ the fields the user is
    changing, so a shallow merge never blanks out existing data
  - `merge_state` — merges extracted fields onto the current form
  - `risk_assessment` — re-reasons over the full merged record every turn
    (severity, next action, root cause, CAPA suggestion)
- **LLMs (via Groq):** The assignment brief specifies `gemma2-9b-it` and
  `llama-3.3-70b-versatile`, but both are decommissioned on Groq as of this
  build (see [console.groq.com/docs/deprecations](https://console.groq.com/docs/deprecations)).
  This implementation uses Groq's current recommended replacements instead:
  - `openai/gpt-oss-20b` — fast extraction/classification calls (intent
    classification, field extraction, completeness checks)
  - `openai/gpt-oss-120b` — heavier risk-reasoning calls (severity, root
    cause, CAPA suggestion)

  Same split rationale as the original brief: a smaller/faster model for
  narrow structured-output tasks, a larger model for deeper reasoning.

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

4. **Completeness Checker (bonus)** — after any of the above, look at the card
   below the AI Risk Assessment. If every critical field (customer name, product,
   batch/lot number, quantity affected, complaint type, description) is present
   and consistent, it shows a green "✓ Complete" state. If something's missing —
   e.g. try:

   > We received a complaint about Paracetamol tablets showing packaging defects —
   > the blister strips were torn during transit.

   — it shows an amber "Missing information" card listing exactly which fields
   are still needed, and the assistant's chat reply appends a "Still missing: ..."
   note.

5. **Complaint Summary (bonus)** — look at the top of the AI Risk Assessment
   card, right below the severity badge. Every complaint now gets an
   auto-generated 1-2 sentence plain-English summary suitable for a QA log
   entry, generated alongside the rest of the risk assessment.

6. **Duplicate Complaint Detection (bonus)** — after saving a complaint (e.g.
   Amoxicillin, batch BMX24602), reset the form and log the exact same
   product + batch number again. A red "⚠ Possible duplicate" card appears
   above the completeness card, naming the specific record it matches
   (record ID + date), and the assistant's chat reply includes an inline
   warning. Matching is a deterministic database lookup on product name +
   batch/lot number against previously _saved_ complaints — it deliberately
   does not fire against in-progress/unsaved drafts, so editing a fresh
   complaint never falsely flags itself.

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
│   │   │   ├── nodes.py          All graph nodes (classify/extract/merge/duplicate-check/risk/completeness)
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
  good data with those nulls. `extract_edit` is prompted to return _only_ the changed
  keys, and `merge_state` only overwrites when a non-null value is present.
- **Why the gpt-oss-20b vs gpt-oss-120b split?** Extraction/classification are
  narrow, fast, structured-output tasks where a smaller model is enough and keeps
  latency low. Risk assessment needs more reasoning depth (root cause plausibility,
  severity judgment), so it uses the larger model. (Originally the brief called for
  a similar gemma2-9b-it / llama-3.3-70b-versatile split — the substitution keeps the
  same design intent, just on models Groq still serves.)
- **Why is Duplicate Detection a plain DB query instead of an LLM call?** The
  match criteria (same product + same batch/lot number) is exact and
  structured — there's no ambiguity for an LLM to resolve, so a deterministic
  SQL lookup is faster, cheaper, and more reliable than paying for an LLM
  call on every turn. It only runs once both fields are populated, and only
  checks against records that have actually been saved (not the in-progress
  draft), so correcting a typo mid-conversation never triggers a false
  positive against yourself.
- **Why generate the Complaint Summary in the same LLM call as risk
  assessment, instead of a separate node?** Both tasks read the exact same
  input (the full merged complaint record) and are cheap, single-pass
  reasoning tasks — bundling them into one call avoids a redundant round
  trip to Groq for what is effectively the same context.

## Known limitations (by design, given scope)

- No OCR for scanned/image-based PDFs — text-based PDFs, DOCX, and plain text/email
  only, per the assignment's "production-grade OCR not required" note.
- No auth/multi-user support.
- No duplicate-complaint detection or full CAPA workflow — flagged as bonus scope.
