from langchain_core.tools import tool


CLINICAL_QUESTIONS = [
    "Quels sont vos symptômes principaux et depuis combien de temps les ressentez-vous ?",
    "Avez-vous de la fièvre ? Si oui, quelle est votre température ?",
    "Avez-vous des antécédents médicaux ou des maladies chroniques connues ?",
    "Prenez-vous actuellement des médicaments ? Si oui, lesquels ?",
    "Avez-vous des allergies connues (médicaments, aliments, etc.) ?",
]


@tool
def get_next_question(question_count: int) -> str:
    """Retourne la prochaine question à poser au patient selon l'index."""
    if question_count < len(CLINICAL_QUESTIONS):
        return CLINICAL_QUESTIONS[question_count]
    return "Toutes les questions ont été posées."


@tool
def get_all_questions() -> list[str]:
    """Retourne la liste complète des questions cliniques."""
    return CLINICAL_QUESTIONS
