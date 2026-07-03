"""LawPlain — legal document plain-language explainer."""

import streamlit as st

from lawplain.entities import summarize_entities
from lawplain.parser import parse_document, parse_pdf
from lawplain.risk import score_clause
from lawplain.simplifier import simplify

st.set_page_config(
    page_title="LawPlain",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .risk-high { background: #fde8e8; border-left: 4px solid #e53e3e; padding: 12px; border-radius: 4px; }
    .risk-medium { background: #fef3cd; border-left: 4px solid #d69e2e; padding: 12px; border-radius: 4px; }
    .risk-low { background: #e8f5e9; border-left: 4px solid #38a169; padding: 12px; border-radius: 4px; }
  .entity-chip { display: inline-block; background: #edf2f7; padding: 2px 8px; border-radius: 12px;
                     margin: 2px; font-size: 0.85em; }
    </style>
    """,
    unsafe_allow_html=True,
)

SEVERITY_COLORS = {"high": "#e53e3e", "medium": "#d69e2e", "low": "#38a169"}
SEVERITY_EMOJI = {"high": "🔴", "medium": "🟡", "low": "🟢"}


def render_entity_chips(items: list[str], label: str):
    if not items:
        st.caption(f"No {label} found.")
        return
    chips = " ".join(f'<span class="entity-chip">{item}</span>' for item in items[:20])
    st.markdown(chips, unsafe_allow_html=True)


def analyze_document(doc):
    full_summary = summarize_entities(doc.raw_text)
    clause_results = []

    for clause in doc.clauses:
        risk = score_clause(clause.text)
        plain = simplify(clause.text)
        clause_results.append({
            "clause": clause,
            "risk": risk,
            "plain": plain,
        })

    return full_summary, clause_results


st.title("⚖️ LawPlain")
st.markdown(
    "**Paste any rental agreement, employment contract, or terms of service.** "
    "LawPlain extracts key entities, highlights risky clauses, and rewrites each section in plain language — "
    "like having a lawyer friend read it for you."
)

st.warning(
    "LawPlain is an educational tool, not legal advice. Always consult a qualified attorney "
    "for important contracts."
)

with st.sidebar:
    st.header("How it works")
    st.markdown(
        """
        1. **Upload** a PDF or paste contract text
        2. **Extract** parties, dates, obligations, penalties
        3. **Score** each clause for risk (CUAD-inspired)
        4. **Rewrite** in plain language
        """
    )
    st.divider()
    st.caption("Built with spaCy NER · sentence-transformers · pdfminer · Streamlit")

input_mode = st.radio("Input method", ["Paste text", "Upload PDF"], horizontal=True)

document = None

if input_mode == "Paste text":
    sample = (
        "LEASE AGREEMENT\n\n"
        "1. PARTIES. This Lease Agreement is entered into between John Smith (Landlord) "
        "and Jane Doe (Tenant) on January 15, 2025.\n\n"
        "2. TERM. The lease shall automatically renew for successive 12-month periods "
        "unless Tenant provides 60 days written notice prior to expiration.\n\n"
        "3. SECURITY DEPOSIT. Tenant shall pay a security deposit of $2,000. "
        "Landlord may deduct from the deposit for any damages, and Tenant waives all claims "
        "regarding the deposit disposition.\n\n"
        "4. INDEMNIFICATION. Tenant agrees to indemnify and hold harmless Landlord "
        "from any claims, damages, or losses arising from Tenant's use of the premises.\n\n"
        "5. TERMINATION. Early termination by Tenant shall result in forfeiture of the "
        "security deposit and payment of a $500 termination fee."
    )
    text_input = st.text_area(
        "Paste your contract text",
        value="",
        height=200,
        placeholder="Paste rental agreement, employment contract, or terms of service here...",
    )
    use_sample = st.checkbox("Load sample lease agreement")
    if use_sample:
        text_input = sample

    if st.button("Analyze", type="primary", use_container_width=True):
        if text_input.strip():
            document = parse_document(text_input)
            st.session_state["document"] = document
            st.session_state["results"] = analyze_document(document)
        else:
            st.error("Please paste some contract text first.")

else:
    uploaded = st.file_uploader("Upload PDF", type=["pdf"])
    if uploaded and st.button("Analyze PDF", type="primary", use_container_width=True):
        document = parse_pdf(uploaded.read())
        st.session_state["document"] = document
        st.session_state["results"] = analyze_document(document)

if "results" in st.session_state:
    full_summary, clause_results = st.session_state["results"]
    doc = st.session_state["document"]

    high_risk = sum(1 for r in clause_results if r["risk"].severity == "high")
    medium_risk = sum(1 for r in clause_results if r["risk"].severity == "medium")

    st.divider()
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Sections", len(doc.clauses))
    col2.metric("🔴 High Risk", high_risk)
    col3.metric("🟡 Medium Risk", medium_risk)
    col4.metric("Parties Found", len(full_summary.parties))

    st.subheader("📌 Key Entities")
    tab_parties, tab_dates, tab_obligations, tab_penalties, tab_amounts = st.tabs(
        ["Parties", "Dates", "Obligations", "Penalties", "Amounts"]
    )
    with tab_parties:
        render_entity_chips(full_summary.parties, "parties")
    with tab_dates:
        render_entity_chips(full_summary.dates, "dates")
    with tab_obligations:
        for ob in full_summary.obligations[:15]:
            st.markdown(f"- {ob}")
        if not full_summary.obligations:
            st.caption("No obligations found.")
    with tab_penalties:
        for p in full_summary.penalties[:15]:
            st.markdown(f"- {p}")
        if not full_summary.penalties:
            st.caption("No penalty clauses found.")
    with tab_amounts:
        render_entity_chips(full_summary.amounts, "amounts")

    st.divider()
    st.subheader("📄 Section-by-Section Analysis")

    filter_risk = st.multiselect(
        "Filter by risk level",
        ["high", "medium", "low"],
        default=["high", "medium", "low"],
    )

    for result in clause_results:
        clause = result["clause"]
        risk = result["risk"]
        plain = result["plain"]

        if risk.severity not in filter_risk:
            continue

        emoji = SEVERITY_EMOJI[risk.severity]
        heading = clause.heading or f"Section {clause.index}"

        with st.expander(f"{emoji} {heading} — Risk: {risk.severity.upper()} ({risk.score:.0%})", expanded=risk.severity == "high"):
            st.markdown(f"**Original:**")
            st.markdown(f'<div class="risk-{risk.severity}">{clause.text}</div>', unsafe_allow_html=True)

            if risk.flags:
                st.markdown("**Risk flags:**")
                for flag in risk.flags:
                    st.markdown(f"- {SEVERITY_EMOJI[flag.severity]} **{flag.category}**: {flag.reason}")

            st.markdown("**Plain language:**")
            st.info(plain["plain"])

            if plain["summary"]:
                st.markdown("**Quick take:**")
                st.markdown(plain["summary"])
