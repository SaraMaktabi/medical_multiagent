from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid
from app.graph import medical_graph
from app.tools.patient_tools import CLINICAL_QUESTIONS

app = FastAPI(
    title="Système Multi-Agents Médical",
    description="API de diagnostic médical multi-agents avec LangGraph",
    version="1.0.0"
)


# ── Modèles Pydantic ──────────────────────────────────────────────────────────

class StartSessionRequest(BaseModel):
    pass


class StartConsultationRequest(BaseModel):
    thread_id: str
    patient_case: str


class ResumeConsultationRequest(BaseModel):
    thread_id: str
    patient_response: Optional[str] = None
    physician_treatment: Optional[str] = None


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_config(thread_id: str):
    return {"configurable": {"thread_id": thread_id}, "recursion_limit": 100}


def _get_state(thread_id: str) -> dict:
    config = _get_config(thread_id)
    snapshot = medical_graph.get_state(config)
    return dict(snapshot.values) if snapshot else {}


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.post("/sessions/start")
def start_session():
    """Crée une nouvelle session de consultation."""
    thread_id = str(uuid.uuid4())
    return {"thread_id": thread_id, "message": "Session créée."}


@app.post("/consultation/start")
def start_consultation(req: StartConsultationRequest):
    """Démarre une consultation."""
    config = _get_config(req.thread_id)
    
    initial_state = {
        "patient_case": req.patient_case,
        "question_count": 0,
        "patient_responses": [],
        "current_question": CLINICAL_QUESTIONS[0],
        "waiting_for_patient": True,
        "waiting_for_physician": False,
        "session_complete": False,
        "diagnostic_summary": "",
        "interim_care": "",
        "physician_treatment": "",
        "final_report": "",
        "iteration_count": 0,
        "messages": [],
        "next": "diagnostic_agent",
    }
    
    medical_graph.update_state(config, initial_state)
    
    try:
        result = medical_graph.invoke(None, config)
    except Exception as e:
        print(f"Erreur invocation: {e}")
        result = initial_state
    
    return {
        "thread_id": req.thread_id,
        "status": "question",
        "current_question": result.get("current_question", CLINICAL_QUESTIONS[0]),
        "question_count": len(result.get("patient_responses", [])),
        "question_number": len(result.get("patient_responses", [])) + 1,
        "patient_responses": result.get("patient_responses", []),
        "waiting_for_patient": result.get("waiting_for_patient", True),
        "waiting_for_physician": result.get("waiting_for_physician", False),
        "diagnostic_complete": False,
    }


@app.post("/consultation/resume")
def resume_consultation(req: ResumeConsultationRequest):
    """Reprend la consultation."""
    config = _get_config(req.thread_id)
    current_state = _get_state(req.thread_id)

    if not current_state:
        raise HTTPException(status_code=404, detail="Session introuvable.")

    update = {}
    
    # Gestion de la réponse patient
    if req.patient_response is not None:
        responses = list(current_state.get("patient_responses", []))
        
        if req.patient_response and req.patient_response != "__COMPLETE__":
            responses.append(req.patient_response)
            new_question_count = len(responses)
            
            next_question = ""
            if new_question_count < len(CLINICAL_QUESTIONS):
                next_question = CLINICAL_QUESTIONS[new_question_count]
            
            update = {
                "patient_responses": responses,
                "question_count": new_question_count,
                "current_question": next_question,
                "waiting_for_patient": new_question_count < len(CLINICAL_QUESTIONS),
            }
            
            if new_question_count >= len(CLINICAL_QUESTIONS):
                update["waiting_for_patient"] = False
                update["current_question"] = ""
                update["next"] = "diagnostic_agent"
    
    # Gestion du traitement médecin
    elif req.physician_treatment is not None:
        update = {
            "physician_treatment": req.physician_treatment,
            "waiting_for_physician": False,
            "next": "report_agent"
        }
    
    else:
        raise HTTPException(status_code=400, detail="Fournissez patient_response ou physician_treatment.")

    # Mettre à jour l'état
    if update:
        medical_graph.update_state(config, update)
    
    # Exécuter le graphe
    try:
        result = medical_graph.invoke(None, config)
    except Exception as e:
        print(f"❌ Erreur invocation: {e}")
        result = _get_state(req.thread_id)
    
    # Construction de la réponse
    responses = result.get("patient_responses", [])
    question_count = len(responses)
    total_questions = len(CLINICAL_QUESTIONS)
    diagnostic_summary = result.get("diagnostic_summary", "")
    physician_treatment = result.get("physician_treatment", "")
    
    response = {
        "thread_id": req.thread_id,
        "question_count": question_count,
        "patient_responses": responses,
        "waiting_for_patient": result.get("waiting_for_patient", False),
        "waiting_for_physician": result.get("waiting_for_physician", False),
        "session_complete": result.get("session_complete", False),
        "diagnostic_summary": diagnostic_summary,
        "interim_care": result.get("interim_care", ""),
        "physician_treatment": physician_treatment,
    }
    
    # Cas 1: Questionnaire en cours
    if question_count < total_questions and not diagnostic_summary:
        next_q = result.get("current_question", "")
        if not next_q and question_count < total_questions:
            next_q = CLINICAL_QUESTIONS[question_count]
        
        response["status"] = "question"
        response["current_question"] = next_q
        response["question_number"] = question_count + 1
        response["diagnostic_complete"] = False
    
    # Cas 2: Diagnostic terminé, attente médecin
    elif diagnostic_summary and not physician_treatment:
        response["status"] = "physician_review"
        response["diagnostic_summary"] = diagnostic_summary
        response["interim_care"] = result.get("interim_care", "")
        response["diagnostic_complete"] = True
        response["question_number"] = total_questions
        response["waiting_for_physician"] = True
    
    # Cas 3: Rapport final généré
    elif result.get("final_report"):
        response["status"] = "complete"
        response["final_report"] = result.get("final_report", "")
        response["session_complete"] = True
    
    # Cas 4: Traitement reçu, en attente du rapport
    elif physician_treatment and not result.get("final_report"):
        response["status"] = "processing"
    
    # Cas 5: Autre
    else:
        response["status"] = "processing"
    
    return response


@app.get("/consultation/{thread_id}")
def get_consultation(thread_id: str):
    """Retourne l'état courant d'une consultation."""
    state = _get_state(thread_id)
    if not state:
        raise HTTPException(status_code=404, detail="Consultation introuvable.")
    
    responses = state.get("patient_responses", [])
    question_count = len(responses)
    total_questions = len(CLINICAL_QUESTIONS)
    
    return {
        "thread_id": thread_id,
        "patient_case": state.get("patient_case", ""),
        "question_count": question_count,
        "patient_responses": responses,
        "current_question": state.get("current_question", CLINICAL_QUESTIONS[question_count] if question_count < total_questions else ""),
        "diagnostic_summary": state.get("diagnostic_summary", ""),
        "interim_care": state.get("interim_care", ""),
        "physician_treatment": state.get("physician_treatment", ""),
        "waiting_for_patient": state.get("waiting_for_patient", False),
        "waiting_for_physician": state.get("waiting_for_physician", False),
        "session_complete": state.get("session_complete", False),
        "question_number": question_count + 1 if question_count < total_questions else total_questions,
        "diagnostic_complete": bool(state.get("diagnostic_summary")),
    }


@app.get("/consultation/{thread_id}/report")
def get_report(thread_id: str):
    """Retourne le rapport final d'une consultation."""
    state = _get_state(thread_id)
    if not state:
        raise HTTPException(status_code=404, detail="Consultation introuvable.")
    if not state.get("final_report"):
        raise HTTPException(status_code=400, detail="Le rapport n'est pas encore disponible.")
    return {
        "thread_id": thread_id,
        "final_report": state.get("final_report", ""),
    }


@app.get("/")
def root():
    return {"message": "Système Multi-Agents Médical - API opérationnelle"}