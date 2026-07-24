import io
import math
import re
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from pypdf import PdfReader

from app_utils import render_sidebar, require_login

st.set_page_config(
    page_title="Compare Reports Engine",
    layout="wide",
    initial_sidebar_state="expanded",
)

render_sidebar()

if not require_login():
    st.stop()

st.markdown('''
<style>
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        margin-top: 0.25rem;
        color: #1d1d1f;
    }
    div[data-testid="stFileUploaderDropzone"] {
        border: 2px dashed rgba(212, 175, 55, 0.2) !important;
        background: #fafafa !important;
        border-radius: 12px !important;
        padding: 1rem !important;
    }
</style>
''', unsafe_allow_html=True)

st.markdown('''
<div style="
    display: inline-block; 
    padding: 4px 12px; 
    border-radius: 9999px; 
    background: rgba(212, 175, 55, 0.08); 
    border: 1px solid rgba(212, 175, 55, 0.3); 
    color: #b8860b; 
    font-size: 0.8rem; 
    font-weight: 500; 
    margin-bottom: 1.25rem;
    letter-spacing: 0.5px;
">
    ⚖️ Side-by-Side Verification
</div>
''', unsafe_allow_html=True)

st.markdown("<h1 style='font-size: 2.5rem; font-weight: 700; letter-spacing: -0.5px; margin-bottom: 0.25rem; color:#1d1d1f;'>Compare Statement Reports</h1>", unsafe_allow_html=True)
st.markdown("<p style='color: #86868b; font-size: 1.05rem; margin-bottom: 2rem;'>Upload two custom period statements below to evaluate performance summaries, visual shifts, and operational variance matrix profiles.</p>", unsafe_allow_html=True)


def _parse_number(raw_text: str):
    if raw_text is None:
        return None
    raw = raw_text.replace("$", "").replace(",", "").strip()
    if raw.endswith("%"):
        raw = raw[:-1].strip()
    try:
        return float(raw)
    except ValueError:
        return None


def _find_metric(text: str, keywords: list[str]):
    for keyword in keywords:
        # Look ahead for numbers after the keyword
        pattern = rf"{re.escape(keyword)}[\s\S]{{0,120}}?([+-]?\d{{1,3}}(?:,\d{{3}})*(?:\.\d+)?\s*%?)"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return _parse_number(match.group(1))

        # Look behind for numbers before the keyword on the same line
        line_pattern = rf"([+-]?\d{{1,3}}(?:,\d{{3}})*(?:\.\d+)?\s*%?).{{0,80}}?{re.escape(keyword)}"
        match = re.search(line_pattern, text, re.IGNORECASE)
        if match:
            return _parse_number(match.group(1))
    return None


def _extract_metrics_from_text(text: str) -> dict:
    lookup = {
        "Total Revenue": ["total revenue", "revenue", "total revenues"],
        "Gross Margin %": ["gross margin", "gross profit margin"],
        "Operational Expenses": ["operating expenses", "operational expenses", "total operating expenses", "opex"],
        "Net Income": ["net income", "profit after tax", "net profit", "income after tax"],
        "Free Cash Flow": ["free cash flow", "fcf"],
    }
    metrics = {}
    normalized = text.replace("\r", "\n").lower()
    for label, keys in lookup.items():
        metrics[label] = _find_metric(normalized, keys)
    return metrics


def _text_from_upload(uploaded_file):
    if uploaded_file is None:
        return ""

    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        try:
            df = pd.read_csv(uploaded_file)
            return df.to_string(index=False)
        except Exception:
            return ""

    try:
        reader = PdfReader(uploaded_file)
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        return ""


def _format_value(label: str, value):
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    return f"{value:.2f}%" if label == "Gross Margin %" else f"${value:,.0f}"


def _compute_delta(label: str, base, comp):
    if base is None or comp is None:
        return None
    if label == "Gross Margin %":
        return comp - base
    return comp - base


def _compute_percent_change(base, comp):
    if base is None or comp is None or base == 0:
        return None
    return ((comp - base) / abs(base)) * 100


col_file1, col_file2 = st.columns(2, gap="medium")

with col_file1:
    st.markdown("**Select Baseline Document (Past/Old)**")
    file_baseline = st.file_uploader("Upload Baseline PDF", type=["pdf", "csv"], key="upload_base_direct", label_visibility="collapsed")

with col_file2:
    st.markdown("**Select Comparison Document (Recent/Live)**")
    file_comparison = st.file_uploader("Upload Comparison PDF", type=["pdf", "csv"], key="upload_comp_direct", label_visibility="collapsed")

st.markdown("<br><hr style='border: 1px solid rgba(0,0,0,0.05);'><br>", unsafe_allow_html=True)

if file_baseline is None or file_comparison is None:
    st.info("💡 **Awaiting Data Input:** Drop both standard statement reports above to instantly compile live delta evaluations.")
else:
    st.markdown('<div class="bento-grid">', unsafe_allow_html=True)
    st.markdown(f'''
    <div class="bento-card col-6">
        <span>📄 Target Baseline File</span>
        <div class="metric-value" style="font-size: 1.25rem; word-break: break-all;">{file_baseline.name}</div>
        <small style="color: #86868b;">Status: Uploaded & Staged</small>
    </div>
    <div class="bento-card col-6">
        <span>📈 Target Comparison File</span>
        <div class="metric-value" style="font-size: 1.25rem; word-break: break-all;">{file_comparison.name}</div>
        <small style="color: #d4af37;">Status: Active Comparison Target</small>
    </div>
    ''', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    baseline_text = _text_from_upload(file_baseline)
    comparison_text = _text_from_upload(file_comparison)
    baseline_metrics = _extract_metrics_from_text(baseline_text)
    comparison_metrics = _extract_metrics_from_text(comparison_text)

    labels = [
        "Total Revenue",
        "Gross Margin %",
        "Operational Expenses",
        "Net Income",
        "Free Cash Flow",
    ]

    rows = []
    for label in labels:
        base_value = baseline_metrics.get(label)
        comp_value = comparison_metrics.get(label)
        rows.append(
            {
                "Financial Indicator": label,
                "Baseline Document": base_value,
                "Comparison Document": comp_value,
                "Absolute Delta": _compute_delta(label, base_value, comp_value),
                "% Change": _compute_percent_change(base_value, comp_value),
            }
        )

    df = pd.DataFrame(rows)

    st.markdown(
        "<p style='color:#6b7280; margin-bottom: 1rem;'>Metrics extracted from the selected documents. Values that could not be parsed are shown as N/A.</p>",
        unsafe_allow_html=True,
    )

    st.markdown('<div class="bento-grid">', unsafe_allow_html=True)
    st.markdown('''
    <div class="bento-card col-12">
        <span style="font-size: 1.3rem;">📋</span>
        <h3 style="margin-bottom: 1rem;">Operational Comparison Matrix</h3>
    </div>
    ''', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    fmt_operational = df.copy()
    fmt_operational["Baseline Document"] = fmt_operational.apply(lambda r: _format_value(r["Financial Indicator"], r["Baseline Document"]), axis=1)
    fmt_operational["Comparison Document"] = fmt_operational.apply(lambda r: _format_value(r["Financial Indicator"], r["Comparison Document"]), axis=1)
    fmt_operational["Absolute Delta"] = fmt_operational.apply(lambda r: _format_value(r["Financial Indicator"], r["Absolute Delta"]), axis=1)
    fmt_operational["% Change"] = fmt_operational["% Change"].apply(lambda x: f"{x:+.2f}%" if x is not None and not (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else "N/A")
    
    st.dataframe(fmt_operational[["Financial Indicator", "Baseline Document", "Comparison Document", "Absolute Delta", "% Change"]], width="stretch", hide_index=True)

    table_csv = fmt_operational.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Export Operational Matrix (CSV)",
        data=table_csv,
        file_name="Operational_Comparison_Matrix.csv",
        mime="text/csv",
    )

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown('<div class="bento-grid">', unsafe_allow_html=True)
    st.markdown('''
    <div class="bento-card col-12">
        <span style="font-size: 1.3rem;">📉</span>
        <h3 style="margin-bottom: 1rem;">Performance Variance Trend (%)</h3>
    </div>
    ''', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    fmt_variance = df.copy()
    fmt_variance["% Change"] = fmt_variance["% Change"].apply(lambda x: f"{x:+.2f}%" if x is not None and not (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else "N/A")
    st.dataframe(fmt_variance[["Financial Indicator", "% Change"]], width="stretch", hide_index=True)
    
    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown('<div class="bento-grid">', unsafe_allow_html=True)
    st.markdown('''
    <div class="bento-card col-12">
        <span style="font-size: 1.3rem;">📊</span>
        <h3 style="margin-bottom: 1rem;">Visual Performance Variance Analysis</h3>
    </div>
    ''', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    chart_df = df[df["Financial Indicator"] != "Gross Margin %"]
    melted_df = chart_df.melt(id_vars=["Financial Indicator"], value_vars=["Baseline Document", "Comparison Document"], 
                              var_name="Report Period", value_name="Value ($)")

    fig = px.bar(
        melted_df,
        x="Financial Indicator",
        y="Value ($)",
        color="Report Period",
        barmode="group",
        color_discrete_sequence=["#e0ccbe", "#d4af37"],
        text_auto='.2s',
    )

    fig.update_layout(
        font_family="DM Sans",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=20, r=20, t=30, b=20),
    )

    st.plotly_chart(fig, use_container_width=True)

    try:
        img_bytes = fig.to_image(format="png", width=1000, height=500)
        st.download_button(
            label="🖼️ Export Visualization Graph (PNG)",
            data=img_bytes,
            file_name="Variance_Analysis_Chart.png",
            mime="image/png",
        )
    except ValueError as exc:
        st.warning(
            "PNG export requires the Kaleido package. Install it with: `pip install kaleido` "
            "to enable direct image downloads."
        )
