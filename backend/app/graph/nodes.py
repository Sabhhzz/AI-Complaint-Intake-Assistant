from app.graph.state import GraphState
from app.graph.llm import call_json, extraction_llm, reasoning_llm
from app.models.schemas import ComplaintForm, RiskAssessment, CompletenessCheck, DuplicateCheck
from app.db import SessionLocal
from app.models.db_models import ComplaintRecord

FORM_FIELDS = list(ComplaintForm.model_fields.keys())
VALID_INTENTS = {"new_complaint", "edit", "chit_chat", "off_topic"}

OFF_TOPIC_REPLY = (
    "I can only help with logging and editing pharmaceutical customer complaints. "
    "Describe a complaint, upload a complaint document, or tell me what to change on the form."
)

# fields that prove a message really contained complaint data
# (complaint_date/severity/priority are excluded: the model fills those in on its own)
EVIDENCE_FIELDS = [
    "customer_name", "product_name", "batch_lot_number",
    "quantity_affected", "complaint_description",
]

# Fields that must be filled before a complaint record is considered
# actionable/submittable. Kept separate from FORM_FIELDS since a few fields
# (e.g. manufacturing_date) are nice-to-have but not blocking.
CRITICAL_FIELDS = [
    "customer_name",
    "product_name",
    "batch_lot_number",
    "quantity_affected",
    "complaint_type",
    "complaint_description",
]


# ---------------------------------------------------------------------------
# 1. INTENT CLASSIFICATION
# ---------------------------------------------------------------------------
def classify_intent(state: GraphState) -> GraphState:
    if state.get("has_document"):
        state["intent"] = "document"
        return state

    current_form = state["current_form"]
    is_empty = all(getattr(current_form, f) is None for f in FORM_FIELDS)

    system = (
        "You are an intent classifier for a pharmaceutical complaint intake assistant. "
        "Classify the user's message into exactly one of: "
        "'new_complaint' (describing a brand new customer complaint about a pharmaceutical product), "
        "'edit' (correcting or adding complaint details to a record that is already partially filled in), "
        "'chit_chat' (ONLY a greeting, thanks, or a question about how to use this assistant or the form), "
        "'off_topic' (ANYTHING else: general knowledge, recipes, coding, math, news, personal advice, "
        "jokes, or any request unrelated to pharmaceutical complaints). "
        f"Context: the form currently {'is EMPTY' if is_empty else 'is ALREADY PARTIALLY FILLED'}. "
        "Only choose 'edit' if the message actually contains complaint details to change "
        "(batch number, quantity, dates, product, customer, etc). "
        "When unsure whether a message is about a complaint, choose 'off_topic'."
    )
    user = (
        f"Message: {state['message']}\n\n"
        'Return JSON: {"intent": "new_complaint" | "edit" | "chit_chat" | "off_topic"}'
    )

    result = call_json(extraction_llm, system, user)
    intent = result.get("intent")
    # fail closed: anything unrecognised is off-topic, never treated as a complaint
    state["intent"] = intent if intent in VALID_INTENTS else "off_topic"
    return state
# ---------------------------------------------------------------------------
# 2a. EXTRACT NEW COMPLAINT (full extraction, from prompt OR document text)
# ---------------------------------------------------------------------------
def extract_new(state: GraphState) -> GraphState:
    source_text = state.get("document_text") or state["message"]

    system = f"""You are extracting structured data from a pharmaceutical customer complaint.
Extract values for these fields ONLY if explicitly present or strongly implied in the text.
Leave a field as null if not mentioned - do NOT guess or invent data.

Fields:
- complaint_source (e.g. "Pharmacy", "Distributor", "Hospital", "Direct Customer")
- customer_name
- product_name
- product_strength_grade (e.g. "500mg", "IP/BP")
- batch_lot_number
- manufacturing_date (format YYYY-MM-DD if determinable, else raw text)
- expiry_date (format YYYY-MM-DD if determinable, else raw text)
- quantity_affected (ALWAYS a string including units, e.g. "48 capsules", "50 kg" - never a bare number)
- complaint_type (e.g. "Quality Defect", "Packaging Issue", "Adverse Event")
- complaint_date (today's context date if not stated, else as mentioned)
- complaint_description (a clean 1-2 sentence summary of what went wrong)
- initial_severity: one of "Critical" | "Major" | "Minor" (your best initial read)
- priority: one of "High" | "Medium" | "Low"

Return a flat JSON object with exactly these keys."""

    user = f"Complaint text:\n{source_text}\n\nReturn the JSON object."
    extracted = call_json(extraction_llm, system, user)
    state["extracted_fields"] = extracted
    return state


# ---------------------------------------------------------------------------
# 2b. EXTRACT EDIT (diff-only - returns ONLY fields the user is changing)
# ---------------------------------------------------------------------------
def extract_edit(state: GraphState) -> GraphState:
    current_form = state["current_form"]
    current_json = current_form.model_dump()

    system = f"""You are updating an existing pharmaceutical complaint record based on a
short follow-up message from the user. The current record already has these values:

{current_json}

The user's message contains a CORRECTION or ADDITION to specific field(s) only.

CRITICAL RULES:
- Return ONLY the fields that the message explicitly changes or adds.
- Do NOT return fields that are unchanged - omit them entirely from your JSON.
- Do NOT re-derive or repeat fields not mentioned in the message.
- ALL field values must be strings, including numeric ones like quantity_affected -
  e.g. write "48 capsules" not 48. Never return a bare number.
- Valid field names: {FORM_FIELDS}

Return a JSON object containing ONLY the changed field(s) and their new values."""

    user = f"User message: {state['message']}\n\nReturn the JSON object with only changed fields."
    extracted = call_json(extraction_llm, system, user)

    # safety net: drop any keys the model hallucinated that aren't real fields
    extracted = {k: v for k, v in extracted.items() if k in FORM_FIELDS}
    state["extracted_fields"] = extracted
    return state


# ---------------------------------------------------------------------------
# 3. MERGE - shallow merge extracted fields onto current form (edit-safe)
# ---------------------------------------------------------------------------
def merge_state(state: GraphState) -> GraphState:
    current = state["current_form"].model_dump()
    new_fields = state.get("extracted_fields", {})

    for key, value in new_fields.items():
        # only overwrite if the new value is non-null/non-empty -
        # never let a null from extraction blank out an existing field
        if value not in (None, "", "null"):
            # defensive coercion: LLMs sometimes return a bare number
            # (e.g. 48 instead of "48 capsules") even when the prompt
            # asks for a string. Stringify anything headed into a text
            # field so a type slip never crashes the pipeline.
            current[key] = str(value) if not isinstance(value, str) else value

    state["updated_form"] = ComplaintForm(**current)
    return state


# ---------------------------------------------------------------------------
# 3b. DUPLICATE CHECK - deterministic DB lookup against SAVED complaints,
# matched on product_name + batch_lot_number. Runs after merge_state so it
# sees the fully merged record (works for new_complaint, edit, and document
# paths alike).
# ---------------------------------------------------------------------------
def check_duplicates(state: GraphState) -> GraphState:
    form = state["updated_form"]

    if not form.product_name or not form.batch_lot_number:
        state["duplicate"] = DuplicateCheck(is_duplicate=False)
        return state

    db = SessionLocal()
    try:
        match = (
            db.query(ComplaintRecord)
            .filter(ComplaintRecord.product_name.ilike(form.product_name))
            .filter(ComplaintRecord.batch_lot_number.ilike(form.batch_lot_number))
            .order_by(ComplaintRecord.id.desc())
            .first()
        )

        if match:
            matched_date_str = str(match.created_at)[:10] if match.created_at else "an earlier date"
            state["duplicate"] = DuplicateCheck(
                is_duplicate=True,
                matched_complaint_id=match.id,
                matched_date=str(match.created_at) if match.created_at else None,
                note=(
                    f"A complaint for {form.product_name} (batch {form.batch_lot_number}) "
                    f"was already logged on {matched_date_str} (record #{match.id})."
                ),
            )
        else:
            state["duplicate"] = DuplicateCheck(is_duplicate=False)
    finally:
        db.close()

    return state


# ---------------------------------------------------------------------------
# 4. RISK ASSESSMENT - reasons over the FULL merged state every time
# ---------------------------------------------------------------------------
def risk_assessment(state: GraphState) -> GraphState:
    form = state["updated_form"].model_dump()

    system = """You are a pharmaceutical QA risk assessment copilot. Given a customer
complaint record, reason about it like an experienced QA investigator.

Return JSON with:
- ai_severity: "Critical" | "Major" | "Minor"
- next_action: one short concrete action (e.g. "Route to QA investigation and issue replacement")
- reasoning: 1-2 sentence justification referencing the specific complaint details
- suggested_root_cause: a plausible root cause category (e.g. "Storage/transport temperature excursion", "Manufacturing process deviation", "Packaging line defect")
- capa_recommendation: one short corrective/preventive action suggestion
- summary: a 1-2 sentence plain-English summary of the complaint suitable for a QA log entry, written for someone who hasn't read the raw complaint record

Base your severity on real pharma risk logic: patient safety impact, whether it's a
contamination/mix-up/potency issue (higher risk) vs cosmetic/packaging issue (lower risk)."""

    user = f"Complaint record:\n{form}\n\nReturn the JSON object."
    result = call_json(reasoning_llm, system, user)

    state["updated_risk"] = RiskAssessment(
        ai_severity=result.get("ai_severity"),
        next_action=result.get("next_action"),
        reasoning=result.get("reasoning"),
        suggested_root_cause=result.get("suggested_root_cause"),
        capa_recommendation=result.get("capa_recommendation"),
        summary=result.get("summary"),
    )
    return state


# ---------------------------------------------------------------------------
# 5. COMPLETENESS CHECK - bonus feature, runs after risk assessment
# ---------------------------------------------------------------------------
def completeness_check(state: GraphState) -> GraphState:
    form = state["updated_form"].model_dump()

    # Deterministic null-check in plain Python first - this is the part that
    # actually needs to be reliable, so it shouldn't depend on an LLM call
    # potentially miscounting or hallucinating field names.
    missing = [f for f in CRITICAL_FIELDS if not form.get(f)]

    # LLM call only for the part that genuinely needs reasoning: flagging
    # logical inconsistencies (e.g. expiry_date before manufacturing_date)
    # that a plain null-check can't catch.
    system = """You are reviewing a pharmaceutical complaint record for logical
consistency issues ONLY (not missing fields - that's handled separately).

Look for problems like:
- expiry_date earlier than manufacturing_date
- complaint_date earlier than manufacturing_date
- any other date/logic inconsistency evident in the record

If you find an issue, return JSON: {"inconsistency_note": "<short description>"}
If everything looks logically consistent (or there isn't enough data to tell),
return JSON: {"inconsistency_note": null}"""

    user = f"Complaint record:\n{form}\n\nReturn the JSON object."
    result = call_json(extraction_llm, system, user)
    inconsistency_note = result.get("inconsistency_note")

    is_complete = (len(missing) == 0) and not inconsistency_note

    note = inconsistency_note
    if missing and not note:
        note = None  # missing_fields list already conveys this; keep note for inconsistencies only

    state["completeness"] = CompletenessCheck(
        is_complete=is_complete,
        missing_fields=missing,
        note=note,
    )
    return state


# ---------------------------------------------------------------------------
# 6. CHIT CHAT (no form changes)
# ---------------------------------------------------------------------------
def _keep_state(state: GraphState) -> GraphState:
    """Non-complaint turns never touch the form or risk assessment."""
    state["updated_form"] = state["current_form"]
    state["updated_risk"] = state["current_risk"]
    state["completeness"] = state.get("completeness") or CompletenessCheck()
    return state


def chit_chat(state: GraphState) -> GraphState:
    system = (
        "You are AIVOA Copilot, an assistant that ONLY helps log and edit pharmaceutical "
        "customer complaints in this form. You may greet the user, thank them, and explain how "
        "to use this tool (type a complaint, upload a PDF/email, or say what to change). "
        "If the user asks for ANYTHING else, reply exactly: " + OFF_TOPIC_REPLY + " "
        "Never answer general knowledge, recipes, coding, or other unrelated questions. "
        "Keep replies to 1-2 sentences."
    )
    resp = extraction_llm.invoke([("system", system), ("human", state["message"])])
    state["assistant_reply"] = resp.content.strip()
    return _keep_state(state)


def off_topic(state: GraphState) -> GraphState:
    # fixed refusal, no LLM call, so it can't be talked into answering
    state["assistant_reply"] = OFF_TOPIC_REPLY
    return _keep_state(state)


def no_data(state: GraphState) -> GraphState:
    # classifier thought it was a complaint, but extraction found nothing usable
    if state.get("intent") == "edit":
        state["assistant_reply"] = (
            "I couldn't find any complaint field to update in that message. "
            'Tell me what to change, e.g. "the batch number is BMX24602".'
        )
    else:
        state["assistant_reply"] = (
            "I couldn't find any complaint details in that. Please describe the complaint "
            "(product, customer, issue) or upload a complaint document."
        )
    state["intent"] = "no_data"   # tells the frontend not to touch the form
    return _keep_state(state)


# ---------------------------------------------------------------------------
# 7. FINAL REPLY (for new_complaint / edit / document paths)
# ---------------------------------------------------------------------------
def generate_reply(state: GraphState) -> GraphState:
    intent = state["intent"]
    if intent == "new_complaint":
        state["assistant_reply"] = "Got it — I've logged the complaint and filled in the form based on what you shared. I've also run an initial risk assessment on the right."
    elif intent == "edit":
        changed = list(state.get("extracted_fields", {}).keys())
        changed_str = ", ".join(changed) if changed else "the details"
        state["assistant_reply"] = f"Updated {changed_str} on the form. Risk assessment has been re-evaluated with the new information."
    elif intent == "document":
        state["assistant_reply"] = "I've extracted the complaint details from your document and populated the form, along with an initial risk assessment."

    duplicate = state.get("duplicate")
    if duplicate and duplicate.is_duplicate:
        state["assistant_reply"] += f" ⚠️ {duplicate.note}"

    completeness = state.get("completeness")
    if completeness and not completeness.is_complete and completeness.missing_fields:
        pretty = ", ".join(f.replace("_", " ") for f in completeness.missing_fields)
        state["assistant_reply"] += f" Still missing: {pretty}."

    return state
