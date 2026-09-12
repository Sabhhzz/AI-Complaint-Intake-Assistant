"""
Core data contract for the whole app.

IMPORTANT DESIGN DECISION:
The frontend (Redux) is the single source of truth for "what does the form
currently say". Every chat/upload request sends the CURRENT form state along
with the new message. The backend never keeps its own session memory - it's
a pure function: (current_state, new_input) -> updated_state.

This sidesteps session-management bugs entirely and matches the demo video:
edits preserve prior fields because we literally send them back in on every call.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class Severity(str, Enum):
    critical = "Critical"
    major = "Major"
    minor = "Minor"


class Priority(str, Enum):
    high = "High"
    medium = "Medium"
    low = "Low"


class ComplaintForm(BaseModel):
    """Left panel - Log Customer Complaint form. All fields optional because
    the form starts empty and gets filled incrementally."""

    # 1. Origin & Customer Details
    complaint_source: Optional[str] = None
    customer_name: Optional[str] = None

    # 2. Product & Batch Identification
    product_name: Optional[str] = None
    product_strength_grade: Optional[str] = None
    batch_lot_number: Optional[str] = None
    manufacturing_date: Optional[str] = None  # ISO date string
    expiry_date: Optional[str] = None
    quantity_affected: Optional[str] = None

    # 3. Complaint Details
    complaint_type: Optional[str] = None
    complaint_date: Optional[str] = None
    complaint_description: Optional[str] = None

    # 4. Initial Assessment & Priority
    initial_severity: Optional[Severity] = None
    priority: Optional[Priority] = None


class RiskAssessment(BaseModel):
    """Right panel - AI Copilot risk assessment. Purely AI-reasoned, re-computed
    every time the form state changes."""
    ai_severity: Optional[Severity] = None
    next_action: Optional[str] = None
    reasoning: Optional[str] = None
    suggested_root_cause: Optional[str] = None
    capa_recommendation: Optional[str] = None
    summary: Optional[str] = None


class DuplicateCheck(BaseModel):
    """Bonus feature - flags whether this product+batch combination matches
    an already-SAVED complaint record. Deterministic DB lookup, no LLM call."""
    is_duplicate: bool = False
    matched_complaint_id: Optional[int] = None
    matched_date: Optional[str] = None
    note: Optional[str] = None


class CompletenessCheck(BaseModel):
    """Bonus feature - flags whether the record has all critical fields filled
    and whether anything looks logically inconsistent (e.g. expiry before
    manufacturing date). Re-computed every turn alongside risk assessment."""
    is_complete: bool = True
    missing_fields: List[str] = Field(default_factory=list)
    note: Optional[str] = None


class ChatRequest(BaseModel):
    message: str
    current_form: ComplaintForm = Field(default_factory=ComplaintForm)
    current_risk: RiskAssessment = Field(default_factory=RiskAssessment)


class ChatResponse(BaseModel):
    assistant_reply: str
    updated_form: ComplaintForm
    updated_risk: RiskAssessment
    completeness: CompletenessCheck
    duplicate: DuplicateCheck
    intent: str


class DocumentExtractRequest(BaseModel):
    # sent alongside a multipart file upload
    current_form: ComplaintForm = Field(default_factory=ComplaintForm)
    current_risk: RiskAssessment = Field(default_factory=RiskAssessment)
