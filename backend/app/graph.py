# backend/app/graph.py

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from app.state import MedicalState
from app.nodes.supervisor import supervisor_node
from app.nodes.diagnostic_agent import diagnostic_agent_node
from app.nodes.physician_review import physician_review_node
from app.nodes.report_agent import report_agent_node


def build_graph():
    """Construit et retourne le graphe LangGraph médical."""

    graph = StateGraph(MedicalState)

    # Ajout des nœuds
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("diagnostic_agent", diagnostic_agent_node)
    graph.add_node("physician_review", physician_review_node)
    graph.add_node("report_agent", report_agent_node)

    # Point d'entrée
    graph.set_entry_point("supervisor")

    # Edges depuis supervisor (routage conditionnel)
    graph.add_conditional_edges(
        "supervisor",
        lambda state: state.get("next", "diagnostic_agent"),
        {
            "diagnostic_agent": "diagnostic_agent",
            "physician_review": "physician_review",
            "report_agent": "report_agent",
            "END": END,  # 🔥 Ajouter END comme condition d'arrêt
            "FINISH": END,  # 🔥 Aussi FINISH
        }
    )

    # Retour au supervisor depuis chaque agent
    graph.add_edge("diagnostic_agent", "supervisor")
    graph.add_edge("physician_review", "supervisor")

    graph.add_edge("report_agent", END)

    # 🔥 Checkpointer pour persistance mémoire
    checkpointer = MemorySaver()
    compiled = graph.compile(checkpointer=checkpointer)

    return compiled


# Instance globale du graphe
medical_graph = build_graph()