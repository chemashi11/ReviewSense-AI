
"""ReviewSense AI â€” redesigned Streamlit dashboard UI."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.file_extraction import inspect_csv_upload, records_frame
from src.recommendations import aggregate_recommendations, analyze_review_feedback
from src.clipboard_upload import render_clipboard_image_upload


# ---------------------------------------------------------
# DESIGN SYSTEM
# ---------------------------------------------------------

COLORS = {
    "navy": "#12263A",
    "navy_light": "#1B3852",
    "purple": "#127C71",
    "purple_light": "#E7F5F2",
    "background": "#F3F6F9",
    "white": "#FFFFFF",
    "text": "#172B3F",
    "muted": "#516477",
    "border": "#D9E2EA",
    "green": "#126B51",
    "green_light": "#E6F4EE",
    "red": "#A83243",
    "red_light": "#FBEAEC",
    "yellow": "#9A5B13",
}


# ---------------------------------------------------------
# GLOBAL STYLES
# ---------------------------------------------------------

def apply_styles():
    """Apply the shared premium SaaS visual system across all pages."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        :root {
            --rs-ink: #172B3F;
            --rs-muted: #516477;
            --rs-brand: #127C71;
            --rs-brand-dark: #0D625B;
            --rs-brand-soft: #E7F5F2;
            --rs-canvas: #F3F6F9;
            --rs-card: #FFFFFF;
            --rs-border: #D9E2EA;
            --rs-navy: #12263A;
            --rs-red: #A83243;
            --rs-red-soft: #FBEAEC;
            --rs-green: #126B51;
            --rs-green-soft: #E6F4EE;
            --rs-shadow: 0 12px 32px rgba(18, 38, 58, 0.07);
        }

        html, body, [class*="css"] {
            font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }
        .stApp { background: var(--rs-canvas); color: var(--rs-ink); color-scheme:light; }
        .block-container {
            width: 100%; max-width: 1680px;
            /* The first block sits below Streamlit's sticky toolbar; preserve its clearance. */
            padding-top: calc(3.75rem + 1rem);
            padding-bottom: 2.75rem; padding-left: clamp(1rem, 3vw, 3rem);
            padding-right: clamp(1rem, 3vw, 3rem);
        }
        [data-testid="stMainBlockContainer"] { padding-top: calc(3.75rem + 1rem); }
        [data-testid="stAppViewContainer"] { background: var(--rs-canvas); color: var(--rs-ink); }
        h1, h2, h3, h4 { color: var(--rs-ink); letter-spacing: -0.035em; }
        h1 { font-size: clamp(2rem, 3.4vw, 3.2rem); line-height: 1.12; font-weight: 800; }
        h2 { font-size: clamp(1.55rem, 2.2vw, 2.05rem); line-height: 1.2; font-weight: 750; }
        h3 { font-size: 1.25rem; line-height: 1.3; font-weight: 700; }
        p, li { color: var(--rs-ink); font-size: 1rem; line-height: 1.65; }
        small, [data-testid="stCaptionContainer"] { color: var(--rs-muted) !important; font-size: 0.88rem; }
        [data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] p,
        [data-testid="stAppViewContainer"] label,
        [data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"] p,
        [data-testid="stAppViewContainer"] [data-testid="stHelp"] {
            color: var(--rs-ink);
        }
        [data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"] p,
        [data-testid="stAppViewContainer"] [data-testid="stHelp"] {
            color: var(--rs-muted);
        }
        [data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"],
        [data-testid="stAppViewContainer"] [data-testid="stText"],
        [data-testid="stAppViewContainer"] [data-testid="stVerticalBlockBorderWrapper"],
        [data-testid="stAppViewContainer"] [data-testid="stMetric"],
        [data-testid="stAppViewContainer"] [data-testid="stDataFrame"] {
            color:var(--rs-ink);
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #12263A 0%, #183650 100%);
            border-right: 1px solid rgba(255,255,255,0.08);
        }
        [data-testid="stSidebar"] > div:first-child { padding-top: 1.4rem; }
        [data-testid="stSidebar"] * { color: #F7FBFF; }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #D4E2ED; }
        [data-testid="stSidebar"] .st-key-sidebar_navigation [data-testid="stVerticalBlock"] {
            align-items:stretch !important; gap:0.3rem;
        }
        [data-testid="stSidebar"] .st-key-sidebar_navigation [data-testid="stButton"] {
            width:100% !important; align-self:stretch !important; margin:0 !important;
        }
        [data-testid="stSidebar"] .st-key-sidebar_navigation [data-testid="stButton"] > button {
            display:flex !important; justify-content:flex-start !important; align-items:center !important;
            width:100% !important; min-height:50px; box-sizing:border-box;
            margin:0; padding:0.72rem 0.9rem; text-align:left !important;
            color:#DCE8F1 !important; background:transparent !important;
            border:1px solid transparent; border-radius:14px; box-shadow:none;
            font-size:0.98rem; font-weight:650;
            transition:background 160ms ease,border-color 160ms ease,color 160ms ease;
        }
        [data-testid="stSidebar"] .st-key-sidebar_navigation [data-testid="stButton"] > button > div {
            display:flex; width:100%; justify-content:flex-start !important; align-items:center;
        }
        [data-testid="stSidebar"] .st-key-sidebar_navigation [data-testid="stButton"] [data-testid="stMarkdownContainer"] {
            width:100%; text-align:left !important;
        }
        [data-testid="stSidebar"] .st-key-sidebar_navigation [data-testid="stButton"] p {
            width:100%; margin:0; text-align:left !important;
        }
        [data-testid="stSidebar"] .st-key-sidebar_navigation [data-testid="stButton"] > button:hover {
            color:#fff !important; background:rgba(255,255,255,0.09) !important;
            border-color:rgba(255,255,255,0.13); box-shadow:0 5px 14px rgba(4,16,27,0.12);
        }
        [data-testid="stSidebar"] .st-key-nav_active_home button,
        [data-testid="stSidebar"] .st-key-nav_active_analyze button,
        [data-testid="stSidebar"] .st-key-nav_active_history button {
            color:#fff !important; background:linear-gradient(110deg,#127C71,#169587) !important;
            border-color:rgba(135,238,218,0.42); box-shadow:0 7px 18px rgba(5,19,31,0.24);
        }
        [data-testid="stSidebar"] .st-key-nav_active_home button:hover,
        [data-testid="stSidebar"] .st-key-nav_active_analyze button:hover,
        [data-testid="stSidebar"] .st-key-nav_active_history button:hover {
            background:linear-gradient(110deg,#159487,#1AA595) !important;
        }
        [data-testid="stSidebar"] .stButton > button:focus-visible {
            outline:3px solid #9DE3D8; outline-offset:2px;
        }
        [data-testid="stHeader"] button[data-testid="stSidebarCollapseButton"],
        [data-testid="stHeader"] button[data-testid="stExpandSidebarButton"],
        [data-testid="stSidebarCollapsedControl"] button,
        button[data-testid="stSidebarCollapseButton"],
        button[data-testid="stExpandSidebarButton"],
        button[aria-label*="sidebar" i] {
            width:48px !important; height:48px !important; min-width:48px !important; min-height:48px !important;
            display:grid !important; place-items:center !important; padding:0 !important;
            color:#DFFFFA !important; background:#126E68 !important; border:2px solid #54D5C4 !important;
            border-radius:13px !important; box-shadow:0 4px 14px rgba(6,33,48,0.22) !important;
            transition:background 150ms ease,transform 150ms ease,box-shadow 150ms ease !important;
        }
        [data-testid="stHeader"] button[data-testid="stSidebarCollapseButton"]:hover,
        [data-testid="stHeader"] button[data-testid="stExpandSidebarButton"]:hover,
        [data-testid="stSidebarCollapsedControl"] button:hover,
        button[data-testid="stSidebarCollapseButton"]:hover,
        button[data-testid="stExpandSidebarButton"]:hover,
        button[aria-label*="sidebar" i]:hover {
            color:#fff !important; background:#159487 !important; transform:scale(1.04);
            box-shadow:0 7px 19px rgba(6,33,48,0.3) !important;
        }
        [data-testid="stHeader"] button[data-testid="stSidebarCollapseButton"] svg,
        [data-testid="stHeader"] button[data-testid="stExpandSidebarButton"] svg,
        [data-testid="stSidebarCollapsedControl"] button svg,
        button[data-testid="stSidebarCollapseButton"] svg,
        button[data-testid="stExpandSidebarButton"] svg,
        button[aria-label*="sidebar" i] svg { width:22px !important; height:22px !important; fill:currentColor; }
        .brand-lockup { display:flex; gap:0.8rem; align-items:center; margin:0.1rem 0 1.35rem; }
        .brand-mark {
            display:grid; place-items:center; width:44px; height:44px; border-radius:14px;
            background:linear-gradient(145deg,#2BC0A7,#127C71); color:#fff; font-size:1.35rem; font-weight:800;
            box-shadow:0 8px 22px rgba(4,16,27,0.25);
        }
        .brand { font-size:1.2rem; font-weight:800; letter-spacing:-0.04em; color:#fff; line-height:1.2; }
        .brand-highlight { color:#65D6C2; }
        .sidebar-caption { color:#B9CBD9; font-size:0.78rem; margin-top:0.22rem; letter-spacing:0.02em; }
        .sidebar-footer { border-top:1px solid rgba(255,255,255,0.14); padding-top:1rem; margin-top:2rem; color:#C4D5E1; font-size:0.82rem; line-height:1.6; }
        .sidebar-footer b { color:#fff; font-size:0.9rem; }

        .rs-page-header {
            display:block; position:relative; width:100%; box-sizing:border-box;
            padding:0.45rem 0 1rem; margin:0 0 1.6rem;
            border-bottom:1px solid var(--rs-border); background:transparent;
        }
        .rs-page-title {
            display:block; margin:0 0 0.3rem; color:#12263A !important;
            font-size:clamp(1.5rem,2.3vw,1.9rem); font-weight:800; line-height:1.25;
            letter-spacing:-0.025em; opacity:1; visibility:visible;
        }
        .rs-page-breadcrumb {
            display:block; margin:0; color:#40566B !important;
            font-size:0.78rem; font-weight:700; line-height:1.45;
            letter-spacing:0.055em; opacity:1; visibility:visible;
        }

        .hero {
            background:linear-gradient(118deg,#142D44 0%,#155B68 55%,#127C71 100%);
            padding:clamp(1.8rem,4vw,3.3rem); border-radius:24px; color:#fff;
            margin-bottom:1.7rem; position:relative; overflow:hidden; isolation:isolate;
            box-shadow:0 18px 40px rgba(18,38,58,0.15); animation:rise-in 520ms ease-out both;
        }
        .hero::before, .hero::after { content:""; position:absolute; z-index:-1; border-radius:50%; pointer-events:none; }
        .hero::before {
            width:31rem; height:31rem; right:-9rem; top:-19rem;
            background:radial-gradient(circle,rgba(121,232,209,0.28),rgba(121,232,209,0) 68%);
            animation:ambient-drift 18s ease-in-out infinite alternate;
        }
        .hero::after {
            width:22rem; height:22rem; right:15%; bottom:-18rem;
            border:1px solid rgba(255,255,255,0.16); box-shadow:0 0 0 28px rgba(255,255,255,0.035),0 0 0 58px rgba(255,255,255,0.025);
        }
        .home-hero {
            min-height:310px; display:flex; flex-direction:column; justify-content:center;
            background:linear-gradient(115deg,#11283F 0%,#16495C 46%,#0D756D 100%);
            background-size:160% 160%; animation:rise-in 520ms ease-out both,gradient-shift 18s ease-in-out infinite alternate;
        }
        .home-hero .hero-title { max-width:800px; font-size:clamp(2.35rem,5vw,4.25rem); }
        .home-hero .hero-description { max-width:690px; font-size:1.08rem; }
        .hero-label { color:#BCEFE4; font-size:0.76rem; font-weight:750; letter-spacing:0.14em; text-transform:uppercase; margin-bottom:0.8rem; }
        .hero-title { color:#fff; font-size:clamp(1.85rem,3vw,2.75rem); line-height:1.14; font-weight:800; letter-spacing:-0.045em; margin:0 0 0.7rem; }
        .hero-description { color:#E5F2F5; font-size:1rem; line-height:1.68; max-width:760px; }
        @keyframes rise-in { from {opacity:0; transform:translateY(10px)} to {opacity:1; transform:translateY(0)} }
        @keyframes gradient-shift { from {background-position:0% 45%} to {background-position:100% 55%} }
        @keyframes ambient-drift { from {transform:translate(-8px,8px)} to {transform:translate(18px,20px)} }

        .section-title { color:var(--rs-ink); font-size:1.28rem; font-weight:750; letter-spacing:-0.025em; margin:1.65rem 0 0.45rem; }
        .section-description { color:var(--rs-muted); font-size:0.96rem; line-height:1.55; margin:0 0 1rem; }
        .content-card {
            background:var(--rs-card); border:1px solid var(--rs-border); border-radius:18px;
            padding:1.25rem 1.35rem; margin-bottom:0.85rem; box-shadow:0 3px 10px rgba(18,38,58,0.035);
            animation:rise-in 420ms ease-out both;
        }
        .feature-card { min-height:185px; transition:transform 180ms ease,box-shadow 180ms ease,border-color 180ms ease; }
        .feature-card:hover { transform:translateY(-4px); box-shadow:var(--rs-shadow); border-color:#A7D8D0; }
        .feature-icon { display:grid; place-items:center; width:42px; height:42px; border-radius:13px; color:var(--rs-brand-dark); background:var(--rs-brand-soft); font-size:1.3rem; font-weight:750; margin-bottom:1rem; }
        .content-card-title { color:var(--rs-ink); font-size:1.05rem; font-weight:750; line-height:1.35; margin-bottom:0.4rem; }
        .content-card-description { color:var(--rs-muted); font-size:0.92rem; line-height:1.6; }
        .metric-card {
            background:#fff; border:1px solid var(--rs-border); border-radius:16px; padding:1.05rem 1.15rem;
            min-height:124px; box-shadow:0 4px 12px rgba(18,38,58,0.045);
        }
        .metric-label { color:var(--rs-muted); font-size:0.84rem; font-weight:650; margin-bottom:0.55rem; }
        .metric-value { color:var(--rs-ink); font-size:clamp(1.55rem,2.2vw,2rem); font-weight:800; line-height:1.2; letter-spacing:-0.04em; }
        .metric-note { color:var(--rs-muted); font-size:0.8rem; margin-top:0.45rem; line-height:1.45; }
        .sentiment-result { padding:1.65rem; border-radius:18px; text-align:center; margin:1.2rem 0 1.5rem; border:1px solid transparent; }
        .sentiment-positive { background:var(--rs-green-soft); border-color:#B5DDC9; }
        .sentiment-negative { background:var(--rs-red-soft); border-color:#E8C0C6; }
        .sentiment-label { font-size:0.78rem; font-weight:750; letter-spacing:0.13em; margin-bottom:0.4rem; }
        .sentiment-value { font-size:clamp(2rem,3.2vw,2.8rem); font-weight:850; line-height:1.15; letter-spacing:-0.04em; }
        .empty-state { background:#fff; border:1px dashed #AEBFCD; border-radius:18px; text-align:center; padding:2.2rem 1.4rem; color:var(--rs-muted); font-size:0.98rem; line-height:1.7; }
        .info-pill { display:inline-flex; align-items:center; background:var(--rs-brand-soft); color:var(--rs-brand-dark); padding:0.38rem 0.72rem; border-radius:999px; font-size:0.78rem; font-weight:700; }
        .footer { text-align:center; color:#53677A; font-size:0.8rem; padding:2rem 0 0.5rem; }

        .stButton > button, .stDownloadButton > button {
            min-height:46px; border-radius:12px; padding:0.6rem 1.15rem; font-size:0.96rem; font-weight:700;
            color:#fff; background:linear-gradient(105deg,#127C71,#0D6E67); border:1px solid #0D6E67;
            box-shadow:0 5px 13px rgba(18,124,113,0.16); transition:transform 160ms ease,box-shadow 160ms ease,filter 160ms ease;
        }
        .stButton > button:hover, .stDownloadButton > button:hover { color:#fff; filter:brightness(1.06); transform:translateY(-1px); box-shadow:0 9px 18px rgba(18,124,113,0.22); border-color:#0D6E67; }
        .stButton > button:focus-visible, .stDownloadButton > button:focus-visible { outline:3px solid #66CBB9; outline-offset:3px; }
        .stTextArea textarea, .stTextInput input,
        [data-baseweb="textarea"], [data-baseweb="input"],
        .stSelectbox div[data-baseweb="select"], .stDateInput input {
            background:#fff !important; color:var(--rs-ink) !important;
            border-color:#A9BBC9 !important; border-radius:12px; font-size:1rem;
        }
        .stTextArea textarea { line-height:1.65; padding:0.85rem 1rem; min-height:150px; }
        .stTextArea textarea::placeholder, .stTextInput input::placeholder,
        [data-baseweb="textarea"] textarea::placeholder, [data-baseweb="input"] input::placeholder {
            color:#5A6C7B !important; opacity:1 !important;
        }
        [data-baseweb="select"] *, [data-baseweb="input"] *, [data-baseweb="textarea"] * { color:var(--rs-ink); }
        .stTextArea textarea:focus, .stTextInput input:focus { border-color:var(--rs-brand); box-shadow:0 0 0 2px rgba(18,124,113,0.16); }
        .stTabs [data-baseweb="tab-list"] {
            justify-content:flex-start !important; gap:0.4rem; border-bottom:1px solid var(--rs-border);
        }
        .stTabs [data-baseweb="tab"] {
            flex:0 0 auto; justify-content:flex-start; color:var(--rs-muted) !important;
            background:transparent !important; border-radius:10px 10px 0 0; padding:0.65rem 1rem;
        }
        .stTabs [data-baseweb="tab"] p { color:inherit !important; font-weight:650; }
        .stTabs [data-baseweb="tab"][aria-selected="true"] { color:var(--rs-brand-dark) !important; }
        .stTabs [data-baseweb="tab-highlight"] { background:var(--rs-brand) !important; }
        .stTabs [data-baseweb="tab-border"] { background:var(--rs-border) !important; }
        [data-testid="stFileUploader"] {
            width:min(100%, 620px); background:#fff; border:1.5px dashed #8CA9BA;
            border-radius:14px; padding:0.65rem 0.8rem;
        }
        [data-testid="stFileUploaderDropzone"] {
            min-height:7rem; background:#F8FBFC !important; border:0 !important;
            transition:background 160ms ease,box-shadow 160ms ease;
        }
        [data-testid="stFileUploaderDropzone"]:hover,
        [data-testid="stFileUploaderDropzone"]:focus-within {
            background:#EAF7F4 !important; box-shadow:inset 0 0 0 1px #8CCFC5;
        }
        [data-testid="stFileUploader"] section { background:transparent !important; }
        [data-testid="stFileUploader"] [data-testid="stFileUploaderDropzoneInstructions"] { color:var(--rs-ink) !important; }
        [data-testid="stFileUploader"] [data-testid="stFileUploaderDropzoneInstructions"] * { color:var(--rs-ink) !important; }
        [data-testid="stFileUploader"] button {
            min-height:38px; color:var(--rs-brand-dark) !important; background:#E7F5F2 !important;
            border:1px solid #A6D9D1 !important; border-radius:9px !important; box-shadow:none !important;
            padding:0.35rem 0.8rem; font-size:0.9rem;
        }
        [data-testid="stFileUploader"] button:hover { background:#D8F0EB !important; transform:none !important; }
        [data-testid="stFileUploader"] svg { color:var(--rs-brand) !important; fill:var(--rs-brand) !important; }
        .st-key-single_review_image, .st-key-batch_file_uploads { width:min(100%, 660px); }
        .batch-upload-intro {
            width:min(100%, 660px); margin:0.2rem 0 0.75rem; padding:1rem 1.1rem;
            background:#fff; border:1px solid var(--rs-border); border-radius:15px;
        }
        .batch-upload-title { color:var(--rs-ink); font-size:1.15rem; font-weight:800; line-height:1.3; }
        .batch-upload-instruction { color:var(--rs-navy); font-size:.96rem; font-weight:700; margin-top:.2rem; }
        .batch-upload-support { color:var(--rs-muted); font-size:.86rem; line-height:1.45; margin-top:.15rem; }
        .batch-upload-footer { display:flex; flex-wrap:wrap; align-items:center; gap:.55rem; margin-top:.7rem; }
        .batch-filetype {
            display:inline-flex; align-items:center; justify-content:center; min-width:54px;
            padding:.28rem .55rem; border-radius:8px; font-size:.72rem; font-weight:800; letter-spacing:.03em;
        }
        .batch-filetype-pdf { color:#A83243; background:#FBEAEC; border:1px solid #E9B9C0; }
        .batch-filetype-word { color:#2459A6; background:#EDF3FF; border:1px solid #C2D4F4; }
        .batch-filetype-csv { color:#126B51; background:#E6F4EE; border:1px solid #B7DCC9; }
        .batch-upload-hint { color:var(--rs-muted); font-size:.78rem; margin-left:.15rem; }
        [data-testid="stDataFrame"] { border:1px solid var(--rs-border); border-radius:14px; overflow:hidden; }
        [data-testid="stVerticalBlockBorderWrapper"] { border-color:var(--rs-border); border-radius:16px; background:#fff; }
        [data-testid="stMetric"] { background:#fff; border:1px solid var(--rs-border); border-radius:14px; padding:0.9rem 1rem; }
        [data-testid="stMetricLabel"] { color:var(--rs-muted); font-size:0.88rem; }
        [data-testid="stMetricValue"] { color:var(--rs-ink); font-weight:800; }
        [data-testid="stAlert"] { border-radius:13px; }
        :focus-visible { outline-color:#137C71; }

        @media (max-width: 900px) {
            .block-container { padding-left:1.15rem; padding-right:1.15rem; }
            .hero { border-radius:19px; }
            .home-hero { min-height:265px; }
            .feature-card { min-height:160px; }
        }
        @media (max-width: 640px) {
            .block-container { padding-bottom:1.5rem; padding-left:0.8rem; padding-right:0.8rem; }
            .rs-page-header { margin-bottom:1rem; }
            .rs-page-breadcrumb { font-size:0.7rem; }
            .hero { padding:1.45rem; margin-bottom:1.2rem; }
            .home-hero { min-height:235px; }
            .section-title { margin-top:1.2rem; }
            .metric-card { min-height:unset; }
        }
        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after { animation-duration:0.01ms !important; animation-iteration-count:1 !important; transition-duration:0.01ms !important; scroll-behavior:auto !important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

# SHARED COMPONENTS
# ---------------------------------------------------------

def _section(title: str, description: str | None = None):
    st.markdown(
        f'<div class="section-title">{title}</div>',
        unsafe_allow_html=True,
    )
    if description:
        st.markdown(
            f'<div class="section-description">{description}</div>',
            unsafe_allow_html=True,
        )


def _hero(label: str, title: str, description: str, hero_class: str = ""):
    st.markdown(
        f"""
        <div class="hero {hero_class}">
            <div class="hero-label">{label}</div>
            <div class="hero-title">{title}</div>
            <div class="hero-description">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _metric_card(label: str, value: str, note: str = ""):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _content_card(title: str, description: str):
    st.markdown(
        f"""
        <div class="content-card">
            <div class="content-card-title">{title}</div>
            <div class="content-card-description">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _feature_card(icon: str, title: str, description: str):
    st.markdown(
        f"""
        <div class="content-card feature-card">
            <div class="feature-icon" aria-hidden="true">{icon}</div>
            <div class="content-card-title">{title}</div>
            <div class="content-card-description">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _empty_state(message: str):
    st.markdown(
        f'<div class="empty-state">{message}</div>',
        unsafe_allow_html=True,
    )


def _format_percentage(value: object) -> str:
    if value is None or pd.isna(value):
        return "Unavailable"
    return f"{float(value) * 100:.1f}%"


# ---------------------------------------------------------
# SIDEBAR AND TOPBAR
# ---------------------------------------------------------

def render_sidebar():
    with st.sidebar:
        st.markdown(
            """
            <div class="brand-lockup">
                <div class="brand-mark">R</div>
                <div>
                    <div class="brand">Review<span class="brand-highlight">Sense</span> AI</div>
                    <div class="sidebar-caption">Movie & TV review intelligence</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        pages = [
            ("\U0001F3E0  Home", "home"),
            ("\u2728  Analyze Review", "analyze"),
            ("\U0001F4DA  Review History", "history"),
        ]
        active_page = st.session_state.get("active_page", "home")
        if active_page not in {page for _, page in pages}:
            active_page = "home"
        st.session_state.active_page = active_page

        with st.container(key="sidebar_navigation"):
            for label, page in pages:
                button_key = f"nav_active_{page}" if page == active_page else f"nav_{page}"
                if st.button(label, key=button_key, width="stretch"):
                    st.session_state.active_page = page
                    st.rerun()

        st.markdown(
            """
            <div class="sidebar-footer">
                <b>Your audience voice, in focus</b><br>
                Understand how viewers respond to movies and TV shows.
            </div>
            """,
            unsafe_allow_html=True,
        )

    return active_page


def render_topbar(page_title: str):
    st.markdown(
        f"""
        <div class="rs-page-header">
            <div class="rs-page-title">{page_title}</div>
            <div class="rs-page-breadcrumb">REVIEW INTELLIGENCE / {page_title.upper()}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------
# OVERVIEW PAGE
# ---------------------------------------------------------

def render_home():
    """Render the movie and TV review product landing page."""
    _hero(
        "MOVIE & TV AUDIENCE FEEDBACK",
        "Understand how audiences feel about what they watch.",
        "ReviewSense AI analyzes movie and TV show reviews to identify audience sentiment, surface the aspects viewers mention, and turn real feedback into practical next steps.",
        hero_class="home-hero",
    )
    left, right, _ = st.columns([1.35, 1.35, 4])
    with left:
        if st.button("Analyze a review", type="primary", key="home_analyze"):
            st.session_state.active_page = "analyze"
            st.rerun()
    with right:
        if st.button("Open review history", key="home_history"):
            st.session_state.active_page = "history"
            st.rerun()

    try:
        from src.review_store import get_saved_reviews
        saved = get_saved_reviews()
    except Exception:
        saved = pd.DataFrame()
    if not saved.empty:
        positive_count = int(saved["Predicted sentiment"].astype(str).str.casefold().eq("positive").sum())
        negative_count = int(saved["Predicted sentiment"].astype(str).str.casefold().eq("negative").sum())
        _section("Your analyzed audience reviews", "A live summary from reviews saved in this workspace.")
        for column, (label, value, note) in zip(st.columns(3), [
            ("Reviews analyzed", f"{len(saved):,}", "Saved review records"),
            ("Positive", f"{positive_count:,}", "Audience reviews"),
            ("Negative", f"{negative_count:,}", "Audience reviews"),
        ]):
            with column:
                _metric_card(label, value, note)

    _section("A clearer view of every review", "Analyze audience feedback, then explore the reviews you have saved.")
    features = [
        ("✦", "Review analysis", "Analyze a movie or TV review and see sentiment, evidence, and practical recommendations."),
        ("▤", "Review history", "Search saved reviews and return to their sentiment results and recommendations."),
        ("◉", "Review history", "Search saved analyses and revisit sentiment, original dates, and review-grounded recommendations."),
    ]
    for column, (icon, title, description) in zip(st.columns(3), features):
        with column:
            _feature_card(icon, title, description)
    st.markdown("**About ReviewSense AI**")
    st.write("The application helps viewers and entertainment teams understand audience response from the words people actually use. Every prediction stays connected to its original review so strengths and concerns are easy to inspect.")
    st.caption("Summary cards use saved review history only.")
    st.markdown('<div class="footer">ReviewSense AI · Movie and TV audience review analysis</div>', unsafe_allow_html=True)
# SINGLE REVIEW ANALYSIS
# ---------------------------------------------------------

def _render_review_feedback(review: str, sentiment: str) -> dict[str, object]:
    """Show evidence and recommendations grounded in the submitted review."""
    feedback = analyze_review_feedback(review, sentiment)
    strengths = feedback["strengths"]
    concerns = feedback["concerns"]
    topics = list(dict.fromkeys(item["topic"] for item in strengths + concerns))
    if strengths and concerns:
        summary = "This review contains both positive and negative feedback. "
    elif concerns:
        summary = "The review mainly raises concerns. "
    else:
        summary = "The review mainly highlights positive experiences. "
    if topics:
        summary += "Main feedback areas: " + ", ".join(topics[:3]) + "."
    st.write(summary)

    _section("Feedback points")
    strengths_column, concerns_column = st.columns(2)
    with strengths_column:
        st.markdown("**What went well**")
        if strengths:
            for item in strengths:
                with st.container(border=True):
                    st.markdown(f"**{item['topic']}**")
                    st.text(f"â€œ{item['evidence']}â€")
        else:
            st.caption("No distinct positive point was identified in this review.")
    with concerns_column:
        st.markdown("**What could improve**")
        if concerns:
            for item in concerns:
                with st.container(border=True):
                    st.markdown(f"**{item['topic']}**")
                    st.text(f"â€œ{item['evidence']}â€")
        else:
            st.caption("No distinct concern was identified in this review.")

    _section("Practical next steps")
    for item in feedback["recommendations"]:
        with st.container(border=True):
            st.markdown(f"**{item['topic']}**")
            st.write(item["recommendation"])
            st.caption(f"Suggested from this review: â€œ{item['evidence']}â€")
    return feedback


def _persist_review_history(records: pd.DataFrame) -> int | None:
    """Save predictions and grounded recommendations without interrupting analysis."""
    from src.review_store import ReviewStoreError, persist_analysis_results

    try:
        saved_records = records.copy()
        if "Recommendations" not in saved_records.columns:
            recommendations = []
            for _, row in saved_records.iterrows():
                review = row["Original review"]
                sentiment = row["Predicted sentiment"]
                if pd.isna(review) or pd.isna(sentiment) or not str(review).strip():
                    recommendations.append([])
                else:
                    recommendations.append(
                        analyze_review_feedback(str(review), str(sentiment))["recommendations"]
                    )
            saved_records["Recommendations"] = recommendations
        return persist_analysis_results(saved_records)
    except ReviewStoreError as error:
        st.warning(str(error))
        return None


def _render_single_review_result(review: str, predict_review) -> None:
    """Render shared sentiment, confidence, and review-grounded recommendations."""
    try:
        with st.spinner("Analyzing audience review…"):
            result = predict_review(review)
        sentiment = result["sentiment"].strip().lower()
        positive = sentiment == "positive"
        result_class = "sentiment-positive" if positive else "sentiment-negative"
        result_color = COLORS["green"] if positive else COLORS["red"]
        st.markdown(
            f"""
            <div class="sentiment-result {result_class}">
                <div class="sentiment-label" style="color:{result_color}">OVERALL SENTIMENT</div>
                <div class="sentiment-value" style="color:{result_color}">{sentiment.title()}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        confidence_items = [
            ("Confidence", result.get("confidence"), "Overall sentiment estimate"),
            ("Positive probability", result.get("positive_probability"), "Likelihood of positive sentiment"),
            ("Negative probability", result.get("negative_probability"), "Likelihood of negative sentiment"),
        ]
        confidence_items = [item for item in confidence_items if item[1] is not None]
        if confidence_items:
            _section("Prediction confidence", "Use these scores as guidance alongside the review text.")
            score_columns = st.columns(len(confidence_items))
            for column, (label, value, note) in zip(score_columns, confidence_items):
                with column:
                    _metric_card(label, _format_percentage(value), note)
        feedback = _render_review_feedback(review, sentiment)
        with st.expander("View review text"):
            st.text(review)
        saved_count = _persist_review_history(
            pd.DataFrame(
                [
                    {
                        "Original review": review,
                        "Predicted sentiment": sentiment.title(),
                        "Date": None,
                        "Source": "Single review analysis",
                        "Prediction confidence": result.get("confidence"),
                        "Positive probability": result.get("positive_probability"),
                        "Negative probability": result.get("negative_probability"),
                        "Status": "Analyzed",
                        "Recommendations": feedback["recommendations"],
                    }
                ]
            )
        )
        if saved_count is not None:
            st.caption("Saved to Review History." if saved_count else "This review is already in Review History.")
    except ValueError as error:
        st.error(str(error))
    except Exception as error:
        st.error(f"Review analysis could not be completed: {error}")


def render_single_review(predict_review, extract_files):
    _hero(
        "MOVIE & TV REVIEW ANALYSIS",
        "Understand one audience review.",
        "Paste a movie or TV show review, or upload a document or screenshot for analysis.",
    )

    text_tab, image_tab = st.tabs(["Paste review", "Upload screenshot"])
    analysis_request = None
    with text_tab:
        st.caption("Paste a movie or TV show review below.")
        pasted_review = st.text_area(
            "Customer review",
            placeholder="Paste a movie or TV show review here.",
            height=190,
            key="single_review_input",
        )
        if st.button("Analyze review", type="primary", key="analyze_single"):
            analysis_request = pasted_review.strip()
            if not analysis_request:
                st.warning("Add review text before analyzing it.")

    with image_tab:
        _section("Add a screenshot", "Browse, drag in an image, or focus the upload area and press Ctrl + V.")
        uploaded_image = render_clipboard_image_upload("single_review_image")
        image_signature = None
        if uploaded_image is not None:
            import hashlib

            image_signature = hashlib.sha256(uploaded_image[1]).hexdigest()
            if st.session_state.get("single_image_ocr_signature") != image_signature:
                st.session_state.single_image_ocr_signature = image_signature
                st.session_state.single_image_ocr_text = ""
                st.session_state.single_image_ocr_error = ""
                with st.spinner("Extracting review text from screenshot?"):
                    extracted = extract_files([uploaded_image])
                if extracted.reviews and (extracted.reviews[0].get("review") or "").strip():
                    st.session_state.single_image_ocr_text = extracted.reviews[0]["review"].strip()
                elif extracted.errors:
                    st.session_state.single_image_ocr_error = extracted.errors[0]
                else:
                    st.session_state.single_image_ocr_error = next(
                        iter(extracted.warnings), "No readable text was found in this screenshot."
                    )

            extracted_text = st.session_state.get("single_image_ocr_text", "")
            ocr_error = st.session_state.get("single_image_ocr_error", "")
            if extracted_text:
                st.success("Review text extracted successfully")
            elif ocr_error:
                st.error(ocr_error)
                if st.button("Retry text extraction", key="retry_single_ocr"):
                    st.session_state.single_image_ocr_signature = None
                    st.rerun()
            if st.button(
                "Analyze review",
                type="primary",
                key="analyze_screenshot_review",
                disabled=not bool(extracted_text),
            ):
                analysis_request = extracted_text
        else:
            for key in ("single_image_ocr_signature", "single_image_ocr_text", "single_image_ocr_error"):
                st.session_state.pop(key, None)

    if analysis_request:
        _render_single_review_result(analysis_request, predict_review)

# BATCH ANALYSIS
# ---------------------------------------------------------

def _render_business_recommendations(results: pd.DataFrame, title: str = "Audience feedback themes") -> None:
    analyzed = results[results["Predicted sentiment"].notna()]
    rows = [
        {"review": row["Original review"], "sentiment": str(row["Predicted sentiment"]).lower()}
        for _, row in analyzed.iterrows()
    ]
    recommendations = aggregate_recommendations(rows)
    _section(title, "Prioritized from the actual audience reviews shown here, with supporting viewer wording.")
    if not recommendations:
        st.caption("No review based recommendations are available for these results.")
        return
    for item in recommendations:
        with st.container(border=True):
            mood = "Improve" if item["sentiment"] == "negative" else "Maintain"
            st.markdown(f"**{mood} Â· {item['topic']}**")
            st.write(item["recommendation"])
            st.caption(f"Supported by {item['support_count']} review(s)")
            for quote in item["evidence"]:
                st.text(f"â€œ{quote}â€")


def _render_batch_results(results: pd.DataFrame) -> None:
    analyzed = results[results["Predicted sentiment"].notna()]
    positive_count = int(analyzed["Predicted sentiment"].str.casefold().eq("positive").sum())
    negative_count = int(analyzed["Predicted sentiment"].str.casefold().eq("negative").sum())
    total_count = len(analyzed)
    positive_pct = (positive_count / total_count * 100) if total_count else 0
    negative_pct = (negative_count / total_count * 100) if total_count else 0

    _section("Sentiment overview", "Counts and percentages use completed predictions from this upload.")
    columns = st.columns(4)
    values = [
        ("Reviews analyzed", f"{total_count:,}", "Completed reviews"),
        ("Positive", f"{positive_count:,}", f"{positive_pct:.1f}% of analyzed reviews"),
        ("Negative", f"{negative_count:,}", f"{negative_pct:.1f}% of analyzed reviews"),
        ("Not analyzed", f"{len(results) - total_count:,}", "Blank or unreadable review text"),
    ]
    for column, (label, value, note) in zip(columns, values):
        with column:
            _metric_card(label, value, note)

    if total_count:
        distribution = pd.DataFrame(
            {"Positive": [positive_count], "Negative": [negative_count]},
            index=["Reviews"],
        )
        st.bar_chart(
            distribution,
            color=[COLORS["green"], COLORS["red"]],
            alt="Positive and negative review counts from the latest uploaded batch",
        )

    _section("Review results")
    search_col, sentiment_col = st.columns([2, 1])
    with search_col:
        query = st.text_input("Search review text", key="batch_search")
    with sentiment_col:
        sentiment_filter = st.selectbox(
            "Filter by sentiment", ["All", "Positive", "Negative"], key="batch_sentiment_filter"
        )
    visible = results.copy()
    if sentiment_filter != "All":
        visible = visible[visible["Predicted sentiment"].eq(sentiment_filter)]
    if query.strip():
        visible = visible[
            visible["Original review"].fillna("").astype(str).str.contains(query, case=False, regex=False)
        ]

    table_columns = ["Original review", "Predicted sentiment"]
    if "Prediction confidence" in visible and visible["Prediction confidence"].notna().any():
        visible["Confidence"] = visible["Prediction confidence"].map(
            lambda value: f"{float(value) * 100:.1f}%" if pd.notna(value) else ""
        )
        table_columns.append("Confidence")
    if "Date" in visible and visible["Date"].notna().any():
        table_columns.append("Date")
    table_columns.append("Status")
    table = visible[table_columns].rename(columns={"Original review": "Review"})
    st.dataframe(
        table,
        width="stretch",
        hide_index=True,
        alt="Uploaded review text with sentiment, optional confidence, dates, and processing status",
    )

    download_columns = ["Original review", "Predicted sentiment"]
    if "Prediction confidence" in results and results["Prediction confidence"].notna().any():
        download_columns.append("Prediction confidence")
    if "Date" in results and results["Date"].notna().any():
        download_columns.append("Date")
    download_columns.append("Status")
    csv_data = results[download_columns].to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download results as CSV",
        data=csv_data,
        file_name="reviewsense_analysis_results.csv",
        mime="text/csv",
        key="download_batch_results",
    )

    _render_business_recommendations(results)


def render_batch_analysis(analyze_reviews, extract_files):
    _section("Analyze reviews from a file", "Upload one or more review documents, preview extracted audience feedback, then analyze and save the results.")
    st.markdown(
        """
        <div class="batch-upload-intro">
            <div class="batch-upload-title">Upload Movie or TV Reviews</div>
            <div class="batch-upload-instruction">Drag &amp; drop your files here or click to browse</div>
            <div class="batch-upload-support">Upload PDF, Word, DOCX, TXT, CSV, or review screenshots</div>
            <div class="batch-upload-footer">
                <span class="batch-filetype batch-filetype-pdf">PDF</span>
                <span class="batch-filetype batch-filetype-word">WORD / DOCX</span>
                <span class="batch-filetype batch-filetype-word">TXT</span>
                <span class="batch-filetype batch-filetype-csv">CSV</span>
                <span class="batch-upload-hint">You can upload multiple files for batch analysis</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("CSV files need a review text column; a date column is optional. Maximum upload size: 500 MB per file.")
    uploaded_files = st.file_uploader(
        "Upload Movie and TV Reviews",
        type=["pdf", "docx", "txt", "csv", "png", "jpg", "jpeg"],
        accept_multiple_files=True,
        max_upload_size=500,
        label_visibility="collapsed",
        help="Upload PDF, Word (DOCX), TXT, CSV, or review screenshot files. Maximum upload size: 500 MB per file.",
        key="batch_file_uploads",
    )

    # Keep Streamlit's seekable upload buffers instead of copying every large file
    # into another bytes object. Extraction helpers rewind and read these buffers.
    upload_payloads = [(uploaded_file.name, uploaded_file) for uploaded_file in (uploaded_files or [])]

    import hashlib

    def _file_identity(filename, uploaded_file):
        identity = getattr(uploaded_file, "file_id", None)
        if identity is None:
            uploaded_file.seek(0)
            prefix = uploaded_file.read(64 * 1024)
            uploaded_file.seek(0)
            identity = hashlib.sha256(prefix).hexdigest()
        return filename, uploaded_file.size, str(identity)

    csv_selections = {}
    inspection_cache = st.session_state.get("batch_csv_inspections", {})
    current_inspections = {}
    csv_uploads = [
        (filename, payload)
        for filename, payload in upload_payloads
        if filename.lower().endswith(".csv")
    ]
    if csv_uploads:
        st.markdown("**Choose the review text column**")
        st.caption("The suggested column is preselected when its name and sample content clearly indicate review text.")
        for filename, uploaded_file in csv_uploads:
            identity = _file_identity(filename, uploaded_file)
            inspection_key = hashlib.sha256(repr(identity).encode("utf-8")).hexdigest()[:16]
            inspection = inspection_cache.get(inspection_key)
            if inspection is None:
                with st.spinner(f"Checking the headers and a small sample in {filename}?"):
                    inspection = inspect_csv_upload(uploaded_file)
            current_inspections[inspection_key] = inspection
            if inspection.error:
                st.error(f"{filename}: the CSV headers or sample could not be read. Check that the file is a valid CSV.")
                continue

            default_index = (
                inspection.columns.index(inspection.suggested_column)
                if inspection.suggested_column in inspection.columns
                else None
            )
            selected_column = st.selectbox(
                f"Review text column in {filename}",
                options=inspection.columns,
                index=default_index,
                placeholder="Choose the column containing movie or TV review text",
                help="Choose the field that contains the actual written review, not a date, rating, ID, or product name.",
                key=f"csv_review_column_{inspection_key}",
            )
            csv_selections[filename] = selected_column
            if selected_column:
                samples = inspection.samples.get(selected_column, [])
                sample_text = " ? ".join(f'?{value[:120]}?' for value in samples[:3])
                st.caption(f"Sample from {selected_column}: {sample_text or 'No non-empty sample values were found.'}")
            else:
                st.info("Choose the column that contains the actual movie or TV review text to continue.")
    st.session_state.batch_csv_inspections = current_inspections

    if upload_payloads:
        with st.container(border=True):
            st.markdown("**Selected files**")
            for filename, payload in upload_payloads:
                size_mb = payload.size / (1024 * 1024)
                file_type = filename.rsplit(".", 1)[-1].upper() if "." in filename else "FILE"
                st.caption(f"{filename} ? {file_type} ? {size_mb:.2f} MB")

    if not upload_payloads and "batch_results" not in st.session_state:
        _empty_state("Choose PDF, Word (DOCX), TXT, or CSV files containing movie or TV reviews to prepare a preview.")
        return

    upload_signature = tuple(_file_identity(name, data) for name, data in upload_payloads)
    if upload_payloads:
        signature_key = hashlib.sha256(repr(upload_signature).encode("utf-8")).hexdigest()[:12]
        if st.button("Extract text and prepare preview", type="primary", key="prepare_batch"):
            missing_columns = [
                filename for filename, _ in csv_uploads if not csv_selections.get(filename)
            ]
            if missing_columns:
                st.warning("Choose the column containing the actual review text for each CSV file before continuing.")
            else:
                csv_review_columns = {
                    filename: selected
                    for filename, selected in csv_selections.items()
                    if selected
                }
                progress_status = st.status("Preparing the uploaded reviews?", expanded=True)
                progress_detail = st.empty()

                def _report_csv_progress(filename, rows_read):
                    progress_detail.write(f"Reading {filename}: {rows_read:,} review rows processed?")
                    progress_status.update(label=f"Reading {filename}: {rows_read:,} review rows processed?")

                try:
                    with progress_status:
                        extraction = extract_files(
                            upload_payloads,
                            csv_review_columns=csv_review_columns,
                            progress_callback=_report_csv_progress,
                        )
                    progress_status.update(label="Review preview prepared", state="complete", expanded=False)
                    st.session_state.batch_extraction = extraction
                    st.session_state.batch_extraction_signature = upload_signature
                    st.session_state.batch_extraction_key = signature_key
                except Exception:
                    progress_status.update(label="Could not prepare the uploaded files", state="error")
                    st.error("Files could not be prepared. Check the file format and try again.")

    extraction = st.session_state.get("batch_extraction")
    signature_key = st.session_state.get("batch_extraction_key", "previous")
    if upload_payloads and st.session_state.get("batch_extraction_signature") != upload_signature:
        st.info("Prepare these files to extract and preview their review text.")
    elif extraction is not None:
        for error in extraction.errors:
            st.error(error)
        for warning in extraction.warnings:
            st.warning(warning)

        split_documents = False
        if extraction.document_text:
            st.markdown("**Document text preview**")
            st.text_area(
                "Extracted document text",
                value=extraction.document_text,
                height=180,
                disabled=True,
                key="document_text_preview",
            )
            split_documents = st.checkbox(
                "Treat blank-line-separated document blocks as separate reviews",
                value=False,
                help="By default, a document without explicit numbered review labels is treated as one review.",
                key="split_document_reviews",
            )

        preview = records_frame(extraction, split_documents=split_documents)
        if preview.empty:
            if extraction.errors:
                st.info("Resolve the file issues above and upload a readable review file.")
            else:
                st.info("No editable review text is available from these files.")
        else:
            st.markdown("**Review preview**")
            edited = st.data_editor(
                preview,
                width="stretch",
                hide_index=True,
                num_rows="dynamic",
                column_config={
                    "review": st.column_config.TextColumn("Review text", width="large", required=True),
                    "date": st.column_config.TextColumn("Date (optional)"),
                    "source": st.column_config.TextColumn("Source file", disabled=True),
                },
                key=f"batch_preview_{signature_key}_{int(split_documents)}",
            )
            provided_dates = edited["date"].notna() & edited["date"].astype(str).str.strip().ne("")
            invalid_dates = provided_dates & pd.to_datetime(
                edited["date"], errors="coerce", utc=True, format="mixed"
            ).isna()
            if invalid_dates.any():
                st.warning(f"{int(invalid_dates.sum())} date value(s) could not be interpreted and will be excluded from time trends.")

            if st.button("Analyze prepared reviews", type="primary", key="analyze_batch"):
                try:
                    records = edited[["review", "date", "source"]].to_dict("records")
                    with st.spinner("Analyzing audience reviews…"):
                        results, analyzed_count, skipped_count = analyze_reviews(records)
                    st.session_state.batch_results = results
                    st.session_state.batch_analyzed = analyzed_count
                    st.session_state.batch_skipped = skipped_count
                    saved_count = _persist_review_history(results)
                    if saved_count is not None:
                        st.caption(f"Saved {saved_count:,} new review(s) to Review History; repeats are skipped.")
                except ValueError as error:
                    st.error(str(error))
                except Exception as error:
                    st.error(f"Batch analysis could not be completed: {error}")

    if "batch_results" in st.session_state:
        _render_batch_results(st.session_state.batch_results)

# REVIEW HISTORY AND EXPLORER
# ---------------------------------------------------------

def render_review_history() -> None:
    """Browse and manage persistent analysis records."""
    from src.review_store import ReviewStoreError, clear_review_history, delete_review, get_saved_reviews

    _hero("SAVED ANALYSES", "Your review history.", "Search past movie and TV reviews, revisit their findings, and manage saved records.")
    try:
        history = get_saved_reviews()
    except ReviewStoreError as error:
        st.error(str(error))
        return
    if history.empty:
        if "confirm_clear_history" in st.session_state:
            st.session_state.confirm_clear_history = False
        _empty_state("No reviews have been saved yet. Analyze a movie or TV review to build your history.")
        if st.button("Analyze a review", type="primary", key="history_go_analyze"):
            st.session_state.active_page = "analyze"
            st.rerun()
        return

    search_col, sentiment_col = st.columns([2, 1])
    with search_col:
        query = st.text_input("Search saved reviews", key="history_search", placeholder="Search review text")
    with sentiment_col:
        sentiment_filter = st.selectbox("Filter sentiment", ["All", "Positive", "Negative"], key="history_sentiment")
    filtered = history.copy()
    if sentiment_filter != "All":
        filtered = filtered[filtered["Predicted sentiment"].astype(str).str.casefold().eq(sentiment_filter.casefold())]
    if query.strip():
        filtered = filtered[filtered["Original review"].astype(str).str.contains(query, case=False, regex=False)]
    st.caption(f"Showing {len(filtered):,} of {len(history):,} saved reviews")

    for _, record in filtered.sort_values("Analysis date", ascending=False, na_position="last").iterrows():
        sentiment = str(record["Predicted sentiment"])
        sentiment_label = "Positive" if sentiment.casefold() == "positive" else "Negative"
        title = f"{sentiment_label} · {str(record['Original review'])[:95]}"
        with st.expander(title):
            st.markdown(f"**{sentiment_label} sentiment**")
            st.write(record["Original review"])
            when = record["Analysis date"]
            st.caption(f"Analyzed: {when:%Y-%m-%d %H:%M UTC}" if pd.notna(when) else "Analysis time unavailable")
            if pd.notna(record["Review date"]):
                st.caption(f"Original review date: {record['Review date']:%Y-%m-%d}")
            if pd.notna(record["Prediction confidence"]):
                st.caption(f"Confidence: {float(record['Prediction confidence']) * 100:.1f}%")
            recommendations = record.get("Recommendations", [])
            if recommendations:
                st.markdown("**Review feedback and recommendations**")
                for item in recommendations:
                    st.markdown(f"**{item.get('topic', 'Review feedback')}**")
                    st.write(item.get("recommendation", ""))
                    st.caption(f"Based on: “{item.get('evidence', '')}”")
            if st.button("Delete this review", key=f"delete_review_{int(record['Record ID'])}"):
                try:
                    delete_review(int(record["Record ID"]))
                    st.rerun()
                except ReviewStoreError as error:
                    st.error(str(error))

    st.space("small")
    confirm = st.checkbox("I understand this permanently deletes all saved review history", key="confirm_clear_history")
    if st.button("Clear review history", disabled=not confirm, key="clear_review_history"):
        try:
            clear_review_history()
            st.rerun()
        except ReviewStoreError as error:
            st.error(str(error))

