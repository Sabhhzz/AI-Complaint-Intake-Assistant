"""
Tests the graph's routing + merge logic WITHOUT calling Groq (mocked), since
this sandbox can't reach api.groq.com. Run this for real (with a real
GROQ_API_KEY) once you have your token, to confirm live extraction quality too.
"""
import sys
sys.path.insert(0, ".")

from unittest.mock import patch
from app.models.schemas import ComplaintForm, RiskAssessment
from app.graph.pipeline import complaint_graph

# --- Mock call_json so we don't hit the real Groq API ---
MOCK_RESPONSES = []

def fake_call_json(llm, system_prompt, user_prompt):
    return MOCK_RESPONSES.pop(0)

with patch("app.graph.nodes.call_json", side_effect=fake_call_json):

    # ---- TEST 1: new complaint, empty form ----
    print("=== TEST 1: New complaint (empty form) ===")
    MOCK_RESPONSES.clear()
    MOCK_RESPONSES.append({"intent": "new_complaint"})
    MOCK_RESPONSES.append({
        "complaint_source": "Pharmacy", "customer_name": "Apollo Pharmacy",
        "product_name": "Amoxicillin Capsules", "product_strength_grade": "500mg",
        "batch_lot_number": None, "manufacturing_date": None, "expiry_date": None,
        "quantity_affected": None, "complaint_type": "Quality Defect",
        "complaint_date": None, "complaint_description": "Discolored capsules reported",
        "initial_severity": "Major", "priority": "High",
    })
    MOCK_RESPONSES.append({
        "ai_severity": "Major", "next_action": "Route to QA investigation and issue replacement",
        "reasoning": "Discoloration suggests possible stability/degradation issue.",
        "suggested_root_cause": "Storage condition deviation",
        "capa_recommendation": "Investigate batch storage conditions",
    })

    state = {
        "message": "Apollo Pharmacy reported discolored capsules in Amoxicillin capsules 500mg.",
        "has_document": False, "document_text": None,
        "current_form": ComplaintForm(), "current_risk": RiskAssessment(),
    }
    result = complaint_graph.invoke(state)
    form = result["updated_form"]
    assert form.product_name == "Amoxicillin Capsules"
    assert form.customer_name == "Apollo Pharmacy"
    print(f"PASS - product_name={form.product_name}, severity={result['updated_risk'].ai_severity}")

    # ---- TEST 2: EDIT - the critical test. Only batch/qty mentioned, everything else must survive ----
    print("\n=== TEST 2: Edit preserves unmentioned fields ===")
    MOCK_RESPONSES.clear()
    MOCK_RESPONSES.append({"intent": "edit"})
    MOCK_RESPONSES.append({
        "batch_lot_number": "BMX24602",
        "quantity_affected": "48 capsules",
    })
    MOCK_RESPONSES.append({
        "ai_severity": "Major", "next_action": "Route to QA investigation and issue replacement",
        "reasoning": "Updated with batch info; same risk profile.",
        "suggested_root_cause": "Storage condition deviation",
        "capa_recommendation": "Investigate batch storage conditions",
    })

    edit_state = {
        "message": "the batch number is BMX24602 and the affected quantity is 48 capsules",
        "has_document": False, "document_text": None,
        "current_form": form,  # <-- previous result carried forward, as frontend would do
        "current_risk": result["updated_risk"],
    }
    edit_result = complaint_graph.invoke(edit_state)
    edited_form = edit_result["updated_form"]

    assert edited_form.batch_lot_number == "BMX24602", "batch number should be set"
    assert edited_form.quantity_affected == "48 capsules", "quantity should be set"
    assert edited_form.product_name == "Amoxicillin Capsules", "product_name must survive the edit!"
    assert edited_form.customer_name == "Apollo Pharmacy", "customer_name must survive the edit!"
    assert edited_form.complaint_description == "Discolored capsules reported", "description must survive!"
    print(f"PASS - batch={edited_form.batch_lot_number}, qty={edited_form.quantity_affected}")
    print(f"       product_name still intact: {edited_form.product_name}")
    print(f"       customer_name still intact: {edited_form.customer_name}")

    print("\nALL TESTS PASSED - merge-safe edit logic works correctly.")
