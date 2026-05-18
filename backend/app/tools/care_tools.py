from langchain_core.tools import tool


@tool
def recommend_interim_care(diagnostic_summary: str) -> str:
    """
    Génère une recommandation intermédiaire prudente basée sur la synthèse clinique.
    Cette recommandation ne remplace pas l'avis du médecin.
    """
    base_recommendations = (
        "En attendant la consultation médicale, il est conseillé de :\n"
        "- Se reposer suffisamment\n"
        "- S'hydrater régulièrement (eau, tisanes)\n"
        "- Surveiller l'évolution des symptômes\n"
        "- Consulter rapidement un médecin en cas d'aggravation\n"
        "- Éviter les efforts physiques intenses\n\n"
        "⚠️ Cette recommandation est générale et préliminaire. "
        "Elle ne remplace pas une consultation médicale professionnelle."
    )
    return base_recommendations
