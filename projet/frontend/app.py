import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from html import escape
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import APIClient

st.set_page_config(
    page_title="ReclamAI | Enterprise Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAVY = "#17243B"
BURGUNDY = "#A63D52"
BLUE = "#4263EB"
IVORY = "#F7F7F5"
WHITE = "#FFFFFF"
MUTED = "#7B8495"
GREEN = "#159B72"
AMBER = "#D99A36"
LINE = "#E8E6E1"
APP_VERSION = "Enterprise v1.2.4"
MIN_CHARS = 10

LOGIC_LABELS = {
    "logistic_regression": "TF-IDF + Logistic Regression",
    "linear_svc": "TF-IDF + Linear SVC",
}


def apply_styles():
    st.markdown(f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {{ font-family: 'Inter', sans-serif; }}

        header[data-testid="stHeader"] {{
            background: {WHITE};
            border-bottom: 1px solid {LINE};
            height: 3.25rem;
            z-index: 100;
        }}
        [data-testid="stDecoration"] {{ display: none; }}

        .stApp {{ background-color: {WHITE}; }}
        .main .block-container {{
            padding-top: 4.6rem !important;
            padding-bottom: 2.5rem !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
            max-width: 1120px;
        }}

        /* Sidebar */
        [data-testid="stSidebar"] {{
            background-color: {IVORY} !important;
            border-right: 1px solid {LINE} !important;
            min-width: 268px !important;
            max-width: 288px !important;
        }}
        [data-testid="stSidebar"] > div:first-child {{
            background-color: {IVORY};
        }}
        [data-testid="stSidebarUserContent"] {{
            padding-top: 1.15rem;
            padding-bottom: 0.75rem;
        }}
        [data-testid="stSidebarNav"] {{ display: none; }}
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{ gap: 0.15rem; }}

        .brand {{
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 0.15rem 0.15rem 0.85rem;
        }}
        .logo-square {{
            background-color: {BURGUNDY};
            color: white;
            width: 36px;
            height: 36px;
            border-radius: 9px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}
        .logo-text {{
            font-size: 1.15rem;
            font-weight: 700;
            color: {NAVY};
            letter-spacing: -0.02em;
            line-height: 1.1;
        }}
        .logo-kicker {{
            font-size: 0.68rem;
            color: {MUTED};
            font-weight: 500;
            margin-top: 1px;
        }}
        .side-rule {{
            height: 1px;
            background: {LINE};
            margin: 0.15rem 0 0.85rem;
            border: 0;
        }}
        .sidebar-section-label {{
            font-size: 0.68rem;
            font-weight: 700;
            color: #A8A296;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin: 0.85rem 0 0.45rem;
            padding: 0 0.1rem;
        }}
        .status-pill {{
            display: flex;
            align-items: center;
            gap: 8px;
            background: {WHITE};
            border: 1px solid {LINE};
            border-radius: 10px;
            padding: 0.55rem 0.7rem;
            color: {GREEN};
            font-weight: 600;
            font-size: 0.88rem;
        }}
        .status-pill.offline {{ color: {BURGUNDY}; }}
        .dot {{
            height: 8px;
            width: 8px;
            background-color: {GREEN};
            border-radius: 50%;
            flex-shrink: 0;
        }}
        .status-pill.offline .dot {{ background-color: {BURGUNDY}; }}
        .spec-card {{
            background: {WHITE};
            border: 1px solid {LINE};
            border-radius: 10px;
            padding: 0.55rem 0.7rem 0.5rem;
            margin-bottom: 0.4rem;
        }}
        .spec-card .k {{
            font-size: 0.68rem;
            color: {MUTED};
            margin: 0 0 0.1rem;
        }}
        .spec-card .v {{
            font-size: 0.84rem;
            font-weight: 650;
            color: {NAVY};
            margin: 0;
            line-height: 1.3;
            word-break: break-word;
        }}
        .spec-card .v.mono {{
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-size: 0.8rem;
            font-weight: 600;
        }}
        .sidebar-footer {{
            margin-top: 1.1rem;
            padding-top: 0.7rem;
            border-top: 1px solid {LINE};
            font-size: 0.72rem;
            color: #B0AAA2;
        }}

        /* Tabs: keep labels and the active underline fully visible */
        .stTabs {{
            margin-top: 0.15rem;
            overflow: visible;
        }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 2rem;
            background: transparent;
            border-bottom: 1px solid {LINE};
            padding: 0.45rem 0.1rem 0;
            margin-bottom: 1.35rem;
            overflow: visible !important;
        }}
        .stTabs [data-baseweb="tab-border"] {{
            background-color: transparent !important;
        }}
        .stTabs button[data-baseweb="tab"] {{
            height: auto !important;
            min-height: 2.7rem;
            background: transparent !important;
            border: none !important;
            padding: 0.55rem 0.05rem 0.7rem !important;
            margin: 0 !important;
            overflow: visible !important;
            color: {MUTED} !important;
            font-weight: 600 !important;
            font-size: 0.92rem !important;
            line-height: 1.35 !important;
        }}
        .stTabs button[data-baseweb="tab"] > div {{
            height: auto !important;
            overflow: visible !important;
            line-height: 1.35 !important;
        }}
        .stTabs button[data-baseweb="tab"] p {{
            margin: 0;
            line-height: 1.35 !important;
            font-size: 0.92rem !important;
        }}
        .stTabs [aria-selected="true"] {{
            color: {BURGUNDY} !important;
            background: transparent !important;
        }}
        .stTabs [data-baseweb="tab-highlight"] {{
            background-color: {BURGUNDY} !important;
            height: 2px !important;
            bottom: 0 !important;
        }}

        .main-title {{
            font-size: 1.55rem;
            font-weight: 700;
            color: {NAVY};
            letter-spacing: -0.02em;
            margin: 0 0 0.2rem;
            line-height: 1.25;
        }}
        .main-subtitle {{
            font-size: 0.9rem;
            color: {MUTED};
            margin: 0 0 1.15rem;
            line-height: 1.45;
        }}
        .section-label {{
            font-size: 1.05rem;
            font-weight: 700;
            color: {NAVY};
            margin: 1.35rem 0 0.55rem;
        }}

        /* Template row: one card, button inside, equal columns */
        div[data-testid="stHorizontalBlock"]:has(.template-card) {{
            align-items: stretch;
            gap: 0.85rem;
        }}
        div[data-testid="stHorizontalBlock"]:has(.template-card) [data-testid="stColumn"] {{
            min-width: 0;
        }}
        div[data-testid="stHorizontalBlock"]:has(.template-card) [data-testid="stVerticalBlockBorderWrapper"] {{
            background: {WHITE};
            border: 1px solid {LINE} !important;
            border-radius: 12px !important;
            height: 100%;
        }}
        div[data-testid="stHorizontalBlock"]:has(.template-card) [data-testid="stVerticalBlock"] {{
            gap: 0.15rem;
            height: 100%;
        }}
        .template-card {{ padding: 0.15rem 0.15rem 0.15rem; }}
        .template-icon {{ line-height: 0; margin-bottom: 0.45rem; }}
        .template-title {{
            font-size: 0.95rem;
            font-weight: 700;
            color: {NAVY};
            margin: 0;
            line-height: 1.3;
        }}
        .template-desc {{
            font-size: 0.78rem;
            color: {MUTED};
            margin: 0.2rem 0 0.55rem;
        }}
        div[data-testid="stHorizontalBlock"]:has(.template-card) .stButton {{
            margin-top: auto;
        }}
        div[data-testid="stHorizontalBlock"]:has(.template-card) .stButton > button {{
            width: 100%;
            background: {IVORY} !important;
            color: {NAVY} !important;
            border: 1px solid {LINE} !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            font-size: 0.82rem !important;
            padding: 0.4rem 0.75rem !important;
            min-height: 2.2rem;
        }}
        div[data-testid="stHorizontalBlock"]:has(.template-card) .stButton > button:hover {{
            border-color: {BURGUNDY} !important;
            color: {BURGUNDY} !important;
        }}

        .stTextArea textarea {{
            border-radius: 12px !important;
            border: 1px solid {LINE} !important;
            padding: 0.95rem 1rem !important;
            font-size: 0.95rem !important;
            line-height: 1.5 !important;
            background: {WHITE} !important;
            color: {NAVY} !important;
        }}
        .stTextArea textarea:focus {{
            border-color: {BURGUNDY} !important;
            box-shadow: 0 0 0 3px rgba(166, 61, 82, 0.12);
        }}
        .char-meta {{
            font-size: 0.75rem;
            color: {MUTED};
            margin: -0.35rem 0 0.65rem;
        }}
        .char-meta.warn {{ color: {AMBER}; }}

        .stButton > button {{
            border-radius: 8px !important;
            font-weight: 600 !important;
        }}
        .stButton > button[kind="primary"] {{
            background-color: {BURGUNDY} !important;
            color: white !important;
            border: none !important;
        }}
        .stButton > button[kind="primary"]:hover {{
            background-color: #8E3346 !important;
        }}
        div[data-testid="stHorizontalBlock"]:has(.action-anchor) .stButton > button {{
            min-height: 2.55rem;
        }}

        .result-kicker {{
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            color: {MUTED};
            margin: 0 0 0.3rem;
        }}
        .result-category {{
            font-size: 1.2rem;
            font-weight: 700;
            color: {NAVY};
            margin: 0 0 0.75rem;
            line-height: 1.3;
        }}
        .confidence-row {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            gap: 0.75rem;
        }}
        .confidence-row strong {{
            font-size: 1.25rem;
            color: {NAVY};
        }}
        .confidence-row span {{
            font-size: 0.75rem;
            color: {MUTED};
        }}
        .confidence-track {{
            height: 8px;
            background: #EEECE8;
            border-radius: 99px;
            overflow: hidden;
            margin: 0.45rem 0 0.7rem;
        }}
        .confidence-fill {{
            height: 100%;
            border-radius: 99px;
        }}
        .badge {{
            display: inline-block;
            border-radius: 999px;
            padding: 0.2rem 0.6rem;
            font-size: 0.75rem;
            font-weight: 600;
        }}
        .badge-review {{ background: #FBF3E4; color: #8A5A12; }}
        .badge-ok {{ background: #E7F6F0; color: #0E7A58; }}
        .badge-urgent {{ background: #F8E8EB; color: {BURGUNDY}; }}
        .badge-calm {{ background: #E7F6F0; color: #0E7A58; }}
        .alt-row {{
            display: flex;
            justify-content: space-between;
            gap: 0.75rem;
            font-size: 0.8rem;
            padding: 0.28rem 0;
            color: {NAVY};
        }}
        .reason {{
            background: #FBF6F7;
            border: 1px solid #F0DDE1;
            border-radius: 8px;
            padding: 0.55rem 0.65rem;
            margin-bottom: 0.4rem;
        }}
        .reason p {{ margin: 0; font-size: 0.78rem; color: {NAVY}; }}
        .reason .match {{ color: {MUTED}; font-size: 0.72rem; margin-top: 0.15rem; }}

        .metric-card {{
            border: 1px solid {LINE};
            border-radius: 12px;
            padding: 1.05rem 1rem;
            text-align: center;
            background: {WHITE};
        }}
        .metric-label {{
            font-size: 0.72rem;
            font-weight: 700;
            color: {MUTED};
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin: 0 0 0.35rem;
        }}
        .metric-value {{
            font-size: 1.45rem;
            font-weight: 700;
            color: {NAVY};
            margin: 0;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.panel-anchor) {{
            border: 1px solid {LINE} !important;
            border-radius: 12px !important;
            background: {WHITE};
            padding: 0.35rem 0.4rem 0.6rem;
            margin-bottom: 0.8rem;
        }}
        </style>
    """, unsafe_allow_html=True)


def get_svg(name):
    icons = {
        "shield": (
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>'
        ),
        "file": (
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#A63D52" stroke-width="2.2">'
            '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>'
            '<polyline points="14 2 14 8 20 8"></polyline>'
            '<line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>'
        ),
        "alert": (
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#A63D52" stroke-width="2.2">'
            '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>'
            '<line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>'
        ),
        "user": (
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#A63D52" stroke-width="2.2">'
            '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>'
        ),
    }
    return icons.get(name, "")


client = APIClient()

EXAMPLES = {
    "Late Fee Dispute": "I am writing to dispute a late fee on my credit card. I have always paid on time but missed the last deadline due to a technical error on the website.",
    "Identity Theft": "URGENT: Someone stole my identity and opened a new mortgage in my name. They are threatening to foreclose on my home! Help immediately!",
    "Poor Service": "I don't like the service I received from my bank last week. It was bad.",
}

TEMPLATES = [
    {"name": "Late Fee Dispute", "desc": "Billing issues", "icon": "file"},
    {"name": "Identity Theft", "desc": "Security issues", "icon": "alert"},
    {"name": "Poor Service", "desc": "Service quality", "icon": "user"},
]

if "prediction_result" not in st.session_state:
    st.session_state.prediction_result = None
if "history" not in st.session_state:
    st.session_state.history = []
if "input_text" not in st.session_state:
    st.session_state.input_text = ""
if "current_text" not in st.session_state:
    st.session_state.current_text = ""
if "main_input" not in st.session_state:
    st.session_state.main_input = st.session_state.input_text


def clear_text():
    st.session_state.input_text = ""
    st.session_state.main_input = ""
    st.session_state.prediction_result = None
    st.session_state.current_text = ""


def set_example(example_name):
    st.session_state.input_text = EXAMPLES[example_name]
    st.session_state.main_input = EXAMPLES[example_name]
    st.session_state.prediction_result = None


def logic_label(model_name):
    if not model_name:
        return LOGIC_LABELS["logistic_regression"]
    key = str(model_name).strip().lower().replace(" ", "_")
    return LOGIC_LABELS.get(key, str(model_name))


def render_sidebar():
    health = client.health(timeout=2)
    online = isinstance(health, dict) and "error" not in health
    model_name = health.get("model_name") if online else None
    build_id = health.get("model_version") if online else None
    threshold = health.get("confidence_threshold") if online else None
    threshold_label = f"{float(threshold):.2f}" if isinstance(threshold, (int, float)) else "Unavailable"
    build_label = build_id or "Unavailable"
    status_class = "status-pill" if online else "status-pill offline"
    status_text = "Engine Active" if online else "Engine Offline"

    st.markdown(
        f"""
        <div class="brand">
            <div class="logo-square">{get_svg("shield")}</div>
            <div>
                <div class="logo-text">ReclamAI</div>
                <div class="logo-kicker">Complaint intelligence</div>
            </div>
        </div>
        <div class="side-rule"></div>
        <div class="sidebar-section-label">Platform Status</div>
        <div class="{status_class}"><span class="dot"></span>{status_text}</div>
        <div class="sidebar-section-label">System Specs</div>
        <div class="spec-card">
            <p class="k">Logic Core</p>
            <p class="v">{escape(logic_label(model_name))}</p>
        </div>
        <div class="spec-card">
            <p class="k">Build ID</p>
            <p class="v mono">{escape(str(build_label))}</p>
        </div>
        <div class="spec-card">
            <p class="k">Confidence Min</p>
            <p class="v">{escape(threshold_label)}</p>
        </div>
        <div class="sidebar-footer">{APP_VERSION}</div>
        """,
        unsafe_allow_html=True,
    )
    if not online and isinstance(health, dict) and health.get("error"):
        st.caption(health["error"])


def render_analysis_hub():
    st.markdown('<p class="main-title">Intelligence Hub</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="main-subtitle">Intelligent customer complaint analysis and risk detection</p>',
        unsafe_allow_html=True,
    )

    columns = st.columns(3, gap="medium")
    for col, data in zip(columns, TEMPLATES):
        with col:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="template-card">
                        <div class="template-icon">{get_svg(data["icon"])}</div>
                        <p class="template-title">{escape(data["name"])}</p>
                        <p class="template-desc">{escape(data["desc"])}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button("Load Template", key=f"btn_{data['name']}", use_container_width=True):
                    set_example(data["name"])
                    st.rerun()

    st.markdown('<div class="section-label">Customer Communication</div>', unsafe_allow_html=True)
    text = st.text_area(
        label="Customer Communication",
        height=168,
        placeholder="Enter the customer complaint in English (at least 10 characters).",
        label_visibility="collapsed",
        key="main_input",
    )
    st.session_state.input_text = text
    char_count = len(text.strip())
    meta_class = "char-meta warn" if char_count < MIN_CHARS else "char-meta"
    st.markdown(
        f'<p class="{meta_class}">{char_count} characters · minimum {MIN_CHARS}</p>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="action-anchor"></div>', unsafe_allow_html=True)
    analyze_col, clear_col, _rest = st.columns([1.45, 1, 3.4])
    analyze = analyze_col.button(
        "Analyze Complaint", type="primary", use_container_width=True, key="analyze_btn"
    )
    clear_col.button("Clear", on_click=clear_text, use_container_width=True, key="clear_btn")

    if analyze:
        if char_count < MIN_CHARS:
            st.warning("The complaint must contain at least 10 characters before it can be analyzed.")
        else:
            with st.spinner("Classifying the complaint..."):
                result = client.predict(text)
            if "error" in result:
                st.error(result["error"])
            else:
                st.session_state.prediction_result = result
                st.session_state.current_text = text

    if st.session_state.prediction_result:
        render_prediction(st.session_state.prediction_result)


def render_prediction(res):
    confidence = float(res.get("confidence") or 0)
    threshold = res.get("confidence_threshold")
    threshold_label = f"{float(threshold):.2f}" if isinstance(threshold, (int, float)) else "—"
    if confidence >= 0.7:
        bar_color = GREEN
    elif confidence >= 0.45:
        bar_color = AMBER
    else:
        bar_color = BURGUNDY
    review = bool(res.get("needs_human_review"))
    urgent = bool(res.get("urgent"))

    st.markdown('<div class="section-label">Analysis</div>', unsafe_allow_html=True)
    left, right = st.columns([1.45, 1], gap="medium")

    with left:
        with st.container(border=True):
            st.markdown('<div class="panel-anchor"></div>', unsafe_allow_html=True)
            st.markdown('<p class="result-kicker">Proposed category</p>', unsafe_allow_html=True)
            st.markdown(
                f'<p class="result-category">{escape(str(res.get("category", "—")))}</p>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f"""
                <div class="confidence-row">
                    <strong>{confidence:.1%}</strong>
                    <span>Review threshold {escape(threshold_label)}</span>
                </div>
                <div class="confidence-track">
                    <div class="confidence-fill" style="width:{min(confidence, 1) * 100:.1f}%; background:{bar_color};"></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if review:
                st.markdown(
                    '<span class="badge badge-review">Human review recommended</span>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<span class="badge badge-ok">Above the review threshold</span>',
                    unsafe_allow_html=True,
                )
            alternatives = res.get("top_categories") or []
            if alternatives:
                rows = "".join(
                    f'<div class="alt-row"><span>{escape(str(item.get("category", "")))}</span>'
                    f'<strong>{float(item.get("confidence") or 0):.1%}</strong></div>'
                    for item in alternatives
                )
                st.markdown(f'<div style="margin-top:0.85rem">{rows}</div>', unsafe_allow_html=True)

    with right:
        with st.container(border=True):
            st.markdown('<div class="panel-anchor"></div>', unsafe_allow_html=True)
            st.markdown('<p class="result-kicker">Urgency</p>', unsafe_allow_html=True)
            if urgent:
                st.markdown('<span class="badge badge-urgent">Urgent</span>', unsafe_allow_html=True)
            else:
                st.markdown('<span class="badge badge-calm">Normal priority</span>', unsafe_allow_html=True)
            score = res.get("urgency_score")
            limit = res.get("urgency_threshold")
            if score is not None and limit is not None:
                st.caption(f"Score {score} · rule threshold {limit}")
            reasons = res.get("urgency_reasons") or []
            if reasons:
                blocks = []
                for reason in reasons:
                    blocks.append(
                        "<div class='reason'>"
                        f"<p>{escape(str(reason.get('description', '')))}</p>"
                        f"<p class='match'>Match: {escape(str(reason.get('match', '')))}</p>"
                        "</div>"
                    )
                st.markdown("".join(blocks), unsafe_allow_html=True)
            elif not urgent:
                st.caption("No urgency rule matched this complaint.")

    render_decision_form(res)


def render_decision_form(res):
    cats_resp = client.get_categories()
    if isinstance(cats_resp, list) and cats_resp:
        categories = [item["category"] for item in cats_resp if item.get("category")]
    else:
        categories = []
    proposed = res.get("category")
    if proposed and proposed not in categories:
        categories = [proposed, *categories]
    if not categories and proposed:
        categories = [proposed]

    with st.container(border=True):
        st.markdown('<div class="panel-anchor"></div>', unsafe_allow_html=True)
        st.markdown('<p class="result-kicker">Agent decision</p>', unsafe_allow_html=True)
        st.markdown(
            '<p class="template-desc">Confirm the proposed category or correct it. The decision is stored by the API.</p>',
            unsafe_allow_html=True,
        )
        with st.form("audit_form", border=False):
            choice_col, urgent_col = st.columns(2)
            final_category = choice_col.selectbox(
                "Final category",
                options=categories or [proposed or ""],
                index=categories.index(proposed) if proposed in categories else 0,
            )
            urgency_choice = urgent_col.radio(
                "Final urgency",
                options=["Urgent", "Normal"],
                index=0 if res.get("urgent") else 1,
                horizontal=True,
            )
            agent_id = st.text_input("Analyst reference", value="Agent_01")
            comment = st.text_area("Internal note", height=80, max_chars=1000)
            submitted = st.form_submit_button("Submit decision", type="primary", use_container_width=True)

        if submitted:
            final_urgent = urgency_choice == "Urgent"
            note = comment.strip() or None
            analyst = agent_id.strip() or None
            with st.spinner("Saving the decision..."):
                saved = client.send_correction(
                    st.session_state.current_text,
                    final_category,
                    final_urgent,
                    analyst,
                    note,
                )
            if isinstance(saved, dict) and "error" in saved:
                st.error(saved["error"])
            else:
                preview = st.session_state.current_text.strip().replace("\n", " ")
                if len(preview) > 42:
                    preview = preview[:42] + "..."
                st.session_state.history.append({
                    "Time": datetime.now().strftime("%H:%M"),
                    "Preview": preview,
                    "Category": final_category,
                    "Urgency": "Urgent" if final_urgent else "Normal",
                    "IsCorrection": "Yes" if saved.get("is_correction") else "No",
                })
                st.session_state.prediction_result = None
                st.success("Decision saved.")
                st.rerun()


def render_performance_dashboard():
    st.markdown('<p class="main-title">Session Intelligence</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="main-subtitle">Operational metrics and classification distribution for the active session</p>',
        unsafe_allow_html=True,
    )

    if not st.session_state.history:
        st.info("Performance data will populate as cases are analyzed.")
        return

    frame = pd.DataFrame(st.session_state.history)
    urgent_count = int((frame["Urgency"] == "Urgent").sum()) if "Urgency" in frame else 0
    if "IsCorrection" in frame and len(frame):
        automation = (frame["IsCorrection"] == "No").mean()
    else:
        automation = 1.0

    processed, critical, auto = st.columns(3)
    with processed:
        st.markdown(
            f'<div class="metric-card"><p class="metric-label">Processed</p><p class="metric-value">{len(frame)}</p></div>',
            unsafe_allow_html=True,
        )
    with critical:
        st.markdown(
            f'<div class="metric-card"><p class="metric-label">Critical</p><p class="metric-value">{urgent_count}</p></div>',
            unsafe_allow_html=True,
        )
    with auto:
        st.markdown(
            f'<div class="metric-card"><p class="metric-label">Automation</p><p class="metric-value">{automation:.0%}</p></div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.85rem'></div>", unsafe_allow_html=True)
    chart_left, chart_right = st.columns(2)
    palette = [BURGUNDY, NAVY, BLUE, MUTED, GREEN, AMBER]

    with chart_left:
        with st.container(border=True):
            figure = px.pie(
                frame,
                names="Category",
                title="<b>Intent Distribution</b>",
                hole=0.5,
                color_discrete_sequence=palette,
            )
            figure.update_layout(margin=dict(t=40, b=0, l=0, r=0), height=300)
            st.plotly_chart(figure, use_container_width=True)

    with chart_right:
        with st.container(border=True):
            timeline = px.bar(
                frame,
                x="Time",
                color="Category",
                title="<b>Temporal Flow</b>",
                color_discrete_sequence=palette,
            )
            timeline.update_layout(margin=dict(t=40, b=0, l=0, r=0), height=300)
            st.plotly_chart(timeline, use_container_width=True)

    with st.container(border=True):
        st.markdown(
            '<p style="font-size:0.9rem; font-weight:700; color:#17243B; margin:0 0 0.6rem;">Transaction History</p>',
            unsafe_allow_html=True,
        )
        st.dataframe(frame, use_container_width=True, hide_index=True)


def main():
    apply_styles()
    with st.sidebar:
        render_sidebar()

    analysis_tab, dashboard_tab = st.tabs(["Real-Time Intelligence", "Performance Analytics"])
    with analysis_tab:
        render_analysis_hub()
    with dashboard_tab:
        render_performance_dashboard()


if __name__ == "__main__":
    main()
