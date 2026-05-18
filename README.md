# 🏥 Système Multi-Agents Médical — LangGraph

Projet académique EMSI — Système d'orientation clinique multi-agents avec LangGraph, FastAPI et Streamlit.

> ⚠️ Ce système est un exercice académique. Il ne fournit pas de diagnostic définitif et ne remplace pas une consultation médicale professionnelle.

---

## 📁 Structure du projet

```
medical_multiagent/
├── backend/
│   ├── app/
│   │   ├── state.py              # MedicalState (TypedDict LangGraph)
│   │   ├── graph.py              # Construction du graphe LangGraph
│   │   ├── api.py                # Endpoints FastAPI
│   │   ├── nodes/
│   │   │   ├── supervisor.py     # Agent Supervisor (routage)
│   │   │   ├── diagnostic_agent.py # Agent Diagnostic (questions + synthèse)
│   │   │   ├── physician_review.py # Physician Review (HITL)
│   │   │   └── report_agent.py   # Report Agent (rapport final)
│   │   └── tools/
│   │       ├── patient_tools.py  # Tool : questions cliniques
│   │       ├── care_tools.py     # Tool : recommandation intermédiaire
│   │       └── mcp_client.py     # Client MCP (connaissances cliniques)
│   ├── main.py                   # Point d'entrée FastAPI
│   ├── langgraph.json            # Config LangGraph Studio
│   ├── .env.example              # Template variables d'environnement
│   └── requirements.txt
├── mcp_server/
│   └── server.py                 # Serveur MCP (Clinical Knowledge Tool)
├── frontend/
│   ├── app.py                    # Interface Streamlit (4 écrans)
│   └── requirements.txt
└── README.md
```

---

## 🚀 Installation et exécution

### Prérequis

- Python 3.11+
- Clé API OpenAI

### 1. Cloner et configurer l'environnement

```bash
# Créer l'environnement virtuel
python -m venv venv
source venv/bin/activate          # Linux/Mac
venv\Scripts\activate             # Windows

# Installer les dépendances backend
cd backend
pip install -r requirements.txt

# Installer les dépendances frontend
cd ../frontend
pip install -r requirements.txt
```

### 2. Configurer les variables d'environnement

```bash
cd backend
cp .env.example .env
# Éditez .env et ajoutez votre clé OpenAI :
# OPENAI_API_KEY=sk-...votre-clé...
```

### 3. Lancer le serveur FastAPI (Terminal 1)

```bash
cd backend
python main.py
# → API disponible sur http://localhost:8000
# → Docs Swagger : http://localhost:8000/docs
```

### 4. Lancer le frontend Streamlit (Terminal 2)

```bash
cd frontend
streamlit run app.py
# → Interface disponible sur http://localhost:8501
```

### 5. (Optionnel) Lancer le serveur MCP (Terminal 3)

```bash
cd mcp_server
python server.py
```

---

## 🧪 LangGraph Studio

Pour visualiser et déboguer le graphe dans LangGraph Studio :

```bash
cd backend
pip install langgraph-cli
langgraph dev
# → Ouvrir http://localhost:8123
```

Le fichier `langgraph.json` pointe vers `app/graph.py:medical_graph`.

---

## 📋 Endpoints FastAPI

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/sessions/start` | Crée une nouvelle session |
| POST | `/consultation/start` | Démarre la consultation avec le cas patient |
| POST | `/consultation/resume` | Reprend la consultation (réponse patient ou médecin) |
| GET | `/consultation/{thread_id}` | État courant de la consultation |
| GET | `/consultation/{thread_id}/report` | Rapport final |

---

## 🔄 Workflow multi-agents

```
START
  │
  ▼
Supervisor              ← Orchestre le routage
  │
  ▼
DiagnosticAgent         ← Pose 5 questions via tool ask_patient
  ├── Tool: ask_patient      (boucle ×5)
  ├── Tool: recommend_interim_care
  └── MCP: get_clinical_knowledge
  │
  ▼
Supervisor
  │
  ▼
PhysicianReview         ← ⏸️ Human-in-the-Loop (médecin traitant)
  │
  ▼
Supervisor
  │
  ▼
ReportAgent             ← Génère le rapport final structuré
  │
  ▼
END
```

---

## 🧪 Jeux de tests

| Cas | Description |
|-----|-------------|
| Syndrome respiratoire | Toux, fièvre modérée, fatigue → antibiotiques si bactérien |
| Red flags | Douleur thoracique + irradiation → urgence cardiaque |
| Cas bénin | Céphalée légère sans fièvre → repos et hydratation |

---

## 📊 Critères d'évaluation couverts

- ✅ Architecture LangGraph avec Supervisor
- ✅ 2 agents métiers (DiagnosticAgent + ReportAgent)
- ✅ Human-in-the-Loop (PhysicianReview)
- ✅ Tools (ask_patient, recommend_interim_care)
- ✅ Intégration MCP (get_clinical_knowledge)
- ✅ API FastAPI (5 endpoints)
- ✅ Frontend Streamlit (4 écrans)
- ✅ Config LangGraph Studio (langgraph.json)
