import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from frontend.api_client import APIClient
from datetime import datetime

# --- CONFIGURATION ---
st.set_page_config(
    page_title="ReclamAI | Intelligent SaaS Suite",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- THEME & CSS (Refined Design) ---
def apply_custom_design():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
        
        * { font-family: 'Inter', sans-serif; }
        
        /* Main background */
        .stApp { background-color: #FAFAFA; }
        
        /* Sidebar styling - Narrower and more elegant */
        [data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E5E7EB;
            padding-top: 1rem;
        }
        [data-testid="stSidebar"] .stMarkdown, [data-testid="stSidebar"] .stText { color: #374151 !important; }
        
        /* Navigation Sidebar Items */
        .nav-item {
            padding: 0.75rem 1rem;
            margin: 0.25rem 0.5rem;
            border-radius: 6px;
            font-size: 0.875rem;
            font-weight: 500;
            color: #4B5563;
            cursor: pointer;
            transition: all 0.2s;
        }
        .nav-item:hover { background-color: #F3F4F6; }
        .nav-item.active { background-color: #EEF2FF; color: #4F46E5; }

        /* SaaS Cards */
        .saas-card {
            background-color: #FFFFFF;
            padding: 2rem;
            border-radius: 12px;
            border: 1px solid #E5E7EB;
            box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
            margin-bottom: 1.5rem;
        }
        
        /* Professional Headers */
        .section-header {
            font-size: 1.25rem;
            font-weight: 600;
            color: #111827;
            margin-bottom: 0.5rem;
            letter-spacing: -0.025em;
        }
        .section-subheader {
            font-size: 0.875rem;
            color: #6B7280;
            margin-bottom: 2rem;
        }

        /* Buttons - Modern SaaS style */
        .stButton>button {
            border-radius: 6px;
            font-weight: 500;
            font-size: 0.875rem;
            padding: 0.5rem 1rem;
            transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
            border: 1px solid #E5E7EB;
            background-color: white;
            color: #374151;
        }
        .stButton>button:hover {
            border-color: #D1D5DB;
            background-color: #F9FAFB;
            box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
        }
        .stButton>button[kind="primary"] {
            background-color: #4F46E5;
            color: white;
            border: none;
        }
        .stButton>button[kind="primary"]:hover {
            background-color: #4338CA;
            box-shadow: 0 4px 6px -1px rgba(79, 70, 229, 0.2);
        }

        /* Input Fields */
        .stTextArea textarea {
            border-radius: 8px;
            border: 1px solid #E5E7EB;
            padding: 1rem;
            font-size: 0.95rem;
            line-height: 1.5;
            transition: border-color 0.2s;
        }
        .stTextArea textarea:focus {
            border-color: #4F46E5;
            box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
        }

        /* Result Cards */
        .result-container {
            display: flex;
            gap: 2rem;
            margin-top: 2rem;
        }
        .result-card {
            flex: 1;
            background: white;
            border-radius: 12px;
            border: 1px solid #E5E7EB;
            padding: 1.5rem;
        }
        .result-label {
            font-size: 0.75rem;
            font-weight: 600;
            color: #6B7280;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 0.5rem;
        }
        .result-value {
            font-size: 1.5rem;
            font-weight: 700;
            color: #111827;
            margin-bottom: 1rem;
        }

        /* Confidence Progress */
        .confidence-bar {
            height: 8px;
            background-color: #F3F4F6;
            border-radius: 4px;
            overflow: hidden;
            margin: 1rem 0;
        }
        .confidence-fill {
            height: 100%;
            border-radius: 4px;
            transition: width 0.6s ease;
        }

        /* Status Badges */
        .badge {
            display: inline-flex;
            align-items: center;
            padding: 0.125rem 0.625rem;
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: 500;
        }
        .badge-urgent { background-color: #FEE2E2; color: #991B1B; }
        .badge-normal { background-color: #DCFCE7; color: #166534; }
        .badge-review { background-color: #FEF3C7; color: #92400E; }

        /* Metric Grid */
        .metric-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        .metric-card {
            background: white;
            padding: 1.5rem;
            border-radius: 12px;
            border: 1px solid #E5E7EB;
        }
        
        /* Hide default streamlit elements for cleaner look */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header {visibility: hidden;}
        
        /* Padding adjustment */
        .block-container {
            padding-top: 2rem !important;
            padding-bottom: 2rem !important;
        }
        </style>
    """, unsafe_allow_html=True)

# --- LOGIC INITIALIZATION ---
client = APIClient()

EXAMPLES = {
    "Late Fee Dispute": "I am writing to dispute a late fee on my credit card. I have always paid on time but missed the last deadline due to a technical error on the website.",
    "Identity Theft": "URGENT: Someone stole my identity and opened a new mortgage in my name. They are threatening to foreclose on my home! Help immediately!",
    "Poor Service": "I don't like the service I received from my bank last week. It was bad."
}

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

# --- MAIN APP ---
def main():
    apply_custom_design()
    
    # --- SIDEBAR (SaaS Style) ---
    with st.sidebar:
        st.markdown("""
            <div style="padding: 1rem 0.5rem; margin-bottom: 2rem;">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <div style="background-color: #4F46E5; padding: 6px; border-radius: 8px;">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
                    </div>
                    <span style="font-size: 1.25rem; font-weight: 700; color: #111827; letter-spacing: -0.025em;">ReclamAI</span>
                </div>
            </div>
        """, unsafe_allow_html=True)
        
        health = client.health()
        is_up = "error" not in health
        
        st.markdown(f"""
            <div style="padding: 0 0.5rem; margin-bottom: 2rem;">
                <p style="font-size: 0.7rem; font-weight: 600; color: #9CA3AF; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.75rem;">Platform Status</p>
                <div style="display: flex; align-items: center; gap: 8px; background: {"#F0FDF4" if is_up else "#FEF2F2"}; padding: 0.5rem 0.75rem; border-radius: 6px; border: 1px solid {"#DCFCE7" if is_up else "#FEE2E2"};">
                    <span style="height: 8px; width: 8px; background-color: {"#22C55E" if is_up else "#EF4444"}; border-radius: 50%;"></span>
                    <span style="font-size: 0.8125rem; font-weight: 600; color: {"#166534" if is_up else "#991B1B"};">{ "Engine Active" if is_up else "Engine Down" }</span>
                </div>
            </div>
        """, unsafe_allow_html=True)
        
        if is_up:
            st.markdown(f"""
                <div style="padding: 0 0.5rem;">
                    <p style="font-size: 0.7rem; font-weight: 600; color: #9CA3AF; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 1rem;">System Specs</p>
                    <div style="display: flex; flex-direction: column; gap: 12px;">
                        <div style="display: flex; justify-content: space-between;">
                            <span style="font-size: 0.75rem; color: #6B7280;">Logic Core</span>
                            <span style="font-size: 0.75rem; font-weight: 600; color: #374151;">{health.get('model_name')}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span style="font-size: 0.75rem; color: #6B7280;">Build ID</span>
                            <span style="font-size: 0.75rem; font-weight: 600; color: #374151; font-family: monospace;">{health.get('model_version')}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span style="font-size: 0.75rem; color: #6B7280;">Confidence Min</span>
                            <span style="font-size: 0.75rem; font-weight: 600; color: #374151;">{health.get('confidence_threshold')}</span>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)

        st.markdown("<div style='position: fixed; bottom: 20px; left: 20px; color: #9CA3AF; font-size: 0.7rem;'>v1.2.4 Enterprise Edition</div>", unsafe_allow_html=True)

    # --- MAIN CONTENT ---
    tab1, tab2 = st.tabs(["Analysis Hub", "Session Intelligence"])

    with tab1:
        render_analysis_tab()

    with tab2:
        render_dashboard_tab()

def render_analysis_tab():
    st.markdown("<div class='section-header'>Complaint Analysis</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-subheader'>Our proprietary NLP engine classifies customer communications and identifies high-risk issues in real-time.</div>", unsafe_allow_html=True)
    
    # Input Area Card
    with st.container():
        st.markdown("<div class='saas-card'>", unsafe_allow_html=True)
        
        # Examples
        st.markdown("<p style='font-size: 0.75rem; font-weight: 600; color: #6B7280; margin-bottom: 0.75rem;'>SELECT A TEMPLATE</p>", unsafe_allow_html=True)
        cols_ex = st.columns([1, 1, 1, 4])
        for i, name in enumerate(EXAMPLES.keys()):
            if cols_ex[i].button(name, key=f"ex_{name}", use_container_width=True):
                set_example(name)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Input Text
        text = st.text_area(
            "COMMUNICATION CONTENT",
            value=st.session_state.input_text,
            height=220, 
            placeholder="Input complaint text here (minimum 10 characters)...",
            label_visibility="visible",
            key="main_input"
        )
        
        col_btn1, col_btn2, _ = st.columns([1.5, 1, 5])
        submitted = col_btn1.button("Run Intelligence Engine", type="primary", use_container_width=True)
        if col_btn2.button("Reset Input", on_click=clear_text, use_container_width=True):
            st.rerun()
            
        st.markdown("</div>", unsafe_allow_html=True)

    if submitted:
        if len(text.strip()) < 10:
            st.warning("Input is below minimum character threshold (10 characters).")
        else:
            with st.spinner("Processing through ReclamAI Neural Engine..."):
                result = client.predict(text)
                if "error" in result:
                    st.error(result["error"])
                else:
                    st.session_state.prediction_result = result
                    st.session_state.current_text = text

    # Results Display (SaaS Result Grid)
    if st.session_state.prediction_result:
        res = st.session_state.prediction_result
        text_anonymized = st.session_state.current_text
        
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("<div class='section-header'>Analysis Output</div>", unsafe_allow_html=True)
        
        col_res1, col_res2 = st.columns([2, 1])
        
        with col_res1:
            st.markdown("<div class='saas-card' style='height: 100%;'>", unsafe_allow_html=True)
            st.markdown("<p class='result-label'>Primary Classification</p>", unsafe_allow_html=True)
            st.markdown(f"<div class='result-value' style='color: #4F46E5;'>{res['category']}</div>", unsafe_allow_html=True)
            
            conf = res['confidence']
            bar_color = "#10B981" if conf >= 0.7 else "#F59E0B" if conf >= 0.45 else "#EF4444"
            
            st.markdown(f"""
                <p class='result-label'>Confidence Analysis</p>
                <div style='display: flex; justify-content: space-between; align-items: baseline;'>
                    <span style='font-size: 1.25rem; font-weight: 700;'>{conf:.1%}</span>
                    <span style='font-size: 0.75rem; font-weight: 500; color: #9CA3AF;'>Threshold: {res['confidence_threshold']}</span>
                </div>
                <div class='confidence-bar'>
                    <div class='confidence-fill' style='width: {conf*100}%; background-color: {bar_color};'></div>
                </div>
            """, unsafe_allow_html=True)
            
            if res.get('needs_human_review'):
                st.markdown("<span class='badge badge-review'>⚠️ Requires Human Verification</span>", unsafe_allow_html=True)
            else:
                st.markdown("<span class='badge badge-normal'>✔️ Automated Approval</span>", unsafe_allow_html=True)
            
            with st.expander("Detailed Probability Map"):
                for item in res['top_categories']:
                    c_val = item['confidence']
                    st.markdown(f"""
                        <div style='display:flex; justify-content:space-between; margin-bottom:4px;'>
                            <span style='font-size:0.8rem; color:#4B5563;'>{item['category']}</span>
                            <span style='font-size:0.8rem; font-weight:600;'>{c_val:.1%}</span>
                        </div>
                    """, unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

        with col_res2:
            st.markdown("<div class='saas-card' style='height: 100%;'>", unsafe_allow_html=True)
            st.markdown("<p class='result-label'>Risk Assessment</p>", unsafe_allow_html=True)
            
            if res.get('urgent'):
                st.markdown("<div class='result-value' style='color: #EF4444;'>HIGH PRIORITY</div>", unsafe_allow_html=True)
                st.markdown("<p style='font-size: 0.8125rem; color: #6B7280; margin-bottom: 1rem;'>The system identified the following risk indicators:</p>", unsafe_allow_html=True)
                for reason in res['urgency_reasons']:
                    st.markdown(f"""
                        <div style='background: #FFF5F5; padding: 0.75rem; border-radius: 6px; border: 1px solid #FEE2E2; margin-bottom: 0.5rem;'>
                            <p style='margin:0; font-size: 0.75rem; font-weight: 600; color: #991B1B;'>{reason['description']}</p>
                            <p style='margin:0; font-size: 0.7rem; color: #DC2626; font-style: italic;'>Match: "{reason['match']}"</p>
                        </div>
                    """, unsafe_allow_html=True)
            else:
                st.markdown("<div class='result-value' style='color: #10B981;'>LOW PRIORITY</div>", unsafe_allow_html=True)
                st.markdown("<p style='font-size: 0.8125rem; color: #6B7280;'>No critical risk markers were detected in this communication.</p>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

        # Agent Feedback Section
        st.markdown("<br>", unsafe_allow_html=True)
        with st.container():
            st.markdown("<div class='saas-card'>", unsafe_allow_html=True)
            st.markdown("<div class='section-header'>Agent Closing Actions</div>", unsafe_allow_html=True)
            
            cats_resp = client.get_categories()
            categories = [c['category'] for c in cats_resp] if "error" not in cats_resp else [res['category']]

            with st.form("correction_form", border=False):
                c1, c2 = st.columns(2)
                final_cat = c1.selectbox("Validated Category", options=categories, 
                                        index=categories.index(res['category']) if res['category'] in categories else 0)
                is_urgent_real = c2.radio("Confirm Urgency Status", options=[True, False], 
                                          index=0 if res['urgent'] else 1, horizontal=True)
                
                agent_id = st.text_input("Reviewer ID", value="Agent_42")
                comment = st.text_area("Internal Resolution Notes", max_chars=1000, height=80)
                
                if st.form_submit_button("Submit Intelligence Feedback", type="primary", use_container_width=True):
                    with st.spinner("Synchronizing Decision..."):
                        corr_res = client.send_correction(text_anonymized, final_cat, is_urgent_real, agent_id, comment)
                        if "error" in corr_res:
                            st.error(corr_res["error"])
                        else:
                            st.success("Case synchronized and AI model feedback logged.")
                            st.session_state.history.append({
                                "Timestamp": datetime.now().strftime("%H:%M:%S"),
                                "Preview": text_anonymized[:35] + "...",
                                "Category": final_cat,
                                "Urgency": "High" if is_urgent_real else "Low",
                                "AI_Correction": "Yes" if corr_res.get("is_correction") else "No",
                                "is_correction": corr_res.get("is_correction", False),
                                "urgent_bool": is_urgent_real
                            })
                            st.session_state.prediction_result = None
                            st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

def render_dashboard_tab():
    st.markdown("<div class='section-header'>Session Analytics</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-subheader'>Real-time operational KPIs based on the current agent session.</div>", unsafe_allow_html=True)
    
    if not st.session_state.history:
        st.info("Analytics will populate as communications are processed.")
        return

    df = pd.DataFrame(st.session_state.history)
    
    # KPI Grid
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Processed Cases", len(df))
    m2.metric("Manual Overrides", df["is_correction"].sum())
    m3.metric("High-Risk Alerts", df["urgent_bool"].sum())
    precision = ((len(df)-df['is_correction'].sum())/len(df))
    m4.metric("Model Precision", f"{precision:.1%}")

    st.markdown("<br>", unsafe_allow_html=True)
    
    # Charts Section
    col_chart1, col_chart2 = st.columns([1, 1])
    
    with col_chart1:
        st.markdown("<div class='saas-card'>", unsafe_allow_html=True)
        fig = px.pie(
            df, 
            names='Category', 
            title='Classification Distribution',
            hole=0.7,
            color_discrete_sequence=['#4F46E5', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6']
        )
        fig.update_layout(
            margin=dict(t=30, b=0, l=0, r=0), 
            height=300,
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    
    with col_chart2:
        st.markdown("<div class='saas-card'>", unsafe_allow_html=True)
        fig2 = px.bar(
            df, 
            x='Timestamp', 
            color='Category', 
            title='Session Timeline',
            color_discrete_sequence=['#4F46E5', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6']
        )
        fig2.update_layout(margin=dict(t=30, b=0, l=0, r=0), height=300)
        st.plotly_chart(fig2, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # Session Log
    st.markdown("<div class='saas-card'>", unsafe_allow_html=True)
    st.markdown("<p class='section-header' style='font-size: 1rem;'>Session Transaction Log</p>", unsafe_allow_html=True)
    display_df = df.drop(columns=['is_correction', 'urgent_bool'])
    st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="Download Full Session Log (CSV) 📥",
        data=csv,
        file_name=f"reclamai_session_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv",
        use_container_width=True
    )
    st.markdown("</div>", unsafe_allow_html=True)

if __name__ == "__main__":
    main()
