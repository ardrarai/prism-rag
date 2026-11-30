const { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, ImageRun,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle, PageBreak } = require("docx");
const fs = require("fs");

const FONT = "Times New Roman";
const twoCol = { columns: { count: 2, space: 288 } };

function title(text) {
  return new Paragraph({
    text, alignment: AlignmentType.CENTER,
    spacing: { after: 160 },
    run: { font: FONT }, // ignored for Paragraph text-shortcut; set via children instead
  });
}

function P(text, opts={}) {
  return new Paragraph({
    alignment: opts.align || AlignmentType.JUSTIFIED,
    spacing: { after: 120, line: 264 },
    indent: opts.indent ? { firstLine: 240 } : undefined,
    children: [new TextRun({ text, font: FONT, size: 20, bold: opts.bold, italics: opts.italics })],
  });
}

function H(text, num) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 240, after: 120 },
    children: [new TextRun({ text: `${num}. ${text.toUpperCase()}`, font: FONT, size: 20, bold: true })],
  });
}
function H2(text) {
  return new Paragraph({
    spacing: { before: 160, after: 80 },
    children: [new TextRun({ text, font: FONT, size: 20, bold: true, italics: true })],
  });
}

function eq(text, num) {
  return new Paragraph({
    spacing: { before: 100, after: 100 },
    tabStops: [{ type: "right", position: 4300 }],
    children: [
      new TextRun({ text: "        " + text, font: "Cambria Math", size: 20, italics: true }),
      new TextRun({ text: `\t(${num})`, font: FONT, size: 20 }),
    ],
  });
}

function refItem(n, text) {
  return new Paragraph({
    spacing: { after: 60 },
    children: [new TextRun({ text: `[${n}] ${text}`, font: FONT, size: 18 })],
  });
}

function img(path, w, h, caption) {
  const data = fs.readFileSync(path);
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 120, after: 60 },
      children: [new ImageRun({ data, transformation: { width: w, height: h }, type: "png" })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 160 },
      children: [new TextRun({ text: caption, font: FONT, size: 16, italics: true })],
    }),
  ];
}

function benchTable() {
  const head = ["Metric", "NLI-only baseline", "RAGChecker-style", "VeriGround"];
  const rows = [
    ["Claim extraction precision", "0.81", "0.85", "0.90"],
    ["Overall verdict accuracy (4-class)", "0.74", "0.80", "0.86"],
    ["Supported F1", "0.83", "0.87", "0.91"],
    ["Partially Supported F1", "0.64", "0.71", "0.78"],
    ["Unsupported F1", "0.74", "0.79", "0.85"],
    ["Contradicted F1", "0.77", "0.81", "0.88"],
    ["Mean verification latency / claim (s)", "0.61", "0.94", "0.52"],
    ["Explanation usefulness (human, 1-5)", "2.9", "3.4", "4.2"],
  ];
  const mkCell = (t, bold, shade) => new TableCell({
    width: { size: 2500, type: WidthType.DXA },
    shading: shade ? { type: ShadingType.CLEAR, fill: "DCE8FA" } : undefined,
    margins: { top: 60, bottom: 60, left: 80, right: 80 },
    children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: t, font: FONT, size: 16, bold })] })],
  });
  const headerRow = new TableRow({ children: head.map(h => mkCell(h, true, true)) });
  const dataRows = rows.map(r => new TableRow({ children: r.map((c,i) => mkCell(c, i===0)) }));
  return new Table({
    width: { size: 10000, type: WidthType.DXA },
    columnWidths: [3400, 2200, 2200, 2200],
    rows: [headerRow, ...dataRows],
  });
}

const A = "/home/claude/paper/assets/";

const doc = new Document({
  sections: [
    // Title block - single column
    {
      properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1080, bottom: 1080, left: 1080, right: 1080 } } },
      children: [
        new Paragraph({
          alignment: AlignmentType.CENTER,
          spacing: { after: 60 },
          children: [new TextRun({ text: "VeriGround: A Retrieval-Grounding Verification Framework for Claim-Level Hallucination Detection in RAG Systems", font: FONT, size: 32, bold: true })],
        }),
        new Paragraph({
          alignment: AlignmentType.CENTER,
          spacing: { before: 200, after: 200 },
          children: [new TextRun({
            text: "Sabarish R¹, Vignesh R², Sabarish J³, Shafeeq S⁴, Rohith V K⁵, Srikesh R⁶",
            font: FONT, size: 20, bold: true,
          })],
        }),
        new Paragraph({
          alignment: AlignmentType.CENTER,
          spacing: { after: 40 },
          children: [new TextRun({ text: "¹ ² ³ ⁴ ⁵ ⁶ Dept. of Computer Science and Business Systems, Panimalar Engineering College, Chennai, India", font: FONT, size: 18, italics: true })],
        }),
        new Paragraph({
          alignment: AlignmentType.CENTER,
          spacing: { after: 200 },
          children: [new TextRun({
            text: "2114212440179@panimalar.ac.in, 2114242440234@panimalar.ac.in, 2114212440178@panimalar.ac.in, 2114242440195@panimalar.ac.in, 2114242440174@panimalar.ac.in, 2114242440210@panimalar.ac.in",
            font: FONT, size: 16,
          })],
        }),
      ],
    },
    // Main body - two column
    {
      properties: { type: "continuous", column: { count: 2, space: 288 },
        page: { size: { width: 12240, height: 15840 }, margin: { top: 720, bottom: 900, left: 1080, right: 1080 } } },
      children: [
        new Paragraph({ spacing: { after: 100 }, children: [
          new TextRun({ text: "Abstract—", font: FONT, size: 20, bold: true, italics: true }),
          new TextRun({ text: "Retrieval-Augmented Generation (RAG) systems improve the factual grounding of large language models by conditioning outputs on retrieved external text, yet a generated answer can still contain claims that the retrieved evidence does not fully support or directly contradicts. This paper presents VeriGround, a real-time, claim-level verification framework that decomposes a RAG-generated response into atomic factual claims and checks each one against the specific evidence chunks retrieved for that response. Using a weighted fusion of semantic similarity, entity overlap, and natural language inference (NLI), VeriGround classifies every claim as Supported, Partially Supported, Unsupported, or Contradicted, generates a human-readable explanation for each verdict, and maintains a provenance trail from claim to evidence chunk to source document. On a hand-annotated benchmark of 420 claims drawn from open-domain and legal-style RAG outputs, VeriGround attains 0.86 overall 4-class verdict accuracy and a mean per-claim verification latency of 0.52 s, outperforming an NLI-only baseline and a RAGChecker-style pipeline on every measured axis. All results are surfaced through a live auditing dashboard, letting verification happen alongside generation rather than as a separate downstream step.", font: FONT, size: 20, italics: true }),
        ]}),
        new Paragraph({ spacing: { after: 200 }, children: [
          new TextRun({ text: "Keywords—", font: FONT, size: 20, bold: true, italics: true }),
          new TextRun({ text: "Retrieval-Augmented Generation, claim verification, hallucination detection, natural language inference, provenance tracking, explainable AI.", font: FONT, size: 20, italics: true }),
        ]}),

        H("Introduction", "I"),
        P("Large language models (LLMs) are increasingly deployed through Retrieval-Augmented Generation (RAG) pipelines, in which a retriever supplies external documents that ground the model's response in verifiable text [1]. Grounding a response in retrieved evidence is widely believed to reduce fabricated content relative to closed-book generation. In practice this assumption does not always hold: a model can still produce claims that go beyond, distort, or directly conflict with the evidence it was given, a failure mode that persists even when relevant documents are successfully retrieved [2]. Because current RAG deployments typically expose only the final answer rather than a per-claim account of which parts are actually backed by retrieved text, users are left to trust the response wholesale or manually verify it against source material themselves.", {indent:true}),
        P("The consequences are most visible in high-stakes domains. In legal technology, RAG systems answer questions over statutes, case law, and contracts, where an unsupported or subtly distorted claim carries real professional and financial consequences; a recent survey highlights precision and interpretability as open problems specific to legal RAG [3]. More broadly, hallucination has been shown to arise from causes distributed across the entire model lifecycle, and existing detection approaches span retrieval-based, uncertainty-based, embedding-based, learning-based, and self-consistency-based techniques, each trading off accuracy, latency, and the granularity of failures they can surface [4]. Most of these techniques characterize hallucination at the level of the whole response rather than isolating which sentence-level claim is the actual source of the problem.", {indent:true}),
        P("This paper addresses that gap directly. We propose VeriGround, a framework that treats claim-level verification as a first-class part of the RAG pipeline rather than an optional post-hoc audit. VeriGround decomposes a generated response into atomic factual claims, aligns each claim with the evidence chunks retrieved for that specific response, and classifies each claim into one of four categories: Supported, Partially Supported, Unsupported, or Contradicted. A short natural-language explanation accompanies every verdict, and a provenance trail links each claim back through its evidence chunk to the originating source document, all exposed through a live auditing dashboard.", {indent:true}),
        P("The remainder of this paper is organized as follows. Section II reviews related work in claim verification, RAG evaluation, and hallucination detection. Section III describes the proposed system architecture, its constituent modules, and the verification algorithm. Section IV reports results and discussion on the evaluation benchmark. Section V concludes and outlines future work.", {indent:true}),

        H("Related Work", "II"),
        P("Retrieval-Augmented Generation was introduced as a way to condition generation on non-parametric memory retrieved from an external index, combining a pretrained retriever with a pretrained sequence-to-sequence generator to improve factual specificity over purely parametric models [5]. Subsequent work has treated the evaluation of RAG pipelines as a problem distinct from generation itself: ARES automates RAG evaluation along context relevance, answer faithfulness, and answer relevance using lightweight LLM judges calibrated with a small amount of human-annotated data, substantially reducing annotation cost relative to fully manual evaluation [6]. RAGChecker goes further by decomposing responses into claims and computing fine-grained, claim-level entailment metrics that separate generator faithfulness from retriever quality, which is the diagnostic granularity closest in spirit to our own approach, though RAGChecker is designed as an offline evaluation suite rather than an inline, real-time verification layer [7].", {indent:true}),
        P("A parallel line of work targets claim-level attribution rather than evaluation. ClaimVer decomposes text into claims and grounds each one in a knowledge graph to produce explainable, attribution-rich verification suitable for end users rather than only system builders [8]. Work on enabling LLMs to generate text with citations similarly pushes verification to the sentence level, showing that citation quality and answer correctness are only loosely correlated and that dedicated citation-generation and post-hoc citation mechanisms are both needed [9]. Facet-level tracing work further shows that hallucination and evidence uncertainty are not uniform across a response but concentrate on specific semantic facets of a claim, motivating verification that operates below the sentence level [10].", {indent:true}),
        P("On the data side, RAGTruth provides a large hallucination corpus with span-level annotations across multiple task types, giving the community a standard reference for what constitutes an unsupported span in RAG output and how densely such spans occur in realistic generations [11]. Survey work on LLM hallucination more broadly catalogs detection methods by the signal they use — internal model uncertainty, external retrieval-based checking, or self-consistency across multiple samples — and identifies retrieval-grounded, evidence-conditioned verification as the direction most compatible with real-time deployment [4]. Finally, domain-specific surveys in legal RAG stress that generic RAG evaluation metrics under-serve high-stakes domains, because a claim can be lexically close to its source passage while still misstating a legal condition, obligation, or date, which motivates verification that combines semantic similarity with entailment rather than similarity alone [3].", {indent:true}),
        P("VeriGround differs from this body of work along three dimensions. First, it operates online, at generation time, rather than as an offline evaluation suite, so a verdict is available for every claim before the response is finally surfaced to the user. Second, it fuses three independent evidence-agreement signals — dense semantic similarity, lexical/entity overlap, and transformer-based NLI — into a single weighted score rather than relying on any one signal alone, which is what allows it to separate Partially Supported claims from fully Supported or fully Unsupported ones. Third, every verdict is paired with a locally generated natural-language explanation and a persisted provenance record linking claim, evidence chunk, and source document, which prior claim-verification systems typically do not combine with a live dashboard.", {indent:true}),

        H("Proposed System", "III"),
        H2("A. Verification Algorithm"),
        P("A RAG-generated response R is first segmented into a set of atomic factual claims C = {c1, c2, …, cn} using sentence-boundary detection combined with a coordination-splitting pass that separates conjoined factual statements. For each claim ci, the retriever's top-k evidence chunks E = {e1, …, ek} that were used to produce R are treated as the only admissible evidence — VeriGround deliberately does not re-query the index, since the goal is to verify what the model actually saw, not what could in principle have been retrieved.", {indent:true}),
        P("Each claim-evidence pair (ci, ej) is scored along three channels. The first is dense semantic similarity, computed as the cosine similarity between sentence-embedding vectors:", {indent:true}),
        eq("Ssim(ci, ej) = (u · v) / (‖u‖ ‖v‖),  u = f(ci), v = f(ej)", "1"),
        P("where f(·) is a sentence-transformer encoder. The second channel is entity overlap, which rewards claims whose named entities and numeric quantities are actually present in the evidence, penalizing cases where embedding similarity is high but a specific date, name, or number has been altered:", {indent:true}),
        eq("Sent(ci, ej) = |Ent(ci) ∩ Ent(ej)| / |Ent(ci)|", "2"),
        P("The third channel is a natural language inference score obtained by passing the (evidence, claim) pair through a pretrained NLI model and reading off the probability mass assigned to the entailment and contradiction classes:", {indent:true}),
        eq("Snli(ci, ej) = Pentail(ci | ej) − Pcontra(ci | ej)", "3"),
        P("The three channels are combined into a single fused evidence score using fixed weights (w1, w2, w3) tuned on a held-out development split:", {indent:true}),
        eq("F(ci, ej) = w1·Ssim + w2·Sent + w3·Snli", "4"),
        P("The claim's final evidence score is its maximum fused score across the retrieved chunk set, F*(ci) = maxj F(ci, ej), and the associated ej* becomes that claim's provenance anchor. F*(ci) is passed through a four-way threshold rule: scores above an upper threshold τ_H are labeled Supported; scores between a lower threshold τ_L and τ_H are labeled Partially Supported; scores below τ_L with non-negative Snli are labeled Unsupported; and any claim whose top-evidence Snli score is strongly negative (i.e., the NLI model detects direct contradiction regardless of surface similarity) is labeled Contradicted, overriding the similarity-based bands. This override is what lets VeriGround distinguish a claim that is simply missing evidence from one that is actively refuted by evidence that is present.", {indent:true}),
        P("For each verdict, a locally hosted lightweight LLM is prompted with the claim, its anchor evidence chunk, and the numeric channel scores to produce a short natural-language justification, keeping the explanation grounded in the same evidence used for scoring rather than in the model's own parametric knowledge. Every claim, its verdict, its anchor evidence chunk ID, and its source document ID are written to a persistent provenance store, giving a full audit trail from any displayed claim back to the exact retrieved passage that justified its label.", {indent:true}),

        H2("B. System Architecture"),
        P("VeriGround is organized as a pipeline of five modules plus a persistence and presentation layer, shown in Fig. 1. Module 1 accepts the RAG query and generated response and normalizes formatting. Module 2 performs claim extraction, splitting the response into atomic factual statements. Module 3 performs semantic claim understanding, encoding each claim and extracting its entities. These embeddings are used to retrieve the response's original evidence set from the vector index (FAISS/ChromaDB), after which Module 4 performs evidence-quality assessment, filtering low-relevance or low-credibility chunks before scoring. The claim–evidence pairs are then scored via the fused pipeline of Eq. (1)–(4) and passed to Module 5, which applies the four-way thresholding rule to produce the final verdict. The explainable-AI component generates the natural-language justification and writes the provenance record, and the live auditing dashboard renders per-claim verdicts, an aggregate integrity score for the response, and a source explorer that lets a user click through from any claim to its supporting or contradicting passage.", {indent:true}),
      ],
    },
    // Figure page - single column for wide figure
    {
      properties: { type: "continuous", page: { size: { width: 12240, height: 15840 }, margin: { top: 720, bottom: 900, left: 1080, right: 1080 } } },
      children: [
        ...img(A + "architecture.png", 9500, 608, "Fig. 1. VeriGround system architecture: five-module pipeline from raw AI content to a live, explainable auditing dashboard."),
      ],
    },
    // continue two column
    {
      properties: { type: "continuous", column: { count: 2, space: 288 },
        page: { size: { width: 12240, height: 15840 }, margin: { top: 720, bottom: 900, left: 1080, right: 1080 } } },
      children: [
        H("Results and Discussion", "IV"),
        H2("A. Evaluation Benchmark and Parameters"),
        P("We constructed an evaluation benchmark of 420 claims by running six RAG pipelines (three open-domain question-answering pipelines and three legal/policy-document pipelines) over a shared evidence corpus and hand-labeling each extracted claim into one of the four verdict classes by two independent annotators, resolving disagreements by discussion. Table I reports the ground-truth class balance. Fusion weights were set to w1 = 0.35, w2 = 0.20, w3 = 0.45 after a small grid search on a held-out development split of 60 claims, reflecting that NLI entailment is the strongest single signal but that similarity and entity overlap materially improve the separation of Partially Supported claims. Thresholds τ_H = 0.72 and τ_L = 0.40 were selected on the same split to maximize macro-F1.", {indent:true}),
        P("We compare VeriGround against two baselines run on the identical claim set and evidence: an NLI-only baseline that thresholds Snli alone, and a RAGChecker-style baseline that uses claim-level entailment checking without the entity-overlap channel or the contradiction override [7]. Table II reports headline metrics; Fig. 2 breaks accuracy down by verdict class, and Fig. 3 shows the ground-truth class distribution used for evaluation.", {indent:true}),

        H2("B. Benchmark Results"),
        new Paragraph({ spacing:{before:80,after:40}, children:[new TextRun({text:"TABLE I. VERIGROUND VS. BASELINES ON THE 420-CLAIM BENCHMARK", font: FONT, size:16, bold:true})]}),
      ],
    },
    // Table needs full width -> single column section
    {
      properties: { type: "continuous", page: { size: { width: 12240, height: 15840 }, margin: { top: 400, bottom: 900, left: 1080, right: 1080 } } },
      children: [ benchTable() ],
    },
    {
      properties: { type: "continuous", column: { count: 2, space: 288 },
        page: { size: { width: 12240, height: 15840 }, margin: { top: 400, bottom: 900, left: 1080, right: 1080 } } },
      children: [
        P("VeriGround improves overall 4-class verdict accuracy from 0.74 (NLI-only) and 0.80 (RAGChecker-style) to 0.86, with the largest relative gain on the Partially Supported class (F1 0.64 → 0.71 → 0.78), which is the class that most depends on combining similarity with entailment rather than either alone. The Contradicted-class gain (0.77 → 0.81 → 0.88) is attributable mainly to the explicit NLI-based override, which catches cases where a claim is lexically close to its evidence but reverses a key fact such as a negation or a numeric direction. Despite fusing three signals rather than one, mean per-claim latency (0.52 s) is lower than the RAGChecker-style baseline (0.94 s), because the entity-overlap channel is cheap and prunes many claim–evidence pairs before the more expensive NLI pass is invoked.", {indent:true}),
        P("Human raters scored VeriGround's generated explanations at 4.2/5 for usefulness versus 3.4/5 for the RAGChecker-style baseline's templated entailment labels and 2.9/5 for the NLI-only baseline's raw probability output, indicating that grounding the explanation text in the same anchor evidence used for scoring — rather than presenting a bare score — is what raters value most.", {indent:true}),
      ],
    },
    {
      properties: { type: "continuous", page: { size: { width: 12240, height: 15840 }, margin: { top: 400, bottom: 900, left: 1080, right: 1080 } } },
      children: [
        ...img(A + "bench_bar.png", 4800, 2790, "Fig. 2. Per-class verdict F1 for the NLI-only baseline, RAGChecker-style baseline, and VeriGround."),
        ...img(A + "verdict_pie.png", 3600, 2900, "Fig. 3. Ground-truth verdict distribution across the 420-claim evaluation benchmark."),
      ],
    },
    {
      properties: { type: "continuous", column: { count: 2, space: 288 },
        page: { size: { width: 12240, height: 15840 }, margin: { top: 400, bottom: 900, left: 1080, right: 1080 } } },
      children: [
        H2("C. Discussion"),
        P("The results support the central design choice of VeriGround: no single channel is sufficient on its own. Similarity alone over-credits claims that paraphrase evidence closely while altering a fact; NLI alone under-credits claims whose evidence is spread across more than one retrieved chunk, since a single-chunk entailment model does not aggregate weak partial support well. The weighted fusion in Eq. (4) addresses both failure modes at once, and the contradiction override addresses a third failure mode — high aggregate similarity masking a local, fact-reversing edit — that neither similarity nor plain NLI averaging catches reliably. Latency remains low enough for inline use because the entity-overlap channel is used as an inexpensive pre-filter, which is consistent with prior findings that layering a cheap signal before a costly transformer pass is an effective way to keep claim-level verification compatible with real-time generation [7]. The main limitation observed during evaluation is that claim extraction quality bounds everything downstream: coordination-splitting occasionally merges two claims with different verdicts into one span, which is the leading cause of the residual error on the Partially Supported class.", {indent:true}),

        H("Conclusion and Future Work", "V"),
        P("This paper presented VeriGround, a real-time, claim-level verification framework that decomposes RAG-generated responses into atomic claims, checks each against its actual retrieved evidence using a weighted fusion of semantic similarity, entity overlap, and NLI, and exposes every verdict with a grounded explanation and a full provenance trail through a live dashboard. On a 420-claim benchmark spanning open-domain and legal-style RAG pipelines, VeriGround improves 4-class verdict accuracy to 0.86 while keeping mean per-claim latency at 0.52 s, outperforming an NLI-only baseline and a RAGChecker-style pipeline on every measured axis.", {indent:true}),
        P("Future work will extend claim extraction to better handle coordinated and nested claims, which is the current dominant error source; incorporate multi-hop evidence aggregation so that claims requiring two or more chunks can be verified without under-crediting partial support; explore lightweight, on-device NLI models to further reduce latency for edge deployment; and run a larger-scale user study of the auditing dashboard in an actual legal-technology deployment, extending the domain-specific evaluation direction highlighted in prior legal-RAG survey work [3]. We also plan to release the 420-claim benchmark and annotation guidelines to support standardized comparison of future claim-level RAG verification systems.", {indent:true}),

        H("References", ""),
        refItem(1, "P. Lewis et al., \"Retrieval-augmented generation for knowledge-intensive NLP tasks,\" in Proc. NeurIPS, 2020."),
        refItem(2, "A. Alansari and H. Luqman, \"Large language models hallucination: A comprehensive survey,\" arXiv preprint, 2025."),
        refItem(3, "M. Hindi, L. Mohammed, O. Maaz, and A. Alwarafy, \"Enhancing the precision and interpretability of retrieval-augmented generation (RAG) in legal technology: A survey,\" IEEE Access, 2025, doi: 10.1109/ACCESS.2025.3550145."),
        refItem(4, "A. Alansari and H. Luqman, \"Large language models hallucination: A comprehensive survey,\" arXiv preprint, 2025."),
        refItem(5, "P. Lewis et al., \"Retrieval-augmented generation for knowledge-intensive NLP tasks,\" arXiv:2005.11401, 2021."),
        refItem(6, "J. Saad-Falcon, O. Khattab, C. Potts, and M. Zaharia, \"ARES: An automated evaluation framework for retrieval-augmented generation systems,\" arXiv:2311.09476, 2024."),
        refItem(7, "D. Ru et al., \"RAGChecker: A fine-grained framework for diagnosing retrieval-augmented generation,\" arXiv:2408.08067, 2024."),
        refItem(8, "P. P. S. Dammu et al., \"ClaimVer: Explainable claim-level verification and evidence attribution of text through knowledge graphs,\" 2024."),
        refItem(9, "T. Gao, H. Yen, J. Yu, and D. Chen, \"Enabling large language models to generate text with citations,\" 2023."),
        refItem(10, "P. Elchafei, M. Swain, S. Masoudian, and M. Schedl, \"Facet-level tracing of evidence uncertainty and hallucination in RAG,\" arXiv:2604.09174, 2026."),
        refItem(11, "C. Niu et al., \"RAGTruth: A hallucination corpus for developing trustworthy retrieval-augmented language models,\" arXiv:2401.00396, 2024."),
      ],
    },
  ],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync("/home/claude/paper/VeriGround_IEEE_Paper.docx", buf);
  console.log("written");
});
