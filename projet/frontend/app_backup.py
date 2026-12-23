import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd
import plotly.express as px
from frontend.api_client import APIClient
from datetime import datetime

st.set_page_config(
    page_title="ReclamAI - Classification Intelligente",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Style CSS personnalisé pour un look plus créatif
st.markdown("""
    <style>
    .main {
        background-color: #f8f9fa;
    }
    .stMetric {
        background-color: #ffffff;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    .confidence-high { color: #28a745; font-weight: bold; }
    .confidence-medium { color: #fd7e14; font-weight: bold; }
    .confidence-low { color: #dc3545; font-weight: bold; }
    div[data-testid="stForm"] {
        background-color: #ffffff;
        padding: 2rem;
        border-radius: 15px;
        border: 1px solid #e0e0e0;
    }
    </style>
    """, unsafe_allow_html=True)

client = APIClient()

# Exemples de réclamations
EXAMPLES = {
    "Normale": "I am writing to dispute a late fee on my credit card. I have always paid on time but missed the last deadline due to a technical error on the website.",
    "Urgente": "URGENT: Someone stole my identity and opened a new mortgage in my name. They are threatening to foreclose on my home! Help immediately!",
    "Vague": "I don't like the service I received from my bank last week. It was bad."
}

# Initialisation du session_state
if "prediction_result" not in st.session_state:
    st.session_state.prediction_result = None
if "history" not in st.session_state:
    st.session_state.history = []
if "input_text" not in st.session_state:
    st.session_state.input_text = ""

def clear_text():
    st.session_state.input_text = ""
    st.session_state.prediction_result = None

def set_example(example_name):
    st.session_state.input_text = EXAMPLES[example_name]
    st.session_state.prediction_result = None

def main():
    st.title("🛡️ ReclamAI")
    st.caption("Plateforme d'analyse et de classification intelligente des réclamations clients")
    
    # Sidebar : Statut de l'API
    with st.sidebar:
        st.header("⚙️ Système")
        health = client.health()
        if "error" in health:
            st.error(f"Backend : Hors-ligne\n\n({health['error']})")
        else:
            st.success("Backend : Opérationnel")
            st.info(f"**Modèle** : {health.get('model_name')}\n\n**Version** : {health.get('model_version')}")
            st.metric("Seuil de confiance", f"{health.get('confidence_threshold')}")

    tab1, tab2 = st.tabs(["🚀 Analyse en Temps Réel", "📊 Tableau de Bord"])

    with tab1:
        render_analysis_tab()

    with tab2:
        render_dashboard_tab()

def render_analysis_tab():
    st.subheader("📝 Nouvelle Analyse")
    
    # Boutons d'exemples
    cols_ex = st.columns([1, 1, 1, 5])
    for i, name in enumerate(EXAMPLES.keys()):
        if cols_ex[i].button(f"Exemple {name}", key=f"ex_{name}"):
            set_example(name)
    
    # Zone de saisie
    text = st.text_area("Texte de la réclamation (en anglais) :", 
                        value=st.session_state.input_text,
                        height=180, 
                        placeholder="Ex: My identity was stolen and...",
                        key="main_input")
    
    col_btn1, col_btn2, _ = st.columns([1, 1, 4])
    submitted = col_btn1.button("🔍 Analyser", type="primary", use_container_width=True)
    if col_btn2.button("🗑️ Effacer", on_click=clear_text, use_container_width=True):
        st.rerun()

    if submitted:
        if len(text.strip()) < 10:
            st.warning("⚠️ Le texte doit faire au moins 10 caractères.")
        else:
            with st.spinner("🧠 Intelligence Artificielle en action..."):
                result = client.predict(text)
                if "error" in result:
                    st.error(result["error"])
                else:
                    st.session_state.prediction_result = result
                    st.session_state.current_text = text

    if st.session_state.prediction_result:
        res = st.session_state.prediction_result
        text = st.session_state.current_text
        
        st.divider()
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown(f"### Résultat : **{res['category']}**")
            
            conf = res['confidence']
            conf_class = "confidence-high" if conf >= 0.7 else "confidence-medium" if conf >= 0.45 else "confidence-low"
            st.markdown(f"Confiance : <span class='{conf_class}'>{conf:.2%}</span>", unsafe_allow_html=True)
            st.progress(conf)
            
            if res.get('needs_human_review'):
                st.warning("🕵️ **Revue Humaine Requise** : La confiance est faible.")
                with st.expander("Voir les alternatives probables"):
                    for item in res['top_categories'][1:]:
                        st.write(f"- {item['category']} : {item['confidence']:.2%}")

        with col2:
            if res.get('urgent'):
                st.error("🚨 **ALERTE URGENCE**")
                for reason in res['urgency_reasons']:
                    st.markdown(f"- **{reason['description']}**")
            else:
                st.success("✅ **Priorité Normale**")

        # Formulaire de validation
        st.divider()
        with st.expander("🖊️ Valider ou Corriger la décision", expanded=True):
            cats_resp = client.get_categories()
            categories = [c['category'] for c in cats_resp] if "error" not in cats_resp else [res['category']]

            with st.form("correction_form"):
                c1, c2 = st.columns(2)
                final_cat = c1.selectbox("Catégorie finale :", options=categories, 
                                        index=categories.index(res['category']) if res['category'] in categories else 0)
                is_urgent_real = c2.radio("L'urgence était-elle justifiée ?", options=[True, False], 
                                          index=0 if res['urgent'] else 1, horizontal=True)
                
                agent_id = st.text_input("ID Agent :", value="Agent_01")
                comment = st.text_area("Note interne :", max_chars=1000)
                
                if st.form_submit_button("✅ Enregistrer la décision", use_container_width=True):
                    with st.spinner("Synchronisation..."):
                        corr_res = client.send_correction(text, final_cat, is_urgent_real, agent_id, comment)
                        if "error" in corr_res:
                            st.error(corr_res["error"])
                        else:
                            st.success("Décision enregistrée !")
                            st.session_state.history.append({
                                "Date": datetime.now().strftime("%H:%M:%S"),
                                "Texte": text[:50] + "...",
                                "Catégorie": final_cat,
                                "Urgent": "Oui" if is_urgent_real else "Non",
                                "Correction": "Oui" if corr_res.get("is_correction") else "Non",
                                "is_correction": corr_res.get("is_correction", False),
                                "urgent_bool": is_urgent_real
                            })
                            st.session_state.prediction_result = None
                            st.rerun()

def render_dashboard_tab():
    if not st.session_state.history:
        st.info("💡 Aucune donnée de session. Commencez par analyser des réclamations.")
        return

    df = pd.DataFrame(st.session_state.history)
    
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total", len(df))
    c2.metric("Corrections", df["is_correction"].sum())
    c3.metric("Urgences", df["urgent_bool"].sum())
    c4.metric("Taux d'automatisation", f"{((len(df)-df['is_correction'].sum())/len(df)):.0%}")

    col_left, col_right = st.columns([1, 1])
    with col_left:
        fig = px.pie(df, names='Catégorie', title='🏷️ Distribution des Catégories', hole=0.4)
        st.plotly_chart(fig, use_container_width=True)
    
    with col_right:
        fig2 = px.bar(df, x='Date', color='Catégorie', title='🕒 Chronologie des Traitements')
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("📋 Historique de Session")
    st.dataframe(df.drop(columns=['is_correction', 'urgent_bool']), use_container_width=True)
    
    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button("📥 Exporter l'historique (CSV)", csv, "session_history.csv", "text/csv")

if __name__ == "__main__":
    main()
