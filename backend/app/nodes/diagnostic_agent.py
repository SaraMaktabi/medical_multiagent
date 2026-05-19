# backend/app/nodes/diagnostic_agent.py

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from app.state import MedicalState
from app.tools.patient_tools import CLINICAL_QUESTIONS
import os


# backend/app/nodes/diagnostic_agent.py

def diagnostic_agent_node(state: MedicalState) -> MedicalState:
    """
    Diagnostic Agent - Génère synthèse ET recommandation personnalisée.
    """
    patient_responses = state.get("patient_responses", [])
    patient_case = state.get("patient_case", "")
    diagnostic_summary = state.get("diagnostic_summary", "")
    
    num_responses = len(patient_responses)
    
    # Si 5 réponses et pas encore de synthèse
    if num_responses >= 5 and not diagnostic_summary:
        print("📊 GÉNÉRATION DE LA SYNTHÈSE ET RECOMMANDATION")
        
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,
            api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Construire le résumé des réponses
        qa_summary = ""
        for i, resp in enumerate(patient_responses):
            if i < len(CLINICAL_QUESTIONS):
                qa_summary += f"Q{i+1}: {CLINICAL_QUESTIONS[i]}\nR{i+1}: {resp}\n\n"
        
        # 🔥 Prompt pour générer synthèse + recommandation
        prompt = f"""Patient: {patient_case}

Questions et réponses:
{qa_summary}

Génère deux parties distinctes:

1. SYNTHÈSE CLINIQUE PRÉLIMINAIRE (6-10 lignes):
   - Résumé du motif de consultation
   - Analyse des symptômes principaux
   - Éléments pertinents de l'anamnèse
   - Orientation clinique suggérée

2. RECOMMANDATIONS INTERMÉDIAIRES personnalisées (5-8 lignes):
   - Conseils spécifiques adaptés aux symptômes décrits
   - Mesures d'auto-soin pertinentes
   - Signes d'alerte à surveiller
   - Délai recommandé pour consulter

IMPORTANT: Adapter les recommandations au cas spécifique du patient.
Réponds en français, professionnel mais accessible."""

        try:
            response = llm.invoke([
                SystemMessage(content="Tu es un assistant médical. Sois précis, personnalisé et utile."),
                HumanMessage(content=prompt)
            ])
            
            content = response.content
            
            # Séparer synthèse et recommandation
            if "SYNTHÈSE" in content and "RECOMMANDATION" in content:
                parts = content.split("RECOMMANDATION")
                diagnostic_summary = parts[0].replace("SYNTHÈSE", "").strip()
                interim_care = "RECOMMANDATION" + parts[1].strip()
            else:
                # Fallback - tout mettre dans la synthèse
                diagnostic_summary = content
                interim_care = generate_fallback_recommendation(patient_responses)
                
        except Exception as e:
            print(f"❌ Erreur LLM: {e}")
            diagnostic_summary = f"Synthèse basée sur {num_responses} réponses. Patient: {patient_case[:100]}"
            interim_care = generate_fallback_recommendation(patient_responses)
        
        return {
            **state,
            "diagnostic_summary": diagnostic_summary,
            "interim_care": interim_care,
            "waiting_for_patient": False,
            "waiting_for_physician": True,
            "next": "physician_review",
        }
    
    # Reste du code pour les questions...


def generate_fallback_recommendation(responses):
    """Génère une recommandation basique de fallback."""
    symptoms = responses[0] if len(responses) > 0 else "symptômes non spécifiés"
    has_fever = "fièvre" in responses[1].lower() if len(responses) > 1 else False
    
    if has_fever:
        return """RECOMMANDATIONS INTERMÉDIAIRES:

• Surveillance de la température toutes les 4 heures
• Hydratation abondante (2L/jour minimum)
• Paracétamol en cas de fièvre > 38.5°C
• Consultation médicale si fièvre persiste > 48h
• Repos au domicile

⚠️ Signes d'alerte: difficultés respiratoires, confusion, douleur intense."""
    
    return f"""RECOMMANDATIONS INTERMÉDIAIRES adaptées à "{symptoms[:100]}":

• Repos adapté à l'intensité des symptômes
• Hydratation régulière (eau, tisanes)
• Surveillance de l'évolution quotidienne
• Consultation médicale si aggravation ou persistance > 72h
• Noter les symptômes pour faciliter la consultation

⚠️ Éviter l'automédication sans avis médical."""