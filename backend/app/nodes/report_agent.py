# backend/app/nodes/report_agent.py

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from app.state import MedicalState
from datetime import datetime
import os


def report_agent_node(state: MedicalState) -> MedicalState:
    """
    Report Agent - Génère le rapport final.
    """
    print("📄 REPORT AGENT - Début")
    
    # 🔥 Éviter de régénérer plusieurs fois
    if state.get("final_report"):
        print("📄 Rapport déjà généré, arrêt")
        return {**state, "session_complete": True, "next": "END"}
    
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.2,
        api_key=os.getenv("OPENAI_API_KEY")
    )

    diagnostic_summary = state.get("diagnostic_summary", "")
    interim_care = state.get("interim_care", "")
    physician_treatment = state.get("physician_treatment", "")
    patient_case = state.get("patient_case", "")
    patient_responses = state.get("patient_responses", [])
    
    from ..tools.patient_tools import CLINICAL_QUESTIONS
    
    qa_section = ""
    for i, resp in enumerate(patient_responses):
        if i < len(CLINICAL_QUESTIONS):
            qa_section += f"Q{i+1}: {CLINICAL_QUESTIONS[i]}\nR{i+1}: {resp}\n\n"
    
    current_time = datetime.now().strftime("%d/%m/%Y à %H:%M")
    
    system_prompt = """Tu es un assistant médical. Génère un rapport de consultation structuré, clair et professionnel.
Le rapport doit inclure une mention légale. Réponds en français."""
    
    user_prompt = f"""
Génère un rapport final structuré.

**CAS INITIAL:** {patient_case}
**QUESTIONNAIRE:** {qa_section}
**SYNTHÈSE CLINIQUE:** {diagnostic_summary}
**RECOMMANDATIONS:** {interim_care}
**AVIS MÉDECIN:** {physician_treatment}
**DATE:** {current_time}
"""
    
    try:
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ])
        final_report = response.content
        print("✅ Rapport généré")
        
        # 🔥 Retourner avec session_complete=True et next=END
        return {
            **state,
            "final_report": final_report,
            "session_complete": True,
            "next": "END"  # 🔥 Utiliser END, pas FINISH
        }
        
    except Exception as e:
        print(f"❌ Erreur OpenAI: {e}")
        return {
            **state,
            "report_error": str(e),
            "session_complete": True,
            "next": "END"
        }