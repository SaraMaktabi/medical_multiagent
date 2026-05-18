# backend/app/nodes/diagnostic_agent.py

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from app.state import MedicalState
from app.tools.patient_tools import CLINICAL_QUESTIONS
import os


def diagnostic_agent_node(state: MedicalState) -> MedicalState:
    """
    Diagnostic Agent - Version avec sécurité anti-boucle.
    """
    patient_responses = state.get("patient_responses", [])
    patient_case = state.get("patient_case", "")
    diagnostic_summary = state.get("diagnostic_summary", "")
    waiting_for_patient = state.get("waiting_for_patient", False)
    iteration_count = state.get("iteration_count", 0)
    
    num_responses = len(patient_responses)
    
    print(f"🔵 DIAGNOSTIC - Réponses: {num_responses}/5, Synthèse: {bool(diagnostic_summary)}, Attente: {waiting_for_patient}, Itération: {iteration_count}")
    
    # 🔥 SÉCURITÉ : Éviter les boucles infinies
    if iteration_count > 50:
        print("⚠️ ARRÊT D'URGENCE - Trop d'itérations")
        return {
            **state,
            "next": "FINISH",
            "session_complete": True,
            "error": "Trop d'itérations"
        }
    
    # 🔥 Cas 1: En attente de réponse patient - NE RIEN FAIRE
    if waiting_for_patient and num_responses < 5:
        print("⏳ En attente réponse patient...")
        return {
            **state,
            "next": "supervisor",
            "iteration_count": iteration_count + 1
        }
    
    # 🔥 Cas 2: 5 réponses reçues - générer la synthèse (une seule fois)
    if num_responses >= 5 and not diagnostic_summary:
        print("📊 GÉNÉRATION DE LA SYNTHÈSE")
        
        # Synthèse basique (pas d'appel OpenAI pour éviter les timeout dans Studio)
        diagnostic_summary = f"""
SYNTHÈSE CLINIQUE PRÉLIMINAIRE

Patient: {patient_case}

Récapitulatif des {num_responses} réponses:
"""
        for i, resp in enumerate(patient_responses):
            if i < len(CLINICAL_QUESTIONS):
                diagnostic_summary += f"\nQ{i+1}: {CLINICAL_QUESTIONS[i][:50]}...\nR{i+1}: {resp}\n"
        
        diagnostic_summary += """
Analyse: Le patient a répondu à l'ensemble du questionnaire.
Une évaluation médicale approfondie est recommandée.

Orientation: Consultation avec un médecin généraliste.
"""
        
        interim_care = """RECOMMANDATIONS GÉNÉRALES:
• Repos adapté
• Hydratation suffisante
• Surveillance des symptômes
• Consulter si aggravation

⚠️ Orientation préliminaire, ne remplace pas une consultation médicale."""
        
        return {
            **state,
            "diagnostic_summary": diagnostic_summary,
            "interim_care": interim_care,
            "waiting_for_patient": False,
            "waiting_for_physician": True,
            "next": "physician_review",  # 🔥 Aller directement au médecin
            "iteration_count": 0  # Réinitialiser le compteur
        }
    
    # 🔥 Cas 3: Synthèse déjà générée - aller au médecin
    if diagnostic_summary and not state.get("physician_treatment"):
        print("✅ Synthèse existante → physician_review")
        return {
            **state,
            "waiting_for_physician": True,
            "next": "physician_review",
            "iteration_count": iteration_count + 1
        }
    
    # 🔥 Cas 4: Moins de 5 réponses - poser une question
    if num_responses < 5:
        next_question = CLINICAL_QUESTIONS[num_responses] if num_responses < len(CLINICAL_QUESTIONS) else "Question suivante"
        print(f"📝 Poser question {num_responses + 1}: {next_question[:50]}...")
        return {
            **state,
            "current_question": next_question,
            "waiting_for_patient": True,
            "next": "supervisor",
            "iteration_count": iteration_count + 1
        }
    
    # Fallback sécurité
    print("⚠️ Fallback → FINISH")
    return {
        **state,
        "next": "FINISH",
        "session_complete": True,
        "iteration_count": iteration_count + 1
    }