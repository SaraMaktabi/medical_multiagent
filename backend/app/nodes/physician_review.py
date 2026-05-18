# backend/app/nodes/physician_review.py

from app.state import MedicalState


def physician_review_node(state: MedicalState) -> MedicalState:
    """
    PhysicianReview - Attend l'intervention du médecin.
    """
    print("🟡 PHYSICIAN REVIEW")
    
    # Si traitement déjà fourni, passer au rapport
    if state.get("physician_treatment"):
        print("   → Traitement reçu, passage au rapport")
        return {
            **state,
            "waiting_for_physician": False,
            "next": "report_agent"
        }
    
    # Sinon, rester en attente
    print("   → En attente du médecin...")
    return {
        **state,
        "waiting_for_physician": True,
        "next": "physician_review"  # Boucle sur lui-même
    }