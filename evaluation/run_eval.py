"""Validate, run and report evaluations of the copilot's retrieval-augmented answers.

Run from the repository root:

    uv run python -m evaluation.run_eval validate --config evaluation/configs/baseline.json
    uv run --env-file .env python -m evaluation.run_eval ingest --config evaluation/configs/baseline.json
    uv run --env-file .env python -m evaluation.run_eval run --config evaluation/configs/baseline.json
    uv run python -m evaluation.run_eval report evaluation/results/<run> [<run> ...]

``validate`` and ``report`` work offline and cost nothing. ``ingest`` loads the synthetic
sample documents into a separate evaluation index (never the app's own index). ``run``
sends every question in the dataset to the AI provider and Pinecone with the keys in .env.
``ingest`` and ``run`` use API credit and ask for confirmation first unless ``--yes`` is
given. Results go to evaluation/results/,
which Git ignores, because answers quote the documents they were drawn from.

``run`` calls the same backend functions as the app's /chat endpoint (generate_embedding,
query_similar, pick_excerpts, generate_answer in serverless/backend/index.py), so it measures
the production code path. One difference: each question is asked on its own, with no chat
history.
"""

from __future__ import annotations

import argparse
import asyncio
import copy
import csv
import json
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest import mock

from evaluation import metrics

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = REPO_ROOT / "evaluation" / "results"

# A config's keys and their defaults. The retrieval defaults are the app's own
# (DEFAULT_SETTINGS in app/types.ts and Config.RETRIEVAL_TOP_K in the backend).
CONFIG_DEFAULTS: dict[str, Any] = {
    "name": None,
    "description": "",
    "dataset": None,
    "chat_model": "gpt-4o-mini",
    "top_k": 8,
    "min_score": 0.3,
    "retrieval_top_k": 20,
    "pinecone_index": None,
    "system_prompt_file": None,
    "decline_markers": list(metrics.DEFAULT_DECLINE_MARKERS),
    "prices": {
        "chat_input_per_million": None,
        "chat_output_per_million": None,
        "embedding_per_million": None,
    },
    "max_questions": None,
}

DATASET_FIELDS = {
    "id",
    "question",
    "expected_sources",
    "key_points",
    "answerable",
    "document_ids",
    "tags",
}

HUMAN_FIELDS = (
    "human_accuracy",
    "human_citation_support",
    "human_groundedness",
    "human_completeness",
)

REVIEW_FIELDS = (
    "id",
    "answerable",
    "question",
    "expected_sources",
    "key_points",
    "answer",
    "cited_sources",
    "auto_key_point_coverage",
    "auto_citations_grounded",
    *HUMAN_FIELDS,
    "reviewer_notes",
)

_SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]+$")


class ConfigError(Exception):
    """A config or dataset file that can't be used, with the reason."""


# =============================================================================
# Loading and validation
# =============================================================================


def _resolve(path: str) -> Path:
    """A path from a config, relative to the repository root unless absolute."""
    p = Path(path)
    return p if p.is_absolute() else REPO_ROOT / p


def _number(cfg: dict[str, Any], key: str, low: float, high: float, *, integer: bool) -> None:
    """Check that a config value is a number in [low, high] (an integer if asked)."""
    value = cfg[key]
    kinds = (int,) if integer else (int, float)
    if isinstance(value, bool) or not isinstance(value, kinds) or not low <= value <= high:
        kind = "a whole number" if integer else "a number"
        raise ConfigError(f'"{key}" must be {kind} from {low} to {high}.')


def _check_prices(prices: Any) -> dict[str, Any]:
    """The prices block merged over the defaults, each price None or a number >= 0."""
    if not isinstance(prices, dict):
        raise ConfigError('"prices" must be an object.')
    merged = {**CONFIG_DEFAULTS["prices"]}
    for key, value in prices.items():
        if key.startswith("_"):
            continue
        if key not in merged:
            raise ConfigError(f'Unknown price "{key}". Known: {", ".join(merged)}.')
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, int | float) or value < 0
        ):
            raise ConfigError(f'Price "{key}" must be null or a number of US dollars >= 0.')
        merged[key] = value
    return merged


def load_config(path: Path) -> dict[str, Any]:
    """Read a config file, fill in defaults and check every value.

    Keys starting with ``_`` are comments and are ignored; any other unknown key is an
    error, so a misspelt setting can't be silently replaced by its default.
    """
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"Can't read config {path}: {type(exc).__name__}.") from exc
    if not isinstance(raw, dict):
        raise ConfigError("A config must be a JSON object.")
    unknown = [k for k in raw if k not in CONFIG_DEFAULTS and not k.startswith("_")]
    if unknown:
        raise ConfigError(f"Unknown config keys: {', '.join(unknown)}.")

    cfg = copy.deepcopy(CONFIG_DEFAULTS)
    cfg.update({k: v for k, v in raw.items() if not k.startswith("_")})
    if not isinstance(cfg["name"], str) or not _SAFE_NAME.match(cfg["name"]):
        raise ConfigError('"name" is required: letters, digits, ".", "_" or "-" only.')
    if not isinstance(cfg["dataset"], str) or not cfg["dataset"]:
        raise ConfigError('"dataset" is required: the path to a .jsonl question set.')
    if not isinstance(cfg["chat_model"], str) or not cfg["chat_model"]:
        raise ConfigError('"chat_model" must be a model name.')
    _number(cfg, "top_k", 1, 100, integer=True)
    _number(cfg, "retrieval_top_k", 1, 1000, integer=True)
    _number(cfg, "min_score", 0, 1, integer=False)
    if cfg["max_questions"] is not None:
        _number(cfg, "max_questions", 1, 100_000, integer=True)
    for key in ("pinecone_index", "system_prompt_file"):
        if cfg[key] is not None and (not isinstance(cfg[key], str) or not cfg[key]):
            raise ConfigError(f'"{key}" must be null or a non-empty string.')
    markers = cfg["decline_markers"]
    if not isinstance(markers, list) or not all(isinstance(m, str) for m in markers):
        raise ConfigError('"decline_markers" must be a list of phrases.')
    cfg["prices"] = _check_prices(cfg["prices"])
    return cfg


def _string_list(item: dict[str, Any], key: str, where: str) -> list[str]:
    """A dataset field that must be a list of non-empty strings (empty list if missing)."""
    value = item.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
        raise ConfigError(f'{where}: "{key}" must be a list of non-empty strings.')
    return value


def _parse_item(raw: Any, where: str) -> dict[str, Any]:
    """Check one dataset line and return it with defaults filled in."""
    if not isinstance(raw, dict):
        raise ConfigError(f"{where}: each line must be a JSON object.")
    unknown = [k for k in raw if k not in DATASET_FIELDS and not k.startswith("_")]
    if unknown:
        raise ConfigError(f"{where}: unknown fields {', '.join(unknown)}.")
    for key in ("id", "question"):
        if not isinstance(raw.get(key), str) or not raw[key].strip():
            raise ConfigError(f'{where}: "{key}" is required.')
    answerable = raw.get("answerable", True)
    if not isinstance(answerable, bool):
        raise ConfigError(f'{where}: "answerable" must be true or false.')
    document_ids = raw.get("document_ids")
    if document_ids is not None:
        document_ids = _string_list(raw, "document_ids", where)
        if not document_ids:
            raise ConfigError(f'{where}: "document_ids" must be omitted or list at least one.')
    return {
        "id": raw["id"],
        "question": raw["question"],
        "expected_sources": _string_list(raw, "expected_sources", where),
        "key_points": _string_list(raw, "key_points", where),
        "answerable": answerable,
        "document_ids": document_ids,
        "tags": _string_list(raw, "tags", where),
    }


def load_dataset(path: Path) -> list[dict[str, Any]]:
    """Read a JSON Lines question set (one question per line; blank lines skipped)."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ConfigError(f"Can't read dataset {path}: {type(exc).__name__}.") from exc
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        where = f"{path.name} line {number}"
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ConfigError(f"{where}: not valid JSON.") from exc
        item = _parse_item(raw, where)
        if item["id"] in seen:
            raise ConfigError(f'{where}: duplicate id "{item["id"]}".')
        seen.add(item["id"])
        items.append(item)
    if not items:
        raise ConfigError(f"{path.name} holds no questions.")
    return items


def _load(config_path: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Load and check a config and the dataset it names."""
    cfg = load_config(Path(config_path))
    items = load_dataset(_resolve(cfg["dataset"]))
    if cfg["system_prompt_file"] and not _resolve(cfg["system_prompt_file"]).is_file():
        raise ConfigError(f"system_prompt_file not found: {cfg['system_prompt_file']}.")
    return cfg, items


def dataset_warnings(cfg: dict[str, Any], items: list[dict[str, Any]]) -> list[str]:
    """Gaps that leave some metrics uncomputed, though the run itself would work."""
    warnings = []
    no_sources = [i["id"] for i in items if i["answerable"] and not i["expected_sources"]]
    no_points = [i["id"] for i in items if i["answerable"] and not i["key_points"]]
    if no_sources:
        warnings.append(f"No expected_sources (retrieval metrics skipped): {', '.join(no_sources)}")
    if no_points:
        warnings.append(f"No key_points (coverage proxy skipped): {', '.join(no_points)}")
    if any(v is None for v in cfg["prices"].values()):
        warnings.append(
            "Some prices are null, so cost will not be estimated. Copy current prices from"
            " your provider's pricing page into the config to estimate it."
        )
    return warnings


def cmd_validate(args: argparse.Namespace) -> int:
    """Check a config and its dataset without calling any service."""
    cfg, items = _load(args.config)
    answerable = sum(1 for i in items if i["answerable"])
    print(f"Config OK: {cfg['name']}")
    print(f"  dataset: {cfg['dataset']} ({len(items)} questions:")
    print(f"           {answerable} answerable, {len(items) - answerable} not answerable)")
    print(
        f"  chat_model={cfg['chat_model']} top_k={cfg['top_k']} min_score={cfg['min_score']}"
        f" retrieval_top_k={cfg['retrieval_top_k']}"
        f" pinecone_index={cfg['pinecone_index'] or '(from .env)'}"
    )
    for warning in dataset_warnings(cfg, items):
        print(f"  note: {warning}")
    return 0


# =============================================================================
# Running
# =============================================================================


class _Recorder:
    """Collects the latency and token usage of each AI provider call."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def take(self) -> list[dict[str, Any]]:
        """Return the calls recorded so far and start a new list."""
        calls, self.calls = self.calls, []
        return calls


class _Recording:
    """Wraps the OpenAI client so every ``create`` call is timed and its usage kept."""

    def __init__(self, target: Any, recorder: _Recorder, path: str = "") -> None:
        self._target = target
        self._recorder = recorder
        self._path = path

    def __getattr__(self, name: str) -> Any:
        attr = getattr(self._target, name)
        if name != "create" or not callable(attr):
            return _Recording(attr, self._recorder, f"{self._path}.{name}".strip("."))

        def create(*args: Any, **kwargs: Any) -> Any:
            """Call the real ``create`` and record its latency and token usage."""
            start = time.perf_counter()
            response = attr(*args, **kwargs)
            usage = getattr(response, "usage", None)
            self._recorder.calls.append(
                {
                    "endpoint": self._path,
                    "ms": (time.perf_counter() - start) * 1000,
                    "prompt_tokens": getattr(usage, "prompt_tokens", None),
                    "completion_tokens": getattr(usage, "completion_tokens", None),
                }
            )
            return response

        return create


def _reported(calls: list[dict[str, Any]], key: str) -> int | None:
    """Total tokens of one kind across calls; None unless every call reported it."""
    values = [c.get(key) for c in calls]
    if not values or any(v is None for v in values):
        return None
    return int(sum(v for v in values if v is not None))


def _load_backend(cfg: dict[str, Any]) -> tuple[Any, str | None]:
    """Import the app's backend and apply the config's retrieval and index settings.

    Returns:
        The backend module, and the name of the index the app itself uses
        (``PINECONE_INDEX`` from .env), read before the config's index replaces it.
    """
    try:
        from serverless.backend import index as backend
    except ImportError as exc:
        raise SystemExit(
            "The backend's packages aren't available. Run this with uv from the repository"
            " root: uv run --env-file .env python -m evaluation.run_eval <command> ..."
        ) from exc
    if not backend.config.OPENAI_API_KEY or not backend.config.PINECONE_API_KEY:
        raise SystemExit(
            "OPENAI_API_KEY or PINECONE_API_KEY is not set. Run with --env-file .env;"
            " `npm run doctor` checks the keys without showing them."
        )
    live_index = backend.config.PINECONE_INDEX
    backend.config.RETRIEVAL_TOP_K = cfg["retrieval_top_k"]
    if cfg["pinecone_index"]:
        backend.config.PINECONE_INDEX = cfg["pinecone_index"]
    return backend, live_index


def evaluate_one(
    backend: Any,
    cfg: dict[str, Any],
    item: dict[str, Any],
    recorder: _Recorder,
    system_prompt: str | None,
) -> dict[str, Any]:
    """Ask one question through the backend's /chat steps and score the result."""
    base = {k: item[k] for k in ("id", "question", "tags", "answerable")}
    base |= {"expected_sources": item["expected_sources"], "key_points": item["key_points"]}
    recorder.take()
    try:
        t0 = time.perf_counter()
        embedding = backend.generate_embedding(item["question"])
        t1 = time.perf_counter()
        candidates = backend.query_similar(
            embedding, top_k=cfg["retrieval_top_k"], document_ids=item["document_ids"]
        )
        t2 = time.perf_counter()
        excerpts, weak = backend.pick_excerpts(
            candidates, top_k=cfg["top_k"], min_score=cfg["min_score"]
        )
        answer = backend.generate_answer(
            item["question"],
            excerpts=excerpts,
            chat_model=cfg["chat_model"],
            system_prompt=system_prompt,
            weak_matches=weak,
        )
        t3 = time.perf_counter()
    except Exception as exc:
        # The exception type only: a message could quote a request or a document.
        return {**base, "error": type(exc).__name__}

    calls = recorder.take()
    embed_calls = [c for c in calls if c["endpoint"].startswith("embeddings")]
    chat_calls = [c for c in calls if c["endpoint"].startswith("chat")]
    tokens = {
        "embedding_tokens": _reported(embed_calls, "prompt_tokens"),
        "prompt_tokens": _reported(chat_calls, "prompt_tokens"),
        "completion_tokens": _reported(chat_calls, "completion_tokens"),
    }
    cites = metrics.citation_metrics(answer, excerpts, item["expected_sources"])
    scores = {
        **metrics.retrieval_metrics(candidates, excerpts, item["expected_sources"]),
        **{k: v for k, v in cites.items() if k != "cited_sources"},
        **metrics.answer_metrics(
            answer,
            item["key_points"],
            answerable=item["answerable"],
            decline_markers=cfg["decline_markers"],
        ),
    }
    return {
        **base,
        "answer": answer,
        "weak_matches": weak,
        "cited_sources": cites["cited_sources"],
        "candidates": [{"filename": c["filename"], "score": c["score"]} for c in candidates],
        "excerpts": [
            {"filename": c["filename"], "score": c["score"], "text": c["text"]} for c in excerpts
        ],
        "metrics": scores,
        "latency_ms": {
            "embedding_ms": (t1 - t0) * 1000,
            "retrieval_ms": (t2 - t1) * 1000,
            "generation_ms": (t3 - t2) * 1000,
            "total_ms": (t3 - t0) * 1000,
        },
        "tokens": tokens,
        "cost_usd": metrics.estimate_cost(tokens, cfg["prices"]),
        "error": None,
    }


def _git_commit() -> str | None:
    """The short hash of the code being evaluated, or None outside a Git checkout."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    return out.stdout.strip() or None


def _review_row(result: dict[str, Any]) -> dict[str, Any]:
    """One review.csv row: the answer, its auto scores and empty human-score columns."""
    m = result.get("metrics", {})
    return {
        "id": result["id"],
        "answerable": result["answerable"],
        "question": result["question"],
        "expected_sources": "; ".join(result["expected_sources"]),
        "key_points": "; ".join(result["key_points"]),
        "answer": result.get("answer") or f"[error: {result.get('error')}]",
        "cited_sources": "; ".join(result.get("cited_sources", [])),
        "auto_key_point_coverage": m.get("key_point_coverage"),
        "auto_citations_grounded": m.get("citations_grounded"),
        **dict.fromkeys(HUMAN_FIELDS, ""),
        "reviewer_notes": "",
    }


def write_run(out_dir: Path, run_info: dict[str, Any], results: list[dict[str, Any]]) -> None:
    """Save a run: results.jsonl, summary.json and review.csv for human scoring."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "results.jsonl").open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = {**run_info, "summary": metrics.summarize(results)}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (out_dir / "review.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=REVIEW_FIELDS)
        writer.writeheader()
        writer.writerows(_review_row(r) for r in results)


def _confirm(cfg: dict[str, Any], items: list[dict[str, Any]], assume_yes: bool) -> bool:
    """Say what the run will spend, and ask before spending it."""
    print(
        f"This run asks {len(items)} questions with {cfg['chat_model']}. Each question makes"
        " one embedding call and one chat call to your AI provider and one Pinecone query,"
        " which uses API credit."
    )
    if assume_yes:
        return True
    return input("Continue? [y/N] ").strip().lower() in ("y", "yes")


def cmd_run(args: argparse.Namespace) -> int:
    """Ask every question in the dataset and save the scored results."""
    cfg, items = _load(args.config)
    limit = args.limit or cfg["max_questions"]
    items = items[:limit] if limit else items
    if not _confirm(cfg, items, args.yes):
        print("Cancelled: nothing was sent.")
        return 1

    backend, live_index = _load_backend(cfg)
    if not cfg["pinecone_index"]:
        print(f'note: searching "{live_index}", the index your app uses (read-only).')
    prompt_file = cfg["system_prompt_file"]
    system_prompt = _resolve(prompt_file).read_text(encoding="utf-8") if prompt_file else None
    started = datetime.now(UTC)
    recorder = _Recorder()
    proxy = _Recording(backend.get_openai(), recorder)
    results = []
    with mock.patch.object(backend, "get_openai", return_value=proxy):
        for n, item in enumerate(items, start=1):
            result = evaluate_one(backend, cfg, item, recorder, system_prompt)
            status = result["error"] or f"{result['latency_ms']['total_ms']:.0f} ms"
            print(f"[{n}/{len(items)}] {item['id']}: {status}", flush=True)
            results.append(result)

    run_info = {
        "run": {
            "started_at": started.isoformat(),
            "finished_at": datetime.now(UTC).isoformat(),
            "git_commit": _git_commit(),
            "embedding_model": backend.config.EMBEDDING_MODEL,
            "embedding_dimensions": backend.config.EMBEDDING_DIMENSIONS,
            "pinecone_index": backend.config.PINECONE_INDEX,
            "system_prompt": prompt_file or "app default",
        },
        "config": cfg,
    }
    out_dir = RESULTS_DIR / f"{started.strftime('%Y%m%d-%H%M%S')}_{cfg['name']}"
    write_run(out_dir, run_info, results)
    print(f"Saved to {out_dir.relative_to(REPO_ROOT)}")
    print("Next: score review.csv by hand (see evaluation/rubric.md), then run `report`.")
    return 0


# =============================================================================
# Loading sample documents into an isolated evaluation index
# =============================================================================

SAMPLE_DOCS_DIR = REPO_ROOT / "evaluation" / "sample-docs"
SAMPLE_FOLDER = "Sample"
INGEST_SUFFIXES = (".pdf", ".docx", ".pptx", ".txt", ".md", ".csv")


def isolation_problem(target: str | None, live: str | None) -> str | None:
    """Why loading documents into ``target`` is refused, or None when it is allowed.

    Loading writes to an index, so it must go to a dedicated evaluation index, never to
    the index the app uses (``live``, from PINECONE_INDEX in .env).
    """
    if not target or not target.strip():
        return (
            'Set "pinecone_index" in the config to a dedicated evaluation index'
            " (for example mba-copilot-eval)."
        )
    if live and target.strip().lower() == live.strip().lower():
        return (
            f'"{target}" is the index your app uses (PINECONE_INDEX in .env). Use a separate'
            " evaluation index, so sample documents never mix with your own."
        )
    return None


def sample_document_id(path: Path) -> str:
    """A stable document ID per file, so loading again replaces the earlier copy."""
    slug = re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")
    return f"eval_{slug or 'document'}"


def _check_index(backend: Any, name: str) -> None:
    """Stop unless the index exists and has the dimension the app's embeddings need."""
    from pinecone import Pinecone

    try:
        described = Pinecone(api_key=backend.config.PINECONE_API_KEY).indexes.describe(name)
    except Exception as exc:
        raise SystemExit(
            f'Can\'t open the Pinecone index "{name}" ({type(exc).__name__}). Create it first:'
            ' see "Isolated knowledge base" in evaluation/README.md.'
        ) from exc
    if described.dimension != backend.config.EMBEDDING_DIMENSIONS:
        raise SystemExit(
            f'The index "{name}" has dimension {described.dimension}; the app needs'
            f" {backend.config.EMBEDDING_DIMENSIONS}."
        )


async def _ingest_files(backend: Any, files: list[Path]) -> int:
    """Parse, embed and store each file with the backend's own upload functions."""
    uploaded_at = datetime.now(UTC).isoformat()
    total = 0
    for path in files:
        document_id = sample_document_id(path)
        filename = f"{SAMPLE_FOLDER}/{path.name}"
        chunks = backend.extract_structured_chunks(backend._FileObj(path.read_bytes(), path.name))
        backend.delete_document(document_id)
        stored = await backend._embed_and_store(
            document_id, filename, uploaded_at, len(chunks), chunks
        )
        print(f"  {filename}: {stored} passages")
        total += stored
    return total


def cmd_ingest(args: argparse.Namespace) -> int:
    """Load documents (by default the synthetic samples) into the config's own index."""
    cfg = load_config(Path(args.config))
    early = isolation_problem(cfg["pinecone_index"], None)
    if early:
        raise ConfigError(early)
    docs_dir = Path(args.docs) if args.docs else SAMPLE_DOCS_DIR
    files = (
        sorted(p for p in docs_dir.iterdir() if p.suffix.lower() in INGEST_SUFFIXES)
        if docs_dir.is_dir()
        else []
    )
    if not files:
        raise ConfigError(f"No documents to load in {docs_dir}.")

    backend, live_index = _load_backend(cfg)
    problem = isolation_problem(cfg["pinecone_index"], live_index)
    if problem:
        raise ConfigError(problem)
    _check_index(backend, cfg["pinecone_index"])
    print(
        f"This loads {len(files)} documents from {docs_dir.name}/ into the Pinecone index"
        f' "{cfg["pinecone_index"]}", replacing any earlier copy of them there. Each passage'
        " is embedded by your AI provider, which uses a little API credit."
    )
    if not args.yes and input("Continue? [y/N] ").strip().lower() not in ("y", "yes"):
        print("Cancelled: nothing was sent.")
        return 1
    total = asyncio.run(_ingest_files(backend, files))
    print(f"Loaded {total} passages. New passages can take a few seconds to become searchable.")
    return 0


# =============================================================================
# Reporting
# =============================================================================


def human_scores(review_csv: Path) -> dict[str, Any]:
    """Mean of each human score (0-2) in a review.csv; blank cells are not yet reviewed."""
    if not review_csv.is_file():
        return {field: {"mean": None, "n": 0} for field in HUMAN_FIELDS}
    with review_csv.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    out: dict[str, Any] = {}
    for field in HUMAN_FIELDS:
        values = []
        for row in rows:
            cell = (row.get(field) or "").strip()
            if cell in ("0", "1", "2"):
                values.append(int(cell))
            elif cell:
                print(
                    f"note: {review_csv.parent.name} {row.get('id')}: {field}={cell!r} is"
                    " not 0, 1 or 2; skipped.",
                    file=sys.stderr,
                )
        out[field] = {"mean": sum(values) / len(values) if values else None, "n": len(values)}
    return out


def _fmt(value: Any, kind: str, n: int | None = None) -> str:
    """A table cell: a percentage, a plain number, or n/a."""
    if value is None:
        return "n/a"
    text = {
        "pct": f"{value * 100:.0f}%",
        "num": f"{value:.2f}",
        "int": f"{value:,.0f}",
        "usd": f"${value:.4f}",
    }[kind]
    return f"{text} (n={n})" if n is not None else text


# Report rows: (section, label, how to read the value from a run, format).
_ROWS: list[tuple[str, str, str, str]] = [
    ("Retrieval (measured)", "Expected source retrieved (hit rate)", "m:source_hit", "pct"),
    ("Retrieval (measured)", "Expected-source recall", "m:source_recall", "pct"),
    ("Retrieval (measured)", "Excerpt precision", "m:excerpt_precision", "pct"),
    ("Retrieval (measured)", "Mean reciprocal rank", "m:reciprocal_rank", "num"),
    ("Retrieval (measured)", "Mean relevance score of excerpts", "m:mean_score", "num"),
    ("Citations (measured)", "Answers with a citation", "m:has_citation", "pct"),
    ("Citations (measured)", "Citations grounded in excerpts", "m:citations_grounded", "pct"),
    ("Citations (measured)", "Citations to expected sources", "m:citations_expected", "pct"),
    ("Answer (proxy)", "Key-point coverage", "m:key_point_coverage", "pct"),
    ("Answer (proxy)", "False decline (answerable)", "m:false_decline", "pct"),
    ("Answer (proxy)", "Correct abstention (unanswerable)", "m:abstained_correctly", "pct"),
    ("Human review (0-2)", "Answer accuracy", "h:human_accuracy", "num"),
    ("Human review (0-2)", "Citation support", "h:human_citation_support", "num"),
    ("Human review (0-2)", "Groundedness", "h:human_groundedness", "num"),
    ("Human review (0-2)", "Completeness", "h:human_completeness", "num"),
    ("Latency (measured)", "Total, median ms", "l:total_ms:p50", "int"),
    ("Latency (measured)", "Total, 95th percentile ms", "l:total_ms:p95", "int"),
    ("Latency (measured)", "Generation, median ms", "l:generation_ms:p50", "int"),
    ("Latency (measured)", "Retrieval, median ms", "l:retrieval_ms:p50", "int"),
    ("Latency (measured)", "Query embedding, median ms", "l:embedding_ms:p50", "int"),
    ("Tokens and cost", "Prompt tokens (total)", "t:prompt_tokens", "int"),
    ("Tokens and cost", "Completion tokens (total)", "t:completion_tokens", "int"),
    ("Tokens and cost", "Embedding tokens (total)", "t:embedding_tokens", "int"),
    ("Tokens and cost", "Estimated cost per question", "c:mean_per_question", "usd"),
    ("Tokens and cost", "Estimated cost (total)", "c:total", "usd"),
]


def _cell(run: dict[str, Any], source: str, kind: str) -> str:
    """Read one report value from a run's summary and human scores."""
    prefix, _, rest = source.partition(":")
    summary = run["summary"]
    if prefix == "m":
        entry = summary["metrics"].get(rest, {})
        return _fmt(entry.get("mean"), kind, entry.get("n"))
    if prefix == "h":
        entry = run["human"][rest]
        return _fmt(entry["mean"], kind, entry["n"])
    if prefix == "l":
        part, stat = rest.split(":")
        return _fmt(summary["latency_ms"][part][stat], kind)
    if prefix == "t":
        entry = summary["tokens"][rest]
        return _fmt(entry["total"] if entry["reported_for"] else None, kind, entry["reported_for"])
    entry = summary["cost_usd"]
    return _fmt(entry[rest], kind, entry["computed_for"])


def render_report(runs: list[dict[str, Any]]) -> str:
    """A Markdown report with one column per run, for reading or comparing settings."""
    header = "| | " + " | ".join(r["dir"] for r in runs) + " |"
    rule = "|---|" + "---|" * len(runs)
    setting_rows = [
        ("Chat model", lambda r: r["config"]["chat_model"]),
        ("Passages read (top_k)", lambda r: r["config"]["top_k"]),
        ("Minimum relevance", lambda r: r["config"]["min_score"]),
        ("Candidates retrieved", lambda r: r["config"]["retrieval_top_k"]),
        ("Pinecone index", lambda r: r["run"]["pinecone_index"]),
        ("Dataset", lambda r: r["config"]["dataset"]),
        ("Code version", lambda r: r["run"]["git_commit"]),
        (
            "Questions (ok / failed)",
            lambda r: f"{r['summary']['succeeded']} / {r['summary']['failed']}",
        ),
    ]
    lines = ["# Evaluation report", "", "## Settings", "", header, rule]
    lines += [
        f"| {label} | " + " | ".join(str(get(r)) for r in runs) + " |"
        for label, get in setting_rows
    ]
    section = None
    for name, label, source, kind in _ROWS:
        if name != section:
            section = name
            lines += ["", f"## {name}", "", header, rule]
        lines.append(f"| {label} | " + " | ".join(_cell(r, source, kind) for r in runs) + " |")
    lines += [
        "",
        "Measured: computed exactly from the run. Proxy: an automatic approximation that a"
        " reviewer should confirm. Human review: scores entered in review.csv (see"
        " evaluation/rubric.md); n is the number of questions each value covers.",
    ]
    return "\n".join(lines) + "\n"


def cmd_report(args: argparse.Namespace) -> int:
    """Print (and save) a report for one run, or a comparison of several."""
    runs = []
    for run_dir in map(Path, args.runs):
        summary_file = run_dir / "summary.json"
        if not summary_file.is_file():
            raise ConfigError(f"No summary.json in {run_dir}: is it a run folder?")
        saved = json.loads(summary_file.read_text(encoding="utf-8"))
        saved |= {"dir": run_dir.name, "human": human_scores(run_dir / "review.csv")}
        runs.append(saved)
    report = render_report(runs)
    out = Path(args.out) if args.out else Path(args.runs[0]) / "report.md"
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved to {out}")
    return 0


# =============================================================================
# Command line
# =============================================================================


def main(argv: list[str] | None = None) -> int:
    """Parse the command line and run the chosen command."""
    parser = argparse.ArgumentParser(
        prog="python -m evaluation.run_eval",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="check a config and dataset (offline)")
    validate.add_argument("--config", required=True)
    validate.set_defaults(func=cmd_validate)
    ingest = sub.add_parser(
        "ingest", help="load sample documents into an isolated evaluation index (uses API credit)"
    )
    ingest.add_argument("--config", required=True)
    ingest.add_argument("--docs", help="folder of documents (default: evaluation/sample-docs)")
    ingest.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    ingest.set_defaults(func=cmd_ingest)
    run = sub.add_parser("run", help="ask every question (uses API credit)")
    run.add_argument("--config", required=True)
    run.add_argument("--limit", type=int, help="ask only the first N questions")
    run.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    run.set_defaults(func=cmd_run)
    report = sub.add_parser("report", help="report or compare saved runs (offline)")
    report.add_argument("runs", nargs="+", help="run folders under evaluation/results/")
    report.add_argument("--out", help="where to save the Markdown report")
    report.set_defaults(func=cmd_report)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
