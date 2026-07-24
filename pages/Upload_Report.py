import streamlit as st
from pathlib import Path

from app_utils import get_user_history, save_uploaded_pdf, save_user_history, save_interaction, require_login, render_sidebar

st.set_page_config(page_title="Ingestion Engine", page_icon="📤", layout="wide")
render_sidebar()

if not require_login():
    st.info("Use the sidebar to log in or sign up, then upload and select your report from history.")
    st.stop()

st.markdown("""
    <style>
    .upload-zone { border: 2px dashed #CBD5E1; padding: 50px; border-radius: 16px; text-align: center; background: #FFFFFF; margin-bottom: 30px; }
    .history-row { display: flex; justify-content: space-between; padding: 12px 16px; background: white; border-radius: 8px; border: 1px solid #E2E8F0; margin-bottom: 8px; font-size: 0.9rem; }
    .status-pill { background: #DCFCE7; color: #166534; padding: 2px 8px; border-radius: 99px; font-weight: 600; font-size: 0.8rem; }
    </style>
""", unsafe_allow_html=True)

st.title("📤 Document Ingestion Engine")

uploaded_file = st.file_uploader("Upload financial statements", type=["pdf"], label_visibility="collapsed")

st.markdown("""
<div class="upload-zone">
    <div style="font-size: 3rem; margin-bottom: 10px;">💾</div>
    <h3 style="margin:0; font-weight:600; color:#111827;">Drag & Drop Financial Statement Documents</h3>
    <p style="color:#6B7280; margin: 6px 0 0 0; font-size:0.9rem;">Accepts PDF data files, balance sheets, and audit reports up to 50MB</p>
</div>
""", unsafe_allow_html=True)

if uploaded_file:
    pdf_path = save_uploaded_pdf(uploaded_file, st.session_state["user_email"])
    st.session_state["uploaded_pdf_path"] = pdf_path
    st.session_state["uploaded_pdf_name"] = uploaded_file.name
    record = save_user_history(st.session_state["user_email"], pdf_path, uploaded_file.name)
    st.session_state["selected_pdf_id"] = record["id"]
    st.session_state["selected_pdf_path"] = pdf_path
    save_interaction(
        st.session_state["user_email"],
        f"Uploaded document {uploaded_file.name}",
        f"Saved and selected {uploaded_file.name} for analysis.",
        document_name=uploaded_file.name,
        page="Upload",
    )
    st.success(f"File '{uploaded_file.name}' received and saved to your history.")

if st.session_state.get("uploaded_pdf_name"):
    st.info(f"Current analysis source: {st.session_state['uploaded_pdf_name']}")

st.markdown("#### Ingestion Historical Logs")
from pathlib import Path

user_email = st.session_state.get("user_email")
user_history = get_user_history(user_email) if user_email else []

if user_history:
    st.write(f"History for {user_email}:")
    for record in user_history:
        cols = st.columns([0.75, 0.25])
        with cols[0]:
            st.markdown(
                f"""**{record['name']}**  
uploaded: {record['uploaded_at']}  
pages: {record['pages']}  
size: {record['size']} bytes"""
            )
        with cols[1]:
            if st.button("Load", key=record['id']):
                st.session_state["selected_pdf_id"] = record["id"]
                st.session_state["selected_pdf_path"] = record["path"]
                st.session_state["uploaded_pdf_name"] = record["name"]
                save_interaction(
                    st.session_state["user_email"],
                    f"Loaded document {record['name']} from history",
                    f"Selected {record['name']} for analysis.",
                    document_name=record['name'],
                    page="Upload",
                )
                st.success(f"Loaded {record['name']} for analysis.")
                st.experimental_rerun()
else:
    st.info("No uploaded documents yet — upload a PDF to enable the dashboard and AI analysis pages.")

if st.session_state.get("selected_pdf_path") and Path(st.session_state["selected_pdf_path"]).exists():
    p = Path(st.session_state["selected_pdf_path"])
    size = p.stat().st_size
    # human-readable size
    for unit in ["bytes", "KB", "MB", "GB"]:
        if size < 1024.0 or unit == "GB":
            human = f"{size:.1f} {unit}"
            break
        size /= 1024.0

    st.markdown(f"""
    <div class="history-row"><span>📄 <b>{p.name}</b> ({human})</span><span class="status-pill">Selected & Active</span></div>
    """, unsafe_allow_html=True)
elif st.session_state.get("uploaded_pdf_path") and Path(st.session_state["uploaded_pdf_path"]).exists():
    p = Path(st.session_state["uploaded_pdf_path"])
    size = p.stat().st_size
    # human-readable size
    for unit in ["bytes", "KB", "MB", "GB"]:
        if size < 1024.0 or unit == "GB":
            human = f"{size:.1f} {unit}"
            break
        size /= 1024.0

    st.markdown(f"""
    <div class="history-row"><span>📄 <b>{p.name}</b> ({human})</span><span class="status-pill">Uploaded & Active</span></div>
    """, unsafe_allow_html=True)
else:
    st.info("No uploaded documents yet — upload a PDF to enable the dashboard and AI analysis pages.")