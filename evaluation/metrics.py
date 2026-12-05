"""Scoring functions for one evaluated question, and the aggregates for a whole run.

Standard library only and free of network calls, so the scoring can be unit-tested and
re-run on saved results without spending API credit.

Every metric here is collected automatically. Some are direct measurements (latency, token
counts, whether a cited file was among the passages the model read). Others are lexical
proxies (key-point coverage, abstention) that approximate a judgement a person should
confirm; the human-review columns in review.csv record that judgement.
"""

from __future__ import annotations

import math
import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

# "(Source: file.pdf)" or "(Sources: a.pdf; b.pdf)": the citation format the default
# system prompt asks for (DEFAULT_SYSTEM_PROMPT in serverless/backend/index.py).
_CITATION = re.compile(r"\(\s*sources?\s*:\s*([^)]*)\)", re.IGNORECASE)
_WHITESPACE = re.compile(r"\s+")

# Phrases that show the model said the documents don't answer the question. The first two
# follow the default system prompt's own wording; a config can replace the list.
DEFAULT_DECLINE_MARKERS: tuple[str, ...] = (
    "documents don't cover",
    "not from your documents",
    "documents do not cover",
    "don't contain",
    "do not contain",
)


def _normalize(text: str) -> str:
    """Lower-case text with runs of whitespace collapsed, and straight apostrophes."""
    return _WHITESPACE.sub(" ", text.replace("\u2019", "'")).strip().lower()


def _base_name(path: str) -> str:
    """The file name at the end of a ``/``-separated path."""
    return path.rsplit("/", 1)[-1]


def same_document(a: str, b: str) -> bool:
    """Whether two file references name the same document.

    A reference can be a full path ("Marketing/week1.pdf") or just its file name
    ("week1.pdf"), so two references match when they are equal or share a file name.
    """
    left, right = _normalize(a), _normalize(b)
    if not left or not right:
        return False
    return left == right or _base_name(left) == _base_name(right)


def matches_any(filename: str, references: Iterable[str]) -> bool:
    """Whether ``filename`` names the same document as any of ``references``."""
    return any(same_document(filename, ref) for ref in references)


def parse_citations(answer: str) -> list[str]:
    """The file names an answer cites, in order, without duplicates."""
    cited: list[str] = []
    for group in _CITATION.findall(answer):
        for part in re.split(r"[;,]", group):
            name = part.strip().strip("\"'`*")
            if name and not any(same_document(name, seen) for seen in cited):
                cited.append(name)
    return cited


def _mean(values: Sequence[float]) -> float | None:
    """The arithmetic mean, or None for no values."""
    return sum(values) / len(values) if values else None


def retrieval_metrics(
    candidates: Sequence[Mapping[str, Any]],
    excerpts: Sequence[Mapping[str, Any]],
    expected_sources: Sequence[str],
) -> dict[str, Any]:
    """How well retrieval found the documents a question should be answered from.

    Args:
        candidates: Every passage the vector search returned, best first.
        excerpts: The passages the model actually read (a subset of the candidates).
        expected_sources: The documents a correct answer draws on. Empty for a question
            the documents are not meant to answer; source metrics are then None.

    Returns:
        source_hit (any expected document among the excerpts), source_recall (share of
        expected documents among the excerpts), excerpt_precision (share of excerpts from
        an expected document), reciprocal_rank (1 / rank of the first candidate from an
        expected document, 0 when none), and the excerpts' top and mean relevance scores.
    """
    scores = [float(e.get("score", 0.0)) for e in excerpts]
    result: dict[str, Any] = {
        "source_hit": None,
        "source_recall": None,
        "excerpt_precision": None,
        "reciprocal_rank": None,
        "top_score": max(scores) if scores else None,
        "mean_score": _mean(scores),
    }
    if not expected_sources:
        return result

    names = [str(e.get("filename", "")) for e in excerpts]
    found = [ref for ref in expected_sources if any(same_document(ref, n) for n in names)]
    relevant = [n for n in names if matches_any(n, expected_sources)]
    rank = next(
        (
            i
            for i, c in enumerate(candidates, start=1)
            if matches_any(str(c.get("filename", "")), expected_sources)
        ),
        None,
    )
    result.update(
        source_hit=bool(found),
        source_recall=len(found) / len(expected_sources),
        excerpt_precision=len(relevant) / len(names) if names else 0.0,
        reciprocal_rank=1 / rank if rank else 0.0,
    )
    return result


def citation_metrics(
    answer: str,
    excerpts: Sequence[Mapping[str, Any]],
    expected_sources: Sequence[str],
) -> dict[str, Any]:
    """Whether the answer's citations point at documents the model was actually given.

    A citation naming a file that was not among the excerpts is unsupported by
    construction. A grounded citation may still misattribute a claim: that check needs a
    person (human_citation_support in review.csv).

    Returns:
        citation_count, has_citation, citations_grounded (share of cited files that were
        among the excerpts) and citations_expected (share of cited files that are expected
        sources; None when the question has no expected sources).
    """
    cited = parse_citations(answer)
    names = [str(e.get("filename", "")) for e in excerpts]
    grounded = [c for c in cited if matches_any(c, names)]
    expected = [c for c in cited if matches_any(c, expected_sources)]
    return {
        "cited_sources": cited,
        "citation_count": len(cited),
        "has_citation": bool(cited),
        "citations_grounded": len(grounded) / len(cited) if cited else None,
        "citations_expected": (len(expected) / len(cited) if cited and expected_sources else None),
    }


def key_point_coverage(answer: str, key_points: Sequence[str]) -> float | None:
    """The share of key points the answer mentions: a lexical proxy for accuracy.

    A key point matches when any of its ``|``-separated alternatives appears in the answer,
    ignoring case and spacing ("net present value|NPV"). Wording can differ from a correct
    answer, so this needs human confirmation. None when the question lists no key points.
    """
    if not key_points:
        return None
    text = _normalize(answer)
    hits = sum(
        1
        for point in key_points
        if any(_normalize(alt) and _normalize(alt) in text for alt in point.split("|"))
    )
    return hits / len(key_points)


def declined(answer: str, markers: Sequence[str] = DEFAULT_DECLINE_MARKERS) -> bool:
    """Whether the answer says the documents don't answer the question."""
    text = _normalize(answer)
    return any(_normalize(m) in text for m in markers if m.strip())


def estimate_cost(tokens: Mapping[str, int | None], prices: Mapping[str, Any]) -> float | None:
    """The estimated cost of one question in US dollars, or None if it can't be computed.

    Args:
        tokens: embedding_tokens, prompt_tokens and completion_tokens, each None when the
            provider did not report it.
        prices: chat_input_per_million, chat_output_per_million and embedding_per_million
            in US dollars, copied by the evaluator from the provider's current price list.
            None for any price leaves the cost uncomputed rather than guessed.
    """
    pairs = (
        ("prompt_tokens", "chat_input_per_million"),
        ("completion_tokens", "chat_output_per_million"),
        ("embedding_tokens", "embedding_per_million"),
    )
    total = 0.0
    for token_key, price_key in pairs:
        count, price = tokens.get(token_key), prices.get(price_key)
        if count is None or price is None:
            return None
        total += count * float(price) / 1_000_000
    return total


def percentile(values: Sequence[float], q: float) -> float | None:
    """The q-th percentile (0-100) by linear interpolation, or None for no values."""
    if not values:
        return None
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q / 100
    low, high = math.floor(pos), math.ceil(pos)
    return ordered[low] + (ordered[high] - ordered[low]) * (pos - low)


# The per-question metrics averaged across a run, and how each is collected.
AUTO_METRICS: dict[str, str] = {
    "source_hit": "measured",
    "source_recall": "measured",
    "excerpt_precision": "measured",
    "reciprocal_rank": "measured",
    "top_score": "measured",
    "mean_score": "measured",
    "has_citation": "measured",
    "citations_grounded": "measured",
    "citations_expected": "measured",
    "key_point_coverage": "proxy",
    "abstained_correctly": "proxy",
    "false_decline": "proxy",
}


def answer_metrics(
    answer: str,
    key_points: Sequence[str],
    *,
    answerable: bool,
    decline_markers: Sequence[str] = DEFAULT_DECLINE_MARKERS,
) -> dict[str, Any]:
    """Proxy checks on the answer text; each one needs human confirmation.

    For a question the documents answer: key_point_coverage, and false_decline (the
    answer said the documents don't cover it). For one they don't: abstained_correctly.
    """
    said_no = declined(answer, decline_markers)
    return {
        "key_point_coverage": key_point_coverage(answer, key_points) if answerable else None,
        "false_decline": said_no if answerable else None,
        "abstained_correctly": said_no if not answerable else None,
    }


def _numbers(results: Iterable[Mapping[str, Any]], key: str) -> list[float]:
    """The values of one metric across results, skipping missing ones (booleans as 0/1)."""
    out: list[float] = []
    for r in results:
        value = r.get("metrics", {}).get(key)
        if value is not None:
            out.append(float(value))
    return out


def summarize(results: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Aggregate a run's per-question results into one summary.

    Questions that failed (an ``error`` is set) are counted but left out of every average.
    """
    ok = [r for r in results if not r.get("error")]
    metrics = {
        key: {"mean": _mean(vals), "n": len(vals), "method": AUTO_METRICS[key]}
        for key in AUTO_METRICS
        for vals in [_numbers(ok, key)]
    }
    latency: dict[str, Any] = {}
    for part in ("embedding_ms", "retrieval_ms", "generation_ms", "total_ms"):
        vals = [float(r["latency_ms"][part]) for r in ok if r.get("latency_ms", {}).get(part)]
        latency[part] = {
            "mean": _mean(vals),
            "p50": percentile(vals, 50),
            "p95": percentile(vals, 95),
        }
    tokens: dict[str, Any] = {}
    for key in ("embedding_tokens", "prompt_tokens", "completion_tokens"):
        vals = [r["tokens"][key] for r in ok if r.get("tokens", {}).get(key) is not None]
        tokens[key] = {"total": sum(vals), "reported_for": len(vals)}
    costs = [float(r["cost_usd"]) for r in ok if r.get("cost_usd") is not None]
    return {
        "questions": len(results),
        "succeeded": len(ok),
        "failed": len(results) - len(ok),
        "metrics": metrics,
        "latency_ms": latency,
        "tokens": tokens,
        "cost_usd": {
            "total": sum(costs) if costs else None,
            "mean_per_question": _mean(costs),
            "computed_for": len(costs),
        },
    }
