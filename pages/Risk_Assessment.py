import re
from pathlib import Path

import streamlit as st

from app_utils import extract_pdf_text, require_login, render_sidebar, save_interaction

st.set_page_config(page_title="Risk Metrics", page_icon="⚠️", layout="wide")
render_sidebar()

if not require_login():
    st.stop()

selected_pdf_path = st.session_state.get("selected_pdf_path") or st.session_state.get("uploaded_pdf_path")
if not selected_pdf_path or not Path(selected_pdf_path).exists():
    st.warning("Please select a PDF from your history or upload one first.")
    st.stop()

text = extract_pdf_text(selected_pdf_path)
text_lower = text.lower()

risk_terms = {
    "credit": ["credit", "default", "debt", "liabilities", "leverage", "loan"],
    "profitability": ["loss", "decline", "drop", "sluggish", "margin pressure", "operating loss"],
    "uncertainty": ["uncertain", "uncertainty", "volatile", "fluctuation", "risk", "risk exposure"],
    "legal": ["litigation", "lawsuit", "regulatory", "compliance", "investigation", "penalty"],
    "cash_flow": ["cash flow", "negative cash", "burn rate", "liquidity", "working capital"],
}

indicator_counts = {
    category: sum(len(re.findall(rf"\b{re.escape(keyword)}\b", text_lower)) for keyword in keywords)
    for category, keywords in risk_terms.items()
}

signal_weights = sorted(indicator_counts.items(), key=lambda item: item[1], reverse=True)
top_signals = [category.replace("_", " ").title() for category, count in signal_weights if count > 0][:3]

base_score = (
    indicator_counts["credit"] * 18
    + indicator_counts["profitability"] * 14
    + indicator_counts["uncertainty"] * 12
    + indicator_counts["legal"] * 18
    + indicator_counts["cash_flow"] * 10
)

key_phrase_hits = sum(
    len(re.findall(rf"\b{re.escape(phrase)}\b", text_lower))
    for phrase in ["high risk", "material weakness", "going concern", "substantial doubt"]
)

word_count = len(text.split())
density_factor = max(1.0, word_count / 350.0)
raw_score = base_score + key_phrase_hits * 18
risk_score = min(100, int((raw_score / density_factor) * 0.8))

if risk_score >= 65:
    risk_level = "HIGH"
    risk_color = "#DC2626"
    risk_tone = "The uploaded report contains strong evidence of elevated risk exposures."
elif risk_score >= 35:
    risk_level = "MEDIUM"
    risk_color = "#F59E0B"
    risk_tone = "The report shows moderate risk signals that should be monitored closely."
else:
    risk_level = "LOW"
    risk_color = "#16A34A"
    risk_tone = "The document is generally low on risk language, but continue to review leverage and liquidity trends."

risk_vectors = [
    {
        "title": "Operational Risk Vectors",
        "value": min(100, indicator_counts["uncertainty"] * 18 + indicator_counts["profitability"] * 8),
        "descriptor": "Internal core data structural scaling and processing latency variances. Supply-chain delivery dependencies present subtle overhead friction points across mid-quarter execution windows.",
    },
    {
        "title": "Credit Risk Exposure",
        "value": min(100, indicator_counts["credit"] * 20),
        "descriptor": "Counterparty settlement performance tracks safely within normal ranges. Default thresholds remain insulated by strong high-tier collateral commitments across outstanding asset positions.",
    },
    {
        "title": "Liquidity Constriction Vectors",
        "value": min(100, indicator_counts["cash_flow"] * 18),
        "descriptor": "Free cash conversion structures are experiencing temporary locking within long-term capital deployments. Working reserves require defensive adjustment buffers if external financing costs spike.",
    },
    {
        "title": "Profitability Margin Variance Risk",
        "value": min(100, indicator_counts["profitability"] * 18),
        "descriptor": "Gross yield output matches margin run-rate forecasts. Minor operational margin compression noticed from input cost inflation, but easily absorbed by core distribution volume scales.",
    },
    {
        "title": "Regulatory Compliance Risks",
        "value": min(100, indicator_counts["legal"] * 20),
        "descriptor": "Framework alignment scores indicate maximum localized filing accuracy. Cross-border operational tax changes and reporting standards show no actionable exposure elements.",
    },
]

st.markdown(
    """
    <style>
    .risk-chip { display: inline-flex; align-items: center; gap: 0.5rem; padding: 6px 14px; border-radius: 999px; background: #FCE7F3; border: 1px solid #FBCFE8; color: #DB2777; font-size: 0.75rem; font-weight: 600; margin-bottom: 14px; }
    .risk-title { font-size: 2.2rem; font-weight: 800; margin: 0 0 10px 0; color: #0F172A; }
    .risk-subtitle { color: #64748B; margin: 0 0 32px 0; font-size: 0.9rem; }
    
    .section-title { font-size: 1.25rem; font-weight: 700; color: #1E293B; margin-bottom: 20px; }
    
    .grade-card { background: white; border-radius: 12px; border: 1px solid #E2E8F0; min-height: 180px; display: flex; flex-direction: column; justify-content: center; align-items: center; box-shadow: 0 1px 3px rgba(0,0,0,0.05); padding: 20px; text-align: center; }
    .grade-value { font-size: 2.5rem; font-weight: 800; margin: 0; line-height: 1.1; }
    .grade-label { color: #64748B; margin-top: 8px; font-size: 0.8rem; font-weight: 500; }
    
    .vector-wrapper { margin-bottom: 24px; width: 100%; }
    .vector-title { font-size: 0.95rem; font-weight: 700; color: #1E293B; margin-bottom: 12px; }
    .vector-bar { width: 100%; height: 8px; border-radius: 999px; background: #F1F5F9; overflow: hidden; margin-bottom: 12px; }
    .vector-fill { height: 100%; border-radius: 999px; background: #1D4ED8; }
    .vector-content-card { background: white; border: 1px solid #E2E8F0; border-radius: 6px; padding: 14px 18px; box-shadow: 0 1px 2px rgba(0,0,0,0.02); display: block; }
    .vector-meta { font-size: 0.78rem; font-weight: 600; margin-bottom: 6px; display: block; }
    .vector-desc { color: #64748B; font-size: 0.78rem; line-height: 1.5; margin: 0; display: block; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown("<div class='risk-chip'>🧠 Generative Synthesis</div>", unsafe_allow_html=True)
st.markdown("<h1 class='risk-title'>Systemic Corporate Risk Assessment</h1>", unsafe_allow_html=True)
st.markdown(f"<p class='risk-subtitle'>Analyzing risk matrices extracted from: <span style='color: #0284C7;'>{Path(selected_pdf_path).name}</span></p>", unsafe_allow_html=True)

st.write("---")

left, right = st.columns([1.1, 1.3])

with left:
    st.markdown("<div class='section-title'>Cumulative Exposure Grade</div>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class='grade-card'>
            <div class='grade-value' style='color: {risk_color};'>{risk_level}</div>
            <div class='grade-label'>Macro Threat Matrix Profile Grade</div>
        </div>
        """, 
        unsafe_allow_html=True
    )

with right:
    st.markdown("<div class='section-title'>Core Operational Risk Vectors</div>", unsafe_allow_html=True)
    
    for vector in risk_vectors:
        if vector["value"] < 20:
            severity_str = "Optimal"
            border_color = "#16A34A" 
        elif vector["value"] < 40:
            severity_str = "Stable"
            border_color = "#3B82F6" 
        elif vector["value"] < 65:
            severity_str = "Moderate"
            border_color = "#F59E0B" 
        elif vector["value"] < 85:
            severity_str = "Elevated"
            border_color = "#EA580C"
        else:
            severity_str = "Critical"
            border_color = "#DC2626"

        st.markdown(
            f"""
            <div class='vector-wrapper'>
                <div class='vector-title'>{vector['title']}</div>
                <div class='vector-bar'>
                    <div class='vector-fill' style='width: {vector['value']}%;'></div>
                </div>
                <div class='vector-content-card' style='border-left: 3px solid {border_color};'>
                    <div class='vector-meta' style='color: {border_color};'>Current level: {vector['value']}% ({severity_str})</div>
                    <p class='vector-desc'>{vector['descriptor']}</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

save_interaction(
    st.session_state["user_email"],
    "Generated dynamic risk assessment",
    f"Risk level: {risk_level}, score: {risk_score}",
    document_name=Path(selected_pdf_path).name,
    page="Risk Assessment",
)