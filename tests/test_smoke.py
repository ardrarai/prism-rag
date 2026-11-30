import os
import pandas as pd
from verify.lettuce import render_highlighted_html
from verify.veriground_adapter import _normalize_claims
from eval.export_for_open_rag_eval import CSV_COLUMNS


def test_render_highlighted_html_marks_span():
    ans = "The capital of France is Paris. The population of France is 69 million."
    spans = [{"start": 32, "end": 71, "confidence": 0.99, "text": "The population of France is 69 million."}]
    out = render_highlighted_html(ans, spans)
    assert "<mark" in out
    assert "The population of France is 69 million." in out


def test_render_highlighted_html_empty_spans():
    out = render_highlighted_html("Clean answer.", [])
    assert "<mark" not in out
    assert "Clean answer." in out


def test_normalize_claims_handles_dicts_and_strings():
    extracted = {"claims": [{"text": "Claim one."}, "Claim two."]}
    assert _normalize_claims(extracted, "fallback") == ["Claim one.", "Claim two."]


def test_answers_csv_schema_if_present():
    csv_path = os.path.join("eval", "results", "answers.csv")
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        assert list(df.columns) == CSV_COLUMNS
        assert len(df) > 0
