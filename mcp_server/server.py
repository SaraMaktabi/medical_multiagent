"""
Serveur MCP minimal exposant un outil de base de connaissances cliniques.
Lancer avec : python mcp_server/server.py
"""

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
import asyncio
import json

app = Server("clinical-knowledge-server")

CLINICAL_KNOWLEDGE = {
    "fièvre": {
        "description": "Température corporelle supérieure à 38°C",
        "red_flags": ["fièvre > 40°C", "fièvre avec raideur de nuque", "fièvre avec convulsions"],
        "general_advice": "Repos, hydratation, antipyrétiques si nécessaire. Consulter si > 48h ou > 39.5°C."
    },
    "toux": {
        "description": "Réflexe de défense des voies respiratoires",
        "red_flags": ["toux avec hémoptysie", "dyspnée sévère", "cyanose"],
        "general_advice": "Humidifier l'air, éviter les irritants. Consulter si persistance > 3 semaines."
    },
    "douleur_thoracique": {
        "description": "Douleur localisée dans la région thoracique",
        "red_flags": ["douleur irradiante au bras gauche", "douleur avec dyspnée", "douleur sévère brutale"],
        "general_advice": "⚠️ Consulter immédiatement si douleur intense ou associée à dyspnée."
    },
    "céphalée": {
        "description": "Douleur crânienne ou céphalique",
        "red_flags": ["céphalée en coup de tonnerre", "céphalée avec fièvre et raideur nuque", "céphalée avec troubles visuels"],
        "general_advice": "Repos, hydratation, antalgiques simples. Consulter si persistance ou red flags."
    },
}


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="get_clinical_knowledge",
            description="Retourne des informations cliniques sur un symptôme donné, incluant les red flags et les conseils généraux.",
            inputSchema={
                "type": "object",
                "properties": {
                    "symptom": {
                        "type": "string",
                        "description": "Le symptôme à rechercher (ex: fièvre, toux, céphalée)"
                    }
                },
                "required": ["symptom"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if name == "get_clinical_knowledge":
        symptom = arguments.get("symptom", "").lower().strip()
        
        # Recherche partielle
        result = None
        for key in CLINICAL_KNOWLEDGE:
            if key in symptom or symptom in key:
                result = CLINICAL_KNOWLEDGE[key]
                break
        
        if result:
            content = (
                f"**Symptôme**: {symptom}\n"
                f"**Description**: {result['description']}\n"
                f"**Red Flags** (urgence): {', '.join(result['red_flags'])}\n"
                f"**Conseils généraux**: {result['general_advice']}"
            )
        else:
            content = (
                f"Aucune information spécifique trouvée pour '{symptom}'. "
                "Recommandation générale : surveiller l'évolution et consulter un médecin si inquiétude."
            )
        
        return [types.TextContent(type="text", text=content)]
    
    raise ValueError(f"Outil inconnu: {name}")


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
