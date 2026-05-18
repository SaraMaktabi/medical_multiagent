from typing import Annotated, Optional
from typing_extensions import TypedDict, Literal
from langgraph.graph.message import add_messages


class MedicalState(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    next: Literal[
        "diagnostic_agent",
        "physician_review",
        "report_agent",
        "FINISH"
    ]
    question_count: int
    patient_responses: list[str]
    interim_care: str
    diagnostic_summary: str
    physician_treatment: str
    final_report: str
    patient_case: str
    current_question: str
    waiting_for_patient: bool
    waiting_for_physician: bool
    session_complete: bool
    iteration_count: int  # 🔥 NOUVEAU : compteur de sécurité