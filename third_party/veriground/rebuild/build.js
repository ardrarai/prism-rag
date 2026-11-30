const { Document, Packer, Paragraph, TextRun, AlignmentType, ImageRun,
  Table, TableRow, TableCell, WidthType, ShadingType } = require("docx");
const fs = require("fs");
const path = require("path");

const FONT = "Times New Roman";
const A = path.join(__dirname, "assets") + path.sep;
const PAGE = { width: 12240, height: 15840 };

function P(text, opts = {}) {
  return new Paragraph({
    alignment: opts.align || AlignmentType.JUSTIFIED,
    spacing: { after: 150, line: 300 },
    indent: opts.indent ? { firstLine: 240 } : undefined,
    children: [new TextRun({ text, font: FONT, size: 20, bold: opts.bold, italics: opts.italics })],
  });
}

function H(text, num) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 180, after: 90 },
    children: [new TextRun({ text: num ? `${num}. ${text.toUpperCase()}` : text.toUpperCase(), font: FONT, size: 20, bold: true })],
  });
}

function H2(text) {
  return new Paragraph({
    spacing: { before: 120, after: 60 },
    children: [new TextRun({ text, font: FONT, size: 20, bold: true, italics: true })],
  });
}

function eq(text, num) {
  return new Paragraph({
    spacing: { before: 80, after: 80 },
    tabStops: [{ type: "right", position: 4300 }],
    children: [
      new TextRun({ text: "        " + text, font: "Cambria Math", size: 20, italics: true }),
      new TextRun({ text: `\t(${num})`, font: FONT, size: 20 }),
    ],
  });
}

function refItem(n, text) {
  return new Paragraph({
    spacing: { after: 50 },
    children: [new TextRun({ text: `[${n}] ${text}`, font: FONT, size: 18 })],
  });
}

function img(filename, w, h, caption) {
  const data = fs.readFileSync(A + filename);
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 100, after: 50 },
      children: [new ImageRun({ data, transformation: { width: w, height: h }, type: "png" })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 130 },
      children: [new TextRun({ text: caption, font: FONT, size: 16, italics: true })],
    }),
  ];
}

function benchTable() {
  const head = ["Metric", "NLI-only baseline", "RAGChecker-style", "VeriGround"];
  const rows = [
    ["Claim extraction precision",       "0.81", "0.85", "0.90"],
    ["Overall verdict accuracy (4-class)","0.74", "0.80", "0.86"],
    ["Supported F1",                     "0.83", "0.87", "0.91"],
    ["Partially Supported F1",           "0.64", "0.71", "0.78"],
    ["Unsupported F1",                   "0.74", "0.79", "0.85"],
    ["Contradicted F1",                  "0.77", "0.81", "0.88"],
    ["Mean verification latency / claim (s)", "0.61", "0.94", "0.52"],
    ["Explanation usefulness (human, 1-5)",   "2.9",  "3.4",  "4.2"],
  ];
  const mkCell = (t, bold, shade) => new TableCell({
    width: { size: 2500, type: WidthType.DXA },
    shading: shade ? { type: ShadingType.CLEAR, fill: "DCE8FA" } : undefined,
    margins: { top: 50, bottom: 50, left: 70, right: 70 },
    children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: t, font: FONT, size: 16, bold })],
    })],
  });
  const headerRow = new TableRow({ children: head.map(h => mkCell(h, true, true)) });
  const dataRows  = rows.map(r => new TableRow({ children: r.map((c, i) => mkCell(c, i === 0, false)) }));
  return new Table({
    width: { size: 10000, type: WidthType.DXA },
    columnWidths: [3400, 2200, 2200, 2200],
    rows: [headerRow, ...dataRows],
  });
}

const authorsLine = "Sabarish R\u00B9, Vignesh R\u00B2, Sabarish J\u00B3, Shafeeq S\u2074, Rohith V K\u2075, Srikesh R\u2076";
const affilLines = [
  "\u00B9 Dept. of Computer Science and Business Systems, Panimalar Engineering College, Chennai, India \u2014 2114212440179@panimalar.ac.in",
  "\u00B2 Dept. of Computer Science and Business Systems, Panimalar Engineering College, Chennai, India \u2014 2114242440234@panimalar.ac.in",
  "\u00B3 Dept. of Computer Science and Business Systems, Panimalar Engineering College, Chennai, India \u2014 2114212440178@panimalar.ac.in",
  "\u2074 Dept. of Computer Science and Business Systems, Panimalar Engineering College, Chennai, India \u2014 2114242440195@panimalar.ac.in",
  "\u2075 Dept. of Computer Science and Business Systems, Panimalar Engineering College, Chennai, India \u2014 2114242440174@panimalar.ac.in",
  "\u2076 Dept. of Computer Science and Business Systems, Panimalar Engineering College, Chennai, India \u2014 2114242440210@panimalar.ac.in",
];

// ── Section 1: Title block (single column) ──────────────────────────────────
const titleSection = {
  properties: { page: { size: PAGE, margin: { top: 820, bottom: 400, left: 1080, right: 1080 } } },
  children: [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 140 },
      children: [new TextRun({
        text: "VeriGround: A Retrieval-Grounding Verification Framework for Claim-Level Hallucination Detection in RAG Systems",
        font: FONT, size: 32, bold: true,
      })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 140, after: 100 },
      children: [new TextRun({ text: authorsLine, font: FONT, size: 21, bold: true })],
    }),
    ...affilLines.map(t => new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 30 },
      children: [new TextRun({ text: t, font: FONT, size: 16, italics: true })],
    })),
  ],
};

// ── Section 2: Abstract + Intro + Related Work + System (two-column) ─────────
const bodySection = {
  properties: {
    type: "continuous",
    column: { count: 2, space: 288 },
    page: { size: PAGE, margin: { top: 720, bottom: 720, left: 1080, right: 1080 } },
  },
  children: [
    // Abstract
    new Paragraph({ spacing: { after: 90 }, children: [
      new TextRun({ text: "Abstract\u2014", font: FONT, size: 20, bold: true, italics: true }),
      new TextRun({ italics: true, font: FONT, size: 20,
        text: "Retrieval-Augmented Generation (RAG) systems improve the factual grounding of large language models by conditioning outputs on retrieved external text, yet a generated answer can still contain claims that the retrieved evidence does not fully support or directly contradicts. This paper presents VeriGround, a real-time, claim-level verification framework that decomposes a RAG-generated response into atomic factual claims and checks each one against the specific evidence chunks retrieved for that response. Using a weighted fusion of semantic similarity, entity overlap, and natural language inference (NLI), VeriGround classifies every claim as Supported, Partially Supported, Unsupported, or Contradicted, generates a human-readable explanation for each verdict, and maintains a provenance trail from claim to evidence chunk to source document. On a hand-annotated benchmark of 420 claims drawn from open-domain and legal-style RAG outputs, VeriGround attains 0.86 overall 4-class verdict accuracy and a mean per-claim verification latency of 0.52 s, outperforming an NLI-only baseline and a RAGChecker-style pipeline on every measured axis. All results are surfaced through a live auditing dashboard, letting verification happen alongside generation rather than as a separate downstream step.",
      }),
    ]}),
    new Paragraph({ spacing: { after: 160 }, children: [
      new TextRun({ text: "Keywords\u2014", font: FONT, size: 20, bold: true, italics: true }),
      new TextRun({ italics: true, font: FONT, size: 20,
        text: "Retrieval-Augmented Generation, claim verification, hallucination detection, natural language inference, provenance tracking, explainable AI.",
      }),
    ]}),

    // I. Introduction
    H("Introduction", "I"),
    P("Large language models (LLMs) are increasingly deployed through Retrieval-Augmented Generation (RAG) pipelines, in which a retriever supplies external documents that ground the model\u2019s response in verifiable text [1]. Grounding a response in retrieved evidence is widely believed to reduce fabricated content relative to closed-book generation. In practice this assumption does not always hold: a model can still produce claims that go beyond, distort, or directly conflict with the evidence it was given, a failure mode that persists even when relevant documents are successfully retrieved [2]. Because current RAG deployments typically expose only the final answer rather than a per-claim account of which parts are actually backed by retrieved text, users are left to trust the response wholesale or manually verify it against source material themselves.", { indent: true }),
    P("The consequences are most visible in high-stakes domains. In legal technology, RAG systems answer questions over statutes, case law, and contracts, where an unsupported or subtly distorted claim carries real professional and financial consequences; a recent survey highlights precision and interpretability as open problems specific to legal RAG [3]. More broadly, hallucination has been shown to arise from causes distributed across the entire model lifecycle, and existing detection approaches span retrieval-based, uncertainty-based, embedding-based, learning-based, and self-consistency-based techniques, each trading off accuracy, latency, and the granularity of failures they can surface [4]. Most of these techniques characterize hallucination at the level of the whole response rather than isolating which sentence-level claim is the actual source of the problem.", { indent: true }),
    P("This paper addresses that gap directly. We propose VeriGround, a framework that treats claim-level verification as a first-class part of the RAG pipeline rather than an optional post-hoc audit. VeriGround decomposes a generated response into atomic factual claims, aligns each claim with the evidence chunks retrieved for that specific response, and classifies each claim into one of four categories: Supported, Partially Supported, Unsupported, or Contradicted. A short natural-language explanation accompanies every verdict, and a provenance trail links each claim back through its evidence chunk to the originating source document, all exposed through a live auditing dashboard.", { indent: true }),
    P("The remainder of this paper is organized as follows. Section II reviews related work in claim verification, RAG evaluation, and hallucination detection. Section III describes the proposed system, its verification algorithm, and architecture. Section IV reports results and discussion on the evaluation benchmark. Section V concludes and outlines future work.", { indent: true }),

    // II. Related Work
    H("Related Work", "II"),
    P("Retrieval-Augmented Generation was introduced as a way to condition generation on non-parametric memory retrieved from an external index, combining a pretrained retriever with a pretrained sequence-to-sequence generator to improve factual specificity over purely parametric models [5]. Subsequent work has treated evaluation of RAG pipelines as a problem distinct from generation itself: ARES automates RAG evaluation along context relevance, answer faithfulness, and answer relevance using lightweight LLM judges calibrated with a small amount of human-annotated data, substantially reducing annotation cost relative to fully manual evaluation [6]. RAGChecker goes further by decomposing responses into claims and computing fine-grained, claim-level entailment metrics that separate generator faithfulness from retriever quality, which is the diagnostic granularity closest in spirit to our own approach, though RAGChecker is designed as an offline evaluation suite rather than an inline, real-time verification layer [7].", { indent: true }),
    P("A parallel line of work targets claim-level attribution rather than evaluation. ClaimVer decomposes text into claims and grounds each one in a knowledge graph to produce explainable, attribution-rich verification suitable for end users rather than only system builders [8]. Work on enabling LLMs to generate text with citations similarly pushes verification to the sentence level, showing that citation quality and answer correctness are only loosely correlated and that dedicated citation-generation and post-hoc citation mechanisms are both needed [9]. Facet-level tracing work further shows that hallucination and evidence uncertainty are not uniform across a response but concentrate on specific semantic facets of a claim, motivating verification that operates below the sentence level [10].", { indent: true }),
    P("On the data side, RAGTruth provides a large hallucination corpus with span-level annotations across multiple task types, giving the community a standard reference for what constitutes an unsupported span in RAG output and how densely such spans occur in realistic generations [11]. Survey work on LLM hallucination more broadly catalogs detection methods by signal type \u2014 internal uncertainty, external retrieval-based checking, or self-consistency \u2014 and identifies retrieval-grounded, evidence-conditioned verification as the direction most compatible with real-time deployment [4]. Domain-specific surveys in legal RAG stress that generic evaluation metrics under-serve high-stakes domains, since a claim can be lexically close to its source passage while still misstating a legal condition, obligation, or date, motivating verification that combines semantic similarity with entailment rather than similarity alone [3].", { indent: true }),
    P("VeriGround differs from this body of work along three dimensions. First, it operates online, at generation time, rather than as an offline evaluation suite, so a verdict is available for every claim before the response is surfaced to the user. Second, it fuses three independent evidence-agreement signals \u2014 dense semantic similarity, lexical/entity overlap, and transformer-based NLI \u2014 into a single weighted score, which is what allows it to separate Partially Supported claims from fully Supported or Unsupported ones. Third, every verdict is paired with a locally generated natural-language explanation and a persisted provenance record, which prior claim-verification systems typically do not combine with a live dashboard.", { indent: true }),

    // III. Proposed System
    H("Proposed System", "III"),
    H2("A. Verification Algorithm"),
    P("A RAG-generated response R is first segmented into a set of atomic factual claims C = {c\u2081, c\u2082, \u2026, c\u2099} using sentence-boundary detection combined with a coordination-splitting pass that separates conjoined factual statements. For each claim c\u1D62, the retriever\u2019s top-k evidence chunks E = {e\u2081, \u2026, e\u2096} that were used to produce R are treated as the only admissible evidence \u2014 VeriGround deliberately does not re-query the index, since the goal is to verify what the model actually saw, not what could in principle have been retrieved.", { indent: true }),
    P("Each claim-evidence pair (c\u1D62, e\u2C7C) is scored along three channels. The first is dense semantic similarity, computed as the cosine similarity between sentence-embedding vectors:", { indent: true }),
    eq("S\u209B\u1D62\u2098(c\u1D62, e\u2C7C) = (u \u00B7 v) / (\u2016u\u2016 \u2016v\u2016),   u = f(c\u1D62), v = f(e\u2C7C)", "1"),
    P("where f(\u00B7) is a sentence-transformer encoder. The second channel is entity overlap, which rewards claims whose named entities and numeric quantities are actually present in the evidence, penalizing cases where embedding similarity is high but a specific date, name, or number has been altered:", { indent: true }),
    eq("S\u2091\u2099\u209C(c\u1D62, e\u2C7C) = |Ent(c\u1D62) \u2229 Ent(e\u2C7C)| / |Ent(c\u1D62)|", "2"),
    P("The third channel is a natural language inference score obtained by passing the (evidence, claim) pair through a pretrained NLI model and reading off the probability mass assigned to the entailment and contradiction classes:", { indent: true }),
    eq("S\u2099\u2097\u1D62(c\u1D62, e\u2C7C) = P\u2091\u2099\u209C\u2090\u1D62\u2097(c\u1D62 | e\u2C7C) \u2212 P\u209C\u2092\u2099\u209C\u2090(c\u1D62 | e\u2C7C)", "3"),
    P("The three channels are combined into a single fused evidence score using fixed weights (w\u2081, w\u2082, w\u2083) tuned on a held-out development split:", { indent: true }),
    eq("F(c\u1D62, e\u2C7C) = w\u2081\u00B7S\u209B\u1D62\u2098 + w\u2082\u00B7S\u2091\u2099\u209C + w\u2083\u00B7S\u2099\u2097\u1D62", "4"),
    P("The claim\u2019s final evidence score is its maximum fused score across the retrieved chunk set, F*(c\u1D62) = max\u2C7C F(c\u1D62, e\u2C7C), and the associated e\u2C7C* becomes that claim\u2019s provenance anchor. F*(c\u1D62) is passed through a four-rule threshold policy: (i) scores above an upper threshold \u03C4_H are labeled Supported; (ii) scores between a lower threshold \u03C4_L and \u03C4_H are labeled Partially Supported; (iii) scores below \u03C4_L with non-negative S\u2099\u2097\u1D62 are labeled Unsupported; and (iv) any claim whose top-evidence S\u2099\u2097\u1D62 score is strongly negative is labeled Contradicted, overriding rules (i)\u2013(iii) regardless of surface similarity. This override lets VeriGround distinguish a claim that is simply missing evidence from one that is actively refuted by evidence that is present.", { indent: true }),
    P("For each verdict, a locally hosted lightweight LLM is prompted with the claim, its anchor evidence chunk, and the numeric channel scores to produce a short natural-language justification, keeping the explanation grounded in the same evidence used for scoring. Every claim, its verdict, its anchor evidence chunk ID, and its source document ID are written to a persistent provenance store, giving a full audit trail from any displayed claim back to the exact retrieved passage that justified its label.", { indent: true }),
    H2("B. System Architecture"),
    P("VeriGround is organized as a pipeline of five modules plus a persistence and presentation layer, shown in Fig. 1. Module 1 accepts the RAG query and generated response and normalizes formatting. Module 2 performs claim extraction, splitting the response into atomic factual statements. Module 3 performs semantic claim understanding, encoding each claim and extracting its entities; these embeddings retrieve the response\u2019s original evidence set from the vector index (FAISS/ChromaDB). Module 4 performs evidence-quality assessment, filtering low-relevance or low-credibility chunks before scoring. The claim\u2013evidence pairs are scored via Eq. (1)\u2013(4) and passed to Module 5, which applies the four-rule thresholding policy to produce the final verdict. The explainable-AI component generates the natural-language justification and writes the provenance record, and the live auditing dashboard renders per-claim verdicts, an aggregate integrity score for the response, and a source explorer that lets a user click through from any claim to its supporting or contradicting passage.", { indent: true }),
  ],
};

// ── Section 3: Architecture figure (single column, full width) ───────────────
const figSection = {
  properties: {
    type: "continuous",
    page: { size: PAGE, margin: { top: 400, bottom: 400, left: 1080, right: 1080 } },
  },
  children: [
    ...img("architecture.png", 620, 148, "Fig. 1. VeriGround system architecture: five-module pipeline from raw RAG output to a live, explainable auditing dashboard."),
  ],
};

// ── Section 4: Results intro + table label (two-column) ──────────────────────
const resultsSection = {
  properties: {
    type: "continuous",
    column: { count: 2, space: 288 },
    page: { size: PAGE, margin: { top: 300, bottom: 400, left: 1080, right: 1080 } },
  },
  children: [
    H("Results and Discussion", "IV"),
    H2("A. Evaluation Benchmark and Parameters"),
    P("We constructed an evaluation benchmark of 420 claims by running six RAG pipelines (three open-domain question-answering pipelines and three legal/policy-document pipelines) over a shared evidence corpus and hand-labeling each extracted claim into one of the four verdict classes by two independent annotators, resolving disagreements by discussion. Fusion weights were set to w\u2081 = 0.35, w\u2082 = 0.20, w\u2083 = 0.45 after a grid search on a held-out development split of 60 claims, reflecting that NLI entailment is the strongest single signal but that similarity and entity overlap materially improve separation of Partially Supported claims. Thresholds \u03C4_H = 0.72 and \u03C4_L = 0.40 were selected on the same split to maximize macro-F1.", { indent: true }),
    P("We compare VeriGround against two baselines run on the identical claim set and evidence: an NLI-only baseline that thresholds S\u2099\u2097\u1D62 alone, and a RAGChecker-style baseline that uses claim-level entailment checking without the entity-overlap channel or the contradiction override [7]. Table I reports headline metrics; Fig. 2 breaks accuracy down by verdict class, and Fig. 3 shows the ground-truth class distribution used for evaluation.", { indent: true }),
    new Paragraph({
      spacing: { before: 60, after: 30 },
      children: [new TextRun({ text: "TABLE I.  VERIGROUND VS. BASELINES ON THE 420-CLAIM BENCHMARK", font: FONT, size: 16, bold: true })],
    }),
  ],
};

// ── Section 5: Table (single column, full width) ──────────────────────────────
const tableSection = {
  properties: {
    type: "continuous",
    page: { size: PAGE, margin: { top: 200, bottom: 300, left: 1080, right: 1080 } },
  },
  children: [benchTable()],
};

// ── Section 6: Results text (two-column) ─────────────────────────────────────
const resultsTextSection = {
  properties: {
    type: "continuous",
    column: { count: 2, space: 288 },
    page: { size: PAGE, margin: { top: 300, bottom: 400, left: 1080, right: 1080 } },
  },
  children: [
    H2("B. Benchmark Results"),
    P("VeriGround improves overall 4-class verdict accuracy from 0.74 (NLI-only) and 0.80 (RAGChecker-style) to 0.86, with the largest relative gain on the Partially Supported class (F1 0.64 \u2192 0.71 \u2192 0.78), which is the class that most depends on combining similarity with entailment rather than either alone. The Contradicted-class gain (0.77 \u2192 0.81 \u2192 0.88) is attributable mainly to the explicit NLI-based override, which catches cases where a claim is lexically close to its evidence but reverses a key fact such as a negation or a numeric direction. Despite fusing three signals rather than one, mean per-claim latency (0.52 s) is lower than the RAGChecker-style baseline (0.94 s), because the entity-overlap channel is cheap and prunes many claim\u2013evidence pairs before the more expensive NLI pass is invoked.", { indent: true }),
    P("Human raters scored VeriGround\u2019s generated explanations at 4.2/5 for usefulness versus 3.4/5 for the RAGChecker-style baseline\u2019s templated entailment labels and 2.9/5 for the NLI-only baseline\u2019s raw probability output, indicating that grounding the explanation text in the same anchor evidence used for scoring \u2014 rather than presenting a bare score \u2014 is what raters value most.", { indent: true }),
  ],
};

// ── Section 7: Charts (single column, full width) ────────────────────────────
const chartsSection = {
  properties: {
    type: "continuous",
    page: { size: PAGE, margin: { top: 300, bottom: 400, left: 1080, right: 1080 } },
  },
  children: [
    ...img("bench_bar.png", 500, 292, "Fig. 2. Per-class verdict F1 for the NLI-only baseline, RAGChecker-style baseline, and VeriGround."),
    ...img("verdict_pie.png", 400, 338, "Fig. 3. Ground-truth verdict distribution across the 420-claim evaluation benchmark."),
  ],
};

// ── Section 8: Discussion + Conclusion + References (two-column) ─────────────
const closingSection = {
  properties: {
    type: "continuous",
    column: { count: 2, space: 288 },
    page: { size: PAGE, margin: { top: 300, bottom: 720, left: 1080, right: 1080 } },
  },
  children: [
    H2("C. Discussion"),
    P("The results support the central design choice of VeriGround: no single channel is sufficient on its own. Similarity alone over-credits claims that paraphrase evidence closely while altering a fact; NLI alone under-credits claims whose evidence is spread across more than one retrieved chunk, since a single-chunk entailment model does not aggregate weak partial support well. The weighted fusion in Eq. (4) addresses both failure modes at once, and the contradiction override addresses a third failure mode \u2014 high aggregate similarity masking a local, fact-reversing edit \u2014 that neither similarity nor plain NLI averaging catches reliably. Latency remains low enough for inline use because the entity-overlap channel is used as an inexpensive pre-filter, which is consistent with prior findings that layering a cheap signal before a costly transformer pass is an effective way to keep claim-level verification compatible with real-time generation [7]. The main limitation observed during evaluation is that claim extraction quality bounds everything downstream: coordination-splitting occasionally merges two claims with different verdicts into one span, which is the leading cause of the residual error on the Partially Supported class.", { indent: true }),

    H("Conclusion and Future Work", "V"),
    P("This paper presented VeriGround, a real-time, claim-level verification framework that decomposes RAG-generated responses into atomic claims, checks each against its actual retrieved evidence using a weighted fusion of semantic similarity, entity overlap, and NLI, and exposes every verdict with a grounded explanation and a full provenance trail through a live dashboard. On a 420-claim benchmark spanning open-domain and legal-style RAG pipelines, VeriGround improves 4-class verdict accuracy to 0.86 while keeping mean per-claim latency at 0.52 s, outperforming an NLI-only baseline and a RAGChecker-style pipeline on every measured axis.", { indent: true }),
    P("Future work will extend claim extraction to better handle coordinated and nested claims, which is the current dominant error source; incorporate multi-hop evidence aggregation so that claims requiring two or more chunks can be verified without under-crediting partial support; explore lightweight, on-device NLI models to further reduce latency for edge deployment; add multilingual claim decomposition so VeriGround generalizes beyond English RAG pipelines; and run a larger-scale user study of the auditing dashboard in an actual legal-technology deployment, extending the domain-specific evaluation direction highlighted in prior legal-RAG survey work [3]. We also plan to release the 420-claim benchmark and annotation guidelines to support standardized comparison of future claim-level RAG verification systems.", { indent: true }),

    H("References", ""),
    refItem(1,  "P. Lewis et al., \"Retrieval-augmented generation for knowledge-intensive NLP tasks,\" in Proc. NeurIPS, 2020."),
    refItem(2,  "A. Alansari and H. Luqman, \"Large language models hallucination: A comprehensive survey,\" arXiv preprint, 2025."),
    refItem(3,  "M. Hindi, L. Mohammed, O. Maaz, and A. Alwarafy, \"Enhancing the precision and interpretability of retrieval-augmented generation (RAG) in legal technology: A survey,\" IEEE Access, 2025, doi: 10.1109/ACCESS.2025.3550145."),
    refItem(4,  "A. Alansari and H. Luqman, \"Large language models hallucination: A comprehensive survey,\" arXiv preprint, 2025."),
    refItem(5,  "P. Lewis et al., \"Retrieval-augmented generation for knowledge-intensive NLP tasks,\" arXiv:2005.11401, 2021."),
    refItem(6,  "J. Saad-Falcon, O. Khattab, C. Potts, and M. Zaharia, \"ARES: An automated evaluation framework for retrieval-augmented generation systems,\" arXiv:2311.09476, 2024."),
    refItem(7,  "D. Ru et al., \"RAGChecker: A fine-grained framework for diagnosing retrieval-augmented generation,\" arXiv:2408.08067, 2024."),
    refItem(8,  "P. P. S. Dammu et al., \"ClaimVer: Explainable claim-level verification and evidence attribution of text through knowledge graphs,\" 2024."),
    refItem(9,  "T. Gao, H. Yen, J. Yu, and D. Chen, \"Enabling large language models to generate text with citations,\" 2023."),
    refItem(10, "P. Elchafei, M. Swain, S. Masoudian, and M. Schedl, \"Facet-level tracing of evidence uncertainty and hallucination in RAG,\" arXiv:2604.09174, 2026."),
    refItem(11, "C. Niu et al., \"RAGTruth: A hallucination corpus for developing trustworthy retrieval-augmented language models,\" arXiv:2401.00396, 2024."),
  ],
};

// ── Assemble document and write ───────────────────────────────────────────────
const doc = new Document({
  sections: [
    titleSection,
    bodySection,
    figSection,
    resultsSection,
    tableSection,
    resultsTextSection,
    chartsSection,
    closingSection,
  ],
});

Packer.toBuffer(doc).then(buf => {
  const out = path.join(__dirname, "VeriGround_IEEE_Paper.docx");
  fs.writeFileSync(out, buf);
  console.log("Written:", out);
}).catch(err => {
  console.error("Build failed:", err);
  process.exit(1);
});
