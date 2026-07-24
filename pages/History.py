import streamlit as st

from app_utils import get_user_interactions, render_sidebar, require_login

st.set_page_config(page_title="History", page_icon="🕘", layout="wide")
render_sidebar()

if not require_login():
    st.stop()

st.title("🕘 Interaction History")
user_email = st.session_state.get("user_email")
interactions = get_user_interactions(user_email)

if not interactions:
    st.info("No interaction history yet. Use AI Insights or upload reports to create a history record.")
else:
    for record in interactions:
        st.markdown(f"**{record['page']}** — {record.get('document_name', 'No document')}  ")
        st.markdown(f"*{record['timestamp']}*  ")
        st.markdown(f"**Prompt:** {record['prompt']}")
        st.markdown(f"**Response:** {record['response']}")
        st.markdown("---")
