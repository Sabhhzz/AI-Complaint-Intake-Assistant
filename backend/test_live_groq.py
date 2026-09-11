"""
Run this ONCE you have a real GROQ_API_KEY set, to sanity-check the live
pipeline end-to-end (not mocked). This sandbox can't reach api.groq.com,
so you must run this on your own machine:

    export GROQ_API_KEY=your_key_here
    cd backend
    python3 test_live_groq.py
"""
import sys
sys.path.insert(0, ".")

from dotenv import load_dotenv
load_dotenv()

from app.models.schemas import ComplaintForm, RiskAssessment
from app.graph.pipeline import complaint_graph

print("=== LIVE TEST: New complaint via Groq ===")
state = {
    "message": "Apollo Pharmacy reported discolored capsules in Amoxicillin capsules 500mg.",
    "has_document": False, "document_text": None,
    "current_form": ComplaintForm(), "current_risk": RiskAssessment(),
}
result = complaint_graph.invoke(state)
print("Intent:", result["intent"])
print("Form:", result["updated_form"].model_dump())
print("Risk:", result["updated_risk"].model_dump())
print("Reply:", result["assistant_reply"])

print("\n=== LIVE TEST: Edit preserves fields ===")
edit_state = {
    "message": "the batch number is BMX24602 and the affected quantity is 48 capsules",
    "has_document": False, "document_text": None,
    "current_form": result["updated_form"], "current_risk": result["updated_risk"],
}
edit_result = complaint_graph.invoke(edit_state)
print("Intent:", edit_result["intent"])
print("Form after edit:", edit_result["updated_form"].model_dump())
print("\nCheck: product_name and customer_name should still be filled in above ^")
