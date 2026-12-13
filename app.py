import os
import re
import io
import html
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from docx import Document
from openai import OpenAI
from groq import Groq

# =========================================================
# CONFIGURATION
# =========================================================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

st.set_page_config(
    page_title="Disinfo Detector — Intelligence Workspace",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================
# SESSION STATE
# =========================================================

DEFAULTS = {
    "history": [],
    "current_result": None,
    "current_page": "Overview",
    "navigation_widget": "Overview",
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


def navigate_to(page):
    st.session_state.current_page = page
    st.session_state.navigation_widget = page


def sync_navigation():
    st.session_state.current_page = st.session_state.navigation_widget


# =========================================================
# DESIGN SYSTEM
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');

:root {
    --bg: #080d16;
    --surface: #0e1623;
    --surface-2: #111d2c;
    --line: rgba(148, 170, 197, .13);
    --muted: #8292a8;
    --text: #e8eef7;
    --mint: #58e0b5;
    --cyan: #70c8ee;
}
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp {
    background:
      radial-gradient(ellipse at 82% -8%, rgba(35, 112, 115, .16), transparent 34%),
      radial-gradient(ellipse at 0% 25%, rgba(38, 76, 124, .13), transparent 35%),
      var(--bg);
    color: var(--text);
}
header[data-testid="stHeader"] { background: rgba(8,13,22,.72); }
.block-container { max-width: 1500px; padding-top: 2rem; padding-bottom: 4rem; }
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0b1421 0%, #09111c 100%);
    border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] .block-container { padding-top: 1.8rem; }
h1,h2,h3,h4 { font-family: 'Space Grotesk', sans-serif !important; color: #f0f5fb !important; letter-spacing: -.035em; }
p, label, li { color: #b0bdcd; }
small, .stCaption { color: var(--muted) !important; }
.brand {
    font: 700 20px 'Space Grotesk', sans-serif;
    letter-spacing: -.8px; color: #f2f6fb; white-space: nowrap;
}
.brand span { color: var(--mint); }
.brand-mark {
    display:inline-flex; width:30px; height:30px; border-radius:9px;
    align-items:center; justify-content:center; margin-right:9px;
    color:var(--mint); background:rgba(88,224,181,.09);
    border:1px solid rgba(88,224,181,.22);
}
.side-kicker {
    margin: 30px 0 10px; color:#65768d; font:500 10px 'DM Mono', monospace;
    letter-spacing:1.8px; text-transform:uppercase;
}
.side-status {
    display:flex; align-items:center; gap:8px; color:#a9b8c9;
    font:500 11px 'DM Mono', monospace; margin:9px 0;
}
.dot { width:7px; height:7px; border-radius:50%; display:inline-block; background:#4bd6a8; box-shadow:0 0 12px rgba(75,214,168,.55); }
.dot.off { background:#65758a; box-shadow:none; }
.hero {
    position:relative; overflow:hidden; padding:34px 36px; border-radius:19px;
    border:1px solid rgba(134,164,193,.17);
    background:linear-gradient(112deg, rgba(20,39,55,.94), rgba(13,25,39,.88) 65%, rgba(13,35,42,.82));
    margin-bottom:25px; box-shadow:0 18px 55px rgba(0,0,0,.16);
    animation: rise .55s ease both;
}
.hero:after {
    content:""; position:absolute; width:340px; height:340px; right:-120px; top:-190px;
    border:1px solid rgba(88,224,181,.13); border-radius:50%;
    box-shadow:0 0 0 34px rgba(88,224,181,.025), 0 0 0 68px rgba(88,224,181,.018);
}
.hero-label { color:var(--mint); font:500 10px 'DM Mono',monospace; letter-spacing:2px; margin-bottom:13px; }
.hero-title { font:600 clamp(29px,3.3vw,43px) 'Space Grotesk',sans-serif; color:#f2f7fc; letter-spacing:-1.8px; line-height:1.08; }
.hero-description { color:#9eafc2; font-size:14px; line-height:1.7; max-width:700px; margin-top:12px; }
.section-eyebrow { color:#71839a; font:500 10px 'DM Mono',monospace; letter-spacing:1.7px; text-transform:uppercase; margin:10px 0 12px; }
.surface, .metric-card, .engine-card {
    background:linear-gradient(145deg, rgba(17,29,44,.94), rgba(12,21,33,.96));
    border:1px solid var(--line); border-radius:15px;
    box-shadow:0 10px 30px rgba(0,0,0,.10);
}
.surface { padding:22px; margin-bottom:15px; }
.metric-card { padding:19px 20px; min-height:122px; transition:transform .22s ease,border-color .22s ease; }
.metric-card:hover, .engine-card:hover { transform:translateY(-3px); border-color:rgba(88,224,181,.34); }
.metric-label { color:#8192a8; font:500 10px 'DM Mono',monospace; letter-spacing:1.4px; text-transform:uppercase; }
.metric-value { color:#f0f5fb; font:600 30px 'Space Grotesk',sans-serif; margin-top:9px; letter-spacing:-1px; }
.metric-note { color:#788ba2; font-size:11px; margin-top:3px; }
.engine-card { padding:19px; min-height:190px; transition:transform .22s ease,border-color .22s ease; }
.engine-name { font:600 21px 'Space Grotesk',sans-serif; color:#eff5fb; margin:9px 0 6px; }
.engine-provider { color:#7890a8; font:500 10px 'DM Mono',monospace; letter-spacing:1.3px; }
.engine-status { display:inline-flex; gap:7px; align-items:center; font:500 10px 'DM Mono',monospace; letter-spacing:1px; margin-top:8px; }
.status-dot { width:6px; height:6px; border-radius:50%; background:var(--mint); box-shadow:0 0 10px rgba(88,224,181,.5); }
.status-dot.off { background:#67788e; box-shadow:none; }
.small-muted { color:#7f91a7; font-size:11px; line-height:1.6; }
.stButton > button {
    border:1px solid rgba(88,224,181,.28); border-radius:10px; min-height:43px;
    color:#061610 !important; font-weight:700; letter-spacing:.15px;
    background:linear-gradient(105deg,#46cda4,#70e4bd);
    box-shadow:0 5px 18px rgba(50,193,148,.10);
    transition:transform .18s ease, box-shadow .18s ease, filter .18s ease;
}
.stButton > button:hover { transform:translateY(-2px); filter:brightness(1.06); box-shadow:0 8px 24px rgba(50,193,148,.2); }
.stButton > button:focus { box-shadow:0 0 0 2px rgba(88,224,181,.22); }
.stDownloadButton > button {
    background:#142235; color:#dce7f3 !important; border:1px solid #2a3d53;
    border-radius:9px; transition:border-color .2s ease;
}
.stDownloadButton > button:hover { border-color:var(--mint); }
.stTextArea textarea, .stTextInput input {
    background:#0a1421 !important; color:#e7eef7 !important;
    border:1px solid #293a4f !important; border-radius:10px !important;
}
.stTextArea textarea:focus, .stTextInput input:focus { border-color:rgba(88,224,181,.65) !important; box-shadow:0 0 0 1px rgba(88,224,181,.12) !important; }
[data-testid="stFileUploader"] {
    background:#0a1421; border:1px dashed #344960; border-radius:12px; padding:10px;
}
[data-testid="stMultiSelect"] > div, [data-testid="stSelectbox"] > div { background:#0a1421; }
div[data-testid="stExpander"] { background:#0e1928; border:1px solid var(--line); border-radius:12px; }
div[data-testid="stRadio"] label { color:#afbdce; }
hr { border-color:var(--line); }
div[data-testid="stAlert"] { border-radius:10px; }
.result-head { display:flex; align-items:center; justify-content:space-between; gap:15px; margin:8px 0 12px; }
.result-provider { color:var(--mint); font:500 10px 'DM Mono',monospace; letter-spacing:1.4px; text-transform:uppercase; }
.score-wrap { background:#0b1522; border:1px solid var(--line); border-radius:13px; padding:17px 18px; margin:12px 0 18px; }
.score-top { display:flex; align-items:baseline; justify-content:space-between; gap:12px; margin-bottom:11px; }
.score-number { color:#f1f6fb; font:600 27px 'Space Grotesk',sans-serif; letter-spacing:-1px; }
.score-label { color:#a5b4c6; font:500 10px 'DM Mono',monospace; letter-spacing:1.2px; }
.score-track { height:9px; width:100%; overflow:hidden; border-radius:99px; background:#1b2a3b; box-shadow:inset 0 1px 3px rgba(0,0,0,.35); }
.score-fill { height:100%; width:var(--score); border-radius:99px; background:linear-gradient(90deg,#ff6473 0%,#f0bd58 52%,#54d9ac 100%); transform-origin:left; animation:fillbar 1.15s cubic-bezier(.2,.8,.2,1) both; box-shadow:0 0 15px rgba(84,217,172,.17); }
.score-foot { display:flex; justify-content:space-between; color:#71839a; font:10px 'DM Mono',monospace; margin-top:7px; }
@keyframes fillbar { from { width:0; } to { width:var(--score); } }
@keyframes rise { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:translateY(0); } }
@media (prefers-reduced-motion: reduce) { *, *:before, *:after { animation:none !important; transition:none !important; } }
.footer { color:#64768c; font:10px 'DM Mono',monospace; text-align:center; margin-top:48px; padding-top:20px; border-top:1px solid var(--line); line-height:1.8; }
</style>
""", unsafe_allow_html=True)



st.markdown("""
<style>
/* DISINFO DETECTOR — PREMIUM UI LAYER */
:root {
  --dd-bg: #080b10;
  --dd-panel: #101720;
  --dd-panel-soft: #131d28;
  --dd-border: rgba(165, 190, 210, .12);
  --dd-accent: #8cf0c8;
  --dd-accent-2: #54cfa7;
  --dd-text: #f1f5f8;
  --dd-muted: #8795a5;
}
.stApp {
  background:
    radial-gradient(ellipse at 75% 0%, rgba(52, 126, 111, .13), transparent 31%),
    radial-gradient(ellipse at 4% 42%, rgba(66, 94, 135, .09), transparent 34%),
    #080b10 !important;
}
.block-container {
  max-width: 1380px !important;
  padding: 2.4rem 3.2rem 4rem !important;
}
[data-testid="stSidebar"] {
  background: #0b1118 !important;
  border-right: 1px solid rgba(165,190,210,.10) !important;
}
[data-testid="stSidebar"] .block-container {
  padding: 2rem 1.15rem 2rem !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] > label {
  display: none !important;
}
[data-testid="stSidebar"] [role="radiogroup"] {
  gap: 7px !important;
}
[data-testid="stSidebar"] [role="radiogroup"] > label {
  position: relative;
  padding: 12px 14px !important;
  border: 1px solid transparent !important;
  border-radius: 11px !important;
  background: transparent !important;
  transition: background .2s ease, border-color .2s ease, transform .2s ease;
}
[data-testid="stSidebar"] [role="radiogroup"] > label:hover {
  background: rgba(255,255,255,.035) !important;
  border-color: var(--dd-border) !important;
  transform: translateX(2px);
}
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) {
  background: linear-gradient(100deg, rgba(91,211,169,.13), rgba(91,211,169,.045)) !important;
  border-color: rgba(140,240,200,.22) !important;
}
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) p {
  color: #baf7df !important;
  font-weight: 700 !important;
}
[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child {
  display: none !important;
}
.brand {
  display: flex;
  align-items: center;
  font-size: 17px !important;
  letter-spacing: -.7px !important;
}
.brand-mark {
  width: 34px !important;
  height: 34px !important;
  border-radius: 11px !important;
  background: linear-gradient(145deg, rgba(140,240,200,.17), rgba(84,207,167,.04)) !important;
  box-shadow: 0 0 25px rgba(84,207,167,.08);
}
.hero {
  padding: 42px 44px !important;
  min-height: 220px;
  border-radius: 22px !important;
  background:
    radial-gradient(circle at 88% 38%, rgba(140,240,200,.12), transparent 25%),
    linear-gradient(115deg, #14212a 0%, #101a23 56%, #10211f 100%) !important;
  border: 1px solid rgba(140,240,200,.16) !important;
  box-shadow: 0 24px 70px rgba(0,0,0,.24), inset 0 1px rgba(255,255,255,.035) !important;
}
.hero-label, .section-eyebrow, .metric-label, .engine-provider, .score-label {
  letter-spacing: 1.6px !important;
}
.hero-title {
  max-width: 760px;
  font-size: clamp(34px, 4vw, 51px) !important;
  letter-spacing: -2.2px !important;
}
.hero-description {
  max-width: 660px !important;
  font-size: 14px !important;
}
.surface, .metric-card, .engine-card, .score-wrap {
  border: 1px solid rgba(165,190,210,.11) !important;
  background: linear-gradient(145deg, rgba(19,29,40,.96), rgba(13,20,29,.98)) !important;
  box-shadow: 0 14px 40px rgba(0,0,0,.16) !important;
}
.surface {
  border-radius: 17px !important;
  padding: 25px !important;
}
.metric-card {
  border-radius: 16px !important;
  min-height: 135px !important;
  padding: 22px !important;
}
.metric-value {
  font-size: 34px !important;
}
.engine-card {
  border-radius: 17px !important;
  min-height: 205px !important;
  padding: 23px !important;
}
.stButton > button, .stDownloadButton > button {
  min-height: 47px !important;
  border-radius: 12px !important;
  font-size: 12px !important;
  font-weight: 700 !important;
  letter-spacing: .55px !important;
}
.stButton > button {
  background: linear-gradient(105deg, #8cf0c8, #5bcfa8) !important;
  color: #07140f !important;
  border: 1px solid rgba(140,240,200,.5) !important;
  box-shadow: 0 8px 25px rgba(70,190,145,.13) !important;
}
.stButton > button:hover {
  box-shadow: 0 10px 32px rgba(70,190,145,.24) !important;
  filter: brightness(1.07);
  transform: translateY(-2px);
}
.stDownloadButton > button {
  background: #172330 !important;
  color: #dce8ee !important;
  border: 1px solid rgba(165,190,210,.17) !important;
}
.stTextArea textarea, .stTextInput input {
  background: #0b131c !important;
  border: 1px solid rgba(165,190,210,.17) !important;
  border-radius: 13px !important;
  padding: 14px 16px !important;
  line-height: 1.65 !important;
}
.stTextArea textarea:focus, .stTextInput input:focus {
  border-color: rgba(140,240,200,.62) !important;
  box-shadow: 0 0 0 3px rgba(140,240,200,.08) !important;
}
[data-testid="stFileUploader"] {
  border: 1px dashed rgba(140,240,200,.30) !important;
  border-radius: 15px !important;
  background: rgba(12,21,29,.78) !important;
  padding: 14px !important;
}
[data-testid="stMultiSelect"] [data-baseweb="select"],
[data-testid="stSelectbox"] [data-baseweb="select"] {
  background: #0b131c !important;
  border-radius: 11px !important;
}
[data-testid="stExpander"] {
  border: 1px solid rgba(165,190,210,.13) !important;
  border-radius: 14px !important;
  background: rgba(16,23,32,.8) !important;
}
[data-testid="stAlert"] {
  border-radius: 13px !important;
  border: 1px solid rgba(165,190,210,.13) !important;
}
.stProgress > div > div > div > div {
  background: linear-gradient(90deg, #54cfa7, #a5f2d5) !important;
}
hr {
  border-color: rgba(165,190,210,.10) !important;
  margin: 1.8rem 0 !important;
}
.footer {
  opacity: .8;
  letter-spacing: .35px;
}
@media (max-width: 900px) {
  .block-container { padding: 1.4rem 1.1rem 3rem !important; }
  .hero { padding: 28px 24px !important; min-height: unset; }
  .hero-title { font-size: 34px !important; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>
""", unsafe_allow_html=True)



st.markdown("""
<style>
/* FRIENDLY PRODUCT TYPOGRAPHY + CUSTOM CONTROLS */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
  --dd-text: #f3f6f8;
  --dd-muted: #a7b3bf;
  --dd-accent: #8cf0c8;
}

/* Replace the terminal / hacker-like typography with a warmer product feel. */
html, body, [class*="css"], button, input, textarea, select {
  font-family: 'Inter', sans-serif !important;
}
h1, h2, h3, h4,
.hero-title, .metric-value, .engine-name, .score-number {
  font-family: 'Manrope', sans-serif !important;
  letter-spacing: -0.035em !important;
}
.brand {
  font-family: 'Manrope', sans-serif !important;
  font-size: 18px !important;
  font-weight: 800 !important;
  letter-spacing: -0.55px !important;
}
.brand-mark {
  font-family: 'Manrope', sans-serif !important;
}
.side-kicker, .side-status, .hero-label, .section-eyebrow,
.metric-label, .engine-provider, .engine-status,
.result-provider, .score-label, .score-foot, .footer {
  font-family: 'Inter', sans-serif !important;
  letter-spacing: .9px !important;
}
.hero-title {
  font-weight: 700 !important;
  letter-spacing: -1.7px !important;
}
.hero-description, .metric-note, .small-muted, p, label, li {
  font-family: 'Inter', sans-serif !important;
}

/* Sidebar navigation: actual pill-like controls, not default radio rows. */
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {
  display: flex !important;
  flex-direction: column !important;
  gap: 8px !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label {
  display: flex !important;
  align-items: center !important;
  min-height: 48px !important;
  box-sizing: border-box !important;
  padding: 0 14px !important;
  margin: 0 !important;
  border: 1px solid rgba(165,190,210,.10) !important;
  border-radius: 12px !important;
  background: rgba(255,255,255,.018) !important;
  cursor: pointer !important;
  transition: background .18s ease, border-color .18s ease, transform .18s ease, box-shadow .18s ease !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:hover {
  background: rgba(255,255,255,.055) !important;
  border-color: rgba(165,190,210,.22) !important;
  transform: translateX(2px) !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked) {
  background: linear-gradient(100deg, rgba(102,218,176,.16), rgba(102,218,176,.055)) !important;
  border-color: rgba(140,240,200,.38) !important;
  box-shadow: inset 3px 0 0 #83e7c1, 0 5px 18px rgba(0,0,0,.12) !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label p {
  color: #c4ced8 !important;
  font-family: 'Inter', sans-serif !important;
  font-size: 13px !important;
  font-weight: 600 !important;
  margin: 0 !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked) p {
  color: #c9f8e5 !important;
  font-weight: 700 !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label > div:first-child {
  display: none !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label::before {
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  width: 25px !important;
  height: 25px !important;
  flex: 0 0 25px !important;
  margin-right: 11px !important;
  border-radius: 8px !important;
  color: #9baab8 !important;
  background: rgba(255,255,255,.055) !important;
  font-size: 14px !important;
  font-weight: 700 !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:nth-child(1)::before { content: "⌂"; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:nth-child(2)::before { content: "✦"; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:nth-child(3)::before { content: "◷"; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:nth-child(4)::before { content: "◇"; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked)::before {
  color: #baf7df !important;
  background: rgba(140,240,200,.13) !important;
}

/* Make every button label readable, including Streamlit's nested paragraph/span. */
.stButton > button,
.stButton > button *,
.stDownloadButton > button,
.stDownloadButton > button * {
  font-family: 'Inter', sans-serif !important;
  font-size: 12px !important;
  font-weight: 700 !important;
  letter-spacing: .25px !important;
  opacity: 1 !important;
  text-shadow: none !important;
}
.stButton > button {
  color: #071811 !important;
  background: linear-gradient(110deg, #a4f3d4 0%, #72dfb7 100%) !important;
  border: 1px solid rgba(164,243,212,.75) !important;
  box-shadow: 0 7px 22px rgba(80,205,158,.19) !important;
  min-height: 49px !important;
}
.stButton > button p,
.stButton > button span,
.stButton > button div {
  color: #071811 !important;
}
.stButton > button:hover {
  color: #04120c !important;
  background: linear-gradient(110deg, #b9f8df 0%, #8cebc8 100%) !important;
  border-color: #b9f8df !important;
  box-shadow: 0 10px 28px rgba(80,205,158,.28) !important;
  transform: translateY(-2px) !important;
}
.stButton > button:focus:not(:active) {
  outline: 2px solid rgba(164,243,212,.45) !important;
  outline-offset: 2px !important;
}
.stDownloadButton > button {
  color: #e7f0f4 !important;
  background: #192633 !important;
  border: 1px solid rgba(165,190,210,.23) !important;
}
.stDownloadButton > button p,
.stDownloadButton > button span,
.stDownloadButton > button div {
  color: #e7f0f4 !important;
}
.stDownloadButton > button:hover {
  background: #223544 !important;
  border-color: rgba(140,240,200,.55) !important;
}

/* Improve contrast of secondary labels and inputs. */
.stTextArea label, .stTextInput label, [data-testid="stFileUploader"] label,
[data-testid="stMultiSelect"] label {
  color: #d3dce4 !important;
  font-weight: 600 !important;
}
.stTextArea textarea, .stTextInput input {
  color: #f3f6f8 !important;
}
.stTextArea textarea::placeholder, .stTextInput input::placeholder {
  color: #778897 !important;
  opacity: 1 !important;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# ANALYSIS HELPERS
# =========================================================

def get_report_labels(language):
    """Localized report headings and machine-readable score label."""
    labels = {
        "en": {
            "Executive Summary": "Executive Summary",
            "Main Claims": "Main Claims",
            "Credibility Analysis": "Credibility Analysis",
            "Combined Credibility Analysis": "Combined Credibility Analysis",
            "Warning Signs": "Warning Signs",
            "Warning Signs and Possible Manipulation": "Warning Signs and Possible Manipulation",
            "Facts vs. Assumptions": "Facts vs. Assumptions",
            "What Needs Verification": "What Needs Verification",
            "What Still Needs Verification": "What Still Needs Verification",
            "Points of Agreement and Disagreement": "Points of Agreement and Disagreement",
            "Final Assessment": "Final Assessment",
            "score": "PRELIMINARY CREDIBILITY SCORE",
        },
        "uk": {
            "Executive Summary": "Короткий висновок",
            "Main Claims": "Основні твердження",
            "Credibility Analysis": "Аналіз достовірності",
            "Combined Credibility Analysis": "Об’єднаний аналіз достовірності",
            "Warning Signs": "Попереджувальні ознаки",
            "Warning Signs and Possible Manipulation": "Попереджувальні ознаки та можливі маніпуляції",
            "Facts vs. Assumptions": "Факти та припущення",
            "What Needs Verification": "Що потрібно перевірити",
            "What Still Needs Verification": "Що ще потрібно перевірити",
            "Points of Agreement and Disagreement": "Збіги та розбіжності",
            "Final Assessment": "Підсумкова оцінка",
            "score": "ПОПЕРЕДНЯ ОЦІНКА ДОСТОВІРНОСТІ",
        },
        "ru": {
            "Executive Summary": "Краткое резюме",
            "Main Claims": "Основные утверждения",
            "Credibility Analysis": "Анализ достоверности",
            "Combined Credibility Analysis": "Объединённый анализ достоверности",
            "Warning Signs": "Тревожные признаки",
            "Warning Signs and Possible Manipulation": "Тревожные признаки и возможные манипуляции",
            "Facts vs. Assumptions": "Факты и предположения",
            "What Needs Verification": "Что необходимо проверить",
            "What Still Needs Verification": "Что ещё необходимо проверить",
            "Points of Agreement and Disagreement": "Совпадения и разногласия",
            "Final Assessment": "Итоговая оценка",
            "score": "ПРЕДВАРИТЕЛЬНАЯ ОЦЕНКА ДОСТОВЕРНОСТИ",
        },
        "pl": {
            "Executive Summary": "Podsumowanie",
            "Main Claims": "Główne twierdzenia",
            "Credibility Analysis": "Analiza wiarygodności",
            "Combined Credibility Analysis": "Łączna analiza wiarygodności",
            "Warning Signs": "Sygnały ostrzegawcze",
            "Warning Signs and Possible Manipulation": "Sygnały ostrzegawcze i możliwa manipulacja",
            "Facts vs. Assumptions": "Fakty a przypuszczenia",
            "What Needs Verification": "Co należy zweryfikować",
            "What Still Needs Verification": "Co wymaga dalszej weryfikacji",
            "Points of Agreement and Disagreement": "Zbieżności i rozbieżności",
            "Final Assessment": "Ocena końcowa",
            "score": "WSTĘPNA OCENA WIARYGODNOŚCI",
        },
    }
    return labels.get(language, labels["en"])


def localize_report_headings(report, language):
    """Normalize known report headings even if a model returns them in English."""
    if not report:
        return report
    labels = get_report_labels(language)
    replacements = {key: value for key, value in labels.items() if key != "score"}
    # Match Markdown section headings, with or without the numbering used by the prompt.
    for english, translated in replacements.items():
        pattern = re.compile(
            r"(?im)^(\s*#{1,6}\s*(?:\d+\.\s*)?)" + re.escape(english) + r"\s*$"
        )
        report = pattern.sub(lambda m: m.group(1) + translated, report)
    # Also translate the final score label while keeping score extraction language-independent.
    score_label_pattern = re.compile(
        r"(?im)^\s*(?:PRELIMINARY CREDIBILITY SCORE|ПОПЕРЕДНЯ ОЦІНКА ДОСТОВІРНОСТІ|"
        r"ПРЕДВАРИТЕЛЬНАЯ ОЦЕНКА ДОСТОВЕРНОСТИ|WSTĘPNA OCENA WIARYGODNOŚCI)\s*:",
    )
    report = score_label_pattern.sub(labels["score"] + ":", report)
    return report


def build_analysis_prompt(language):
    language_names = {
        "en": "English", "uk": "Ukrainian", "ru": "Russian", "pl": "Polish"
    }
    output_language = language_names.get(language, "English")
    labels = get_report_labels(language)
    sections = [
        "Executive Summary", "Main Claims", "Credibility Analysis", "Warning Signs",
        "Facts vs. Assumptions", "What Needs Verification", "Final Assessment"
    ]
    section_lines = "\n".join(
        f"## {i}. {labels.get(section, section)}" for i, section in enumerate(sections, 1)
    )
    return f"""
You are an analytical assistant specializing in misinformation, media literacy,
and preliminary fact-checking. Analyze the submitted material carefully and objectively.
Write the entire report in {output_language}.

MANDATORY LANGUAGE RULE: All prose, headings, section titles, and labels must be in {output_language}.
Use the exact localized section headings below. Do not use English headings unless English is selected.

Rules:
- Do not invent facts, sources, studies, citations, or verification.
- Do not claim to have opened a URL or independently checked facts.
- Separate what is supported by the submitted material from assumptions and unverified claims.
- Explain uncertainty, avoid political bias, and do not treat confident language as proof.
- Assess the quality of evidence, source transparency, consistency, specificity, and factual support.

Return a structured report with these exact sections:
{section_lines}

At the very end provide a preliminary score from 0 to 100. This is a heuristic assessment
of the quality of the provided material, NOT a probability that the claim is true.
Use this exact final format (translate the label into {output_language}):
{labels['score']}: XX/100
Do not omit this final line.
"""


def build_synthesis_prompt(language):
    language_names = {
        "en": "English", "uk": "Ukrainian", "ru": "Russian", "pl": "Polish"
    }
    output_language = language_names.get(language, "English")
    labels = get_report_labels(language)
    sections = [
        "Executive Summary", "Main Claims", "Combined Credibility Analysis",
        "Warning Signs and Possible Manipulation", "Points of Agreement and Disagreement",
        "What Still Needs Verification", "Final Assessment"
    ]
    section_lines = "\n".join(
        f"## {labels.get(section, section)}" for section in sections
    )
    return f"""
You are the lead analyst of Disinfo Detector. You receive independent reports from
multiple AI systems that analyzed the same submitted material.
Create ONE balanced, coherent final report in {output_language}, based on the reports.

MANDATORY LANGUAGE RULE: All prose, headings, section titles, and labels must be in {output_language}.
Use the exact localized section headings below. Do not use English headings unless English is selected.

Important:
- Do not simply concatenate or summarize each model separately.
- Identify conclusions supported by multiple reports, meaningful disagreements, and gaps.
- Do not treat majority opinion as proof. Explain uncertainty and distinguish evidence from inference.
- Do not invent external verification, sources, facts, or citations.
- If a model made an unsupported claim, do not repeat it as fact.
- Mention that the analysis is preliminary and based only on submitted material.
- Give one overall heuristic credibility score from 0 to 100. It is not a probability.
- Explain briefly why the score was chosen, considering evidence quality and agreement/disagreement.
- The final report must be useful to a reader and must not mention internal API details.

Use these exact sections:
{section_lines}

End with this exact line:
{labels['score']}: XX/100
"""


def extract_score(result):
    match = re.search(
        r"(?:PRELIMINARY CREDIBILITY SCORE|ПОПЕРЕДНЯ ОЦІНКА ДОСТОВІРНОСТІ|ПРЕДВАРИТЕЛЬНАЯ ОЦЕНКА ДОСТОВЕРНОСТИ|WSTĘPNA OCENA WIARYGODNOŚCI)\s*:\s*(\d{1,3})\s*/\s*100",
        result or "",
        re.IGNORECASE,
    )
    return max(0, min(100, int(match.group(1)))) if match else None


def get_score_info(score):
    if score <= 20:
        return "VERY LOW", "#ff6473"
    if score <= 40:
        return "LOW", "#ff9b69"
    if score <= 60:
        return "UNCERTAIN", "#eac66b"
    if score <= 80:
        return "GOOD", "#a9d88b"
    return "HIGH", "#58dcb0"


def render_score_bar(score, title="PRELIMINARY CREDIBILITY SCORE"):
    if score is None:
        st.info("The model did not return a score in the required format.")
        return
    label, color = get_score_info(score)
    st.markdown(
        f"""
        <div class="score-wrap">
          <div class="score-top">
            <div>
              <div class="score-label">{title}</div>
              <div class="score-number">{score}<span style="font-size:14px;color:#7f91a7"> / 100</span></div>
            </div>
            <div style="color:{color};font:600 11px 'DM Mono',monospace;letter-spacing:1px">{label}</div>
          </div>
          <div class="score-track"><div class="score-fill" style="--score:{score}%"></div></div>
          <div class="score-foot"><span>LOWER CREDIBILITY</span><span>HIGHER CREDIBILITY</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def extract_uploaded_content(uploaded_file):
    """Return extracted text and optional Gemini multimodal part."""
    if uploaded_file is None:
        return "", None, None

    name = uploaded_file.name.lower()
    data = uploaded_file.getvalue()

    if name.endswith(".txt"):
        return data.decode("utf-8", errors="replace"), None, None

    if name.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        text_content = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        return text_content, None, None

    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            extracted = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
        except ImportError:
            extracted = ""
        gemini_part = types.Part.from_bytes(data=data, mime_type="application/pdf")
        return extracted, gemini_part, "PDF"

    image_mimes = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }
    for extension, mime_type in image_mimes.items():
        if name.endswith(extension):
            gemini_part = types.Part.from_bytes(data=data, mime_type=mime_type)
            return "", gemini_part, "IMAGE"

    raise ValueError("Unsupported file format.")


def build_user_content(text_input, source_url, file_text):
    pieces = []
    if text_input.strip():
        pieces.append("USER-PROVIDED INFORMATION:\n" + text_input.strip())
    if file_text.strip():
        pieces.append("UPLOADED DOCUMENT CONTENT:\n" + file_text.strip())
    if source_url.strip():
        pieces.append(
            "USER-PROVIDED SOURCE URL: " + source_url.strip()
            + "\nThe URL has NOT been opened or independently checked. Do not claim to have visited it."
        )
    return "\n\n".join(pieces)


def analyze_gemini(user_content, file_part=None, prompt=None):
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is missing.")
    client = genai.Client(api_key=GEMINI_API_KEY)
    contents = [prompt or build_analysis_prompt(st.session_state.get("language", "en")), user_content]
    if file_part is not None:
        contents.append(file_part)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(temperature=0.2, max_output_tokens=3500),
    )
    if not response.text:
        raise ValueError("Gemini returned an empty response.")
    return response.text


def analyze_openrouter(user_content, prompt=None):
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY is missing.")
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=OPENROUTER_API_KEY, timeout=90.0)
    response = client.chat.completions.create(
        model=OPENROUTER_MODEL,
        messages=[
            {"role": "system", "content": prompt or build_analysis_prompt(st.session_state.get("language", "en"))},
            {"role": "user", "content": user_content},
        ],
        temperature=0.2,
        max_tokens=3500,
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("OpenRouter returned an empty response.")
    return content


def analyze_groq(user_content, prompt=None):
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing.")
    client = Groq(api_key=GROQ_API_KEY, timeout=90.0)
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": prompt or build_analysis_prompt(st.session_state.get("language", "en"))},
            {"role": "user", "content": user_content},
        ],
        temperature=0.2,
        max_tokens=3500,
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("Groq returned an empty response.")
    return content


def synthesize_reports(results, language):
    """Create one final report from the successful independent model reports."""
    prompt = build_synthesis_prompt(language)
    reports = []
    for item in results:
        reports.append(
            f"MODEL: {item['engine']} ({item['model']})\\n"
            f"REPORT:\\n{item['report']}"
        )
    synthesis_input = (
        "SUBMITTED MATERIAL WAS ANALYZED BY THE FOLLOWING INDEPENDENT MODELS. "
        "Use only these reports as input; do not claim independent fact-checking.\\n\\n"
        + "\\n\\n--- REPORT SEPARATOR ---\\n\\n".join(reports)
    )
    # Prefer Gemini as the dedicated synthesis stage; fall back to another configured provider.
    if GEMINI_API_KEY:
        return localize_report_headings(analyze_gemini(synthesis_input, prompt=prompt), language)
    if OPENROUTER_API_KEY:
        return localize_report_headings(analyze_openrouter(synthesis_input, prompt=prompt), language)
    if GROQ_API_KEY:
        return localize_report_headings(analyze_groq(synthesis_input, prompt=prompt), language)
    raise ValueError("No configured AI provider is available for synthesis.")



ENGINES = {
    "Gemini": {
        "key": GEMINI_API_KEY,
        "model": GEMINI_MODEL,
        "run": analyze_gemini,
        "provider": "GOOGLE",
        "description": "Multimodal analysis and document support.",
    },
    "OpenRouter": {
        "key": OPENROUTER_API_KEY,
        "model": OPENROUTER_MODEL,
        "run": analyze_openrouter,
        "provider": "OPENROUTER",
        "description": "Independent analysis through the free-model router.",
    },
    "Groq": {
        "key": GROQ_API_KEY,
        "model": GROQ_MODEL,
        "run": analyze_groq,
        "provider": "GROQ",
        "description": "Fast inference using GPT-OSS 120B.",
    },
}


def save_analysis(results, preview, summary, language):
    scores = [item["score"] for item in results if item["score"] is not None]
    summary_score = extract_score(summary)
    if summary_score is None and scores:
        summary_score = round(sum(scores) / len(scores))
    record = {
        "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "results": results,
        "summary": summary,
        "summary_score": summary_score,
        "average_score": summary_score,
        "language": language,
        "preview": (preview or "File analysis").replace("\\n", " ")[:140],
    }
    st.session_state.history.insert(0, record)
    st.session_state.current_result = record



def render_header(label, title, description):
    st.markdown(
        f"""
        <div class="hero">
          <div class="hero-label">{label}</div>
          <div class="hero-title">{title}</div>
          <div class="hero-description">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def localized_engine_description(name):
    descriptions = {
        "Gemini": {
            "en": "Multimodal analysis and document support.",
            "ru": "Мультимодальный анализ и работа с документами.",
            "uk": "Мультимодальний аналіз і робота з документами.",
            "pl": "Analiza multimodalna i obsługa dokumentów.",
        },
        "OpenRouter": {
            "en": "Independent analysis through the free-model router.",
            "ru": "Независимый анализ через маршрутизатор бесплатных моделей.",
            "uk": "Незалежний аналіз через маршрутизатор безкоштовних моделей.",
            "pl": "Niezależna analiza przez router darmowych modeli.",
        },
        "Groq": {
            "en": "Fast inference using GPT-OSS 120B.",
            "ru": "Быстрая обработка с использованием GPT-OSS 120B.",
            "uk": "Швидка обробка з використанням GPT-OSS 120B.",
            "pl": "Szybkie wnioskowanie z użyciem GPT-OSS 120B.",
        },
    }
    return descriptions.get(name, {}).get(st.session_state.get("language", "en"), ENGINES[name]["description"])


def render_engine_card(name):
    config = ENGINES[name]
    online = bool(config["key"])
    dot_class = "status-dot" if online else "status-dot off"
    status = tr("API key detected") if online else tr("API key missing")
    st.markdown(
        f"""
        <div class="engine-card">
          <div class="engine-provider">{config['provider']}</div>
          <div class="engine-name">{html.escape(name)}</div>
          <div class="engine-status"><span class="{dot_class}"></span>{status}</div>
          <p class="small-muted" style="margin-top:13px">{html.escape(localized_engine_description(name))}</p>
          <div class="small-muted" style="font-family:'DM Mono',monospace;font-size:10px">{html.escape(config['model'])}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_results(results):
    if not results:
        return
    if len(results) > 1:
        st.markdown('<div class="section-eyebrow">CROSS-MODEL COMPARISON</div>', unsafe_allow_html=True)
        cols = st.columns(len(results))
        for col, result in zip(cols, results):
            with col:
                score = result["score"]
                st.markdown(
                    f"""<div class="metric-card">
                    <div class="metric-label">{html.escape(result['engine'].upper())}</div>
                    <div class="metric-value">{str(score) + '/100' if score is not None else '—'}</div>
                    <div class="metric-note">{'Preliminary score' if score is not None else 'No score returned'}</div>
                    </div>""",
                    unsafe_allow_html=True,
                )
        scored = [r["score"] for r in results if r["score"] is not None]
        if len(scored) >= 2:
            spread = max(scored) - min(scored)
            st.caption(
                f"Difference between the highest and lowest model scores: {spread} points. "
                "Model scores are heuristic outputs, not probabilities or independent proof."
            )

    for result in results:
        with st.container():
            st.markdown(
                f'<div class="result-head"><div class="result-provider">{html.escape(result["engine"])} · ANALYSIS REPORT</div></div>',
                unsafe_allow_html=True,
            )
            render_score_bar(result["score"])
            st.markdown(result["report"])
            st.divider()



# =========================================================
# LANGUAGE + LOCALIZED UI
# =========================================================

LANGUAGES = {
    "en": "🇬🇧 English",
    "uk": "🇺🇦 Українська",
    "ru": "🇷🇺 Русский",
    "pl": "🇵🇱 Polski",
}

TRANSLATIONS = {
    "en": {
        "Overview":"Overview", "New Analysis":"New Analysis", "Analysis History":"Analysis History", "AI Engines":"AI Engines",
        "Workspace":"WORKSPACE", "Engine status":"ENGINE STATUS", "System":"SYSTEM",
        "See beyond the headline.":"See beyond the headline.",
        "A multi-model workspace for examining claims, spotting manipulation patterns, and assessing the quality of evidence.":"A multi-model workspace for examining claims, spotting manipulation patterns, and assessing the quality of evidence.",
        "Total investigations":"TOTAL INVESTIGATIONS", "Reports saved this session":"Reports saved this session",
        "Average credibility score":"AVERAGE CREDIBILITY SCORE", "Across final assessments":"Across final assessments",
        "Connected engines":"CONNECTED ENGINES", "API keys detected in environment":"API keys detected in environment",
        "Investigation desk":"INVESTIGATION DESK", "Start here":"START HERE", "Run a new investigation":"Run a new investigation",
        "Submit an article, social post, claim, document, or image. Three AI engines will analyze it independently and combine their findings into one final report.":"Submit an article, social post, claim, document, or image. Three AI engines will analyze it independently and combine their findings into one final report.",
        "Start new analysis":"＋  START NEW ANALYSIS", "Recent work":"RECENT WORK", "Investigation history":"Investigation history",
        "Return to reports from this Streamlit session. History resets when the session is restarted.":"Return to reports from this Streamlit session. History resets when the session is restarted.",
        "View analysis history":"VIEW ANALYSIS HISTORY", "Available AI engines":"AVAILABLE AI ENGINES",
        "Analyze information.":"Analyze information.", "Run independent model assessments. One synthesis stage combines their findings into a single final conclusion.":"Run independent model assessments. One synthesis stage combines their findings into a single final conclusion.",
        "Source material":"01 / SOURCE MATERIAL", "Paste a news article, post, or claim":"Paste a news article, post, or claim",
        "Paste the information you want to examine...":"Paste the information you want to examine...",
        "Source URL (optional)":"Source URL (optional)", "Attach a document or image (optional)":"Attach a document or image (optional)",
        "Supported: TXT, DOCX, PDF, PNG, JPG, JPEG, WEBP.":"Supported: TXT, DOCX, PDF, PNG, JPG, JPEG, WEBP.",
        "Select AI engines":"02 / SELECT AI ENGINES", "Choose engines for this investigation":"Choose engines for this investigation",
        "Only engines with a configured API key can run.":"Only engines with a configured API key can run.",
        "Image note":"Image understanding is currently supported through Gemini. Other selected engines will be skipped for image-only attachments.",
        "Run investigation":"⚡  RUN INVESTIGATION", "Paste some information or attach a file first.":"Paste some information or attach a file first.",
        "Select at least one configured AI engine.":"Select at least one configured AI engine.",
        "The uploaded file did not contain readable text.":"The uploaded file did not contain readable text.",
        "Preparing analysis...":"Preparing analysis...", "Final synthesis...":"Combining the three AI assessments into one conclusion...",
        "Investigation finished":"Investigation finished", "Final conclusion":"FINAL ANALYTICAL CONCLUSION",
        "Based on independent assessments from":"Based on independent assessments from",
        "models":"models", "Individual model assessments":"View individual model assessments",
        "Download final report":"⬇  DOWNLOAD FINAL REPORT", "Analysis history.":"Analysis history.",
        "Reports generated during the current Streamlit session.":"Reports generated during the current Streamlit session.",
        "No investigations recorded yet. Start a new analysis to build your history.":"No investigations recorded yet. Start a new analysis to build your history.",
        "investigations recorded":"investigations recorded", "Clear session history":"CLEAR SESSION HISTORY",
        "History is stored in Streamlit session state, not in a permanent database.":"History is stored in Streamlit session state, not in a permanent database.",
        "Analysis engines.":"Analysis engines.", "Three independent providers are available. API key detection confirms local configuration, not guaranteed provider uptime.":"Three independent providers are available. API key detection confirms local configuration, not guaranteed provider uptime.",
        "Model configuration":"MODEL CONFIGURATION", "API key detected":"API KEY DETECTED", "API key missing":"API KEY MISSING",
        "READY":"READY", "NOT CONFIGURED":"NOT CONFIGURED", "Language":"Language",
        "Language changed":"Language changed. The interface and future conclusions will use this language.",
        "Analysis is preliminary and may contain errors. The score is a heuristic indicator, not a probability or proof.":"AI assessments are preliminary and may contain errors. The score is a heuristic indicator, not a probability or proof.",
        "The submitted URL is not fetched or independently verified by this app.":"URLs supplied by users are not fetched or independently verified by this app.",
        "Final score":"FINAL CREDIBILITY SCORE", "No score returned":"No score returned",
        "The model did not return a score in the required format.":"The model did not return a score in the required format.",
        "LOWER CREDIBILITY":"LOWER CREDIBILITY", "HIGHER CREDIBILITY":"HIGHER CREDIBILITY",
        "VERY LOW":"VERY LOW", "LOW":"LOW", "UNCERTAIN":"UNCERTAIN", "GOOD":"GOOD", "HIGH":"HIGH",
        "Combined assessment":"COMBINED ASSESSMENT", "Independent model outputs":"INDEPENDENT MODEL OUTPUTS",
        "Synthesis unavailable":"The synthesis stage failed. Individual model reports are available below.",
        "Average of model scores":"Fallback score: average of available model scores.",
        "Source URL has not been opened":"The supplied URL has not been opened or independently checked.",
        "Clear history confirm":"Clear all investigation history from this session?"
    },
    "ru": {
        "Overview":"Обзор", "New Analysis":"Новый анализ", "Analysis History":"История анализов", "AI Engines":"ИИ-модели",
        "Workspace":"РАБОЧЕЕ ПРОСТРАНСТВО", "Engine status":"СТАТУС МОДЕЛЕЙ", "System":"СИСТЕМА",
        "See beyond the headline.":"Смотри глубже заголовков.",
        "A multi-model workspace for examining claims, spotting manipulation patterns, and assessing the quality of evidence.":"Рабочее пространство для проверки утверждений, поиска манипуляций и оценки качества доказательств.",
        "Total investigations":"ВСЕГО ПРОВЕРОК", "Reports saved this session":"Отчёты за эту сессию",
        "Average credibility score":"СРЕДНЯЯ ОЦЕНКА", "Across final assessments":"По итоговым заключениям",
        "Connected engines":"ПОДКЛЮЧЕНО МОДЕЛЕЙ", "API keys detected in environment":"API-ключи обнаружены",
        "Investigation desk":"РАБОЧАЯ ЗОНА", "Start here":"НАЧНИ ЗДЕСЬ", "Run a new investigation":"Запустить новую проверку",
        "Submit an article, social post, claim, document, or image. Three AI engines will analyze it independently and combine their findings into one final report.":"Добавь статью, публикацию, утверждение, документ или изображение. Три ИИ независимо изучат материал, а затем объединят выводы в одно заключение.",
        "Start new analysis":"＋  НАЧАТЬ ПРОВЕРКУ", "Recent work":"ПОСЛЕДНИЕ РАБОТЫ", "Investigation history":"История проверок",
        "Return to reports from this Streamlit session. History resets when the session is restarted.":"Возвращайся к отчётам текущей сессии. История сбрасывается после перезапуска.",
        "View analysis history":"ОТКРЫТЬ ИСТОРИЮ", "Available AI engines":"ДОСТУПНЫЕ ИИ-МОДЕЛИ",
        "Analyze information.":"Анализируй информацию.", "Run independent model assessments. One synthesis stage combines their findings into a single final conclusion.":"Три модели независимо анализируют материал, после чего отдельный этап синтеза формирует единое заключение.",
        "Source material":"01 / ИСХОДНЫЙ МАТЕРИАЛ", "Paste a news article, post, or claim":"Вставь новость, публикацию или утверждение",
        "Paste the information you want to examine...":"Вставь информацию для проверки...",
        "Source URL (optional)":"Ссылка на источник (необязательно)", "Attach a document or image (optional)":"Прикрепить документ или изображение (необязательно)",
        "Supported: TXT, DOCX, PDF, PNG, JPG, JPEG, WEBP.":"Поддерживаются: TXT, DOCX, PDF, PNG, JPG, JPEG, WEBP.",
        "Select AI engines":"02 / ВЫБОР ИИ-МОДЕЛЕЙ", "Choose engines for this investigation":"Выбери модели для проверки",
        "Only engines with a configured API key can run.":"Работают только модели с настроенным API-ключом.",
        "Image note":"Анализ изображений сейчас поддерживается через Gemini. Остальные модели будут пропущены при проверке только изображения.",
        "Run investigation":"⚡  ЗАПУСТИТЬ ПРОВЕРКУ", "Paste some information or attach a file first.":"Сначала вставь текст или прикрепи файл.",
        "Select at least one configured AI engine.":"Выбери хотя бы одну настроенную ИИ-модель.",
        "The uploaded file did not contain readable text.":"В загруженном файле не удалось найти читаемый текст.",
        "Preparing analysis...":"Подготовка анализа...", "Final synthesis...":"Объединяем результаты трёх ИИ в одно заключение...",
        "Investigation finished":"Проверка завершена", "Final conclusion":"ЕДИНОЕ АНАЛИТИЧЕСКОЕ ЗАКЛЮЧЕНИЕ",
        "Based on independent assessments from":"Основано на независимом анализе",
        "models":"моделей", "Individual model assessments":"Показать отдельные анализы моделей",
        "Download final report":"⬇  СКАЧАТЬ ИТОГОВЫЙ ОТЧЁТ", "Analysis history.":"История анализов.",
        "Reports generated during the current Streamlit session.":"Отчёты, созданные в текущей сессии.",
        "No investigations recorded yet. Start a new analysis to build your history.":"Пока проверок нет. Запусти новый анализ, чтобы создать историю.",
        "investigations recorded":"проверок сохранено", "Clear session history":"ОЧИСТИТЬ ИСТОРИЮ",
        "History is stored in Streamlit session state, not in a permanent database.":"История хранится только в текущей сессии, а не в постоянной базе данных.",
        "Analysis engines.":"ИИ-модели.", "Three independent providers are available. API key detection confirms local configuration, not guaranteed provider uptime.":"Доступны три независимых провайдера. Наличие API-ключа не гарантирует доступность сервиса.",
        "Model configuration":"КОНФИГУРАЦИЯ МОДЕЛЕЙ", "API key detected":"API-КЛЮЧ НАЙДЕН", "API key missing":"API-КЛЮЧ ОТСУТСТВУЕТ",
        "READY":"ГОТОВА", "NOT CONFIGURED":"НЕ НАСТРОЕНА", "Language":"Язык",
        "Language changed":"Язык изменён. Интерфейс и новые заключения будут использовать выбранный язык.",
        "Analysis is preliminary and may contain errors. The score is a heuristic indicator, not a probability or proof.":"Анализ предварительный и может содержать ошибки. Оценка является ориентиром, а не вероятностью или доказательством.",
        "The submitted URL is not fetched or independently verified by this app.":"Ссылки, добавленные пользователем, не открываются и не проверяются приложением.",
        "Final score":"ИТОГОВАЯ ОЦЕНКА ДОСТОВЕРНОСТИ", "No score returned":"Оценка не получена",
        "The model did not return a score in the required format.":"Модель не вернула оценку в нужном формате.",
        "LOWER CREDIBILITY":"НИЗКАЯ ДОСТОВЕРНОСТЬ", "HIGHER CREDIBILITY":"ВЫСОКАЯ ДОСТОВЕРНОСТЬ",
        "VERY LOW":"ОЧЕНЬ НИЗКАЯ", "LOW":"НИЗКАЯ", "UNCERTAIN":"НЕОПРЕДЕЛЁННАЯ", "GOOD":"ХОРОШАЯ", "HIGH":"ВЫСОКАЯ",
        "Combined assessment":"ОБЩАЯ ОЦЕНКА", "Independent model outputs":"ОТДЕЛЬНЫЕ ОТВЕТЫ МОДЕЛЕЙ",
        "Synthesis unavailable":"Не удалось создать единое заключение. Ниже доступны отдельные отчёты моделей.",
        "Average of model scores":"Резервная оценка: среднее значение оценок доступных моделей.",
        "Source URL has not been opened":"Указанная ссылка не открывалась и не проверялась.",
        "Clear history confirm":"Очистить всю историю проверок этой сессии?"
    },
    "uk": {
        "Overview":"Огляд", "New Analysis":"Новий аналіз", "Analysis History":"Історія аналізів", "AI Engines":"ШІ-моделі",
        "Workspace":"РОБОЧИЙ ПРОСТІР", "Engine status":"СТАТУС МОДЕЛЕЙ", "System":"СИСТЕМА",
        "See beyond the headline.":"Дивись глибше за заголовки.",
        "A multi-model workspace for examining claims, spotting manipulation patterns, and assessing the quality of evidence.":"Простір для перевірки тверджень, виявлення маніпуляцій та оцінки якості доказів.",
        "Total investigations":"УСЬОГО ПЕРЕВІРОК", "Reports saved this session":"Звіти за цю сесію",
        "Average credibility score":"СЕРЕДНЯ ОЦІНКА", "Across final assessments":"За підсумковими висновками",
        "Connected engines":"ПІДКЛЮЧЕНО МОДЕЛЕЙ", "API keys detected in environment":"API-ключі виявлено",
        "Investigation desk":"РОБОЧА ЗОНА", "Start here":"ПОЧНИ ТУТ", "Run a new investigation":"Запустити нову перевірку",
        "Submit an article, social post, claim, document, or image. Three AI engines will analyze it independently and combine their findings into one final report.":"Додай статтю, допис, твердження, документ або зображення. Три ШІ незалежно проаналізують матеріал і об’єднають висновки в один звіт.",
        "Start new analysis":"＋  ПОЧАТИ ПЕРЕВІРКУ", "Recent work":"ОСТАННІ РОБОТИ", "Investigation history":"Історія перевірок",
        "Return to reports from this Streamlit session. History resets when the session is restarted.":"Повернення до звітів поточної сесії. Історія скидається після перезапуску.",
        "View analysis history":"ВІДКРИТИ ІСТОРІЮ", "Available AI engines":"ДОСТУПНІ ШІ-МОДЕЛІ",
        "Analyze information.":"Аналізуй інформацію.", "Run independent model assessments. One synthesis stage combines their findings into a single final conclusion.":"Три моделі незалежно аналізують матеріал, після чого окремий етап синтезу формує єдиний висновок.",
        "Source material":"01 / ВИХІДНИЙ МАТЕРІАЛ", "Paste a news article, post, or claim":"Встав новину, допис або твердження",
        "Paste the information you want to examine...":"Встав інформацію для перевірки...",
        "Source URL (optional)":"Посилання на джерело (необов’язково)", "Attach a document or image (optional)":"Додати документ або зображення (необов’язково)",
        "Supported: TXT, DOCX, PDF, PNG, JPG, JPEG, WEBP.":"Підтримуються: TXT, DOCX, PDF, PNG, JPG, JPEG, WEBP.",
        "Select AI engines":"02 / ВИБІР ШІ-МОДЕЛЕЙ", "Choose engines for this investigation":"Обери моделі для перевірки",
        "Only engines with a configured API key can run.":"Працюють лише моделі з налаштованим API-ключем.",
        "Image note":"Аналіз зображень наразі підтримується через Gemini. Інші моделі буде пропущено під час перевірки лише зображення.",
        "Run investigation":"⚡  ЗАПУСТИТИ ПЕРЕВІРКУ", "Paste some information or attach a file first.":"Спочатку встав текст або додай файл.",
        "Select at least one configured AI engine.":"Обери хоча б одну налаштовану ШІ-модель.",
        "The uploaded file did not contain readable text.":"У завантаженому файлі не вдалося знайти текст для читання.",
        "Preparing analysis...":"Підготовка аналізу...", "Final synthesis...":"Об’єднуємо результати трьох ШІ в один висновок...",
        "Investigation finished":"Перевірку завершено", "Final conclusion":"ЄДИНИЙ АНАЛІТИЧНИЙ ВИСНОВОК",
        "Based on independent assessments from":"На основі незалежного аналізу",
        "models":"моделей", "Individual model assessments":"Показати окремі аналізи моделей",
        "Download final report":"⬇  ЗАВАНТАЖИТИ ПІДСУМКОВИЙ ЗВІТ", "Analysis history.":"Історія аналізів.",
        "Reports generated during the current Streamlit session.":"Звіти, створені протягом поточної сесії.",
        "No investigations recorded yet. Start a new analysis to build your history.":"Поки перевірок немає. Запусти новий аналіз, щоб створити історію.",
        "investigations recorded":"перевірок збережено", "Clear session history":"ОЧИСТИТИ ІСТОРІЮ",
        "History is stored in Streamlit session state, not in a permanent database.":"Історія зберігається лише в поточній сесії, а не в постійній базі даних.",
        "Analysis engines.":"ШІ-моделі.", "Three independent providers are available. API key detection confirms local configuration, not guaranteed provider uptime.":"Доступні три незалежні провайдери. Наявність API-ключа не гарантує доступність сервісу.",
        "Model configuration":"КОНФІГУРАЦІЯ МОДЕЛЕЙ", "API key detected":"API-КЛЮЧ ЗНАЙДЕНО", "API key missing":"API-КЛЮЧ ВІДСУТНІЙ",
        "READY":"ГОТОВА", "NOT CONFIGURED":"НЕ НАЛАШТОВАНА", "Language":"Мова",
        "Language changed":"Мову змінено. Інтерфейс і нові висновки використовуватимуть цю мову.",
        "Analysis is preliminary and may contain errors. The score is a heuristic indicator, not a probability or proof.":"Аналіз попередній і може містити помилки. Оцінка є орієнтиром, а не ймовірністю чи доказом.",
        "The submitted URL is not fetched or independently verified by this app.":"Посилання, додані користувачем, не відкриваються та не перевіряються застосунком.",
        "Final score":"ПІДСУМКОВА ОЦІНКА ДОСТОВІРНОСТІ", "No score returned":"Оцінку не отримано",
        "The model did not return a score in the required format.":"Модель не повернула оцінку в потрібному форматі.",
        "LOWER CREDIBILITY":"НИЖЧА ДОСТОВІРНІСТЬ", "HIGHER CREDIBILITY":"ВИЩА ДОСТОВІРНІСТЬ",
        "VERY LOW":"ДУЖЕ НИЗЬКА", "LOW":"НИЗЬКА", "UNCERTAIN":"НЕВИЗНАЧЕНА", "GOOD":"ХОРОША", "HIGH":"ВИСОКА",
        "Combined assessment":"ЗАГАЛЬНА ОЦІНКА", "Independent model outputs":"ОКРЕМІ ВІДПОВІДІ МОДЕЛЕЙ",
        "Synthesis unavailable":"Не вдалося створити єдиний висновок. Нижче доступні окремі звіти моделей.",
        "Average of model scores":"Резервна оцінка: середнє значення оцінок доступних моделей.",
        "Source URL has not been opened":"Надане посилання не відкривалося й не перевірялося.",
        "Clear history confirm":"Очистити всю історію перевірок цієї сесії?"
    },
    "pl": {
        "Overview":"Przegląd", "New Analysis":"Nowa analiza", "Analysis History":"Historia analiz", "AI Engines":"Modele AI",
        "Workspace":"OBSZAR ROBOCZY", "Engine status":"STATUS MODELI", "System":"SYSTEM",
        "See beyond the headline.":"Spójrz poza nagłówek.",
        "A multi-model workspace for examining claims, spotting manipulation patterns, and assessing the quality of evidence.":"Przestrzeń do sprawdzania twierdzeń, wykrywania manipulacji i oceny jakości dowodów.",
        "Total investigations":"ŁĄCZNA LICZBA ANALIZ", "Reports saved this session":"Raporty z tej sesji",
        "Average credibility score":"ŚREDNIA OCENA WIARYGODNOŚCI", "Across final assessments":"Na podstawie końcowych ocen",
        "Connected engines":"POŁĄCZONE MODELE", "API keys detected in environment":"Wykryto klucze API",
        "Investigation desk":"OBSZAR ANALIZY", "Start here":"ZACZNIJ TUTAJ", "Run a new investigation":"Rozpocznij nową analizę",
        "Submit an article, social post, claim, document, or image. Three AI engines will analyze it independently and combine their findings into one final report.":"Dodaj artykuł, post, twierdzenie, dokument lub obraz. Trzy modele AI przeanalizują go niezależnie, a następnie połączą wyniki w jeden raport.",
        "Start new analysis":"＋  ROZPOCZNIJ ANALIZĘ", "Recent work":"OSTATNIE DZIAŁANIA", "Investigation history":"Historia analiz",
        "Return to reports from this Streamlit session. History resets when the session is restarted.":"Wróć do raportów z bieżącej sesji Streamlit. Historia resetuje się po ponownym uruchomieniu.",
        "View analysis history":"ZOBACZ HISTORIĘ", "Available AI engines":"DOSTĘPNE MODELE AI",
        "Analyze information.":"Analizuj informacje.", "Run independent model assessments. One synthesis stage combines their findings into a single final conclusion.":"Trzy modele niezależnie analizują materiał, a osobny etap syntezy tworzy jeden wspólny wniosek.",
        "Source material":"01 / MATERIAŁ ŹRÓDŁOWY", "Paste a news article, post, or claim":"Wklej artykuł, post lub twierdzenie",
        "Paste the information you want to examine...":"Wklej informacje do sprawdzenia...",
        "Source URL (optional)":"Adres źródła (opcjonalnie)", "Attach a document or image (optional)":"Dołącz dokument lub obraz (opcjonalnie)",
        "Supported: TXT, DOCX, PDF, PNG, JPG, JPEG, WEBP.":"Obsługiwane: TXT, DOCX, PDF, PNG, JPG, JPEG, WEBP.",
        "Select AI engines":"02 / WYBÓR MODELI AI", "Choose engines for this investigation":"Wybierz modele do analizy",
        "Only engines with a configured API key can run.":"Działają tylko modele z skonfigurowanym kluczem API.",
        "Image note":"Analiza obrazów jest obecnie obsługiwana przez Gemini. Pozostałe modele zostaną pominięte przy analizie samego obrazu.",
        "Run investigation":"⚡  URUCHOM ANALIZĘ", "Paste some information or attach a file first.":"Najpierw wklej tekst lub dołącz plik.",
        "Select at least one configured AI engine.":"Wybierz co najmniej jeden skonfigurowany model AI.",
        "The uploaded file did not contain readable text.":"Nie udało się odczytać tekstu z przesłanego pliku.",
        "Preparing analysis...":"Przygotowywanie analizy...", "Final synthesis...":"Łączenie wyników trzech modeli AI w jeden wniosek...",
        "Investigation finished":"Analiza zakończona", "Final conclusion":"JEDEN KOŃCOWY WNIOSEK",
        "Based on independent assessments from":"Na podstawie niezależnych analiz",
        "models":"modeli", "Individual model assessments":"Pokaż oddzielne analizy modeli",
        "Download final report":"⬇  POBIERZ RAPORT KOŃCOWY", "Analysis history.":"Historia analiz.",
        "Reports generated during the current Streamlit session.":"Raporty utworzone w bieżącej sesji Streamlit.",
        "No investigations recorded yet. Start a new analysis to build your history.":"Brak zapisanych analiz. Rozpocznij nową analizę, aby utworzyć historię.",
        "investigations recorded":"zapisanych analiz", "Clear session history":"WYCZYŚĆ HISTORIĘ",
        "History is stored in Streamlit session state, not in a permanent database.":"Historia jest przechowywana w stanie sesji, a nie w stałej bazie danych.",
        "Analysis engines.":"Modele AI.", "Three independent providers are available. API key detection confirms local configuration, not guaranteed provider uptime.":"Dostępnych jest trzech niezależnych dostawców. Wykrycie klucza API nie gwarantuje dostępności usługi.",
        "Model configuration":"KONFIGURACJA MODELI", "API key detected":"WYKRYTO KLUCZ API", "API key missing":"BRAK KLUCZA API",
        "READY":"GOTOWY", "NOT CONFIGURED":"NIE SKONFIGUROWANO", "Language":"Język",
        "Language changed":"Język został zmieniony. Interfejs i nowe wnioski będą używać tego języka.",
        "Analysis is preliminary and may contain errors. The score is a heuristic indicator, not a probability or proof.":"Analiza ma charakter wstępny i może zawierać błędy. Wynik jest wskaźnikiem heurystycznym, a nie prawdopodobieństwem ani dowodem.",
        "The submitted URL is not fetched or independently verified by this app.":"Adresy URL podane przez użytkownika nie są otwierane ani niezależnie weryfikowane przez aplikację.",
        "Final score":"KOŃCOWA OCENA WIARYGODNOŚCI", "No score returned":"Brak wyniku",
        "The model did not return a score in the required format.":"Model nie zwrócił wyniku w wymaganym formacie.",
        "LOWER CREDIBILITY":"NIŻSZA WIARYGODNOŚĆ", "HIGHER CREDIBILITY":"WYŻSZA WIARYGODNOŚĆ",
        "VERY LOW":"BARDZO NISKA", "LOW":"NISKA", "UNCERTAIN":"NIEPEWNA", "GOOD":"DOBRA", "HIGH":"WYSOKA",
        "Combined assessment":"WSPÓLNA OCENA", "Independent model outputs":"ODDZIELNE WYNIKI MODELI",
        "Synthesis unavailable":"Nie udało się utworzyć wspólnego wniosku. Poniżej dostępne są oddzielne raporty modeli.",
        "Average of model scores":"Wynik zastępczy: średnia ocen dostępnych modeli.",
        "Source URL has not been opened":"Podany adres URL nie został otwarty ani niezależnie sprawdzony.",
        "Clear history confirm":"Wyczyścić całą historię analiz z tej sesji?"
    }
}


def tr(key):
    language = st.session_state.get("language", "en")
    return TRANSLATIONS.get(language, TRANSLATIONS["en"]).get(key, key)


# Language survives normal reruns, sidebar navigation, and page refreshes through URL query state.
if "language" not in st.session_state:
    try:
        initial_language = st.query_params.get("lang", "en")
    except Exception:
        initial_language = "en"
    st.session_state.language = initial_language if initial_language in LANGUAGES else "en"


def change_language():
    selected_language = st.session_state.get("language_picker", "en")
    st.session_state.language = selected_language
    try:
        st.query_params["lang"] = selected_language
    except Exception:
        pass


def render_language_picker():
    left, rest = st.columns([0.08, 0.92])
    with left:
        if hasattr(st, "popover"):
            with st.popover("🌐", help=tr("Language")):
                st.markdown(f"**{tr('Language')}**")
                current = st.session_state.language
                st.selectbox(
                    tr("Language"),
                    options=list(LANGUAGES.keys()),
                    format_func=lambda code: LANGUAGES[code],
                    index=list(LANGUAGES.keys()).index(current),
                    key="language_picker",
                    on_change=change_language,
                    label_visibility="collapsed",
                )
        else:
            st.selectbox(
                "🌐",
                options=list(LANGUAGES.keys()),
                format_func=lambda code: LANGUAGES[code],
                key="language_picker",
                on_change=change_language,
                label_visibility="collapsed",
            )
    with rest:
        st.markdown(
            '<div style="height:38px;display:flex;align-items:center;color:#71839a;font-size:11px;letter-spacing:.7px">DISINFO DETECTOR · INTELLIGENCE WORKSPACE</div>',
            unsafe_allow_html=True,
        )


def render_score_bar_local(score):
    if score is None:
        st.info(tr("The model did not return a score in the required format."))
        return
    label, color = get_score_info(score)
    label = tr(label)
    st.markdown(
        f"""
        <div class="score-wrap">
          <div class="score-top">
            <div>
              <div class="score-label">{html.escape(tr("Final score"))}</div>
              <div class="score-number">{score}<span style="font-size:14px;color:#7f91a7"> / 100</span></div>
            </div>
            <div style="color:{color};font:600 11px Inter,sans-serif;letter-spacing:1px">{html.escape(label)}</div>
          </div>
          <div class="score-track"><div class="score-fill" style="--score:{score}%"></div></div>
          <div class="score-foot"><span>{html.escape(tr("LOWER CREDIBILITY"))}</span><span>{html.escape(tr("HIGHER CREDIBILITY"))}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_final_result(record):
    st.markdown(f'<div class="section-eyebrow">{html.escape(tr("Final conclusion"))}</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="small-muted">{html.escape(tr("Based on independent assessments from"))} {len(record.get("results", []))} {html.escape(tr("models"))}</div>',
        unsafe_allow_html=True,
    )
    render_score_bar_local(record.get("summary_score"))
    if record.get("summary"):
        st.markdown(localize_report_headings(record["summary"], record.get("language", st.session_state.get("language", "en"))))
    else:
        st.warning(tr("Synthesis unavailable"))
    if record.get("summary_score") is None:
        st.caption(tr("Average of model scores"))
    with st.expander(tr("Individual model assessments")):
        for item in record.get("results", []):
            st.markdown(f"**{html.escape(item['engine'])} · {html.escape(item['model'])}**")
            if item.get("error"):
                st.error(item["error"])
            else:
                st.markdown(localize_report_headings(item["report"], record.get("language", st.session_state.get("language", "en"))))
            st.divider()


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:
    st.markdown(
        '<div class="brand"><span class="brand-mark">⌁</span>DISINFO<span> DETECTOR</span></div>',
        unsafe_allow_html=True,
    )
    st.markdown(f'<div class="side-kicker">{tr("Workspace")}</div>', unsafe_allow_html=True)

    page_keys = ["Overview", "New Analysis", "Analysis History", "AI Engines"]
    st.radio(
        "Navigation",
        page_keys,
        format_func=tr,
        key="navigation_widget",
        label_visibility="collapsed",
        on_change=sync_navigation,
    )

    st.markdown(f'<div class="side-kicker">{tr("Engine status")}</div>', unsafe_allow_html=True)
    for engine_name in ENGINES:
        is_ready = bool(ENGINES[engine_name]["key"])
        dot = "dot" if is_ready else "dot off"
        state = tr("READY") if is_ready else tr("NOT CONFIGURED")
        st.markdown(
            f'<div class="side-status"><span class="{dot}"></span>{engine_name.upper()} <span style="margin-left:auto;color:#71839a">{state}</span></div>',
            unsafe_allow_html=True,
        )

    st.markdown(
        f'<div class="side-kicker">{tr("System")}</div><div class="small-muted">DISINFO DETECTOR · BUILD 0.5<br>Three-model analysis + unified synthesis</div>',
        unsafe_allow_html=True,
    )

page = st.session_state.current_page
render_language_picker()


# =========================================================
# OVERVIEW
# =========================================================

if page == "Overview":
    render_header(
        "INTELLIGENCE WORKSPACE / 01",
        tr("See beyond the headline."),
        tr("A multi-model workspace for examining claims, spotting manipulation patterns, and assessing the quality of evidence."),
    )

    total = len(st.session_state.history)
    scored = [r.get("summary_score") for r in st.session_state.history if r.get("summary_score") is not None]
    average = round(sum(scored) / len(scored)) if scored else None
    ready_count = sum(bool(ENGINES[name]["key"]) for name in ENGINES)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            f'<div class="metric-card"><div class="metric-label">{tr("Total investigations")}</div><div class="metric-value">{total:02d}</div><div class="metric-note">{tr("Reports saved this session")}</div></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<div class="metric-card"><div class="metric-label">{tr("Average credibility score")}</div><div class="metric-value">{average if average is not None else "—"}</div><div class="metric-note">{tr("Across final assessments")}</div></div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f'<div class="metric-card"><div class="metric-label">{tr("Connected engines")}</div><div class="metric-value">{ready_count}<span style="font-size:16px;color:#71839a"> / 3</span></div><div class="metric-note">{tr("API keys detected in environment")}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown(f'<div class="section-eyebrow">{tr("Investigation desk")}</div>', unsafe_allow_html=True)
    left, right = st.columns([1.25, 1])
    with left:
        st.markdown(
            f"""<div class="surface">
            <div class="section-eyebrow">{tr("Start here")}</div>
            <h3 style="margin:0 0 8px">{tr("Run a new investigation")}</h3>
            <p class="small-muted">{tr("Submit an article, social post, claim, document, or image. Three AI engines will analyze it independently and combine their findings into one final report.")}</p>
            </div>""",
            unsafe_allow_html=True,
        )
        st.button(
            tr("Start new analysis"),
            key="overview_new",
            use_container_width=True,
            on_click=navigate_to,
            args=("New Analysis",),
        )
    with right:
        st.markdown(
            f"""<div class="surface">
            <div class="section-eyebrow">{tr("Recent work")}</div>
            <h3 style="margin:0 0 8px">{tr("Investigation history")}</h3>
            <p class="small-muted">{tr("Return to reports from this Streamlit session. History resets when the session is restarted.")}</p>
            </div>""",
            unsafe_allow_html=True,
        )
        st.button(
            tr("View analysis history"),
            key="overview_history",
            use_container_width=True,
            on_click=navigate_to,
            args=("Analysis History",),
        )

    st.markdown(f'<div class="section-eyebrow">{tr("Available AI engines")}</div>', unsafe_allow_html=True)
    engine_cols = st.columns(3)
    for col, engine_name in zip(engine_cols, ENGINES):
        with col:
            render_engine_card(engine_name)

    if st.session_state.history:
        st.markdown(f'<div class="section-eyebrow">{tr("Recent work")}</div>', unsafe_allow_html=True)
        for record in st.session_state.history[:3]:
            st.markdown(
                f'<div class="surface" style="padding:14px 18px"><span class="small-muted">{html.escape(record["date"])}</span><br><span style="color:#e6edf6">{html.escape(record["preview"])}</span></div>',
                unsafe_allow_html=True,
            )


# =========================================================
# NEW ANALYSIS
# =========================================================

elif page == "New Analysis":
    render_header(
        "INVESTIGATION DESK / 02",
        tr("Analyze information."),
        tr("Run independent model assessments. One synthesis stage combines their findings into a single final conclusion."),
    )

    st.markdown(f'<div class="section-eyebrow">{tr("Source material")}</div>', unsafe_allow_html=True)
    text_input = st.text_area(
        tr("Paste a news article, post, or claim"),
        height=190,
        placeholder=tr("Paste the information you want to examine..."),
    )
    source_url = st.text_input(
        tr("Source URL (optional)"),
        placeholder="https://example.com/article",
    )
    uploaded_file = st.file_uploader(
        tr("Attach a document or image (optional)"),
        type=["txt", "docx", "pdf", "png", "jpg", "jpeg", "webp"],
    )
    st.caption(tr("Supported: TXT, DOCX, PDF, PNG, JPG, JPEG, WEBP."))

    st.markdown(f'<div class="section-eyebrow">{tr("Select AI engines")}</div>', unsafe_allow_html=True)
    available = [name for name, cfg in ENGINES.items() if cfg["key"]]
    selected = st.multiselect(
        tr("Choose engines for this investigation"),
        options=list(ENGINES.keys()),
        default=available,
        help=tr("Only engines with a configured API key can run."),
    )

    if uploaded_file is not None and uploaded_file.name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        st.info(tr("Image note"))

    if st.button(tr("Run investigation"), use_container_width=True, key="run_multi_analysis"):
        if not text_input.strip() and uploaded_file is None:
            st.warning(tr("Paste some information or attach a file first."))
        elif not selected:
            st.warning(tr("Select at least one configured AI engine."))
        else:
            try:
                file_text, file_part, file_kind = extract_uploaded_content(uploaded_file)
                user_content = build_user_content(text_input, source_url, file_text)

                if not user_content.strip() and file_part is None:
                    st.warning(tr("The uploaded file did not contain readable text."))
                else:
                    results = []
                    progress = st.progress(0, text=tr("Preparing analysis..."))
                    runnable = []
                    for engine_name in selected:
                        if not ENGINES[engine_name]["key"]:
                            st.warning(f"{engine_name}: API key is missing; skipped.")
                            continue
                        if file_kind == "IMAGE" and engine_name != "Gemini" and not user_content.strip():
                            st.warning(f"{engine_name}: image-only analysis is not supported; skipped.")
                            continue
                        if file_kind == "PDF" and not file_text.strip() and engine_name != "Gemini":
                            st.warning(f"{engine_name}: this PDF has no extractable text; skipped.")
                            continue
                        runnable.append(engine_name)

                    if not runnable:
                        st.error("No selected engine can process this input.")
                    else:
                        analysis_prompt = build_analysis_prompt(st.session_state.language)
                        for index, engine_name in enumerate(runnable, start=1):
                            progress.progress(
                                (index - 1) / (len(runnable) + 1),
                                text=f"Analyzing with {engine_name}...",
                            )
                            try:
                                if engine_name == "Gemini":
                                    report = analyze_gemini(user_content, file_part, prompt=analysis_prompt)
                                    report = localize_report_headings(report, st.session_state.language)
                                else:
                                    report = ENGINES[engine_name]["run"](user_content, prompt=analysis_prompt)
                                    report = localize_report_headings(report, st.session_state.language)
                                results.append({
                                    "engine": engine_name,
                                    "model": ENGINES[engine_name]["model"],
                                    "report": report,
                                    "score": extract_score(report),
                                    "error": None,
                                })
                            except Exception as error:
                                results.append({
                                    "engine": engine_name,
                                    "model": ENGINES[engine_name]["model"],
                                    "report": "",
                                    "score": None,
                                    "error": f"{type(error).__name__}: {error}",
                                })
                            progress.progress(index / (len(runnable) + 1), text=f"Finished {engine_name}.")

                        successful = [r for r in results if r["report"]]
                        if successful:
                            progress.progress(len(runnable) / (len(runnable) + 1), text=tr("Final synthesis..."))
                            summary = ""
                            synthesis_error = None
                            try:
                                summary = synthesize_reports(successful, st.session_state.language)
                            except Exception as error:
                                synthesis_error = f"{type(error).__name__}: {error}"
                                st.warning(f"{tr('Synthesis unavailable')} ({synthesis_error})")

                            save_analysis(
                                successful,
                                text_input or (uploaded_file.name if uploaded_file else ""),
                                summary,
                                st.session_state.language,
                            )
                            st.session_state.current_result["synthesis_error"] = synthesis_error
                            st.success(f"{tr('Investigation finished')}: {len(successful)} / {len(runnable)}")
                        for failed in [r for r in results if r["error"]]:
                            st.error(f"{failed['engine']} failed: {failed['error']}")
                        progress.empty()
            except Exception as error:
                st.error(f"Could not prepare the input: {type(error).__name__}: {error}")

    if st.session_state.current_result:
        st.markdown("---")
        render_final_result(st.session_state.current_result)
        report_text = localize_report_headings(st.session_state.current_result.get("summary") or "\n\n".join(
            f"===== {r['engine']} ({r['model']}) =====\n\n{r['report']}"
            for r in st.session_state.current_result["results"]
        ), st.session_state.current_result.get("language", st.session_state.get("language", "en")))
        st.download_button(
            tr("Download final report"),
            data=report_text,
            file_name="disinfo_detector_final_report.txt",
            mime="text/plain",
            use_container_width=True,
        )


# =========================================================
# ANALYSIS HISTORY
# =========================================================

elif page == "Analysis History":
    render_header(
        "INVESTIGATION RECORDS / 03",
        tr("Analysis history."),
        tr("Reports generated during the current Streamlit session."),
    )

    if not st.session_state.history:
        st.info(tr("No investigations recorded yet. Start a new analysis to build your history."))
    else:
        st.markdown(f"**{len(st.session_state.history)} {tr('investigations recorded')}**")
        for index, record in enumerate(st.session_state.history):
            score_text = (
                f"{tr('Final score')}: {record.get('summary_score')}/100"
                if record.get("summary_score") is not None
                else tr("No score returned")
            )
            with st.expander(f"{record['date']}  ·  {score_text}  ·  {record['preview'][:70]}"):
                render_final_result(record)
                report_text = localize_report_headings(
                    record.get("summary") or "\n\n".join(
                        f"===== {r['engine']} ({r['model']}) =====\n\n{r['report']}"
                        for r in record["results"]
                    ), record.get("language", st.session_state.get("language", "en"))
                )
                st.download_button(
                    tr("Download final report"),
                    data=report_text,
                    file_name=f"disinfo_report_{index + 1}.txt",
                    mime="text/plain",
                    key=f"history_download_{index}",
                )

        st.markdown("---")
        if st.button(tr("Clear session history"), key="clear_history"):
            st.session_state.history = []
            st.session_state.current_result = None
            st.rerun()
        st.caption(tr("History is stored in Streamlit session state, not in a permanent database."))


# =========================================================
# AI ENGINES
# =========================================================

elif page == "AI Engines":
    render_header(
        "AI INFRASTRUCTURE / 04",
        tr("Analysis engines."),
        tr("Three independent providers are available. API key detection confirms local configuration, not guaranteed provider uptime."),
    )

    cols = st.columns(3)
    for col, engine_name in zip(cols, ENGINES):
        with col:
            render_engine_card(engine_name)

    st.markdown(f'<div class="section-eyebrow">{tr("Model configuration")}</div>', unsafe_allow_html=True)
    for engine_name, config in ENGINES.items():
        st.markdown(
            f'<div class="surface" style="padding:15px 18px"><div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap"><strong>{html.escape(engine_name)}</strong><span class="small-muted">{tr("API key detected") if config["key"] else tr("API key missing")}</span></div><div class="small-muted" style="font-family:Inter,sans-serif;margin-top:7px">{html.escape(config["model"])}</div></div>',
            unsafe_allow_html=True,
        )

    engine_config_note = {
        "en": "OpenRouter uses OPENROUTER_MODEL (default: openrouter/free). Groq uses GROQ_MODEL (default: openai/gpt-oss-120b). You can change these values in your .env file.",
        "ru": "OpenRouter использует OPENROUTER_MODEL (по умолчанию: openrouter/free). Groq использует GROQ_MODEL (по умолчанию: openai/gpt-oss-120b). Эти значения можно изменить в файле .env.",
        "uk": "OpenRouter використовує OPENROUTER_MODEL (за замовчуванням: openrouter/free). Groq використовує GROQ_MODEL (за замовчуванням: openai/gpt-oss-120b). Ці значення можна змінити у файлі .env.",
        "pl": "OpenRouter używa OPENROUTER_MODEL (domyślnie: openrouter/free). Groq używa GROQ_MODEL (domyślnie: openai/gpt-oss-120b). Wartości można zmienić w pliku .env.",
    }
    st.info(engine_config_note.get(st.session_state.language, engine_config_note["en"]))


# =========================================================
# FOOTER
# =========================================================

st.markdown(
    f"""
    <div class="footer">
      DISINFO DETECTOR · THREE-MODEL ANALYSIS + UNIFIED SYNTHESIS<br>
      {html.escape(tr("Analysis is preliminary and may contain errors. The score is a heuristic indicator, not a probability or proof."))}<br>
      {html.escape(tr("The submitted URL is not fetched or independently verified by this app."))}
    </div>
    """,
    unsafe_allow_html=True,
)
