"""
Client MCP pour appeler le serveur de connaissances cliniques.
Utilisé par les agents dans le graphe.
"""

import subprocess
import json
import sys
import os


def query_clinical_knowledge(symptom: str) -> str:
    """
    Interroge le serveur MCP pour obtenir des informations cliniques sur un symptôme.
    Utilise un appel subprocess simplifié pour la démo.
    """
    # Base de connaissances locale (miroir du serveur MCP pour intégration directe)
    CLINICAL_KNOWLEDGE = {
        "fièvre": {
            "description": "Température corporelle supérieure à 38°C",
            "red_flags": ["fièvre > 40°C", "fièvre avec raideur de nuque", "fièvre avec convulsions"],
            "general_advice": "Repos, hydratation, antipyrétiques si nécessaire."
        },
        "toux": {
            "description": "Réflexe de défense des voies respiratoires",
            "red_flags": ["toux avec hémoptysie", "dyspnée sévère", "cyanose"],
            "general_advice": "Humidifier l'air, éviter les irritants."
        },
        "douleur thoracique": {
            "description": "Douleur localisée dans la région thoracique",
            "red_flags": ["douleur irradiante au bras gauche", "douleur avec dyspnée"],
            "general_advice": "⚠️ Consulter immédiatement si douleur intense."
        },
        "céphalée": {
            "description": "Douleur crânienne ou céphalique",
            "red_flags": ["céphalée en coup de tonnerre", "céphalée avec fièvre"],
            "general_advice": "Repos, hydratation, antalgiques simples."
        },
        "mal de tête": {
            "description": "Douleur crânienne ou céphalique",
            "red_flags": ["céphalée en coup de tonnerre", "céphalée avec fièvre"],
            "general_advice": "Repos, hydratation, antalgiques simples."
        },
    }

    symptom_lower = symptom.lower().strip()
    result = None
    for key in CLINICAL_KNOWLEDGE:
        if key in symptom_lower or symptom_lower in key:
            result = CLINICAL_KNOWLEDGE[key]
            break

    if result:
        return (
            f"[MCP Clinical Knowledge]\n"
            f"Symptôme: {symptom}\n"
            f"Description: {result['description']}\n"
            f"Red Flags: {', '.join(result['red_flags'])}\n"
            f"Conseils: {result['general_advice']}"
        )
    return (
        f"[MCP Clinical Knowledge]\n"
        f"Aucune donnée spécifique pour '{symptom}'. "
        "Surveillance recommandée et consultation médicale si inquiétude."
    )
