from __future__ import annotations
import os
import sys
from typing import Any

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_VG_BACKEND = os.path.join(_REPO_ROOT, "third_party", "veriground", "backend")
if _VG_BACKEND not in sys.path:
    sys.path.insert(0, _VG_BACKEND)


def _check_spacy():
    import spacy
    try:
        spacy.load("en_core_web_sm")
    except OSError:
        pass


def _normalize_claims(extracted: Any, fallback_text: str) -> list[str]:
    raw_items = extracted.get("claims", []) if isinstance(extracted, dict) else extracted
    claims: list[str] = []
    for item in raw_items or []:
        if isinstance(item, str) and item.strip():
            claims.append(item.strip())
        elif isinstance(item, dict):
            val = item.get("text") or item.get("claim") or item.get("sentence") or ""
            if str(val).strip():
                claims.append(str(val).strip())
    if not claims and fallback_text.strip():
        claims = [fallback_text.strip()]
    return claims


def verify_claims(answer: str, evidence_chunks: list[str]) -> dict[str, Any]:
    if not answer.strip() or not evidence_chunks:
        return {"claims": [], "summary": {"total": 0, "supported": 0, "flagged": 0, "grounded_pct": 0}}

    _check_spacy()
    from nlp_engine import extract_claims_from_text
    from evidence_retrieval import build_faiss_index, retrieve_evidence
    from nli_verification import verify_claim_against_evidence_list

    extracted = extract_claims_from_text(answer)
    claims = _normalize_claims(extracted, answer)

    source_docs = [
        {"id": f"chunk_{i+1}", "text": chunk}
        for i, chunk in enumerate(evidence_chunks)
        if chunk.strip()
    ]
    index, indexed_chunks = build_faiss_index(source_docs)

    rows: list[dict[str, Any]] = []
    supported_count = 0
    flagged_count = 0

    for claim in claims:
        hits = retrieve_evidence(claim, index, indexed_chunks, k=3)
        if not hits:
            rows.append({
                "claim": claim,
                "verdict": "Unsupported",
                "fused_score": 0.0,
                "sem_sim": 0.0,
                "p_entail": 0.0,
                "p_contradict": 0.0,
                "evidence": "",
            })
            flagged_count += 1
            continue

        res = verify_claim_against_evidence_list(claim, hits)
        verdict = res.get("verdict") or res.get("overall_verdict") or "Unsupported"
        if verdict == "Supported":
            supported_count += 1
        elif verdict in ("Unsupported", "Contradicted"):
            flagged_count += 1

        top_ev = hits[0].get("text") or hits[0].get("passage") or ""
        rows.append({
            "claim": claim,
            "verdict": verdict,
            "fused_score": round(float(res.get("fused_score", res.get("score", 0.0))), 3),
            "sem_sim": round(float(res.get("sem_sim", hits[0].get("score", 0.0))), 3),
            "p_entail": round(float(res.get("p_entail", 0.0)), 3),
            "p_contradict": round(float(res.get("p_contradict", 0.0)), 3),
            "evidence": str(top_ev)[:220],
        })

    total = len(rows)
    grounded_pct = round(100 * supported_count / total) if total else 0
    return {
        "claims": rows,
        "summary": {
            "total": total,
            "supported": supported_count,
            "flagged": flagged_count,
            "grounded_pct": grounded_pct,
        },
    }
