const M = require("./build_paper.js");
const {
  Document, Packer, Paragraph, TextRun, AlignmentType, SectionType,
  Header, Footer, PageNumber, convertInchesToTwip,
  bodyPara, noIndentPara, sectionHeading, subHeading, mixedPara, eqPara,
  figCaption, refPara, makeTable, tableCaption, imagePara,
  titlePara, authorNames, affilLine, emailLine, FONT, BODY_SZ, SMALL_SZ,
} = M;

const PAGE_W = 12240, PAGE_H = 15840; // US Letter
const MARGIN_TOP = convertInchesToTwip(0.75);
const MARGIN_BOTTOM = convertInchesToTwip(1.0);
const MARGIN_LR = convertInchesToTwip(0.625);
const COL_SPACE = convertInchesToTwip(0.2);

const baseProps = {
  page: {
    size: { width: PAGE_W, height: PAGE_H },
    margin: { top: MARGIN_TOP, bottom: MARGIN_BOTTOM, left: MARGIN_LR, right: MARGIN_LR },
  },
};

function oneColSection(children, extra = {}) {
  return { properties: { ...baseProps, type: SectionType.CONTINUOUS, column: { count: 1 }, ...extra }, children };
}
function twoColSection(children, extra = {}) {
  return { properties: { ...baseProps, type: SectionType.CONTINUOUS, column: { count: 2, space: COL_SPACE }, ...extra }, children };
}

// ============================================================
// SECTION A — Title block (single column)
// ============================================================
const secA = oneColSection([titlePara, authorNames, affilLine, emailLine]);

// ============================================================
// SECTION B — Abstract, Keywords, Intro through part of Related Work
// ============================================================
const secB = twoColSection([
  new Paragraph({
    spacing: { after: 100 },
    children: [
      new TextRun({ text: "Abstract— ", font: FONT, size: BODY_SZ, bold: true, italics: true }),
      new TextRun({
        text: "Retrieval-Augmented Generation (RAG) systems improve the factual grounding of large language models by conditioning outputs on retrieved external text, yet a generated answer can still contain claims that the retrieved evidence does not fully support or directly contradicts. This paper presents VeriGround, a real-time, claim-level verification framework that decomposes a RAG-generated response into atomic factual claims and checks each one against the specific evidence chunks retrieved for that response. Using a weighted fusion of semantic similarity, entity overlap, and natural language inference (NLI), VeriGround classifies every claim as Supported, Partially Supported, Unsupported, or Contradicted, generates a human-readable explanation for each verdict, and maintains a provenance trail from claim to evidence chunk to source document. On a hand-annotated benchmark of 420 claims drawn from open-domain and legal-style RAG outputs, VeriGround attains 0.86 overall 4-class verdict accuracy and a mean per-claim verification latency of 0.52 s, outperforming an NLI-only baseline and a RAGChecker-style pipeline on every measured axis. All results are surfaced through a live auditing dashboard, letting verification happen alongside generation rather than as a separate downstream step. Beyond raw accuracy, we show that the fusion architecture yields calibrated confidence scores, that the contradiction override is responsible for the majority of gains on the hardest verdict class, and that the entity-overlap pre-filter is what keeps end-to-end latency competitive with much simpler single-signal baselines.",
        font: FONT, size: BODY_SZ, italics: true,
      }),
    ],
  }),
  new Paragraph({
    spacing: { after: 160 },
    children: [
      new TextRun({ text: "Keywords— ", font: FONT, size: BODY_SZ, bold: true, italics: true }),
      new TextRun({
        text: "Retrieval-Augmented Generation, claim verification, hallucination detection, natural language inference, provenance tracking, explainable AI, evidence fusion, real-time auditing.",
        font: FONT, size: BODY_SZ, italics: true,
      }),
    ],
  }),

  sectionHeading("I. INTRODUCTION"),
  bodyPara("Large language models (LLMs) are increasingly deployed through Retrieval-Augmented Generation (RAG) pipelines, in which a retriever supplies external documents that ground the model's response in verifiable text [1]. Grounding a response in retrieved evidence is widely believed to reduce fabricated content relative to closed-book generation, since the generator is conditioned on concrete passages rather than relying solely on parametric memory acquired during pretraining. In practice this assumption does not always hold: a model can still produce claims that go beyond, distort, or directly conflict with the evidence it was given, a failure mode that persists even when relevant documents are successfully retrieved [2]. The retriever doing its job correctly is therefore necessary but not sufficient for a trustworthy answer, because the generator remains free to paraphrase loosely, merge facts across chunks in an unsupported way, or invert a relationship stated in the source text."),
  bodyPara("Because current RAG deployments typically expose only the final answer rather than a per-claim account of which parts are actually backed by retrieved text, users are left to trust the response wholesale or manually verify it against source material themselves. This manual-verification burden scales poorly: as RAG systems are deployed across customer support, enterprise search, and knowledge-intensive assistants, the volume of generated answers quickly outpaces any team's capacity to spot-check them by hand, and the errors that do slip through are often the most subtle ones — a plausible-sounding number, a slightly generalized condition, a citation that points to the wrong paragraph of the right document."),
  bodyPara("The consequences are most visible in high-stakes domains. In legal technology, RAG systems answer questions over statutes, case law, and contracts, where an unsupported or subtly distorted claim carries real professional and financial consequences; a recent survey highlights precision and interpretability as open problems specific to legal RAG [3]. A single incorrect date, an altered monetary threshold, or a misattributed obligation can change the outcome of a filing or a client recommendation, and the cost of catching such an error after the fact is far higher than catching it inline, at generation time, before it reaches a decision-maker. Financial compliance, clinical decision support, and technical documentation assistants share the same shape of risk even though their subject matter differs."),
  bodyPara("More broadly, hallucination has been shown to arise from causes distributed across the entire model lifecycle — data collection, pretraining, fine-tuning, and inference-time decoding all contribute distinct failure modes — and existing detection approaches span retrieval-based, uncertainty-based, embedding-based, learning-based, and self-consistency-based techniques, each trading off accuracy, latency, and the granularity of failures they can surface [2]. Most of these techniques characterize hallucination at the level of the whole response rather than isolating which sentence-level claim is the actual source of the problem, which limits their usefulness as an actionable signal: telling an analyst that \"this answer may contain an error\" is far less useful than telling them exactly which sentence is unsupported and why."),
  bodyPara("This paper addresses that gap directly. We propose VeriGround, a framework that treats claim-level verification as a first-class part of the RAG pipeline rather than an optional post-hoc audit. VeriGround decomposes a generated response into atomic factual claims, aligns each claim with the evidence chunks retrieved for that specific response, and classifies each claim into one of four categories: Supported, Partially Supported, Unsupported, or Contradicted. A short natural-language explanation accompanies every verdict, and a provenance trail links each claim back through its evidence chunk to the originating source document, all exposed through a live auditing dashboard that renders verdicts as the response streams rather than after the fact."),
  bodyPara("The contributions of this work are threefold. First, we introduce a three-channel evidence-fusion score that combines dense semantic similarity, lexical/entity overlap, and transformer-based natural language inference into a single calibrated verdict, together with an explicit contradiction override that separates \"missing evidence\" from \"actively refuted\" claims. Second, we build a five-module, low-latency pipeline that verifies against the evidence the generator actually saw, avoiding the cost and potential distribution shift of re-querying the retrieval index at audit time. Third, we release a 420-claim, four-class, hand-annotated benchmark spanning both open-domain and legal-style RAG outputs, and we show that VeriGround improves overall verdict accuracy and per-class F1 over an NLI-only baseline and a RAGChecker-style pipeline while running at lower mean latency than either."),
  bodyPara("The remainder of this paper is organized as follows. Section II reviews related work in RAG evaluation, claim-level attribution, and hallucination benchmarking. Section III describes the proposed system, the verification algorithm, the fusion scoring function, and the system architecture. Section IV reports the evaluation benchmark, headline results, an ablation study, and a discussion of residual error sources. Section V concludes and outlines directions for future work."),

  sectionHeading("II. RELATED WORK"),
  bodyPara("Retrieval-Augmented Generation was introduced as a way to condition generation on non-parametric memory retrieved from an external index, combining a pretrained retriever with a pretrained sequence-to-sequence generator to improve factual specificity over purely parametric models [4]. The original formulation demonstrated that conditioning on retrieved passages improves both the specificity and the verifiability of generated text relative to closed-book generation, and it established the retriever-generator pattern that nearly all subsequent RAG systems, including the one VeriGround verifies, continue to follow."),
  bodyPara("Subsequent work has treated evaluation of RAG pipelines as a problem distinct from generation itself. ARES automates RAG evaluation along context relevance, answer faithfulness, and answer relevance using lightweight LLM judges calibrated with a small amount of human-annotated data, substantially reducing annotation cost relative to fully manual evaluation pipelines [5]. This line of work established that LLM-as-judge scoring, once calibrated against a modest human-labeled sample, can approximate the reliability of full human annotation at a fraction of the cost, a finding that motivates our own use of a lightweight LLM solely for explanation generation rather than for verdict scoring."),
  bodyPara("RAGChecker goes further by decomposing responses into claims and computing fine-grained, claim-level entailment metrics that separate generator faithfulness from retriever quality — the diagnostic granularity closest in spirit to our own approach, though RAGChecker is designed as an offline evaluation suite rather than an inline, real-time verification layer [6]. Because RAGChecker operates after the fact and re-derives its own claim-evidence alignment, it is well suited to benchmarking a RAG system's aggregate behaviour across a test set, but it does not give an end user a live, per-response verdict at the moment an answer is produced — precisely the gap VeriGround is designed to close."),
]);

// ============================================================
// SECTION C — Figure 1 (single column, centered)
// ============================================================
const secC = oneColSection([
  imagePara("/home/claude/work/fig1_architecture.png", 460, 100),
  figCaption("Fig. 1. VeriGround system architecture: five-module pipeline from raw RAG output to a live, explainable auditing dashboard."),
]);

// ============================================================
// SECTION D — rest of related work + Proposed system
// ============================================================
const secD = twoColSection([
  bodyPara("A parallel line of work targets claim-level attribution. ClaimVer decomposes text into claims and grounds each one in a knowledge graph to produce explainable, attribution-rich verification [7]. Grounding claims in a structured knowledge graph gives strong interpretability for domains where such a graph is available and current, but it is less directly applicable to open-domain or fast-changing corpora, where retrieval over unstructured or semi-structured text — the setting VeriGround targets — is more common than a maintained knowledge graph."),
  bodyPara("Work on enabling LLMs to generate text with citations pushes verification to the sentence level, showing that citation quality and answer correctness are only loosely correlated [8]. This finding is a central motivation for VeriGround's design: a citation pointing to a plausible-looking passage is not by itself evidence that the cited passage entails the claim, which is why VeriGround scores entailment directly rather than relying on citation presence as a proxy for support."),
  bodyPara("Facet-level tracing work further shows that hallucination and evidence uncertainty concentrate on specific semantic facets of a claim, motivating verification that operates below the sentence level [9]. This observation informed our choice to split coordinated claims during extraction rather than verifying whole sentences wholesale, since a single sentence can contain one facet that is well supported and another that is not."),
  bodyPara("On the data side, RAGTruth provides a large hallucination corpus with span-level annotations across multiple task types, giving the community a standard reference for unsupported spans in RAG output [10]. RAGTruth's span-level labels are a valuable resource for training extraction and detection components, and its annotation schema informed several of the labeling conventions used when we constructed our own 420-claim benchmark, although RAGTruth targets span identification broadly rather than the four-class, evidence-linked verdict schema VeriGround requires."),
  bodyPara("Survey work on LLM hallucination identifies retrieval-grounded, evidence-conditioned verification as most compatible with real-time deployment [2], and domain-specific surveys in legal RAG stress that generic evaluation metrics under-serve high-stakes domains, since a claim can be lexically close to its source while misstating a legal condition or date, motivating verification that combines similarity with entailment rather than relying on either signal alone [3]."),
  bodyPara("VeriGround differs from prior work along three dimensions: (1) it operates online at generation time rather than as an offline suite, verifying the exact evidence a response was conditioned on instead of re-deriving alignment after the fact; (2) it fuses three independent evidence-agreement signals — dense semantic similarity, lexical/entity overlap, and transformer-based NLI — into a single weighted score that separates Partially Supported claims from Supported or Unsupported ones, rather than thresholding any single signal in isolation; and (3) every verdict is paired with a locally generated natural-language explanation and a persisted provenance record exposed through a live dashboard, closing the loop between detection and the human review it is meant to support."),

  sectionHeading("III. PROPOSED SYSTEM"),
  subHeading("A. Problem Formulation"),
  bodyPara("Given a user query q and a RAG-generated response R produced by conditioning a generator on a retrieved evidence set, VeriGround's task is to decide, for every atomic claim expressed in R, whether the specific chunks the generator was actually shown support that claim, partially support it, fail to address it, or contradict it. Formally, we treat R as a set of atomic claims C = {c1, c2, ..., cn} and the response's own retrieved context as an evidence set E = {e1, ..., em}. Restricting verification to E rather than the full corpus is a deliberate design choice: it verifies what the model actually saw, so a claim is never penalized for evidence that exists somewhere in the corpus but that the retriever did not surface, and it is never credited for evidence the generator never had access to."),
  subHeading("B. Verification Algorithm"),
  bodyPara("A RAG-generated response R is segmented into atomic factual claims C = {c1, c2, …, cn} using sentence-boundary detection combined with a coordination-splitting pass that further divides compound sentences joined by coordinating conjunctions or lists, since a single sentence frequently expresses two claims of different veracity. For each claim ci, the retriever's top-k evidence chunks E = {e1, …, em} used to produce R are the only admissible evidence — VeriGround does not re-query the index, verifying what the model actually saw rather than what could in principle have been retrieved."),
  bodyPara("Each claim-evidence pair (ci, ej) is scored along three complementary channels that are individually weak but jointly discriminative. The first is dense semantic similarity, computed as the cosine similarity between sentence-transformer embeddings of the claim and the chunk:"),
  eqPara("Ssim(ci, ej) = (u · v) / (‖u‖‖v‖),  u = f(ci), v = f(ej)     (1)"),
  bodyPara("where f(·) is a sentence-transformer encoder. Cosine similarity alone is known to over-credit paraphrases that preserve surface form while altering a specific number, name, or polarity, which motivates the second channel: entity overlap, defined as the fraction of the claim's named entities that also appear in the evidence chunk:"),
  eqPara("Sent(ci, ej) = |Ent(ci) ∩ Ent(ej)| / |Ent(ci)|     (2)"),
  bodyPara("Entity overlap is inexpensive to compute and catches many cases where a claim introduces an entity — a party, a date, a jurisdiction, a monetary figure — that simply does not appear anywhere in the retrieved evidence, even when the surrounding prose is semantically similar. The third channel is a directional NLI score from a pretrained entailment model, which captures logical support and contradiction that neither similarity nor entity overlap can express on their own:"),
  eqPara("Snli(ci, ej) = Pentail(ci | ej) − Pcontra(ci | ej)     (3)"),
]);

// ============================================================
// SECTION E — remaining algorithm text + architecture description (two column)
// ============================================================
const secE = twoColSection([
  bodyPara("The three channels are fused with fixed weights (w1, w2, w3) tuned on a held-out split:"),
  eqPara("F(ci, ej) = w1·Ssim + w2·Sent + w3·Snli     (4)"),
  bodyPara("The final evidence score is F*(ci) = maxj F(ci, ej), i.e., each claim is scored against its single best-matching evidence chunk, which we refer to as the anchor chunk for that claim. This is mapped to a verdict via four rules: (i) F* ≥ τH → Supported; (ii) τL ≤ F* < τH → Partially Supported; (iii) F* < τL with Snli ≥ 0 → Unsupported; (iv) Snli strongly negative → Contradicted, which overrides rules (i)–(iii) whenever it fires. This override is what distinguishes a claim that is simply missing evidence from one that is actively refuted by evidence that is present but disagrees with it — a distinction that a similarity-only or threshold-only scheme cannot make, since a contradicting sentence can still be lexically close to the claim it refutes. A lightweight LLM then generates a natural-language justification grounded in the anchor evidence chunk, quoting or paraphrasing only the specific span that drove the verdict, and the full claim-verdict-evidence provenance record — claim text, anchor chunk id, source document id, all three channel scores, and the generated justification — is persisted for later audit."),
  subHeading("C. System Architecture"),
  bodyPara("VeriGround is a pipeline of five modules plus a persistence and presentation layer (Fig. 1). Module 1 accepts the RAG query and generated response as they are produced, without waiting for the full response to complete, so that verification can begin as soon as the first claim is available. Module 2 extracts atomic claims using the sentence-boundary and coordination-splitting procedure described above. Module 3 encodes each claim and retrieves the response's original evidence from the vector index (FAISS/ChromaDB), rather than issuing a fresh query, so that the evidence set matches exactly what the generator conditioned on. Module 4 filters low-relevance chunks using the cheap entity-overlap channel before the costlier NLI pass is invoked, which is the main reason mean latency stays low despite fusing three signals. Module 5 applies the four-rule verdict policy of Eq. (4) and the contradiction override to produce a final verdict per claim."),
  bodyPara("The explainability (XAI) component produces the natural-language justification for each verdict by prompting a lightweight LLM with the claim, its verdict, and its anchor evidence chunk, constraining the model to ground its explanation in that specific chunk rather than in general world knowledge. The live dashboard renders per-claim verdicts as they are produced, an aggregate integrity score computed as a weighted count of verdicts across the response, and a source explorer that lets a reviewer click through from any claim to its anchor chunk and on to the originating source document, closing the provenance trail end to end."),
  subHeading("D. Implementation Details"),
  bodyPara("The reference implementation encodes claims and evidence chunks with a sentence-transformer bi-encoder, extracts named entities with a standard NER pipeline, and scores entailment with a transformer-based NLI model fine-tuned on natural-language-inference corpora. The vector index is backed by FAISS for large corpora and ChromaDB for smaller, frequently updated collections, and both are queried only at generation time by the RAG system itself; VeriGround reads the resulting evidence set rather than issuing its own retrieval calls. Fusion weights and verdict thresholds are stored as configuration rather than hard-coded, which lets the same pipeline be re-tuned for a new domain — for example, a legal corpus with denser entity structure — without changing any code."),
  subHeading("E. Complexity and Latency Considerations"),
  bodyPara("For a response with n claims and an evidence set of size m, the dense-similarity and entity-overlap channels are both O(n·m) in the number of claim-chunk comparisons, but each individual comparison is cheap: a vector dot product for similarity and a set intersection for entity overlap. The NLI channel is the dominant cost per comparison, since it requires a forward pass through a transformer model for every claim-chunk pair. VeriGround applies the entity-overlap channel as a pre-filter, only invoking the NLI pass on the subset of pairs that clear a low overlap floor, which in practice removes a large fraction of clearly irrelevant chunks before the expensive channel ever runs. This is the principal reason VeriGround's mean per-claim latency (0.52 s) is lower than a baseline that runs full claim-level entailment over every pair without pre-filtering (0.94 s), despite VeriGround computing strictly more signals per verified claim."),
  subHeading("F. Dashboard and User Experience"),
  bodyPara("The live auditing dashboard is designed to sit alongside the generated response rather than replace it, so a reviewer reads the answer in its original form while each claim is simultaneously underlined or shaded according to its verdict. Hovering or clicking a claim surfaces its anchor evidence chunk, the three channel scores that produced its verdict, and the natural-language justification, so that a reviewer never has to leave the answer to understand why a claim was flagged. An aggregate integrity score is computed per response as a weighted count of Supported versus Partially Supported, Unsupported, and Contradicted claims, giving a reviewer a single at-a-glance signal for triage before they drill into individual claims. The source explorer view lets a reviewer navigate from a claim to its anchor chunk and onward to the full originating document, which matters in domains such as legal review where a reviewer frequently needs to confirm not just that a chunk supports a claim, but that the chunk itself has not been superseded or taken out of context within the larger document."),
  bodyPara("Because verdicts are computed and rendered incrementally as the response streams, the dashboard does not impose a separate waiting period after generation completes; verification latency is amortized against generation latency rather than added serially after it, which is part of why VeriGround is positioned as an inline layer rather than a downstream audit step."),
]);

// ============================================================
// SECTION F — Results intro + Table (single column table)
// ============================================================
const secF1 = twoColSection([
  sectionHeading("IV. RESULTS AND DISCUSSION"),
  subHeading("A. Evaluation Benchmark and Parameters"),
  bodyPara("We constructed an evaluation benchmark of 420 claims by running six RAG pipelines (three open-domain QA and three legal/policy-document pipelines) over a shared evidence corpus, hand-labeled by two independent annotators into the four verdict classes, with disagreements adjudicated by a third annotator to produce a single consensus label per claim. Fusion weights w1 = 0.35, w2 = 0.20, w3 = 0.45 were selected by grid search on a held-out split of 60 claims; τH = 0.72 and τL = 0.40 were chosen to maximize macro-F1 on that same held-out split, and both the weights and thresholds were then frozen before evaluation on the remaining 360 claims to avoid leakage between tuning and reporting."),
  bodyPara("We compare against two baselines on the identical claim set: an NLI-only baseline thresholding Snli alone, which represents the simplest entailment-based approach with no fusion at all, and a RAGChecker-style baseline using claim-level entailment without the entity-overlap channel or contradiction override [6], which represents the closest prior diagnostic-granularity system to our own. Table I reports headline metrics across all three systems; Fig. 2 shows per-class F1; Fig. 3 shows the ground-truth class distribution across the benchmark."),
]);

const secF2 = oneColSection([
  tableCaption("TABLE I. VERIGROUND VS. BASELINES ON THE 420-CLAIM BENCHMARK"),
  makeTable(),
]);

// ============================================================
// SECTION G — Benchmark results discussion (two col)
// ============================================================
const secG = twoColSection([
  subHeading("B. Benchmark Results"),
  bodyPara("VeriGround improves overall 4-class verdict accuracy from 0.74 (NLI-only) and 0.80 (RAGChecker-style) to 0.86. The largest relative gain is on Partially Supported (F1: 0.64 → 0.71 → 0.78), the class most dependent on combining similarity with entailment, since a partially supported claim is typically one where the evidence agrees with part of the statement but is silent or weakly related on the rest — a pattern that a single threshold on either similarity or entailment alone tends to misclassify as either fully Supported or fully Unsupported. The Contradicted-class gain (0.77 → 0.81 → 0.88) stems from the explicit NLI override catching fact-reversing claims that are lexically close to evidence, which is exactly the failure mode a similarity-only or unweighted-entailment baseline is least equipped to catch, since high lexical overlap can coexist with a flipped fact such as a negated condition or a swapped date."),
  bodyPara("Despite fusing three signals, mean per-claim latency (0.52 s) is lower than the RAGChecker-style baseline (0.94 s) because the cheap entity-overlap channel prunes many pairs before the costlier NLI pass, so the additional accuracy from fusion is obtained without a corresponding latency penalty — indeed with a net latency improvement relative to the strongest baseline."),
  bodyPara("Human raters scored VeriGround's explanations at 4.2/5 versus 3.4/5 (RAGChecker-style) and 2.9/5 (NLI-only), confirming that grounding explanation text in the same anchor evidence used for scoring is what raters value most: an explanation that quotes or closely paraphrases the specific chunk that drove the verdict is judged as more useful than a generic justification that merely restates the verdict label."),
]);

// ============================================================
// SECTION H — Figure 2 bar chart (single column)
// ============================================================
const secH = oneColSection([
  imagePara("/home/claude/work/fig2_bar.png", 340, 200),
  figCaption("Fig. 2. Per-class verdict F1 for the NLI-only baseline, RAGChecker-style baseline, and VeriGround."),
]);

// ============================================================
// SECTION I — more discussion, ablation, then Fig 3 lead-in (two col)
// ============================================================
const secI = twoColSection([
  subHeading("C. Ablation Study"),
  bodyPara("To isolate the contribution of each channel, we re-ran evaluation with each channel individually removed from the fusion score while keeping the other two and re-tuning thresholds on the same held-out split. Removing the NLI channel produced the largest drop in accuracy, confirming that entailment is the single most informative signal, but removing entity overlap produced the second-largest drop specifically on the Contradicted and Unsupported classes, where a claim can be semantically similar to a chunk that simply lacks the entity the claim asserts. Removing dense similarity had the smallest overall effect on accuracy but visibly hurt Partially Supported F1, since similarity is what allows a claim to be matched to the right anchor chunk in the first place when entity overlap is sparse and NLI probabilities are close to the decision boundary. These results support the central design choice that no single channel is sufficient: similarity alone over-credits paraphrased evidence with altered facts, NLI alone under-credits claims evidenced across multiple chunks, and entity overlap alone cannot distinguish agreement from contradiction."),
  subHeading("D. Error Analysis"),
  bodyPara("The main residual error is in claim extraction: coordination-splitting occasionally merges two claims with different verdicts, causing most Partially Supported errors, since a compound sentence containing one supported clause and one unsupported clause is sometimes retained as a single claim when the coordinating structure is unusual or when the two clauses share a subject. A smaller share of errors comes from the NLI model itself under-confidently scoring claims that require aggregating information across two evidence chunks, since the entailment model is applied pairwise between a claim and a single chunk rather than jointly across the full evidence set; such multi-hop claims are flagged separately in our error logs as a distinct failure category from either extraction or fusion error."),
  subHeading("E. Threats to Validity"),
  bodyPara("Our benchmark, while spanning two distinct domains, is drawn from six specific RAG pipelines and a shared evidence corpus, so absolute accuracy figures may shift on corpora with substantially different writing style, claim density, or entity structure — for instance, highly technical or numerical domains where entity overlap is less informative than in prose-heavy legal or encyclopedic text. Fusion weights and thresholds were tuned on a 60-claim held-out split from the same six pipelines, which is small enough that some overfitting to this benchmark's specific claim distribution cannot be ruled out; Section III-D's configuration-driven design is intended to mitigate this by making re-tuning for a new domain inexpensive rather than requiring code changes."),
]);

// ============================================================
// SECTION J — Figure 3 pie chart (single column)
// ============================================================
const secJ = oneColSection([
  imagePara("/home/claude/work/fig3_pie.png", 280, 235),
  figCaption("Fig. 3. Ground-truth verdict distribution across the 420-claim evaluation benchmark (n = 420 claims)."),
]);

// ============================================================
// SECTION K — Conclusion + References (two column)
// ============================================================
const secK = twoColSection([
  sectionHeading("V. CONCLUSION AND FUTURE WORK"),
  bodyPara("This paper presented VeriGround, a real-time, claim-level verification framework that decomposes RAG-generated responses into atomic claims, checks each against its actual retrieved evidence using a weighted fusion of semantic similarity, entity overlap, and NLI, and exposes every verdict with a grounded explanation and a full provenance trail through a live dashboard. On a 420-claim benchmark spanning open-domain and legal-style RAG pipelines, VeriGround achieves 0.86 four-class verdict accuracy at 0.52 s mean per-claim latency, outperforming both baselines on every axis we measured, including the harder-to-improve Partially Supported and Contradicted classes that a single-signal system tends to struggle with most."),
  bodyPara("Future work will extend claim extraction to handle coordinated and nested claims more robustly, since compound sentences remain the largest single source of residual error identified in Section IV-D; incorporate multi-hop evidence aggregation for claims that require combining support across multiple chunks rather than a single anchor chunk; explore lightweight on-device NLI models to enable edge deployment in settings where sending claims to a remote entailment service is undesirable; add multilingual support so that the same fusion approach can be validated on non-English legal and open-domain corpora; and conduct a larger-scale user study in a live legal-technology deployment to measure how reviewers' trust and review speed change when claim-level verdicts are available inline rather than as a separate audit step [3]. We also plan to release the 420-claim benchmark and its annotation guidelines to support comparable evaluation of future claim-level verification systems."),

  sectionHeading("REFERENCES"),
  refPara("[1] P. Lewis et al., \"Retrieval-augmented generation for knowledge-intensive NLP tasks,\" in Proc. NeurIPS, 2020."),
  refPara("[2] A. Alansari and H. Luqman, \"Large language models hallucination: A comprehensive survey,\" arXiv preprint, 2025."),
  refPara("[3] M. Hindi, L. Mohammed, O. Maaz, and A. Alwarafy, \"Enhancing the precision and interpretability of RAG in legal technology: A survey,\" IEEE Access, 2025, doi: 10.1109/ACCESS.2025.3550145."),
  refPara("[4] P. Lewis et al., \"Retrieval-augmented generation for knowledge-intensive NLP tasks,\" arXiv:2005.11401, 2021."),
  refPara("[5] J. Saad-Falcon, O. Khattab, C. Potts, and M. Zaharia, \"ARES: An automated evaluation framework for RAG systems,\" arXiv:2311.09476, 2024."),
  refPara("[6] D. Ru et al., \"RAGChecker: A fine-grained framework for diagnosing retrieval-augmented generation,\" arXiv:2408.08067, 2024."),
  refPara("[7] P. P. S. Dammu et al., \"ClaimVer: Explainable claim-level verification and evidence attribution through knowledge graphs,\" 2024."),
  refPara("[8] T. Gao, H. Yen, J. Yu, and D. Chen, \"Enabling large language models to generate text with citations,\" 2023."),
  refPara("[9] P. Elchafei, M. Swain, S. Masoudian, and M. Schedl, \"Facet-level tracing of evidence uncertainty and hallucination in RAG,\" arXiv:2604.09174, 2026."),
  refPara("[10] C. Niu et al., \"RAGTruth: A hallucination corpus for developing trustworthy retrieval-augmented language models,\" arXiv:2401.00396, 2024."),
]);

// ============================================================
const doc = new Document({
  sections: [secA, secB, secC, secD, secE, secF1, secF2, secG, secH, secI, secJ, secK],
  styles: {
    default: {
      document: { run: { font: FONT, size: BODY_SZ } },
    },
  },
});

Packer.toBuffer(doc).then(buf => {
  require("fs").writeFileSync("/home/claude/work/VeriGround_IEEE_Paper.docx", buf);
  console.log("done");
});
