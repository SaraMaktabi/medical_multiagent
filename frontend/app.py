"""
Frontend Streamlit — Système Multi-Agents Médical
Lancer avec : streamlit run frontend/app.py
"""

import streamlit as st
import requests
import time
from datetime import datetime

API_BASE = "http://localhost:8000"

CLINICAL_QUESTIONS = [
    "Quels sont vos symptômes principaux et depuis combien de temps les ressentez-vous ?",
    "Avez-vous de la fièvre ? Si oui, quelle est votre température ?",
    "Avez-vous des antécédents médicaux ou des maladies chroniques connues ?",
    "Prenez-vous actuellement des médicaments ? Si oui, lesquels ?",
    "Avez-vous des allergies connues (médicaments, aliments, etc.) ?",
]

st.set_page_config(
    page_title="Système Multi-Agents Médical",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.main-title {
    font-size:2rem; font-weight:bold; color:#1a5276;
    text-align:center; padding:1rem 0;
    border-bottom:3px solid #2e86c1; margin-bottom:1.5rem;
}
.step-badge {
    display:inline-block; background:#2e86c1; color:white;
    padding:4px 14px; border-radius:20px; font-size:0.85rem;
    font-weight:bold; margin-bottom:0.8rem;
}
.info-box {
    background:#eaf4fb; border-left:5px solid #2e86c1;
    padding:1rem; border-radius:0 8px 8px 0; margin:0.5rem 0;
}
.warning-box {
    background:#fef9e7; border-left:5px solid #f39c12;
    padding:1rem; border-radius:0 8px 8px 0; margin:0.5rem 0;
}
.success-box {
    background:#eafaf1; border-left:5px solid #27ae60;
    padding:1rem; border-radius:0 8px 8px 0; margin:0.5rem 0;
}
.question-card {
    background:#f8f9fa; border:2px solid #2e86c1;
    border-radius:10px; padding:1.2rem; margin:1rem 0;
}
.qa-agent {
    background:#eaf4fb; border-radius:10px 10px 10px 0;
    padding:8px 14px; margin:6px 0 2px 0; font-style:italic;
}
.qa-patient {
    background:#eafaf1; border-radius:10px 10px 0 10px;
    padding:8px 14px; margin:2px 0 10px 0; text-align:right;
}
.chip { display:inline-block; padding:2px 10px; border-radius:12px; font-size:0.78rem; font-weight:bold; margin-right:6px; }
.chip-b { background:#2e86c1; color:white; }
.chip-g { background:#27ae60; color:white; }
.chip-o { background:#e67e22; color:white; }
.disclaimer {
    background:#fdf2f8; border:2px solid #a569bd; border-radius:8px;
    padding:1rem; text-align:center; font-style:italic;
    color:#6c3483; margin:1rem 0;
}
.progress-step { padding:8px 14px; border-radius:6px; margin:4px 0; font-size:0.9rem; }
.s-active { background:#2e86c1; color:white; font-weight:bold; }
.s-done   { background:#27ae60; color:white; }
.s-pend   { background:#ecf0f1; color:#7f8c8d; }
.report-box {
    background:#fafafa; border:1px solid #d5d8dc; border-radius:10px;
    padding:1.5rem; line-height:1.8; white-space:pre-wrap;
}
</style>
""", unsafe_allow_html=True)

# ── Session state ──────────────────────────────────────────────────────────────

def init():
    """Initialise toutes les variables de session."""
    defaults = {
        "thread_id": None, 
        "phase": "start",
        "question_number": 1,  # 🔥 CORRIGÉ : commencer à 1
        "current_question": "",
        "patient_responses": [], 
        "patient_case": "",
        "diagnostic_summary": "", 
        "interim_care": "",
        "physician_treatment": "", 
        "final_report": "",
        "err": "",
        "waiting_for_patient": False,
        "waiting_for_physician": False,
        "diagnostic_complete": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init()

# ── API helpers ────────────────────────────────────────────────────────────────

def api_post(endpoint, data):
    """Effectue une requête POST vers l'API."""
    try:
        r = requests.post(f"{API_BASE}{endpoint}", json=data, timeout=90)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.session_state["err"] = (
            "❌ Impossible de joindre l'API FastAPI.\n"
            "Lancez le serveur : cd backend && uvicorn main:app --reload"
        )
    except requests.exceptions.HTTPError as e:
        st.session_state["err"] = f"❌ Erreur API ({e.response.status_code}): {e.response.text}"
    except Exception as e:
        st.session_state["err"] = f"❌ Erreur : {e}"
    return None


def apply_result(result):
    """Met à jour l'état de session à partir du résultat API."""
    if not result:
        return
    
    # Mettre à jour les champs communs
    if "patient_responses" in result:
        st.session_state["patient_responses"] = result["patient_responses"]
    if "diagnostic_summary" in result and result["diagnostic_summary"]:
        st.session_state["diagnostic_summary"] = result["diagnostic_summary"]
    if "interim_care" in result:
        st.session_state["interim_care"] = result["interim_care"]
    if "waiting_for_patient" in result:
        st.session_state["waiting_for_patient"] = result["waiting_for_patient"]
    if "waiting_for_physician" in result:
        st.session_state["waiting_for_physician"] = result["waiting_for_physician"]
    
    # Déterminer la phase selon le statut
    status = result.get("status", "")
    
    if status == "question":
        st.session_state["phase"] = "questions"
        st.session_state["current_question"] = result.get("current_question", "")
        st.session_state["question_number"] = result.get("question_number", 1)
        st.session_state["diagnostic_complete"] = False
        
    elif status == "physician_review":
        st.session_state["phase"] = "physician"
        st.session_state["diagnostic_summary"] = result.get("diagnostic_summary", st.session_state["diagnostic_summary"])
        st.session_state["interim_care"] = result.get("interim_care", "")
        st.session_state["diagnostic_complete"] = True
        
    elif status == "complete":
        st.session_state["phase"] = "report"
        st.session_state["final_report"] = result.get("final_report", "")
        
    elif status == "processing":
        # En cours de traitement, rester dans la phase actuelle
        pass


def do_start(patient_case):
    """Démarre une nouvelle consultation."""
    # Créer une session
    s = api_post("/sessions/start", {})
    if not s:
        return False
    
    thread_id = s["thread_id"]
    
    # Démarrer la consultation
    r = api_post("/consultation/start", {
        "thread_id": thread_id, 
        "patient_case": patient_case
    })
    if not r:
        return False
    
    # Mettre à jour l'état
    st.session_state.update({
        "thread_id": thread_id,
        "patient_case": patient_case,
        "patient_responses": [],
        "err": "",
        "question_number": 1,
    })
    
    apply_result(r)
    return True


def do_patient(answer):
    """Envoie une réponse patient."""
    r = api_post("/consultation/resume", {
        "thread_id": st.session_state["thread_id"], 
        "patient_response": answer
    })
    if not r:
        return False
    
    st.session_state["err"] = ""
    apply_result(r)
    return True


def do_physician(treatment):
    """Envoie le traitement du médecin."""
    r = api_post("/consultation/resume", {
        "thread_id": st.session_state["thread_id"], 
        "physician_treatment": treatment
    })
    if not r:
        return False
    
    st.session_state.update({"physician_treatment": treatment, "err": ""})
    apply_result(r)
    return True


def reset():
    """Réinitialise complètement la session."""
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    init()


def get_consultation_state():
    """Récupère l'état actuel de la consultation depuis l'API."""
    if not st.session_state["thread_id"]:
        return None
    
    try:
        r = requests.get(f"{API_BASE}/consultation/{st.session_state['thread_id']}", timeout=30)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


# ── Sidebar ────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 🏥 Progression")
    st.markdown("---")
    
    phase = st.session_state["phase"]
    q_num = st.session_state.get("question_number", 1)
    
    order = ["start", "questions", "physician", "report"]
    labels = ["📋 Cas patient", f"❓ Questions ({min(q_num,5)}/5)", "👨‍⚕️ Revue médecin", "📄 Rapport final"]
    
    ci = order.index(phase) if phase in order else 0
    
    for i, (lbl, stp) in enumerate(zip(labels, order)):
        if stp == phase:
            css = "s-active"
        elif i < ci:
            css = "s-done"
        else:
            css = "s-pend"
        st.markdown(f'<div class="progress-step {css}">{lbl}</div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    if st.session_state["thread_id"]:
        st.caption(f"Session : `{st.session_state['thread_id'][:16]}…`")
    
    st.markdown("---")
    st.markdown("**🤖 Agents LangGraph**")
    for a in ["🔵 Supervisor", "🟢 Diagnostic Agent", "🟡 Physician Review *(HITL)*", "🟠 Report Agent"]:
        st.markdown(a)
    
    st.markdown("---")
    st.markdown("**🔌 MCP Server**")
    st.caption("Clinical Knowledge Tool")
    st.markdown("---")
    
    if st.button("🔄 Nouvelle consultation", use_container_width=True):
        reset()
        st.rerun()
    
    st.markdown("""
    <div style="font-size:0.75rem;color:#7f8c8d;text-align:center;margin-top:1rem;">
    Projet académique · EMSI<br>LangGraph Multi-Agent System
    </div>""", unsafe_allow_html=True)

# ── Header ─────────────────────────────────────────────────────────────────────

st.markdown('<div class="main-title">🏥 Système Multi-Agents d\'Orientation Clinique</div>', unsafe_allow_html=True)
st.markdown("""
<div class="disclaimer">
⚠️ Exercice académique — Ce système ne fournit pas de diagnostic définitif
et ne remplace pas une consultation médicale professionnelle.
</div>""", unsafe_allow_html=True)

if st.session_state["err"]:
    st.error(st.session_state["err"])

# ─────────────────────────────────────────────────────────────────────────────
# ÉCRAN 1 — Cas patient
# ─────────────────────────────────────────────────────────────────────────────

if phase == "start":
    st.markdown('<span class="step-badge">ÉTAPE 1 / 4 — Cas patient initial</span>', unsafe_allow_html=True)
    st.markdown("### 📋 Décrivez le motif de consultation")
    st.markdown("""<div class="info-box">Décrivez brièvement le cas du patient.
    Le <strong>Diagnostic Agent</strong> posera ensuite 5 questions cliniques structurées.</div>""", unsafe_allow_html=True)

    col_f, col_d = st.columns([2, 1])
    with col_f:
        st.markdown("**Cas de test rapides :**")
        ca, cb, cc = st.columns(3)
        preset = ""
        with ca:
            if st.button("🫁 Respiratoire", use_container_width=True):
                preset = "Patient de 28 ans, toux sèche depuis 5 jours, fièvre à 38.2°C, légère fatigue. Pas d'antécédents particuliers."
        with cb:
            if st.button("🚨 Red flags", use_container_width=True):
                preset = "Patient de 55 ans, douleur thoracique irradiante vers le bras gauche, transpiration importante, essoufflement depuis 2h."
        with cc:
            if st.button("💊 Cas bénin", use_container_width=True):
                preset = "Patiente de 22 ans, léger mal de tête depuis ce matin lié au manque de sommeil. Pas de fièvre, pas de symptômes associés."

        patient_case = st.text_area(
            "Cas patient", value=preset,
            placeholder="Ex: Patient de 35 ans consultant pour fièvre et toux depuis 3 jours...",
            height=150, label_visibility="collapsed"
        )

        if st.button("🚀 Démarrer la consultation", type="primary", use_container_width=True):
            if not patient_case or len(patient_case.strip()) < 10:
                st.warning("⚠️ Veuillez décrire le cas patient (min. 10 caractères).")
            else:
                with st.spinner("🔄 Initialisation du workflow LangGraph..."):
                    success = do_start(patient_case.strip())
                    if success:
                        st.rerun()

    with col_d:
        st.markdown("#### 📊 Workflow LangGraph")
        st.code("""START
  │
  ▼
Supervisor
  │
  ▼
DiagnosticAgent
  ├─ ask_patient ×5
  └─ interim_care (tool)
  │
  ▼
Supervisor
  │
  ▼
PhysicianReview
  ← Human-in-the-Loop
  │
  ▼
Supervisor
  │
  ▼
ReportAgent
  │
  ▼
END""", language="text")

# ─────────────────────────────────────────────────────────────────────────────
# ÉCRAN 2 — Questions patient
# ─────────────────────────────────────────────────────────────────────────────

elif phase == "questions":
    st.markdown('<span class="step-badge">ÉTAPE 2 / 4 — Questionnaire clinique</span>', unsafe_allow_html=True)
    st.markdown("### ❓ Diagnostic Agent — Questionnaire patient")

    responses = st.session_state.get("patient_responses", [])
    q_num = len(responses) + 1  # 🔥 La prochaine question à poser
    total_questions = 5
    
    st.progress((q_num - 1) / total_questions, text=f"Question {q_num} sur {total_questions}")

    # 🔥 Afficher l'historique uniquement s'il y a des réponses
    if responses and len(responses) > 0:
        st.markdown("**📜 Échanges précédents :**")
        
        for i, resp in enumerate(responses):
            if i < len(CLINICAL_QUESTIONS):
                # Afficher la question (agent)
                st.markdown(f"""
<div class="qa-agent">
    <span class="chip chip-b">🤖 Agent Q{i+1}</span> {CLINICAL_QUESTIONS[i]}
</div>
""", unsafe_allow_html=True)
                # Afficher la réponse (patient)
                st.markdown(f"""
<div class="qa-patient">
    {resp} <span class="chip chip-g">👤 Patient</span>
</div>
""", unsafe_allow_html=True)
        
        st.markdown("---")
    
    # 🔥 Vérifier si toutes les questions sont terminées
    if len(responses) >= total_questions:
        st.info("📊 Questionnaire terminé ! Génération de la synthèse clinique...")
        time.sleep(1)
        # Récupérer l'état depuis l'API
        state = get_consultation_state()
        if state and state.get("diagnostic_summary"):
            st.session_state["diagnostic_summary"] = state["diagnostic_summary"]
            st.session_state["interim_care"] = state.get("interim_care", "")
        st.session_state["phase"] = "physician"
        st.rerun()
        st.stop()
    
    # 🔥 Afficher la question actuelle (NE PAS l'afficher dans l'historique)
    current_q = st.session_state.get("current_question", "")
    if not current_q and q_num <= len(CLINICAL_QUESTIONS):
        current_q = CLINICAL_QUESTIONS[q_num - 1]
    
    st.markdown(f"""
<div class="question-card" style="background:#f0f7ff; border-left:4px solid #2196f3; padding:1rem; border-radius:10px; margin:1rem 0;">
    <span class="chip chip-b" style="background:#2196f3;">🤖 Diagnostic Agent — Question {q_num}/{total_questions}</span>
    <p style="margin-top:10px;font-size:1.05rem;font-weight:500;">{current_q}</p>
</div>
""", unsafe_allow_html=True)
    
    # Formulaire pour la réponse
    with st.form(f"form_q_{q_num}"):
        answer = st.text_area(
            "Votre réponse", 
            placeholder="Décrivez votre situation en détail...", 
            height=120
        )
        
        submitted = st.form_submit_button("✅ Envoyer la réponse", type="primary", use_container_width=True)
        
        if submitted and not answer.strip():
            st.warning("⚠️ Veuillez saisir une réponse avant d'envoyer.")
        elif submitted and answer.strip():
            with st.spinner(f"🔄 Envoi de la réponse {q_num}/{total_questions}..."):
                success = do_patient(answer.strip())
                if success:
                    st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# ÉCRAN 3 — Revue médecin (HITL)
# ─────────────────────────────────────────────────────────────────────────────

elif phase == "physician":
    # 🔥 DEBUG - Afficher ce qu'il y a dans session_state
    st.write("### DEBUG - Contenu de session_state")
    st.write(f"diagnostic_summary: {st.session_state.get('diagnostic_summary', 'VIDE')}")
    st.write(f"interim_care: {st.session_state.get('interim_care', 'VIDE')}")
    st.write(f"patient_responses: {len(st.session_state.get('patient_responses', []))} réponses")
    st.markdown("---")
    
    st.markdown('<span class="step-badge">ÉTAPE 3 / 4 — Revue médecin traitant (HITL)</span>', unsafe_allow_html=True)
    st.markdown("### 👨‍⚕️ Physician Review — Intervention humaine")

    st.markdown("""<div class="warning-box">
    <strong>⏸️ Interruption Human-in-the-Loop</strong><br>
    Le graphe LangGraph est en pause. Examinez la synthèse clinique
    et proposez une conduite à tenir avant la génération du rapport final.
    </div>""", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📊 Synthèse & Recommandation", "📝 Questionnaire patient"])

    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### 🔬 Synthèse clinique préliminaire")
            st.markdown('<div class="info-box"><em>Produite par le Diagnostic Agent (LLM + MCP)</em></div>', unsafe_allow_html=True)
            st.markdown(st.session_state.get("diagnostic_summary", "Génération en cours..."))
        with c2:
            st.markdown("#### 💊 Recommandation intermédiaire")
            st.markdown('<div class="warning-box"><em>Recommandation générale prudente — non définitive</em></div>', unsafe_allow_html=True)
            st.markdown(st.session_state.get("interim_care", ""))

    with tab2:
        responses = st.session_state.get("patient_responses", [])
        for i, resp in enumerate(responses):
            q_txt = CLINICAL_QUESTIONS[i] if i < len(CLINICAL_QUESTIONS) else f"Question {i+1}"
            st.markdown(f"**Q{i+1} :** {q_txt}")
            st.info(resp)

    st.markdown("---")
    st.markdown("#### ✍️ Traitement / Conduite à tenir — Médecin traitant")
    st.markdown("""<div class="warning-box">
    <span class="chip chip-o">👨‍⚕️ Médecin</span>
    Saisissez votre prescription ou conduite à tenir basée sur la synthèse ci-dessus.
    </div>""", unsafe_allow_html=True)

    with st.form("physician_form"):
        physician_input = st.text_area(
            "Traitement",
            placeholder="Ex: Amoxicilline 1g x3/jour pendant 7 jours. Paracétamol 1g si fièvre > 38.5°C. Repos 3 jours...",
            height=180, label_visibility="collapsed"
        )
        if st.form_submit_button("✅ Valider et générer le rapport final", type="primary", use_container_width=True):
            if not physician_input.strip():
                st.warning("⚠️ Veuillez saisir un traitement ou une conduite à tenir.")
            else:
                with st.spinner("🔄 Génération du rapport par le Report Agent..."):
                    success = do_physician(physician_input.strip())
                    if success:
                        st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# ÉCRAN 4 — Rapport final
# ─────────────────────────────────────────────────────────────────────────────

elif phase == "report":
    st.markdown('<span class="step-badge">ÉTAPE 4 / 4 — Rapport final</span>', unsafe_allow_html=True)
    st.markdown("""<div class="success-box">
    <strong>✅ Consultation complète</strong> — Le Report Agent a généré le rapport final structuré.
    </div>""", unsafe_allow_html=True)

    st.markdown("### 📄 Rapport de consultation clinique")

    col_r, col_s = st.columns([2, 1])

    with col_r:
        final_report = st.session_state.get("final_report", "Rapport en cours de génération...")
        st.markdown(f'<div class="report-box">{final_report.replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)

    with col_s:
        st.markdown("#### 📋 Récapitulatif de la session")

        with st.expander("🗒️ Cas initial", expanded=True):
            st.write(st.session_state.get("patient_case", ""))

        with st.expander("❓ Réponses patient (5/5)", expanded=False):
            responses = st.session_state.get("patient_responses", [])
            for i, resp in enumerate(responses):
                q_txt = CLINICAL_QUESTIONS[i] if i < len(CLINICAL_QUESTIONS) else f"Q{i+1}"
                st.markdown(f"**Q{i+1} :** {q_txt}")
                st.info(resp)

        with st.expander("👨‍⚕️ Avis médecin", expanded=False):
            st.write(st.session_state.get("physician_treatment") or "—")

        st.markdown("---")
        
        if st.session_state.get("final_report"):
            st.download_button(
                "⬇️ Télécharger le rapport (.txt)",
                data=st.session_state["final_report"],
                file_name=f"rapport_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
                mime="text/plain",
                use_container_width=True
            )
        
        st.markdown("---")
        
        if st.button("🔄 Nouvelle consultation", type="primary", use_container_width=True):
            reset()
            st.rerun()

    st.markdown("""
    <div class="disclaimer" style="margin-top:2rem;">
    ⚠️ <strong>Ce système ne remplace pas une consultation médicale.</strong><br>
    Ce rapport est produit à titre académique et d'orientation préliminaire uniquement.
    </div>""", unsafe_allow_html=True)