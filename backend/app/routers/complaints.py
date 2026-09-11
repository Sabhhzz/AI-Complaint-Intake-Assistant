from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.models.db_models import ComplaintRecord
from app.models.schemas import ComplaintForm, RiskAssessment
from pydantic import BaseModel

router = APIRouter()


class SaveComplaintRequest(BaseModel):
    form: ComplaintForm
    risk: RiskAssessment


@router.post("/complaints/save")
def save_complaint(req: SaveComplaintRequest, db: Session = Depends(get_db)):
    record = ComplaintRecord(**req.form.model_dump(), **{
        "ai_severity": req.risk.ai_severity,
        "next_action": req.risk.next_action,
        "reasoning": req.risk.reasoning,
        "suggested_root_cause": req.risk.suggested_root_cause,
        "capa_recommendation": req.risk.capa_recommendation,
    })
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "status": "saved"}


@router.get("/complaints")
def list_complaints(db: Session = Depends(get_db)):
    records = db.query(ComplaintRecord).order_by(ComplaintRecord.created_at.desc()).all()
    return records
