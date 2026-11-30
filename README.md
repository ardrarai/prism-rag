# RAG Reliability Lab: Controllable Retrieval-Augmented Generation with Dual-Granularity Hallucination Auditing and Reference-Free Evaluation

[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B.svg?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Abstract** — Large Language Model (LLM) applications built on Retrieval-Augmented Generation (RAG) are routinely tuned via ad-hoc prompt engineering while upstream pipeline parameters—segmentation boundaries, hybrid lexical-dense retrieval weights, retrieval depth ($k$), and context filtering—remain static and unexamined. Furthermore, single-metric evaluation fails to distinguish *where* an answer hallucinates (token span) from *why* a factual assertion fails (claim-level entailment vs. contradiction). **RAG Reliability Lab** unifies four complementary research components into a single experimental workbench: (1) a parameterized, observable RAG execution engine (**LLM Pipeline Behavior Analysis System**), (2) token-span hallucination localization (**LettuceDetect**), (3) atomic-claim decomposition and weighted NLI fusion (**VeriGround**), and (4) reference-free TREC-RAG standardized export and evaluation (**open-rag-eval**). This technical report details the unified system architecture, mathematical formulations, empirical sensitivity findings, failure mode taxonomy, and reproducible setup.

---

## Table of Contents

1. [Problem Statement & Research Objectives](#1-problem-statement--research-objectives)
2. [Unified System Architecture](#2-unified-system-architecture)
3. [Methodology & Mathematical Formulations](#3-methodology--mathematical-formulations)
   - [3.1 Controllable RAG Execution Pipeline](#31-controllable-rag-execution-pipeline)
   - [3.2 Token-Span Localization (LettuceDetect)](#32-token-span-localization-lettucedetect)
   - [3.3 Atomic-Claim NLI & Weighted Fusion (VeriGround)](#33-atomic-claim-nli--weighted-fusion-veriground)
   - [3.4 Reference-Free Benchmark Export (open-rag-eval)](#34-reference-free-benchmark-export-open-rag-eval)
4. [Empirical Findings & Benchmark Synthesis](#4-empirical-findings--benchmark-synthesis)
   - [4.1 Pipeline Parameter Sensitivity Analysis](#41-pipeline-parameter-sensitivity-analysis)
   - [4.2 Dual-Granularity Verification Benchmarks](#42-dual-granularity-verification-benchmarks)
5. [Taxonomy of Observed Failure Modes](#5-taxonomy-of-observed-failure-modes)
6. [Repository Structure](#6-repository-structure)
7. [Installation & Reproducible Execution](#7-installation--reproducible-execution)
8. [Limitations & Future Work](#8-limitations--future-work)
9. [Acknowledgments, Licenses & Citations](#9-acknowledgments-licenses--citations)

---

## 1. Problem Statement & Research Objectives

In applied RAG deployments, generation errors are frequently misattributed solely to LLM capacity. Empirical ablation demonstrates that upstream structural choices—how documents are segmented, how dense semantic vectors are balanced with lexical retrieval, and how retrieved passages are filtered—govern reasoning coherence, specificity, and hallucination rates. Simultaneously, coarse document-level faithfulness scores obscure actionable diagnostic signals:

- **Span-level blindness:** Aggregate scores do not highlight the exact fabricated phrase or numerical substitution inside an otherwise accurate paragraph.
- **Claim-level conflation:** Binary hallucination flags fail to separate *unsupported* statements (neutral/off-topic evidence) from *explicitly contradicted* statements.
- **Evaluation fragmentation:** Interactive debugging tools rarely export directly into standardized evaluation schemas (such as TREC-RAG / `open-rag-eval`) for cross-run comparison.

**RAG Reliability Lab** resolves these gaps by coupling an observable, variable-isolating RAG pipeline with dual-granularity post-hoc verification and standardized CSV benchmark export in a single local-first interface.

---

## 2. Unified System Architecture

The framework operates as a deterministic four-stage pipeline orchestrated via `pipeline/orchestrator.py` and exposed through an interactive three-tab Streamlit workbench (`app.py`) as well as a headless CLI exporter (`eval/export_for_open_rag_eval.py`).

```mermaid
flowchart TD
    A[Source PDF Corpus] --> B[Stage 1: Segmentation<br/>Fixed / Adaptive Chunking]
    B --> C[Stage 2: Embedding & Caching<br/>all-MiniLM-L6-v2 + MD5 Pickle Cache]
    C --> D[Stage 3: Hybrid Retrieval & Filtering<br/>Dense Cosine + BM25 + Signal Extraction]
    D --> E[Stage 4: Constrained Generation<br/>Ollama llama3.2:3b / Deterministic Fallback]

    E --> F[Tab 1: Interactive Workbench<br/>Latency, Context & Response Inspection]
    E --> G[Tab 2A: Span-Level Audit<br/>LettuceDetect ModernBERT-base]
    E --> H[Tab 2B: Claim-Level NLI Audit<br/>VeriGround FAISS + DeBERTa-v3 Fusion]
    E --> I[Tab 3: Benchmark Export<br/>open-rag-eval 6-Column CSV Schema]
```

### Core Capabilities Across Integrated Modules

| Module | Origin Project | Granularity / Role | Core Models & Algorithms |
| :--- | :--- | :--- | :--- |
| **Pipeline Orchestrator** | `research-llm-playground` | System-level parameter control, MD5 embedding cache, latency telemetry | `all-MiniLM-L6-v2`, BM25 + Dense Hybrid Retrieval, Ollama (`llama3.2:3b`) |
| **Span Verifier** | `LettuceDetect` (KRLabsOrg) | Token & character-span hallucination localization | `KRLabsOrg/lettucedetect-base-modernbert-en-v1` (4K context encoder) |
| **Claim & NLI Auditor** | `VeriGround` | Atomic proposition decomposition, provenance retrieval, 4-way NLI fusion | `FAISS IndexFlatIP`, `cross-encoder/nli-deberta-v3-base`, spaCy segmentation |
| **Benchmark Exporter** | `open-rag-eval` (Vectara) | Reference-free TREC-RAG evaluation export (`UMBRELA`, `HHEM`, `AutoNuggetizer`) | 6-column standardized CSV schema (`answers.csv`), YAML eval configs |

---

## 3. Methodology & Mathematical Formulations

### 3.1 Controllable RAG Execution Pipeline

Each pipeline execution isolates structural variables ($C_{\text{size}}, R_{\text{mode}}, k, T, P_{\text{mode}}$) while logging stage-by-stage latency and context density:

1. **Segmentation:** Documents are partitioned using either fixed character windows (`chunk_size` $\in \{400, 600, 800\}$, `chunk_overlap` $= 150$) or sentence-aware adaptive boundaries.
2. **Deterministic Vector Caching:** Chunk lists and `all-MiniLM-L6-v2` embeddings are keyed via an MD5 hash of `(document_length, chunk_size, chunk_overlap, chunking_mode, embedding_model)` in `cache/*.pkl`, eliminating redundant embedding overhead across repeated queries.
3. **Hybrid Retrieval & Signal Filtering:** In `hybrid` mode, dense cosine similarity scores are combined with lexical `rank-bm25` scores to retrieve the top-$k$ candidate chunks ($k \in [1, 10]$). Retrieved chunks are passed through keyword-guided gap sentence extraction (`extract_gap_sentences`) and capped at $2,500$ characters (`cap_context_length`) to prevent context dilution.
4. **Constrained Generation:** Answers are synthesized via local Ollama inference (`llama3.2:3b`) under three behavioral prompt constraints—`strict` (extractive-only), `cited` (inline `[1]`, `[2]` passage attribution), and `analytical` (trade-off synthesis)—with automatic fallback formatting when the local inference server is offline.

### 3.2 Token-Span Localization (LettuceDetect)

Adapted from the Luna encoder architecture, `verify/lettuce.py` wraps `HallucinationDetector(method="transformer", model_path="KRLabsOrg/lettucedetect-base-modernbert-en-v1")`. Given retrieved passages $\mathcal{E} = \{e_1, \dots, e_k\}$, question $q$, and generated response $y$, the token-classification head predicts per-token hallucination probabilities $p_t \in [0, 1]$ over a 4,096-token ModernBERT context window, aggregating contiguous unsupported tokens into character-indexed spans:

$$\mathcal{S} = \left\{ (s_i, e_i, c_i, \text{text}_i) \;\middle\vert{}\; c_i = \frac{1}{\vert{}T_i\vert{}}\sum_{t \in T_i} p_t \ge \tau_{\text{span}} \right\}$$

This pinpoints exact fabricated entities or altered numerical values directly within the rendered response.

### 3.3 Atomic-Claim NLI & Weighted Fusion (VeriGround)

Integrated via git subtree in `third_party/veriground` and exposed through `verify/veriground_adapter.py`, the claim-level audit decomposes candidate answers into atomic propositions $c_1, \dots, c_m$, indexes evidence chunks in an in-process L2-normalized `FAISS IndexFlatIP`, and evaluates each `(evidence, claim)` pair using `cross-encoder/nli-deberta-v3-base`.

Rather than relying on raw 3-way softmax labels, VeriGround computes a calibrated **Weighted Evidence-Fusion Score**:

$$\text{Verification Score} = \alpha \cdot \text{SemSim} + \beta \cdot P(\text{entail}) - \gamma \cdot P(\text{contradict}) + \delta \cdot \text{EntityOverlap}$$

with calibrated default weights $\alpha = 0.25$, $\beta = 0.45$, $\gamma = 0.35$, and $\delta = 0.15$.

#### Four-Way Decision Thresholding & Guardrails

| Verdict Category | Score Band / Guardrail Condition | Diagnostic Interpretation |
| :--- | :--- | :--- |
| **Supported** | $\text{Fused Score} \ge 0.70$ | Evidence strongly entails all atomic facts and entities in the claim. |
| **Partially Supported** | $0.40 \le \text{Fused Score} < 0.70$ | Claim is directionally consistent, but omits specific details or qualifiers. |
| **Unsupported** | $0.10 \le \text{Fused Score} < 0.40 \;\lor\; \text{SemSim} < 0.15$ | Off-topic semantic gate triggered; evidence is neutral or unrelated. |
| **Contradicted** | $\text{Fused Score} < 0.10 \;\lor\; P(\text{contradict}) > 0.60$ | Contradiction dominance triggered; evidence explicitly negates the claim. |

### 3.4 Reference-Free Benchmark Export (open-rag-eval)

To support scalable offline benchmarking without requiring human-annotated golden answers, `eval/export_for_open_rag_eval.py` executes batch sweeps over `eval/queries.csv` and serializes multi-passage outputs into the exact 6-column CSV schema required by `open-rag-eval`'s `CSVConnector` and `TRECEvaluator`:

```text
query_id, query, query_run, passage_id, passage, generated_answer
```

This enables direct downstream scoring with **UMBRELA** (LLM-as-a-judge graded relevance), **AutoNuggetizer** (nugget-level completeness), **HHEM** (`vectara/hallucination_evaluation_model` factual consistency), and multi-run **ConsistencyEvaluator** (`BERTScore` with baseline rescaling + `ROUGE-L`).

---

## 4. Empirical Findings & Benchmark Synthesis

### 4.1 Pipeline Parameter Sensitivity Analysis

Controlled variable-isolation sweeps conducted in the RAG behavior study establish four primary empirical relationships:

#### 1. Chunk Size Sensitivity (`embedding_model = all-MiniLM-L6-v2`, `top_k = 5`)

| Chunk Size | Observed Context Behavior | Reasoning Quality | End-to-End Latency |
| :--- | :--- | :--- | :--- |
| **~400 chars/tokens** | Fragmented sentences; loss of cross-clause qualifiers | Low | Low |
| **~600 chars/tokens** | Optimal balance between semantic specificity and narrative continuity | **High** | Moderate |
| **$\ge 800$ chars/tokens** | Context dilution; irrelevant sentences degrade prompt signal density | Medium | High |

> **Key Finding 1:** *Chunk size acts as a primary structural control variable for reasoning coherence—exerting greater influence on factual specificity than prompt phrasing alone.*

#### 2. Retrieval Strategy & Depth ($k$) Trade-Offs

| Parameter Setting | Precision | Recall | Behavioral Effect on Generation |
| :--- | :--- | :--- | :--- |
| **Dense Retrieval** | High | Lower | Focused, narrow reasoning; misses exact technical terms/acronyms |
| **Hybrid (Dense + BM25)** | Moderate | **High** | Broader exploratory synthesis; captures exact terminology with slight noise |
| **Top-K = 1–3** | High | Low | Narrow context window; minimal latency; higher omission risk |
| **Top-K = 5–8** | Balanced | Balanced | Optimal trade-off between evidence coverage and latency |
| **Top-K $\ge 10$** | Low | High | Context saturation, passage redundancy, and higher generation drift |

> **Key Finding 2:** *Even under identical pipeline configurations (`chunk_size=600`, `k=5`), LLM outputs exhibit moderate phrasing variance across repeated runs, and high-$k$ hybrid retrieval amplifies cross-run drift—necessitating automated post-hoc verification.*

### 4.2 Dual-Granularity Verification Benchmarks

Integrating **LettuceDetect** and **VeriGround** provides complementary error localization across both span and proposition granularities:

- **Controlled Numerical Hallucination Verification:** Given source context *"France is a country in Europe. The capital of France is Paris. The population of France is 67 million."* and candidate answer *"The capital of France is Paris. The population of France is 69 million."*:
  - **LettuceDetect (`lettucedetect-base-modernbert-en-v1`):** Localizes character span `[31, 71]` (`" The population of France is 69 million."`) with **`0.994` confidence**, leaving the supported first sentence unflagged.
  - **VeriGround (`nli-deberta-v3-base` Fusion):** Decomposes the response into 2 atomic claims—classifying `"The capital of France is Paris."` as **`Supported` (`Fused Score = 0.799`)** and `"The population of France is 69 million."` as **`Contradicted` (`Fused Score = 0.000`)**, yielding a `50%` Grounding Score.
- **Reference Benchmark Baselines (Upstream Published Results):**
  - *LettuceDetect:* ModernBERT-base/large and EuroBERT-210M/610M achieve up to **+17 F1 points** over zero-shot LLM judges (e.g., GPT-4.1-mini) on multilingual RAGTruth/PsiloQA benchmarks while running locally on consumer hardware; v2 models (`lettucedect-v2-qwen-2b` at `0.689` span-F1 and `lettucedect-v2-mmbert-base` at `0.642` span-F1) extend span detection to code and tool outputs.
  - *VeriGround NLI Calibration:* Combining `SemSim` off-topic gating (`< 0.15`) with `P(contradict)` dominance (`> 0.60`) cleanly separates neutral/unanswerable claims (`Fused Score = 0.0076`, `Unsupported`) from direct factual negations (`Fused Score = 0.0000`, `Contradicted`).

---

## 5. Taxonomy of Observed Failure Modes

Rather than treating pipeline variance as incidental bugs, this framework formalizes four recurring system-level failure modes and their mitigations:

| Failure Mode | Root Cause in Pipeline | Detection Signal | Mitigation in Lab |
| :--- | :--- | :--- | :--- |
| **Context Fragmentation** | Small chunk size ($< 400$) splits assertions from conditions | VeriGround `Partially Supported` verdicts | Set `chunk_size = 600` with `150`-char overlap |
| **Context Dilution** | Large chunk size ($\ge 800$) or high $k \ge 10$ floods prompt | Increased latency + lower context density | Enable gap-sentence filtering & cap context at $2,500$ chars |
| **Numerical / Entity Fabrication** | LLM extrapolates plausible numbers not present in passages | LettuceDetect span confidence $> 0.90$ + VeriGround `Contradicted` | Switch `prompt_mode` to `strict` and lower temperature to `0.0–0.2` |
| **Off-Topic Hallucination** | High $k$ retrieves tangential passages that trigger fluent synthesis | VeriGround off-topic gate (`SemSim < 0.15` $\rightarrow$ `Unsupported`) | Use `hybrid` retrieval with `top_k = 5` |

---

## 6. Repository Structure

```text
rag-reliability-lab/
├── app.py                              # Unified 3-tab Streamlit UI (Run, Dual Verify, Eval Logs)
├── pytest.ini                          # Pytest test discovery & root pythonpath config
├── requirements.txt                    # Consolidated dependencies (RAG, Transformers, FAISS, Eval)
├── sample.pdf                          # Default biomedical/dental AR research corpus for quickstart
├── .streamlit/
│   └── config.toml                     # Dark slate & cyan ML workbench theme configuration
├── pipeline/
│   ├── orchestrator.py                 # End-to-end RAG execution, caching, filtering & metrics
│   ├── chunking/                       # Fixed-size and sentence-aware adaptive chunkers
│   ├── embedding/                      # Sentence-Transformers (all-MiniLM-L6-v2) encoder
│   ├── retrieval/                      # Dense cosine and BM25 hybrid retrieval engines
│   ├── generation/                     # Ollama client (strict/cited/analytical) + offline fallback
│   └── evaluation/                     # Latency, richness, and run-overlap metrics
├── verify/
│   ├── lettuce.py                      # LettuceDetect ModernBERT span detector & HTML highlighter
│   └── veriground_adapter.py           # Adapter bridging VeriGround claim extraction, FAISS & NLI
├── eval/
│   ├── queries.csv                     # 20-query domain evaluation suite (q01–q20)
│   ├── eval_config.yaml                # open-rag-eval TRECEvaluator configuration
│   └── export_for_open_rag_eval.py     # CLI runner exporting 6-column answers.csv
├── third_party/
│   └── veriground/                     # Vendored VeriGround repository (backend, docs, MIT license)
├── utils/
│   ├── config_schema.py                # Typed PipelineConfig dataclass
│   └── pdf_loader.py                   # PDF text extraction utility
└── tests/
    └── test_smoke.py                   # Fast unit & schema verification test suite
```

---

## 7. Installation & Reproducible Execution

### Prerequisites
- **Python:** 3.10 or 3.11
- **Hardware:** Runs fully on consumer CPUs (8–12 GB RAM); CUDA GPU optional for faster transformer inference
- **Ollama (Optional):** Required only for live local LLM generation (`llama3.2:3b`); the pipeline automatically falls back to deterministic context previews when Ollama is offline

### Step 1: Environment Setup

```powershell
git clone [https://github.com/ardrarai/rag-reliability-lab.git](https://github.com/ardrarai/rag-reliability-lab.git)
cd rag-reliability-lab

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install --upgrade pip
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### Step 2: Run Verification Smoke Tests

```powershell
pytest -q
```

### Step 3: Launch the Interactive Workbench

*(Optional)* In a separate terminal, start Ollama with `llama3.2:3b`:

```powershell
ollama pull llama3.2:3b
ollama serve
```

Start the Streamlit application:

```powershell
streamlit run app.py
```

1. **Tab 1 (`1. Run & Configure`):** Adjust `Chunk Size`, `Retrieval Strategy` (`dense` / `hybrid`), `Top-K`, `Temperature`, and `Prompt Constraint Mode` (`strict` / `cited` / `analytical`) in the sidebar, upload any PDF (or use the built-in `sample.pdf`), and execute queries.
2. **Tab 2 (`2. Verify (Span + Claim)`):** Audit either the latest Tab 1 output or custom `(question, evidence, answer)` inputs with side-by-side LettuceDetect span highlighting and VeriGround claim-level NLI scoring.
3. **Tab 3 (`3. Evaluation Logs`):** Inspect exported `open-rag-eval` runs (`eval/results/answers.csv`) or scored TREC-RAG results (`eval/results/eval_results.csv`).

### Step 4: Batch Export & `open-rag-eval` Scoring

Generate the 6-column evaluation dataset across all 20 benchmark queries:

```powershell
python eval/export_for_open_rag_eval.py --pdf sample.pdf --queries eval/queries.csv --out eval/results/answers.csv
```

*(Add `--allow-fallback` if running without an active Ollama server.)*

To score the exported runs using `open-rag-eval` (requires `OPENAI_API_KEY` and `HF_TOKEN` for UMBRELA and HHEM):

```powershell
open-rag-eval eval --config eval/eval_config.yaml
```

---

## 8. Limitations & Future Work

- **Heuristic Context Filtering:** The current gap-sentence filter relies on lexical keyword triggers (`limitation`, `future`, `lack`, `gap`, `uncertain`); replacing this with a cross-encoder reranker would improve recall on implicit claims.
- **CPU Inference Latency on First Model Load:** Initial cold-start loading of `lettucedetect-base-modernbert-en-v1` and `cross-encoder/nli-deberta-v3-base` requires downloading ~1.2 GB of weights from Hugging Face (cached locally thereafter).
- **Typed Span Taxonomy Integration:** Future iterations can integrate LettuceDetect v2's taxonomy head (`lettucedect-v2-taxonomy-head`) to classify spans into fine-grained error subcategories (e.g., *numerical contradiction* vs. *invented entity*) alongside VeriGround's NLI verdicts.

---

## 9. Acknowledgments, Licenses & Citations

This repository unifies original research software and open-source frameworks under their respective licenses:

- **LLM Pipeline Behavior Analysis System (`research-llm-playground`)** — MIT License, © Ardra Rai. Controllable RAG orchestration, parameter sweep methodology, and failure mode analysis.
- **VeriGround** — MIT License, © Sabarish R. and Vignesh R. ([SabarishR08/VeriGround](https://github.com/SabarishR08/VeriGround)). Atomic claim decomposition, in-process FAISS evidence retrieval, and calibrated 4-way DeBERTa-v3 NLI fusion.
- **LettuceDetect** — MIT License, © KRLabsOrg ([KRLabsOrg/LettuceDetect](https://github.com/KRLabsOrg/LettuceDetect)). Token- and character-span hallucination detection via ModernBERT encoders.
- **open-rag-eval** — Apache 2.0 License, © Vectara ([vectara/open-rag-eval](https://github.com/vectara/open-rag-eval)). Standardized TREC-RAG evaluation schema, UMBRELA, AutoNuggetizer, and HHEM metrics.

### BibTeX Citations

```bibtex
@misc{Kovacs:2025,
  title={LettuceDetect: A Hallucination Detection Framework for RAG Applications},
  author={{\'A}d{\'a}m Kov{\'a}cs and G{\'a}bor Recski},
  year={2025},
  eprint={2502.17125},
  archivePrefix={arXiv},
  primaryClass={cs.CL},
  url={[https://arxiv.org/abs/2502.17125](https://arxiv.org/abs/2502.17125)}
}

@inproceedings{kovacs-etal-2026-beyond,
  title={Beyond Document Grounding: Span-Level Hallucination Detection over Code, Tool Output, and Documents},
  author={Kov{\'a}cs, {\'A}d{\'a}m and He, Bowei and Liu, Xue and Boros, Istv{\'a}n and T{\'o}th, Szilveszter and Recski, Gabor},
  booktitle={Proceedings of the 1st Workshop on Grounding Language Models: Learning Faithfully and Efficiently (GroundLM 2026)},
  year={2026},
  publisher={Association for Computational Linguistics},
  url={[https://aclanthology.org/2026.groundlm-1.44/](https://aclanthology.org/2026.groundlm-1.44/)}
}

@article{upadhyay2024umbrela,
  title={UMBRELA: UMbrela is the (Open-Source Reproduction of the) Bing RELevance Assessor},
  author={Upadhyay, Shivani and Pradeep, Ronak and Thakur, Nandan and Craswell, Nick and Lin, Jimmy},
  journal={arXiv preprint arXiv:2406.06519},
  year={2024}
}
```
