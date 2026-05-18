# backend/app/nodes/supervisor.py

from app.state import MedicalState


def supervisor_node(state: MedicalState) -> MedicalState:
    """Superviseur avec sécurité anti-boucle."""
    
    # 🔥 Vérifier si session terminée
    if state.get("session_complete", False):
        print("🏁 Session terminée")
        return {**state, "next": "FINISH"}
    
    if state.get("final_report"):
        print("🏁 Rapport généré")
        return {**state, "next": "FINISH", "session_complete": True}
    
    # Récupérer la prochaine action
    next_action = state.get("next", "diagnostic_agent")
    
    print(f"🟣 SUPERVISOR - next: {next_action}")
    
    # 🔥 Si c'est FINISH, s'arrêter
    if next_action == "FINISH":
        return {**state, "next": "FINISH", "session_complete": True}
    
    # Si c'est physician_review, y aller
    if next_action == "physician_review" or state.get("waiting_for_physician"):
        print("👨‍⚕️ → physician_review")
        return {**state, "next": "physician_review", "waiting_for_physician": True}
    
    # Si c'est report_agent, y aller
    if next_action == "report_agent":
        print("📄 → report_agent")
        return {**state, "next": "report_agent"}
    
    # Si traitement médecin présent, aller au rapport
    if state.get("physician_treatment") and not state.get("final_report"):
        print("📄 Traitement présent → report_agent")
        return {**state, "next": "report_agent"}
    
    # Sinon, aller au diagnostic_agent
    print("❓ → diagnostic_agent")
    return {**state, "next": "diagnostic_agent"}