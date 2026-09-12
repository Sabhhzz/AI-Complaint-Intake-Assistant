from langgraph.graph import StateGraph, END
from app.graph.state import GraphState
from app.graph.nodes import (
    classify_intent, extract_new, extract_edit, merge_state,
    check_duplicates, risk_assessment, completeness_check, chit_chat, generate_reply,
)


def route_after_classify(state: GraphState) -> str:
    intent = state["intent"]
    if intent == "chit_chat":
        return "chit_chat"
    if intent == "edit":
        return "extract_edit"
    # "new_complaint" or "document" both do a full extraction
    return "extract_new"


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

    graph.set_entry_point("classify_intent")

    graph.add_conditional_edges(
        "classify_intent",
        route_after_classify,
        {
            "extract_new": "extract_new",
            "extract_edit": "extract_edit",
            "chit_chat": "chit_chat",
        },
    )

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
