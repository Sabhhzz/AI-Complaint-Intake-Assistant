from fastapi import APIRouter
from app.models.schemas import ChatRequest, ChatResponse
from app.graph.pipeline import complaint_graph

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    initial_state = {
        "message": req.message,
        "has_document": False,
        "document_text": None,
        "current_form": req.current_form,
        "current_risk": req.current_risk,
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
