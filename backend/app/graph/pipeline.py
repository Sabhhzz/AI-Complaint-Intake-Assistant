from langgraph.graph import StateGraph, END
from app.graph.state import GraphState
from app.graph.nodes import (
    classify_intent, extract_new, extract_edit, merge_state,
    risk_assessment, chit_chat, off_topic, no_data, generate_reply,
    EVIDENCE_FIELDS,
)


def route_after_classify(state: GraphState) -> str:
    intent = state["intent"]
    if intent == "chit_chat":
        return "chit_chat"
    if intent == "off_topic":
        return "off_topic"
    if intent == "edit":
        return "extract_edit"
    return "extract_new"   # new_complaint or document


def route_after_extract(state: GraphState) -> str:
    # second line of defence: if the classifier was fooled, extraction will come back empty
    fields = state.get("extracted_fields") or {}
    check = fields.keys() if state["intent"] == "edit" else EVIDENCE_FIELDS
    has_data = any(fields.get(k) not in (None, "", "null") for k in check)
    return "merge_state" if has_data else "no_data"


def build_graph():
    graph = StateGraph(GraphState)

    graph.add_node("classify_intent", classify_intent)
    graph.add_node("extract_new", extract_new)
    graph.add_node("extract_edit", extract_edit)
    graph.add_node("merge_state", merge_state)
    graph.add_node("check_duplicates", check_duplicates)
    graph.add_node("risk_assessment", risk_assessment)
    graph.add_node("completeness_check", completeness_check)
    graph.add_node("chit_chat", chit_chat)
    graph.add_node("generate_reply", generate_reply)
    graph.add_node("off_topic", off_topic)
    graph.add_node("no_data", no_data)

    graph.set_entry_point("classify_intent")

    graph.add_conditional_edges(
        "classify_intent",
        route_after_classify,
        {
            "extract_new": "extract_new",
            "extract_edit": "extract_edit",
            "chit_chat": "chit_chat",
            "off_topic": "off_topic",
        },
    )
    
    graph.add_conditional_edges("extract_new", route_after_extract,
                                {"merge_state": "merge_state", "no_data": "no_data"})
    graph.add_conditional_edges("extract_edit", route_after_extract,
                                {"merge_state": "merge_state", "no_data": "no_data"})

    graph.add_edge("off_topic", END)
    graph.add_edge("no_data", END)
    graph.add_edge("extract_new", "merge_state")
    graph.add_edge("extract_edit", "merge_state")
    graph.add_edge("merge_state", "check_duplicates")
    graph.add_edge("check_duplicates", "risk_assessment")
    graph.add_edge("risk_assessment", "completeness_check")
    graph.add_edge("completeness_check", "generate_reply")
    graph.add_edge("generate_reply", END)
    graph.add_edge("chit_chat", END)

    return graph.compile()


complaint_graph = build_graph()
