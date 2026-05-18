# backend/app/graph_studio.py (pour LangGraph Studio uniquement)
from langgraph.graph import StateGraph, END
from app.state import MedicalState
from app.nodes.supervisor import supervisor_node
from app.nodes.diagnostic_agent import diagnostic_agent_node
from app.nodes.physician_review import physician_review_node
from app.nodes.report_agent import report_agent_node


def build_graph():
    """Version SANS checkpointer pour LangGraph Studio."""
    graph = StateGraph(MedicalState)

    graph.add_node("supervisor", supervisor_node)
    graph.add_node("diagnostic_agent", diagnostic_agent_node)
    graph.add_node("physician_review", physician_review_node)
    graph.add_node("report_agent", report_agent_node)

    graph.set_entry_point("supervisor")

    graph.add_conditional_edges(
        "supervisor",
        lambda state: state.get("next", "diagnostic_agent"),
        {
            "diagnostic_agent": "diagnostic_agent",
            "physician_review": "physician_review",
            "report_agent": "report_agent",
            "FINISH": END,
        }
    )

    graph.add_edge("diagnostic_agent", "supervisor")
    graph.add_edge("physician_review", "supervisor")
    graph.add_edge("report_agent", END)

    # 🔥 PAS de checkpointer ici
    compiled = graph.compile()
    return compiled


# Instance pour LangGraph Studio
medical_graph = build_graph()