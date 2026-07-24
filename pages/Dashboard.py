import streamlit as st
from pathlib import Path

from pypdf import PdfReader
from app_utils import extract_pdf_text, render_sidebar, require_login

st.set_page_config(page_title="Executive Dashboard", page_icon="📈", layout="wide")
render_sidebar()

if not require_login():
    st.stop()

st.markdown("""
    <style>
    .fin-card { background: #FFFFFF; padding: 20px; border-radius: 14px; border: 1px solid #E2E8F0; box-shadow: 0 1px 3px rgba(0,0,0,0.02); margin-bottom:16px; }
    .card-label { font-size: 0.9rem; color: #6B7280; font-weight: 600; text-transform: uppercase; }
    .card-value { font-size: 1.4rem; font-weight: 700; color: #111827; margin: 6px 0; }
    </style>
""", unsafe_allow_html=True)

st.title("📈 Executive Overview Dashboard")

selected_pdf_path = st.session_state.get("selected_pdf_path")
if not selected_pdf_path or not Path(selected_pdf_path).exists():
    st.warning("Please select a PDF from your history or upload one first.")
    st.stop()

# File metadata
p = Path(selected_pdf_path)
size = p.stat().st_size
# human-readable
for unit in ["bytes", "KB", "MB", "GB"]:
    if size < 1024.0 or unit == "GB":
        human = f"{size:.1f} {unit}"
        break
    size /= 1024.0

# Pages and text
reader = PdfReader(str(p))
num_pages = len(reader.pages)
text = extract_pdf_text(str(p))

# Summary: extractive first 3 sentences
sentences = [s.strip() for s in text.replace("\n", " ").split('.') if s.strip()]
summary = '. '.join(sentences[:3])
if summary and not summary.endswith('.'):
    summary += '.'

# Longer summary for display
long_summary = text[:2500]

st.info(f"Dashboard generated from: {p.name}")

col1, col2 = st.columns(2)
with col1:
    st.markdown(f'<div class="fin-card"><span class="card-label">Document Size</span><div class="card-value">{human}</div></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="fin-card"><span class="card-label">Number of Pages</span><div class="card-value">{num_pages}</div></div>', unsafe_allow_html=True)
with col2:
    st.markdown(f'<div class="fin-card"><span class="card-label">Summary Length</span><div class="card-value">{len(long_summary)} characters</div></div>', unsafe_allow_html=True)

# Larger uploaded report summary (restore previous behavior)
long_summary = text[:2500]
st.markdown("""
<div class="fin-card" style="border-left: 4px solid #2563EB;">
    <div style="font-weight:600; font-size:0.9rem; color:#2563EB;">Uploaded Report Summary</div>
    <p style="margin: 8px 0 0 0; color:#111827; font-size:0.95rem;">""" + long_summary.replace("\n", "<br>") + """
    </p>
</div>
""", unsafe_allow_html=True)
