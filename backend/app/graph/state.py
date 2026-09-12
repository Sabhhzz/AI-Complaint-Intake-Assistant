from typing import TypedDict, Optional
from app.models.schemas import ComplaintForm, RiskAssessment, CompletenessCheck, DuplicateCheck


class GraphState(TypedDict, total=False):
    message: str                     # user's chat message (may be empty if doc-only)
    document_text: Optional[str]     # extracted raw text from uploaded PDF/email, if any
    has_document: bool

    current_form: ComplaintForm      # what the form looked like BEFORE this turn
    current_risk: RiskAssessment

    intent: str                      # "new_complaint" | "edit" | "document" | "chit_chat"

    extracted_fields: dict           # raw dict of fields the LLM extracted this turn
    updated_form: ComplaintForm      # after merge
    duplicate: DuplicateCheck        # after check_duplicates
    updated_risk: RiskAssessment     # after risk reasoning
    completeness: CompletenessCheck  # after completeness_check

    assistant_reply: str
