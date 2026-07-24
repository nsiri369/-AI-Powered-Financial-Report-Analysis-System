import streamlit as st

from app_utils import authenticate_user, register_user, reset_password, render_sidebar

st.set_page_config(page_title="AI Financial Analyzer", page_icon="📊", layout="wide")
render_sidebar()

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [data-testid="stAppViewContainer"] { font-family: 'Inter', sans-serif; background-color: #F8FAFC !important; color: #111827; }
    .hero-title { font-size: 3.5rem; font-weight: 700; color: #111827; letter-spacing: -0.04em; margin-bottom: 10px; line-height: 1.1; }
    .hero-subtitle { font-size: 1.25rem; color: #6B7280; line-height: 1.6; margin-bottom: 30px; max-width: 800px; }
    .auth-card { background: #FFFFFF; padding: 24px; border-radius: 16px; border: 1px solid #E2E8F0; box-shadow: 0 12px 32px rgba(15, 23, 42, 0.08); }
    .feature-card { background: #FFFFFF; padding: 22px; border-radius: 16px; border: 1px solid #E2E8F0; margin-bottom: 16px; }
    .small-note { color: #6B7280; font-size: 0.92rem; }
    </style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="hero-title">AI Financial Analyzer</h1>', unsafe_allow_html=True)
st.markdown('<p class="hero-subtitle">Secure login, personalized PDF upload history, and AI-powered insights from your financial documents.</p>', unsafe_allow_html=True)

if st.session_state.get("authenticated") and st.session_state.get("user_email"):
    st.success(f"Welcome back, {st.session_state.get('user_email')}! Use the menu to continue.")
    st.markdown("---")
    st.markdown("### Quick Start")
    st.markdown("- Upload a PDF via the Upload Report page")
    st.markdown("- Select the report from your personal history")
    st.markdown("- Explore Dashboard, AI Insights, Risk Assessment, and History")
    st.markdown("")
    st.page_link("pages/Upload_Report.py", label="🚀 Go to Upload Report", use_container_width=True)
    st.markdown("---")
    st.markdown("### Why use this app")
    st.markdown("This app keeps your uploaded financial reports and analysis history scoped to your account.")
else:
    st.markdown("## Login or Create an Account")
    form_mode = st.radio("Choose an action", ["Login", "Sign Up", "Forgot Password"], horizontal=True)

    with st.form(key="auth_form"):
        email = st.text_input("Email", value=st.session_state.get("auth_email", ""))
        username = ""
        if form_mode == "Sign Up":
            username = st.text_input("Username", value=st.session_state.get("auth_username", ""))
        password_label = "Password" if form_mode != "Forgot Password" else "New Password"
        password = st.text_input(password_label, type="password")
        confirm_password = None
        if form_mode in ["Sign Up", "Forgot Password"]:
            confirm_password = st.text_input("Confirm Password", type="password")
        submitted = st.form_submit_button("Submit")

    if submitted:
        if not email:
            st.error("Enter your email.")
        elif form_mode == "Login":
            if not password:
                st.error("Enter your password.")
            elif authenticate_user(email, password):
                st.session_state["authenticated"] = True
                st.session_state["user_email"] = email.strip().lower()
                st.session_state["auth_email"] = email.strip().lower()
                st.success("Login successful. Redirecting to Upload Report...")
                st.rerun()
            else:
                st.error("Invalid email or password.")
        elif form_mode == "Sign Up":
            if not username:
                st.error("Enter a username.")
            elif not password or not confirm_password:
                st.error("Enter and confirm your password.")
            elif password != confirm_password:
                st.error("Passwords do not match.")
            else:
                try:
                    register_user(email, password, username=username)
                    st.session_state["authenticated"] = True
                    st.session_state["user_email"] = email.strip().lower()
                    st.session_state["auth_email"] = email.strip().lower()
                    st.session_state["auth_username"] = username.strip()
                    st.success("Signup successful. You are now logged in.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        else:
            if not password or not confirm_password:
                st.error("Enter and confirm your new password.")
            elif password != confirm_password:
                st.error("Passwords do not match.")
            else:
                try:
                    reset_password(email, password)
                    st.success("Password reset successful. Please log in with your new password.")
                except ValueError as exc:
                    st.error(str(exc))

    st.markdown("---")
    st.markdown("<p class='small-note'>Use Sign Up to create a new account, Login if you already have credentials, or Forgot Password to reset your password.</p>", unsafe_allow_html=True)
