from __future__ import annotations
import html
from typing import Any

_DETECTOR = None


def _get_detector(model_path: str = "KRLabsOrg/lettucedect-base-modernbert-en-v1"):
    global _DETECTOR
    if _DETECTOR is None:
        from lettucedetect.models.inference import HallucinationDetector

        _DETECTOR = HallucinationDetector(
            method="transformer",
            model_path=model_path,
        )
    return _DETECTOR


def detect_spans(
    question: str,
    contexts: list[str],
    answer: str,
    min_confidence: float = 0.5,
    model_path: str = "KRLabsOrg/lettucedect-base-modernbert-en-v1",
) -> list[dict[str, Any]]:
    if not answer.strip() or not contexts:
        return []
    detector = _get_detector(model_path=model_path)
    spans = detector.predict(
        context=contexts,
        question=question,
        answer=answer,
        output_format="spans",
        min_confidence=min_confidence,
    )
    return spans or []


def render_highlighted_html(answer: str, spans: list[dict[str, Any]]) -> str:
    if not spans:
        return f"<div style='line-height:1.6'>{html.escape(answer)}</div>"

    sorted_spans = sorted(spans, key=lambda s: s["start"])
    parts: list[str] = []
    cursor = 0
    for sp in sorted_spans:
        start = max(cursor, int(sp["start"]))
        end = min(len(answer), int(sp["end"]))
        if start > cursor:
            parts.append(html.escape(answer[cursor:start]))
        if end > start:
            conf = float(sp.get("confidence", 0.0))
            snippet = html.escape(answer[start:end])
            parts.append(
                f"<mark style='background-color:#ffcccc;padding:2px 4px;border-radius:4px;' "
                f"title='Unsupported span (conf={conf:.2f})'>{snippet}</mark>"
            )
            cursor = end
    if cursor < len(answer):
        parts.append(html.escape(answer[cursor:]))
    return f"<div style='line-height:1.7;font-size:1.02rem'>{''.join(parts)}</div>"
