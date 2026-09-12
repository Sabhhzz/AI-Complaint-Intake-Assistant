import json
from fastapi import APIRouter, UploadFile, File, Form
from app.models.schemas import ChatResponse, ComplaintForm, RiskAssessment
from app.graph.pipeline import complaint_graph
from app.utils.document_parser import extract_text_from_upload

router = APIRouter()


@router.post("/upload", response_model=ChatResponse)
async def upload_document(
    file: UploadFile = File(...),
    current_form: str = Form(default="{}"),
    current_risk: str = Form(default="{}"),
):
    content = await file.read()
    doc_text = extract_text_from_upload(file.filename, content)

    form_obj = ComplaintForm(**json.loads(current_form)) if current_form else ComplaintForm()
    risk_obj = RiskAssessment(**json.loads(current_risk)) if current_risk else RiskAssessment()

    initial_state = {
        "message": "",
        "has_document": True,
        "document_text": doc_text,
        "current_form": form_obj,
        "current_risk": risk_obj,
    }

    result = complaint_graph.invoke(initial_state)

    return ChatResponse(
        assistant_reply=result["assistant_reply"],
        updated_form=result["updated_form"],
        updated_risk=result["updated_risk"],
        completeness=result["completeness"],
        duplicate=result["duplicate"],
        intent=result["intent"],
    )
