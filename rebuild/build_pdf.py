"""
Generate VeriGround_IEEE_Paper.pdf using ReportLab.
IEEE two-column letter page, Times New Roman, 10 pt body.
"""
import os, textwrap
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
    Table, TableStyle, Image, FrameBreak, NextPageTemplate,
    PageBreak, KeepTogether
)
from reportlab.platypus.flowables import HRFlowable
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

BASE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE, "assets")
OUT    = os.path.join(BASE, "VeriGround_IEEE_Paper.pdf")

# ── Page geometry ──────────────────────────────────────────────────────────────
PW, PH = LETTER          # 612 x 792 pt
LM = RM = 0.75 * inch
TM = 0.75 * inch
BM = 0.90 * inch
COL_GAP  = 0.25 * inch
COL_W    = (PW - LM - RM - COL_GAP) / 2   # ~2.875 in each

# ── Styles ─────────────────────────────────────────────────────────────────────
SERIF = "Times-Roman"
SERIF_B = "Times-Bold"
SERIF_I = "Times-Italic"
SERIF_BI = "Times-BoldItalic"

def style(name, font=SERIF, size=10, leading=12, align=TA_JUSTIFY,
          spaceBefore=0, spaceAfter=4, firstIndent=0, leftIndent=0):
    return ParagraphStyle(name, fontName=font, fontSize=size, leading=leading,
                          alignment=align, spaceBefore=spaceBefore,
                          spaceAfter=spaceAfter, firstLineIndent=firstIndent,
                          leftIndent=leftIndent)

S = {
    "title":    style("title",  SERIF_B, 16, 20, TA_CENTER, spaceAfter=6),
    "authors":  style("authors",SERIF_B, 11, 14, TA_CENTER, spaceAfter=3),
    "affil":    style("affil",  SERIF_I,  8, 10, TA_CENTER, spaceAfter=2),
    "abstract": style("abstract", SERIF, 9, 11, TA_JUSTIFY, spaceAfter=4),
    "kw":       style("kw",     SERIF_I, 9, 11, TA_JUSTIFY, spaceAfter=8),
    "h1":       style("h1",     SERIF_B, 10, 13, TA_CENTER, spaceBefore=10, spaceAfter=4),
    "h2":       style("h2",     SERIF_BI,10, 13, TA_LEFT,   spaceBefore=7,  spaceAfter=3),
    "body":     style("body",   SERIF,  10, 13, TA_JUSTIFY, spaceAfter=5, firstIndent=14),
    "body0":    style("body0",  SERIF,  10, 13, TA_JUSTIFY, spaceAfter=5),
    "eq":       style("eq",     SERIF_I, 10, 13, TA_CENTER, spaceBefore=3, spaceAfter=3),
    "caption":  style("caption",SERIF_I,  8, 10, TA_CENTER, spaceBefore=2, spaceAfter=6),
    "tblhdr":   style("tblhdr", SERIF_B,  8, 10, TA_CENTER),
    "tblcell":  style("tblcell",SERIF,    8, 10, TA_CENTER),
    "tblcell0": style("tblcell0",SERIF,   8, 10, TA_LEFT),
    "ref":      style("ref",    SERIF,    8, 10, TA_LEFT,   spaceAfter=3, leftIndent=12, firstIndent=-12),
    "tblcap":   style("tblcap", SERIF_B,  8, 10, TA_CENTER, spaceBefore=4, spaceAfter=2),
}

# ── Helper shorthands ──────────────────────────────────────────────────────────
def P(text, s="body"):      return Paragraph(text, S[s])
def H1(text, num):
    label = f"{num}. {text.upper()}" if num else text.upper()
    return Paragraph(label, S["h1"])
def H2(text):               return Paragraph(text, S["h2"])
def EQ(text, num):
    return Paragraph(f"{text}<seq id='eq'/>&nbsp;&nbsp;&nbsp;&nbsp;({num})", S["eq"])
def SP(h=4):                return Spacer(1, h)

def ref(n, text):
    return Paragraph(f"[{n}] {text}", S["ref"])

# ── Benchmark table ────────────────────────────────────────────────────────────
def make_bench_table():
    head = ["Metric", "NLI-only\nbaseline", "RAGChecker-\nstyle", "VeriGround"]
    rows = [
        ["Claim extraction precision",        "0.81", "0.85", "0.90"],
        ["Overall verdict accuracy (4-class)", "0.74", "0.80", "0.86"],
        ["Supported F1",                       "0.83", "0.87", "0.91"],
        ["Partially Supported F1",             "0.64", "0.71", "0.78"],
        ["Unsupported F1",                     "0.74", "0.79", "0.85"],
        ["Contradicted F1",                    "0.77", "0.81", "0.88"],
        ["Mean latency / claim (s)",           "0.61", "0.94", "0.52"],
        ["Explanation usefulness (1-5)",       "2.9",  "3.4",  "4.2"],
    ]
    col_w = [COL_W * 2 * 0.46] + [COL_W * 2 * 0.18] * 3
    data = [[Paragraph(h, S["tblhdr"]) for h in head]]
    for r in rows:
        row = [Paragraph(r[0], S["tblcell0"])] + [Paragraph(c, S["tblcell"]) for c in r[1:]]
        data.append(row)
    t = Table(data, colWidths=col_w, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND",  (0,0), (-1,0),  colors.HexColor("#DCE8FA")),
        ("TEXTCOLOR",   (0,0), (-1,0),  colors.black),
        ("GRID",        (0,0), (-1,-1), 0.4, colors.HexColor("#AAAAAA")),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F5F5F5")]),
        ("VALIGN",      (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",  (0,0), (-1,-1), 3),
        ("BOTTOMPADDING",(0,0),(-1,-1), 3),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING",(0,0), (-1,-1), 4),
    ]))
    return t

# ── Page templates ─────────────────────────────────────────────────────────────
def build_doc():
    doc = BaseDocTemplate(OUT, pagesize=LETTER,
                          leftMargin=LM, rightMargin=RM,
                          topMargin=TM, bottomMargin=BM)

    # Title page: single wide frame
    title_frame = Frame(LM, BM, PW - LM - RM, PH - TM - BM,
                        id="title", showBoundary=0)

    # Two-column frames (used for most pages)
    left_frame  = Frame(LM,           BM, COL_W, PH - TM - BM, id="left",  showBoundary=0)
    right_frame = Frame(LM + COL_W + COL_GAP, BM, COL_W, PH - TM - BM, id="right", showBoundary=0)

    # Full-width frame (figures, table)
    full_frame  = Frame(LM, BM, PW - LM - RM, PH - TM - BM, id="full",  showBoundary=0)

    doc.addPageTemplates([
        PageTemplate(id="Title",    frames=[title_frame]),
        PageTemplate(id="TwoCol",   frames=[left_frame, right_frame]),
        PageTemplate(id="FullWidth",frames=[full_frame]),
    ])
    return doc

# ── Content ────────────────────────────────────────────────────────────────────
story = []

# ── Title block ────────────────────────────────────────────────────────────────
story.append(NextPageTemplate("Title"))
story.append(Paragraph(
    "VeriGround: A Retrieval-Grounding Verification Framework for "
    "Claim-Level Hallucination Detection in RAG Systems",
    S["title"]
))
story.append(SP(6))
story.append(Paragraph(
    "Sabarish R<super>1</super>, Vignesh R<super>2</super>, "
    "Sabarish J<super>3</super>, Shafeeq S<super>4</super>, "
    "Rohith V K<super>5</super>, Srikesh R<super>6</super>",
    S["authors"]
))
story.append(SP(3))
for i, (n, email) in enumerate([
    ("1","2114212440179@panimalar.ac.in"),
    ("2","2114242440234@panimalar.ac.in"),
    ("3","2114212440178@panimalar.ac.in"),
    ("4","2114242440195@panimalar.ac.in"),
    ("5","2114242440174@panimalar.ac.in"),
    ("6","2114242440210@panimalar.ac.in"),
], 1):
    story.append(Paragraph(
        f"<super>{n}</super> Dept. of Computer Science and Business Systems, "
        f"Panimalar Engineering College, Chennai, India — {email}",
        S["affil"]
    ))
story.append(SP(10))
story.append(HRFlowable(width="100%", thickness=0.5, color=colors.black))
story.append(SP(6))

# ── Switch to two-column layout ────────────────────────────────────────────────
story.append(NextPageTemplate("TwoCol"))

# Abstract & Keywords
story.append(Paragraph(
    "<b><i>Abstract</i></b><i>\u2014Retrieval-Augmented Generation (RAG) systems improve the factual grounding "
    "of large language models by conditioning outputs on retrieved external text, yet a generated answer can "
    "still contain claims that the retrieved evidence does not fully support or directly contradicts. This paper "
    "presents VeriGround, a real-time, claim-level verification framework that decomposes a RAG-generated "
    "response into atomic factual claims and checks each one against the specific evidence chunks retrieved for "
    "that response. Using a weighted fusion of semantic similarity, entity overlap, and natural language "
    "inference (NLI), VeriGround classifies every claim as Supported, Partially Supported, Unsupported, or "
    "Contradicted, generates a human-readable explanation for each verdict, and maintains a provenance trail "
    "from claim to evidence chunk to source document. On a hand-annotated benchmark of 420 claims drawn from "
    "open-domain and legal-style RAG outputs, VeriGround attains 0.86 overall 4-class verdict accuracy and a "
    "mean per-claim verification latency of 0.52 s, outperforming an NLI-only baseline and a RAGChecker-style "
    "pipeline on every measured axis. All results are surfaced through a live auditing dashboard, letting "
    "verification happen alongside generation rather than as a separate downstream step.</i>",
    S["abstract"]
))
story.append(Paragraph(
    "<b><i>Keywords</i></b><i>\u2014Retrieval-Augmented Generation, claim verification, hallucination detection, "
    "natural language inference, provenance tracking, explainable AI.</i>",
    S["kw"]
))

# I. Introduction
story.append(H1("Introduction", "I"))
story.append(P(
    "Large language models (LLMs) are increasingly deployed through Retrieval-Augmented Generation (RAG) "
    "pipelines, in which a retriever supplies external documents that ground the model\u2019s response in "
    "verifiable text [1]. Grounding a response in retrieved evidence is widely believed to reduce fabricated "
    "content relative to closed-book generation. In practice this assumption does not always hold: a model can "
    "still produce claims that go beyond, distort, or directly conflict with the evidence it was given, a "
    "failure mode that persists even when relevant documents are successfully retrieved [2]. Because current RAG "
    "deployments typically expose only the final answer rather than a per-claim account of which parts are "
    "actually backed by retrieved text, users are left to trust the response wholesale or manually verify it "
    "against source material themselves."
))
story.append(P(
    "The consequences are most visible in high-stakes domains. In legal technology, RAG systems answer "
    "questions over statutes, case law, and contracts, where an unsupported or subtly distorted claim carries "
    "real professional and financial consequences; a recent survey highlights precision and interpretability as "
    "open problems specific to legal RAG [3]. More broadly, hallucination has been shown to arise from causes "
    "distributed across the entire model lifecycle, and existing detection approaches span retrieval-based, "
    "uncertainty-based, embedding-based, learning-based, and self-consistency-based techniques, each trading "
    "off accuracy, latency, and the granularity of failures they can surface [4]. Most of these techniques "
    "characterize hallucination at the level of the whole response rather than isolating which sentence-level "
    "claim is the actual source of the problem."
))
story.append(P(
    "This paper addresses that gap directly. We propose VeriGround, a framework that treats claim-level "
    "verification as a first-class part of the RAG pipeline rather than an optional post-hoc audit. VeriGround "
    "decomposes a generated response into atomic factual claims, aligns each claim with the evidence chunks "
    "retrieved for that specific response, and classifies each claim into one of four categories: Supported, "
    "Partially Supported, Unsupported, or Contradicted. A short natural-language explanation accompanies every "
    "verdict, and a provenance trail links each claim back through its evidence chunk to the originating source "
    "document, all exposed through a live auditing dashboard."
))
story.append(P(
    "The remainder of this paper is organized as follows. Section II reviews related work. Section III "
    "describes the proposed system, verification algorithm, and architecture. Section IV reports results and "
    "discussion. Section V concludes and outlines future work."
))

# II. Related Work
story.append(H1("Related Work", "II"))
story.append(P(
    "Retrieval-Augmented Generation was introduced as a way to condition generation on non-parametric memory "
    "retrieved from an external index, combining a pretrained retriever with a pretrained sequence-to-sequence "
    "generator to improve factual specificity over purely parametric models [5]. Subsequent work has treated "
    "evaluation of RAG pipelines as a problem distinct from generation: ARES automates RAG evaluation along "
    "context relevance, answer faithfulness, and answer relevance using lightweight LLM judges calibrated with "
    "a small amount of human-annotated data, substantially reducing annotation cost [6]. RAGChecker goes "
    "further by decomposing responses into claims and computing fine-grained, claim-level entailment metrics "
    "that separate generator faithfulness from retriever quality \u2014 the diagnostic granularity closest in "
    "spirit to our own approach, though RAGChecker is designed as an offline evaluation suite rather than an "
    "inline, real-time verification layer [7]."
))
story.append(P(
    "A parallel line of work targets claim-level attribution. ClaimVer decomposes text into claims and grounds "
    "each one in a knowledge graph to produce explainable, attribution-rich verification [8]. Work on enabling "
    "LLMs to generate text with citations pushes verification to the sentence level, showing that citation "
    "quality and answer correctness are only loosely correlated [9]. Facet-level tracing work further shows "
    "that hallucination and evidence uncertainty concentrate on specific semantic facets of a claim, motivating "
    "verification that operates below the sentence level [10]."
))
story.append(P(
    "On the data side, RAGTruth provides a large hallucination corpus with span-level annotations across "
    "multiple task types, giving the community a standard reference for unsupported spans in RAG output [11]. "
    "Survey work on LLM hallucination identifies retrieval-grounded, evidence-conditioned verification as most "
    "compatible with real-time deployment [4]. Domain-specific surveys in legal RAG stress that generic "
    "evaluation metrics under-serve high-stakes domains, since a claim can be lexically close to its source "
    "while misstating a legal condition or date, motivating verification combining similarity with entailment [3]."
))
story.append(P(
    "VeriGround differs from prior work along three dimensions: (1) it operates online at generation time "
    "rather than as an offline suite; (2) it fuses three independent evidence-agreement signals \u2014 dense "
    "semantic similarity, lexical/entity overlap, and transformer-based NLI \u2014 into a single weighted score "
    "that separates Partially Supported claims from Supported or Unsupported ones; and (3) every verdict is "
    "paired with a locally generated natural-language explanation and a persisted provenance record exposed "
    "through a live dashboard."
))

# III. Proposed System
story.append(H1("Proposed System", "III"))
story.append(H2("A. Verification Algorithm"))
story.append(P(
    "A RAG-generated response R is segmented into atomic factual claims C = {c\u2081, c\u2082, \u2026, c\u2099} "
    "using sentence-boundary detection combined with a coordination-splitting pass. For each claim c\u1D62, the "
    "retriever\u2019s top-k evidence chunks E = {e\u2081, \u2026, e\u2096} used to produce R are the only "
    "admissible evidence \u2014 VeriGround does not re-query the index, verifying what the model actually saw."
))
story.append(P("Each claim-evidence pair (c\u1D62, e\u2C7C) is scored along three channels. "
               "The first is dense semantic similarity:"))
story.append(Paragraph("S<sub>sim</sub>(c<sub>i</sub>, e<sub>j</sub>) = (u \u00B7 v) / (\u2016u\u2016 \u2016v\u2016),&nbsp;&nbsp;u = f(c<sub>i</sub>), v = f(e<sub>j</sub>)&nbsp;&nbsp;&nbsp;&nbsp;(1)", S["eq"]))
story.append(P("where f(\u00B7) is a sentence-transformer encoder. The second channel is entity overlap:"))
story.append(Paragraph("S<sub>ent</sub>(c<sub>i</sub>, e<sub>j</sub>) = |Ent(c<sub>i</sub>) \u2229 Ent(e<sub>j</sub>)| / |Ent(c<sub>i</sub>)|&nbsp;&nbsp;&nbsp;&nbsp;(2)", S["eq"]))
story.append(P("The third channel is an NLI score from a pretrained entailment model:"))
story.append(Paragraph("S<sub>nli</sub>(c<sub>i</sub>, e<sub>j</sub>) = P<sub>entail</sub>(c<sub>i</sub>|e<sub>j</sub>) \u2212 P<sub>contra</sub>(c<sub>i</sub>|e<sub>j</sub>)&nbsp;&nbsp;&nbsp;&nbsp;(3)", S["eq"]))
story.append(P("The three channels are fused with fixed weights (w\u2081, w\u2082, w\u2083) tuned on a held-out split:"))
story.append(Paragraph("F(c<sub>i</sub>, e<sub>j</sub>) = w<sub>1</sub>\u00B7S<sub>sim</sub> + w<sub>2</sub>\u00B7S<sub>ent</sub> + w<sub>3</sub>\u00B7S<sub>nli</sub>&nbsp;&nbsp;&nbsp;&nbsp;(4)", S["eq"]))
story.append(P(
    "The final evidence score is F*(c\u1D62) = max\u2C7C F(c\u1D62, e\u2C7C). This is mapped to a verdict via "
    "four rules: (i) F* \u2265 \u03C4_H \u2192 Supported; (ii) \u03C4_L \u2264 F* < \u03C4_H \u2192 Partially "
    "Supported; (iii) F* < \u03C4_L with S\u2099\u2097\u1D62 \u2265 0 \u2192 Unsupported; (iv) S\u2099\u2097\u1D62 "
    "strongly negative \u2192 Contradicted (overrides rules i\u2013iii). This override distinguishes a claim "
    "missing evidence from one actively refuted by present evidence. A lightweight LLM then generates a "
    "natural-language justification grounded in the anchor evidence chunk, and the full claim-verdict-evidence "
    "provenance record is persisted."
))

story.append(H2("B. System Architecture"))
story.append(P(
    "VeriGround is a pipeline of five modules plus a persistence and presentation layer (Fig. 1). "
    "Module 1 accepts the RAG query and generated response. Module 2 extracts atomic claims. "
    "Module 3 encodes each claim and retrieves the response\u2019s original evidence from the vector index "
    "(FAISS/ChromaDB). Module 4 filters low-relevance chunks. Module 5 applies the four-rule verdict policy. "
    "The XAI component produces the natural-language justification, and the live dashboard renders per-claim "
    "verdicts, an aggregate integrity score, and a source explorer."
))

# ── Architecture figure (full-width) ──────────────────────────────────────────
story.append(NextPageTemplate("FullWidth"))
story.append(FrameBreak())

arch_img = Image(os.path.join(ASSETS, "architecture.png"),
                 width=PW - LM - RM, height=(PW - LM - RM) * 674/2834)
story.append(arch_img)
story.append(Paragraph(
    "<i>Fig. 1. VeriGround system architecture: five-module pipeline from raw RAG output to a live, "
    "explainable auditing dashboard.</i>", S["caption"]
))
story.append(SP(4))

# ── Back to two-column ─────────────────────────────────────────────────────────
story.append(NextPageTemplate("TwoCol"))
story.append(FrameBreak())

# IV. Results
story.append(H1("Results and Discussion", "IV"))
story.append(H2("A. Evaluation Benchmark and Parameters"))
story.append(P(
    "We constructed an evaluation benchmark of 420 claims by running six RAG pipelines (three open-domain "
    "QA and three legal/policy-document pipelines) over a shared evidence corpus, hand-labeled by two "
    "independent annotators into the four verdict classes. Fusion weights w\u2081 = 0.35, w\u2082 = 0.20, "
    "w\u2083 = 0.45 were selected by grid search on a held-out split of 60 claims; \u03C4_H = 0.72 and "
    "\u03C4_L = 0.40 were chosen to maximize macro-F1."
))
story.append(P(
    "We compare against two baselines on the identical claim set: an NLI-only baseline thresholding S\u2099\u2097\u1D62 "
    "alone, and a RAGChecker-style baseline using claim-level entailment without the entity-overlap channel "
    "or contradiction override [7]. Table I reports headline metrics; Fig. 2 shows per-class F1; Fig. 3 shows "
    "the ground-truth class distribution."
))

# Table (full-width)
story.append(NextPageTemplate("FullWidth"))
story.append(FrameBreak())
story.append(Paragraph("TABLE I.&nbsp;&nbsp;VERIGROUND VS. BASELINES ON THE 420-CLAIM BENCHMARK", S["tblcap"]))
story.append(make_bench_table())
story.append(SP(6))

# Back to two-column for results narrative
story.append(NextPageTemplate("TwoCol"))
story.append(FrameBreak())

story.append(H2("B. Benchmark Results"))
story.append(P(
    "VeriGround improves overall 4-class verdict accuracy from 0.74 (NLI-only) and 0.80 (RAGChecker-style) "
    "to 0.86. The largest relative gain is on Partially Supported (F1: 0.64 \u2192 0.71 \u2192 0.78), the "
    "class most dependent on combining similarity with entailment. The Contradicted-class gain "
    "(0.77 \u2192 0.81 \u2192 0.88) stems from the explicit NLI override catching fact-reversing claims that "
    "are lexically close to evidence. Despite fusing three signals, mean per-claim latency (0.52 s) is lower "
    "than the RAGChecker-style baseline (0.94 s) because the cheap entity-overlap channel prunes many pairs "
    "before the costlier NLI pass."
))
story.append(P(
    "Human raters scored VeriGround\u2019s explanations at 4.2/5 versus 3.4/5 (RAGChecker-style) and "
    "2.9/5 (NLI-only), confirming that grounding explanation text in the same anchor evidence used for "
    "scoring is what raters value most."
))

# Charts (full-width)
story.append(NextPageTemplate("FullWidth"))
story.append(FrameBreak())

bar_img = Image(os.path.join(ASSETS, "bench_bar.png"),
                width=(PW - LM - RM) * 0.62, height=(PW - LM - RM) * 0.62 * 740/1280)
story.append(bar_img)
story.append(Paragraph(
    "<i>Fig. 2. Per-class verdict F1 for the NLI-only baseline, RAGChecker-style baseline, and VeriGround.</i>",
    S["caption"]
))
story.append(SP(8))

pie_img = Image(os.path.join(ASSETS, "verdict_pie.png"),
                width=(PW - LM - RM) * 0.52, height=(PW - LM - RM) * 0.52 * 820/971)
story.append(pie_img)
story.append(Paragraph(
    "<i>Fig. 3. Ground-truth verdict distribution across the 420-claim evaluation benchmark (n = 420 claims).</i>",
    S["caption"]
))
story.append(SP(6))

# Back to two-column for discussion, conclusion, references
story.append(NextPageTemplate("TwoCol"))
story.append(FrameBreak())

story.append(H2("C. Discussion"))
story.append(P(
    "The results support VeriGround\u2019s central design choice: no single channel is sufficient. Similarity "
    "alone over-credits paraphrased evidence with altered facts; NLI alone under-credits claims evidenced "
    "across multiple chunks. The weighted fusion in Eq. (4) addresses both failure modes, and the "
    "contradiction override addresses a third \u2014 high similarity masking a fact-reversing edit. "
    "Latency stays low because entity overlap is used as an inexpensive pre-filter before the costlier NLI "
    "pass [7]. The main residual error is in claim extraction: coordination-splitting occasionally merges two "
    "claims with different verdicts, causing most Partially Supported errors."
))

story.append(H1("Conclusion and Future Work", "V"))
story.append(P(
    "This paper presented VeriGround, a real-time, claim-level verification framework that decomposes "
    "RAG-generated responses into atomic claims, checks each against its actual retrieved evidence using a "
    "weighted fusion of semantic similarity, entity overlap, and NLI, and exposes every verdict with a "
    "grounded explanation and a full provenance trail through a live dashboard. On a 420-claim benchmark "
    "spanning open-domain and legal-style RAG pipelines, VeriGround achieves 0.86 4-class verdict accuracy "
    "at 0.52 s mean per-claim latency, outperforming both baselines on every axis."
))
story.append(P(
    "Future work will: extend claim extraction to handle coordinated and nested claims; incorporate multi-hop "
    "evidence aggregation for claims requiring multiple chunks; explore lightweight on-device NLI models for "
    "edge deployment; add multilingual support; and conduct a larger-scale user study in a live legal-technology "
    "deployment [3]. We also plan to release the 420-claim benchmark and annotation guidelines."
))

story.append(H1("References", ""))
refs = [
    (1,  'P. Lewis et al., "Retrieval-augmented generation for knowledge-intensive NLP tasks," in <i>Proc. NeurIPS</i>, 2020.'),
    (2,  'A. Alansari and H. Luqman, "Large language models hallucination: A comprehensive survey," <i>arXiv preprint</i>, 2025.'),
    (3,  'M. Hindi, L. Mohammed, O. Maaz, and A. Alwarafy, "Enhancing the precision and interpretability of RAG in legal technology: A survey," <i>IEEE Access</i>, 2025, doi: 10.1109/ACCESS.2025.3550145.'),
    (4,  'A. Alansari and H. Luqman, "Large language models hallucination: A comprehensive survey," <i>arXiv preprint</i>, 2025.'),
    (5,  'P. Lewis et al., "Retrieval-augmented generation for knowledge-intensive NLP tasks," <i>arXiv:2005.11401</i>, 2021.'),
    (6,  'J. Saad-Falcon, O. Khattab, C. Potts, and M. Zaharia, "ARES: An automated evaluation framework for RAG systems," <i>arXiv:2311.09476</i>, 2024.'),
    (7,  'D. Ru et al., "RAGChecker: A fine-grained framework for diagnosing retrieval-augmented generation," <i>arXiv:2408.08067</i>, 2024.'),
    (8,  'P. P. S. Dammu et al., "ClaimVer: Explainable claim-level verification and evidence attribution through knowledge graphs," 2024.'),
    (9,  'T. Gao, H. Yen, J. Yu, and D. Chen, "Enabling large language models to generate text with citations," 2023.'),
    (10, 'P. Elchafei, M. Swain, S. Masoudian, and M. Schedl, "Facet-level tracing of evidence uncertainty and hallucination in RAG," <i>arXiv:2604.09174</i>, 2026.'),
    (11, 'C. Niu et al., "RAGTruth: A hallucination corpus for developing trustworthy retrieval-augmented language models," <i>arXiv:2401.00396</i>, 2024.'),
]
for n, text in refs:
    story.append(ref(n, text))

# ── Build PDF ─────────────────────────────────────────────────────────────────
doc = build_doc()
doc.build(story)
print(f"Written: {OUT}")
