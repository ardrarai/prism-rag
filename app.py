import os
import sys
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="PrismRAG",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.8rem; padding-bottom: 2rem; max-width: 1200px; }
    [data-testid="stMetric"] {
        background-color: #131A2A;
        border: 1px solid #1E293B;
        padding: 14px 18px;
        border-radius: 10px;
    }
    .hero-banner {
        background: linear-gradient(135deg, #131A2A 0%, #0F172A 100%);
        border: 1px solid #1E293B;
        border-left: 4px solid #38BDF8;
        padding: 18px 22px;
        border-radius: 10px;
        margin-bottom: 1.1rem;
    }
    .hero-title { font-size: 1.65rem; font-weight: 700; color: #F8FAFC; margin: 0; }
    .hero-sub { font-size: 0.92rem; color: #94A3B8; margin-top: 4px; }
    .answer-box {
        background-color: #131A2A;
        border: 1px solid #1E293B;
        padding: 18px 20px;
        border-radius: 10px;
        line-height: 1.65;
        color: #E2E8F0;
    }
    .stage-card {
        background-color: #131A2A;
        border: 1px solid #1E293B;
        border-radius: 10px;
        padding: 14px 16px;
        height: 100%;
    }
    .stage-step { font-size: 0.72rem; font-weight: 700; color: #38BDF8; text-transform: uppercase; letter-spacing: 0.05em; }
    .stage-name { font-size: 0.98rem; font-weight: 600; color: #F8FAFC; margin-top: 2px; }
    .stage-desc { font-size: 0.82rem; color: #94A3B8; margin-top: 4px; }
    .pill {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background-color: rgba(56, 189, 248, 0.12);
        color: #38BDF8;
        border: 1px solid rgba(56, 189, 248, 0.3);
        margin-right: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _style_verdict(val: str) -> str:
    v = str(val).strip()
    if v == "Supported":
        return "background-color: rgba(34, 197, 94, 0.18); color: #86EFAC; font-weight: 600;"
    if v == "Partially Supported":
        return "background-color: rgba(245, 158, 11, 0.18); color: #FCD34D; font-weight: 600;"
    if v in ("Contradicted", "Unsupported"):
        return "background-color: rgba(239, 68, 68, 0.20); color: #FCA5A5; font-weight: 600;"
    return ""


with st.sidebar:
    st.markdown("### Pipeline Configuration")
    chunk_size = st.selectbox("Chunk Size (chars)", [400, 600, 800], index=1)
    retrieval_mode = st.selectbox("Retrieval Strategy", ["dense", "hybrid"], index=1)
    top_k = st.slider("Retrieval Depth (Top-K)", 1, 10, 5)
    temperature = st.slider("Generation Temperature", 0.0, 1.0, 0.2, 0.1)
    prompt_mode = st.selectbox("Prompt Constraint Mode", ["strict", "cited", "analytical"], index=1)

    st.divider()
    st.markdown("### Document Source")
    uploaded = st.file_uploader("Upload PDF (optional)", type=["pdf"])
    pdf_path = os.path.join(ROOT, "sample.pdf")
    active_doc = "sample.pdf"
    if uploaded is not None:
        tmp_pdf = os.path.join(ROOT, "cache", uploaded.name)
        os.makedirs(os.path.dirname(tmp_pdf), exist_ok=True)
        with open(tmp_pdf, "wb") as f:
            f.write(uploaded.getbuffer())
        pdf_path = tmp_pdf
        active_doc = uploaded.name
    st.caption(f"Active corpus: `{active_doc}`")

st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-title">PrismRAG</div>
        <div class="hero-sub">
            Controllable Retrieval-Augmented Generation with Dual-Granularity Hallucination Auditing
            (Span-Level via LettuceDetect &amp; Claim-Level NLI via VeriGround)
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_run, tab_verify, tab_results = st.tabs([
    "1. Run & Configure",
    "2. Verify (Span + Claim)",
    "3. Evaluation Logs",
])

with tab_run:
    st.markdown(
        f"<span class='pill'>Chunk: {chunk_size}</span>"
        f"<span class='pill'>Retrieval: {retrieval_mode}</span>"
        f"<span class='pill'>Top-K: {top_k}</span>"
        f"<span class='pill'>Mode: {prompt_mode}</span>"
        f"<span class='pill'>Temp: {temperature:.1f}</span>",
        unsafe_allow_html=True,
    )
    st.write("")

    if "run_query_input" not in st.session_state:
        st.session_state["run_query_input"] = "How is augmented reality used in dental implant surgery?"

    col_q, col_btn = st.columns([5, 1])
    query = col_q.text_input(
        "Research Query",
        key="run_query_input",
        label_visibility="collapsed",
    )
    run_clicked = col_btn.button("Run Pipeline", type="primary", use_container_width=True)

    p1, p2, p3 = st.columns(3)
    if p1.button("Sample: AR in Implant Surgery", use_container_width=True):
        st.session_state["run_query_input"] = "How is augmented reality used in dental implant surgery?"
        st.rerun()
    if p2.button("Sample: Hardware & Displays", use_container_width=True):
        st.session_state["run_query_input"] = "What hardware devices and head-mounted displays are used in dental AR systems?"
        st.rerun()
    if p3.button("Sample: Limitations & Gaps", use_container_width=True):
        st.session_state["run_query_input"] = "What are the current limitations and research gaps in dental augmented reality?"
        st.rerun()

    if run_clicked:
        with st.spinner("Loading pipeline models and retrieving passages..."):
            from pipeline.orchestrator import run_pipeline
            from utils.config_schema import PipelineConfig

            cfg = PipelineConfig(
                chunk_size=chunk_size,
                chunk_overlap=150,
                embedding_model="all-MiniLM-L6-v2",
                retrieval_mode=retrieval_mode,
                top_k=top_k,
                temperature=temperature,
                prompt_mode=prompt_mode,
                chunking_mode="fixed",
            )
            out = run_pipeline(cfg, pdf_path, query, enable_db_logging=False)
        st.session_state["last_run"] = {"query": query, **out}

    if "last_run" in st.session_state:
        lr = st.session_state["last_run"]
        answer_text = lr.get("output") or lr.get("answer") or ""
        metrics = lr.get("metrics", {})
        passages = lr.get("context_used", [])

        st.write("")
        m1, m2, m3 = st.columns(3)
        m1.metric("Passages Used", len(passages))
        m2.metric("Output Length", f"{len(answer_text)} chars")
        m3.metric("Total Latency", f"{metrics.get('total_latency', 0):.2f} s")

        st.markdown("#### Generated Response")
        st.markdown(f"<div class='answer-box'>{answer_text}</div>", unsafe_allow_html=True)

        st.write("")
        with st.expander(f"Inspect Retrieved Evidence Passages ({len(passages)})", expanded=False):
            for i, ch in enumerate(passages, 1):
                st.markdown(f"**Passage [{i}]**")
                st.info(ch)
    else:
        st.write("")
        s1, s2, s3, s4 = st.columns(4)
        s1.markdown(
            "<div class='stage-card'><div class='stage-step'>Stage 01</div>"
            "<div class='stage-name'>Adaptive / Fixed Chunking</div>"
            "<div class='stage-desc'>Segments PDF text into sentence-aware windows with configurable overlap.</div></div>",
            unsafe_allow_html=True,
        )
        s2.markdown(
            "<div class='stage-card'><div class='stage-step'>Stage 02</div>"
            "<div class='stage-name'>Dense + BM25 Hybrid</div>"
            "<div class='stage-desc'>Fuses MiniLM semantic embeddings with lexical BM25 scores and gap filtering.</div></div>",
            unsafe_allow_html=True,
        )
        s3.markdown(
            "<div class='stage-card'><div class='stage-step'>Stage 03</div>"
            "<div class='stage-name'>Constrained Generation</div>"
            "<div class='stage-desc'>Runs local Ollama inference under strict, cited, or analytical prompt modes.</div></div>",
            unsafe_allow_html=True,
        )
        s4.markdown(
            "<div class='stage-card'><div class='stage-step'>Stage 04</div>"
            "<div class='stage-name'>Dual Verification</div>"
            "<div class='stage-desc'>Audits responses at token-span (LettuceDetect) and atomic-claim (VeriGround) levels.</div></div>",
            unsafe_allow_html=True,
        )

with tab_verify:
    source_choice = st.radio(
        "Verification Input Source",
        ["Use latest Run tab output", "Paste custom question / evidence / answer"],
        horizontal=True,
    )

    if source_choice == "Paste custom question / evidence / answer":
        if st.button("Load Controlled Hallucination Example"):
            st.session_state["v_q"] = "What is the capital of France? What is the population of France?"
            st.session_state["v_ev"] = "France is a country in Europe. The capital of France is Paris. The population of France is 67 million."
            st.session_state["v_ans"] = "The capital of France is Paris. The population of France is 69 million."
        v_q = st.text_input("Question", key="v_q")
        c_left, c_right = st.columns(2)
        v_ev = c_left.text_area("Source Evidence (one passage per line)", key="v_ev", height=130)
        v_ans = c_right.text_area("Candidate Answer to Audit", key="v_ans", height=130)
        contexts = [line.strip() for line in v_ev.splitlines() if line.strip()]
    else:
        lr = st.session_state.get("last_run", {})
        v_q = lr.get("query", "")
        v_ans = lr.get("output") or lr.get("answer") or ""
        contexts = lr.get("context_used", [])
        if not v_ans:
            st.info("Run a query in Tab 1 first, or switch to 'Paste custom question / evidence / answer'.")

    if st.button("Run Dual Verification", type="primary") and v_ans and contexts:
        with st.spinner("Auditing token spans (LettuceDetect) and atomic claims (VeriGround)..."):
            from verify.lettuce import detect_spans, render_highlighted_html
            from verify.veriground_adapter import verify_claims

            spans = detect_spans(v_q, contexts, v_ans)
            vg = verify_claims(v_ans, contexts)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Unsupported Spans", len(spans))
        m2.metric("Atomic Claims", vg["summary"]["total"])
        m3.metric("Flagged Claims", vg["summary"]["flagged"])
        m4.metric("Grounding Score", f"{vg['summary']['grounded_pct']}%")

        st.divider()
        st.markdown("#### 1. Token-Span Localization (LettuceDetect)")
        highlighted = render_highlighted_html(v_ans, spans).replace(
            "#ffcccc", "rgba(239, 68, 68, 0.28); color: #FCA5A5; border: 1px solid rgba(239, 68, 68, 0.5)"
        )
        st.markdown(f"<div class='answer-box'>{highlighted}</div>", unsafe_allow_html=True)
        if spans:
            st.dataframe(pd.DataFrame(spans), use_container_width=True, hide_index=True)

        st.write("")
        st.markdown("#### 2. Atomic Claim NLI & Provenance Audit (VeriGround)")
        if vg["claims"]:
            claims_df = pd.DataFrame(vg["claims"])
            styled_df = claims_df.style.map(_style_verdict, subset=["verdict"])
            st.dataframe(
                styled_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "fused_score": st.column_config.ProgressColumn(
                        "Fused Score", min_value=0.0, max_value=1.0, format="%.3f"
                    ),
                },
            )

with tab_results:
    st.markdown("#### Benchmark & Open-RAG-Eval Logs")
    eval_csv = os.path.join(ROOT, "eval", "results", "eval_results.csv")
    answers_csv = os.path.join(ROOT, "eval", "results", "answers.csv")
    if os.path.exists(eval_csv):
        df = pd.read_csv(eval_csv)
        st.dataframe(df, use_container_width=True, hide_index=True)
    elif os.path.exists(answers_csv):
        df = pd.read_csv(answers_csv)
        c1, c2 = st.columns(2)
        c1.metric("Evaluated Queries", df["query_id"].nunique())
        c2.metric("Exported Context Rows", len(df))
        st.caption("Showing `eval/results/answers.csv` (ready for `open-rag-eval eval --config eval/eval_config.yaml`).")
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info(
            "No evaluation logs found yet. Export runs with:\n\n"
            "```bash\n"
            "python eval/export_for_open_rag_eval.py --pdf sample.pdf --queries eval/queries.csv --out eval/results/answers.csv\n"
            "```"
        )
