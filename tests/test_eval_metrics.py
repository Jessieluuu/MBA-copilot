"""Tests for the evaluation framework's scoring and loading (offline; no API calls)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from evaluation import metrics, run_eval

if TYPE_CHECKING:
    from pathlib import Path

EXCERPTS = [
    {"filename": "Marketing/week1.pdf", "score": 0.82, "text": "Segmentation..."},
    {"filename": "Finance/notes.docx", "score": 0.41, "text": "NPV..."},
]


def test_same_document_matches_full_path_and_file_name():
    """A citation by file name alone names the same document as its full path."""
    assert metrics.same_document("week1.pdf", "Marketing/week1.pdf")
    assert metrics.same_document("Marketing/Week1.PDF", "marketing/week1.pdf")
    assert not metrics.same_document("week2.pdf", "Marketing/week1.pdf")
    assert not metrics.same_document("", "week1.pdf")


def test_parse_citations_reads_the_prompt_format_once_per_file():
    """Single and grouped citations are read, and a repeated file is listed once."""
    answer = (
        "Price drives demand (Source: week1.pdf). NPV is positive "
        "(Sources: Finance/notes.docx; week1.pdf). Again (source: WEEK1.pdf)."
    )
    assert metrics.parse_citations(answer) == ["week1.pdf", "Finance/notes.docx"]
    assert metrics.parse_citations("No citations here.") == []


def test_retrieval_metrics_for_an_answerable_question():
    """Hit, recall, precision and reciprocal rank follow the expected sources."""
    candidates = [{"filename": "Other/x.pdf"}, *EXCERPTS]
    result = metrics.retrieval_metrics(candidates, EXCERPTS, ["week1.pdf", "missing.pdf"])
    assert result["source_hit"] is True
    assert result["source_recall"] == 0.5
    assert result["excerpt_precision"] == 0.5
    assert result["reciprocal_rank"] == 0.5
    assert result["top_score"] == 0.82


def test_retrieval_metrics_skip_source_scores_without_expected_sources():
    """An unanswerable question has no expected sources, so no source metrics."""
    result = metrics.retrieval_metrics(EXCERPTS, EXCERPTS, [])
    assert result["source_hit"] is None
    assert result["reciprocal_rank"] is None
    assert result["mean_score"] is not None


def test_citation_metrics_flag_citations_to_files_the_model_never_saw():
    """A cited file outside the excerpts lowers the grounded share."""
    answer = "A (Source: week1.pdf). B (Source: invented.pdf)."
    result = metrics.citation_metrics(answer, EXCERPTS, ["week1.pdf"])
    assert result["citation_count"] == 2
    assert result["citations_grounded"] == 0.5
    assert result["citations_expected"] == 0.5
    assert metrics.citation_metrics("No sources.", EXCERPTS, [])["citations_grounded"] is None


def test_key_point_coverage_accepts_alternatives():
    """Any `|`-separated alternative counts, ignoring case and spacing."""
    answer = "The project's  NPV is positive, so accept it."
    assert metrics.key_point_coverage(answer, ["net present value|npv", "IRR"]) == 0.5
    assert metrics.key_point_coverage(answer, []) is None


def test_answer_metrics_separate_declines_by_question_type():
    """Declining is correct for unanswerable questions and a miss otherwise."""
    no = "Your documents don\u2019t cover this. General knowledge, not from your documents: ..."
    unanswerable = metrics.answer_metrics(no, [], answerable=False)
    assert unanswerable["abstained_correctly"] is True
    assert unanswerable["false_decline"] is None
    answerable = metrics.answer_metrics(no, ["npv"], answerable=True)
    assert answerable["false_decline"] is True
    assert answerable["abstained_correctly"] is None


def test_estimate_cost_needs_every_price_and_token_count():
    """Cost is computed only when nothing would have to be guessed."""
    tokens = {"embedding_tokens": 10, "prompt_tokens": 1000, "completion_tokens": 200}
    prices = {
        "chat_input_per_million": 1.0,
        "chat_output_per_million": 2.0,
        "embedding_per_million": 0.5,
    }
    assert metrics.estimate_cost(tokens, prices) == (1000 * 1.0 + 200 * 2.0 + 10 * 0.5) / 1e6
    assert metrics.estimate_cost(tokens, {**prices, "embedding_per_million": None}) is None
    assert metrics.estimate_cost({**tokens, "prompt_tokens": None}, prices) is None


def test_percentile_interpolates():
    """Median and 95th percentile by linear interpolation."""
    assert metrics.percentile([1.0, 2.0, 3.0, 4.0], 50) == 2.5
    assert metrics.percentile([], 95) is None


def test_summarize_leaves_failed_questions_out_of_averages():
    """A failed question is counted, but not averaged as a zero."""
    ok = {
        "metrics": {"source_hit": True, "key_point_coverage": 0.5},
        "latency_ms": {"embedding_ms": 1, "retrieval_ms": 2, "generation_ms": 3, "total_ms": 6},
        "tokens": {"embedding_tokens": 5, "prompt_tokens": None, "completion_tokens": None},
        "cost_usd": None,
        "error": None,
    }
    summary = metrics.summarize([ok, {"error": "APIConnectionError"}])
    assert (summary["questions"], summary["succeeded"], summary["failed"]) == (2, 1, 1)
    assert summary["metrics"]["source_hit"] == {"mean": 1.0, "n": 1, "method": "measured"}
    assert summary["metrics"]["key_point_coverage"]["method"] == "proxy"
    assert summary["tokens"]["prompt_tokens"] == {"total": 0, "reported_for": 0}
    assert summary["cost_usd"]["total"] is None


def test_shipped_configs_and_sample_dataset_are_valid():
    """Every config in evaluation/configs loads, and so does the dataset it names."""
    configs = sorted((run_eval.REPO_ROOT / "evaluation" / "configs").glob("*.json"))
    assert configs
    for path in configs:
        cfg = run_eval.load_config(path)
        assert run_eval.load_dataset(run_eval._resolve(cfg["dataset"]))


def test_load_config_rejects_misspelt_keys(tmp_path: Path):
    """A typo must not silently fall back to a default setting."""
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"name": "x", "dataset": "d.jsonl", "topk": 3}))
    try:
        run_eval.load_config(path)
    except run_eval.ConfigError as exc:
        assert "topk" in str(exc)
    else:
        raise AssertionError("expected ConfigError")


def test_load_dataset_rejects_duplicate_ids(tmp_path: Path):
    """Two questions with one id would make review rows ambiguous."""
    path = tmp_path / "d.jsonl"
    line = json.dumps({"id": "q1", "question": "What?"})
    path.write_text(f"{line}\n{line}\n")
    try:
        run_eval.load_dataset(path)
    except run_eval.ConfigError as exc:
        assert "duplicate" in str(exc)
    else:
        raise AssertionError("expected ConfigError")


def test_loading_documents_is_refused_into_the_apps_own_index():
    """Sample documents may only be loaded into a separate, named evaluation index."""
    assert run_eval.isolation_problem(None, "mba-copilot") is not None
    assert run_eval.isolation_problem("  ", "mba-copilot") is not None
    assert run_eval.isolation_problem("MBA-Copilot", "mba-copilot") is not None
    assert run_eval.isolation_problem("mba-copilot-eval", "mba-copilot") is None


def test_sample_document_ids_are_stable_per_file():
    """Loading the same file again reuses its ID, so the earlier copy is replaced."""
    from pathlib import Path

    assert run_eval.sample_document_id(Path("Harbor Coffee_Pricing.md")) == (
        "eval_harbor-coffee-pricing"
    )
    assert run_eval.sample_document_id(Path("x/notes.pdf")) == "eval_notes"


def test_example_configs_search_an_isolated_index():
    """The shipped configs never point at the app's default index name."""
    for path in (run_eval.REPO_ROOT / "evaluation" / "configs").glob("*.json"):
        cfg = run_eval.load_config(path)
        assert run_eval.isolation_problem(cfg["pinecone_index"], "mba-copilot") is None
