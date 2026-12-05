# Evaluation Report

This report keeps three kinds of evidence apart:

| Kind | What it shows | Status |
|---|---|---|
| **Software tests** | The code does what it was written to do: builds, unit tests, deployment checks | Completed (Section 1) |
| **Preliminary qualitative findings** | Informal observations from using the copilot for coursework | Recorded (Section 2); not benchmark results |
| **Answer-quality evaluation** | How accurate, well-sourced, fast and costly the answers are, measured on a defined question set | **Not yet run** (Sections 3 and 4) |

Passing software tests does not show that answers are good, and the preliminary findings
are not measurements. **No answer-quality, latency or cost results exist yet**; the result
tables in Section 4 are intentionally empty and will be filled in only from actual runs.

The framework, metrics and rubric are described in
[`evaluation/README.md`](../evaluation/README.md) and
[`evaluation/rubric.md`](../evaluation/rubric.md).

## 1. Completed software and deployment tests

These tests check software behaviour and configuration. **They do not measure answer
quality.**

| Date | Test | Scope | Result | Evidence |
|---|---|---|---|---|
| 2026-12-02 | Deployment health check (`npm run doctor`) | Both keys valid, Pinecone index ready (1,024 dimensions), Vercel linked, keys on Vercel, private Blob store connected, site reachable | All checks passed | Command output at setup |
| 2026-12-02 | Lint (`npm run lint`) | Whole frontend after the redesign and course picker | Passed, no findings | Command output |
| 2026-12-02 | Production build (`npm run build`) | Whole frontend after the redesign and course picker | Built successfully | Command output |
| 2026-12-02 | JavaScript unit tests (`npm run test:js`) | 137 tests, including 2 new tests for the course picker's selection logic | 137 passed, 0 failed | Command output |
| 2026-12-05 | Evaluation framework unit tests (`tests/test_eval_metrics.py`) | 16 tests of the framework's own code: citation parsing, retrieval and citation metrics, key-point coverage, abstention, cost estimation, aggregation, config and dataset validation, and the guard that keeps `ingest` away from the app's index | 16 passed, 0 failed | Command output |
| 2026-12-05 | Evaluation runner, offline checks | Config validation; scoring and report generation with a stand-in backend (no API calls); `run` and `ingest` stop without contacting any service when cancelled, when no separate index is set, or when the backend's packages are missing | Worked as designed | Command output; the stand-in data was discarded |
| 2026-12-05 | Full test suite (`npm test`) | 112 Python tests (the original backend suite plus the 16 evaluation tests) under pytest, and 137 JavaScript tests | 249 passed, 0 failed. 6 warnings, all from existing dependencies or backend setup, none from the evaluation code | Command output |
| 2026-12-05 | Python lint, format and type checks (`ruff check`, `ruff format --check`, `ty check`) | All Python code, including `evaluation/` | Passed after one quote-style formatting fix in `evaluation/run_eval.py` | Command output |

### Not yet verified

- **`ingest` and `run` against live services** have not been executed.
- **An end-to-end answer on the live site** (sign in, upload, ask, see sources) has not
  been recorded as a formal test.
- **The redesigned interface** was verified by build and tests, not by a recorded visual
  review.

## 2. Preliminary qualitative findings

**What these are.** While using the copilot for my own coursework, I noticed the patterns
below. They are informal, manual observations. They were not recorded systematically, the
number of occurrences was not counted, and the questions and documents involved are course
materials, which are not disclosed here. **They are not benchmark results and should not
be read as rates or measurements.** They are reported because they shaped the evaluation
design.

| # | Observation | Interpretation | How it shaped the evaluation |
|---|---|---|---|
| 1 | **Incomplete knowledge coverage could lead to incorrect answers.** When the documents I had uploaded did not fully cover a topic, some answers were incorrect. | Retrieval can only surface what has been indexed. When coverage is partial, the closest passages may be related but insufficient, and the model may fill the gap. | The test set includes questions the documents do not answer (scored for correct abstention), and a knowledge-coverage experiment is proposed (Phase 6). |
| 2 | **Adding a more authoritative document improved an answer.** After I uploaded a more authoritative source on a topic, the answer to the same question improved. | Answer quality depends on the knowledge base, not only on the model and retrieval settings. | The framework compares knowledge bases as well as settings (`pinecone_index` in a config). Phase 6 tests the effect with and without an authoritative document. |
| 3 | **Answers could be incorrect despite providing citations.** Some answers cited a source document and were still wrong. | A citation shows which document a passage came from, not that the passage supports the claim. | Citation quality is scored twice: automatically (was the cited file actually retrieved?) and by a reviewer (does the cited passage support the claim?), separately from answer accuracy. The README advises users to check the cited passage. |

## 3. Proposed answer-quality evaluation

Each phase that calls the AI provider or Pinecone uses API credit, and Phase 3 needs a new
Pinecone index. **Each needs the owner's approval before it is run.** The commands are in
[`evaluation/README.md`, "Smoke test, then comparison"](../evaluation/README.md#smoke-test-then-comparison).

| Phase | What | Needs | Status |
|---|---|---|---|
| 1. Static checks | Run `npm test` (pytest + Node), `ruff check`, `ruff format --check`, `ty check` | `uv` and `npm run setup` | **Done** 2026-12-05 (Section 1) |
| 2. Manual functional tests | The test cases in Section 5, on the live site | The deployed site | Not started |
| 3. Isolated knowledge base | Create the index `mba-copilot-eval` (1,024 dimensions, cosine) in Pinecone; load the synthetic documents with `ingest` | Approval to create the index and use API credit | Not started |
| 4. Smoke test | `run --limit 3` with `configs/baseline.json`: confirms the pipeline end to end on three questions | Phase 3; approval for API usage | Not started |
| 5. Baseline and comparison | Full synthetic set (10 questions) with `baseline.json` and with `strict-relevance.json`; human review of every answer; repeat both runs to check that differences hold | As above | Not started |
| 6. Knowledge-coverage experiment | The same questions against an index with and without an authoritative document for a topic (following preliminary findings 1 and 2) | As above | Not started |
| 7. Private course set | 20-30 questions written from my own course materials, stored in `evaluation/private/` (never published); reported only as aggregate metrics | Approval for API usage | Not started |

**Synthetic set composition** (`evaluation/datasets/sample-synthetic.jsonl`): 10 questions
over three fictional documents (pricing, capital budgeting, operations): 3 fact lookups,
2 calculations, 1 concept question, 1 reasoning question, 1 cross-document question and 2
questions the documents do not answer.

## 4. Results

*To be completed from actual runs. Every value will state its sample size (n), the
configuration and the code version.*

### 4.1 Synthetic set, baseline configuration

| Metric | Type | Result |
|---|---|---|
| Expected source retrieved (hit rate) | Measured | Not yet run |
| Expected-source recall | Measured | Not yet run |
| Excerpt precision | Measured | Not yet run |
| Mean reciprocal rank | Measured | Not yet run |
| Answers with a citation | Measured | Not yet run |
| Citations grounded in excerpts | Measured | Not yet run |
| Key-point coverage | Proxy | Not yet run |
| Correct abstention (unanswerable questions) | Proxy | Not yet run |
| Answer accuracy (0-2) | Human review | Not yet run |
| Citation support (0-2) | Human review | Not yet run |
| Groundedness (0-2) | Human review | Not yet run |
| Completeness (0-2) | Human review | Not yet run |
| Total response time, median and 95th percentile | Measured | Not yet run |
| Tokens per question | Measured, where reported | Not yet run |
| Estimated cost per question | Computed from tokens and the provider's current prices | Not yet run |

### 4.2 Configuration comparison

Not yet run. `uv run python -m evaluation.run_eval report <baseline run> <variant run>` produces
the comparison table.

### 4.3 Private course set

Not yet run. Only aggregate metrics will be reported; questions, answers and passages stay
private.

## 5. Manual functional test cases

| ID | Feature | Steps | Expected result | Status |
|---|---|---|---|---|
| M1 | Sign-in | Open the site signed out; enter a wrong password, then the right one | Wrong password rejected with a message; right one opens the app | Not yet run |
| M2 | Folder upload | Upload the `evaluation/sample-docs` folder | Three documents appear under one folder; all ticked | Not yet run |
| M3 | Cited answer | Ask "What is the NPV of the NovaFab machine?" | Answer gives $68,618 and cites `capital-budgeting-notes.md`; **Sources Used** lists the passage | Not yet run |
| M4 | Unanswerable question | Ask "Who is the CEO of NovaFab?" | Says the documents don't cover it; any general knowledge is labelled | Not yet run |
| M5 | Course picker | Create two folders with one document each; click each course button | Only that folder's documents are ticked; header reads "Searching 1 selected document"; the button is highlighted | Not yet run |
| M6 | Course picker, mixed selection | Tick documents from two folders by hand | No course button is highlighted | Not yet run |
| M7 | Weak-match warning | Set Minimum Relevance to its highest value in Settings; ask any question | Weak-match notice shown under **Sources Used** | Not yet run |
| M8 | Citation display | Expand **Sources Used** on any answer | Numbered cards with file name, relevance bar and percentage | Not yet run |

## 6. Threats to validity

- **Small sample.** Ten synthetic questions can reveal clear failures but cannot support
  fine-grained comparisons; differences of one or two questions are not meaningful.
- **Synthetic documents are short and clean.** Real course materials (long PDFs, slides,
  tables) are harder to retrieve from, so the private course set (Phase 7) matters more
  for real-world quality.
- **Answers vary between runs.** Generation uses temperature 0.3; repeated runs are needed
  before concluding that one configuration is better.
- **Lexical proxies.** Key-point coverage and abstention detection match words, not
  meaning; they guide review and do not replace it.
- **Single reviewer.** Human scores from one reviewer are subjective; a second,
  independent reviewer would improve reliability.
- **Latency vantage point.** Latency measured from a laptop includes the network path to
  each provider and is not the latency users see through the deployed app.
- **Anecdotal findings.** The preliminary findings in Section 2 come from unstructured use
  and may not generalize; the proposed phases are designed to test them.
