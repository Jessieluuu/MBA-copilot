# Evaluation Report

This report separates **completed** testing (with dates and evidence) from **proposed**
testing that has not yet been run. **No answer-quality, latency or cost results exist
yet**; the result tables in Section 3 are intentionally empty and will be filled in only
from actual runs.

The framework, metrics and rubric are described in
[`evaluation/README.md`](../evaluation/README.md) and
[`evaluation/rubric.md`](../evaluation/rubric.md).

## 1. Completed testing

| Date | Test | Scope | Result | Evidence |
|---|---|---|---|---|
| 2026-12-02 | Deployment health check (`npm run doctor`) | Both keys valid, Pinecone index ready (1,024 dimensions), Vercel linked, keys on Vercel, private Blob store connected, site reachable | All checks passed | Command output at setup |
| 2026-12-02 | Lint (`npm run lint`) | Whole frontend after the redesign and course picker | Passed, no findings | Command output |
| 2026-12-02 | Production build (`npm run build`) | Whole frontend after the redesign and course picker | Built successfully | Command output |
| 2026-12-02 | JavaScript unit tests (`npm run test:js`) | 137 tests, including 2 new tests for the course picker's selection logic | 137 passed, 0 failed | Command output |
| 2026-12-05 | Evaluation framework unit tests (`tests/test_eval_metrics.py`) | 13 tests: citation parsing, retrieval and citation metrics, key-point coverage, abstention, cost estimation, aggregation, config and dataset validation | 13 passed, 0 failed (run directly with Python 3.12; not yet run under pytest) | Command output |
| 2026-12-05 | Evaluation runner, offline smoke test | Config validation; scoring and report generation with a stand-in backend (no API calls); confirmation prompt cancels without sending anything | Worked as designed | Command output; the stand-in data was discarded |

These checks show that the application builds, its automated tests pass, the deployment is
configured correctly, and the evaluation framework's scoring logic behaves as specified.
**They say nothing about answer quality.**

### Not yet verified

- **Answer quality, retrieval relevance, citation correctness, latency and cost:** not
  measured (Section 2).
- **The original Python test suite** (pytest, about 64 tests) and the Python lint and type
  checks (Ruff, ty) have not been run in my environment, because they need `uv`, which is
  not installed. The new evaluation code has therefore not yet been checked by Ruff or ty.
- **An end-to-end answer on the live site** (sign in, upload, ask, see sources) has not
  been recorded as a test.
- **The redesigned interface** was verified by build and tests, not by a recorded visual
  review.

## 2. Proposed testing

Each step that calls the AI provider or Pinecone uses API credit and needs the owner's
approval before it is run.

| Phase | What | Needs | Status |
|---|---|---|---|
| 1. Static checks | Install `uv`; run `npm test` (pytest + Node), `ruff check`, `ruff format --check`, `ty check` | Approval to install `uv` | Not started |
| 2. Manual functional tests | The test cases in Section 4, on the live site | The deployed site | Not started |
| 3. Smoke run | `run --limit 3` with `configs/baseline.json` on the synthetic set | Sample documents in an index; approval for API usage | Not started |
| 4. Baseline | Full synthetic set (10 questions) with the app's default settings; human review of all answers | As above | Not started |
| 5. Comparison | `configs/strict-relevance.json` (4 passages, 45% minimum relevance) against the baseline; repeat both runs to check that differences hold | As above | Not started |
| 6. Private course set | 20-30 questions written from my own course materials, stored in `evaluation/private/` (never published); reported only as aggregate metrics | Approval for API usage | Not started |

**Synthetic set composition** (`evaluation/datasets/sample-synthetic.jsonl`): 10 questions
over three fictional documents (pricing, capital budgeting, operations): 3 fact lookups,
2 calculations, 1 concept question, 1 reasoning question, 1 cross-document question and 2
questions the documents do not answer.

## 3. Results

*To be completed from actual runs. Every value will state its sample size (n), the
configuration and the code version.*

### 3.1 Synthetic set, baseline configuration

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

### 3.2 Configuration comparison

Not yet run. `python -m evaluation.run_eval report <baseline run> <variant run>` produces
the comparison table.

### 3.3 Private course set

Not yet run. Only aggregate metrics will be reported; questions, answers and passages stay
private.

## 4. Manual functional test cases

| ID | Feature | Steps | Expected result | Status |
|---|---|---|---|---|
| M1 | Sign-in | Open the site signed out; enter a wrong password, then the right one | Wrong password rejected with a message; right one opens the app | Not yet run |
| M2 | Folder upload | Upload the `evaluation/sample-docs` folder | Three documents appear under one folder; all ticked | Not yet run |
| M3 | Grounded answer | Ask "What is the NPV of the NovaFab machine?" | Answer gives $68,618 and cites `capital-budgeting-notes.md`; **Sources Used** lists the passage | Not yet run |
| M4 | Unanswerable question | Ask "Who is the CEO of NovaFab?" | Says the documents don't cover it; any general knowledge is labelled | Not yet run |
| M5 | Course picker | Create two folders with one document each; click each course button | Only that folder's documents are ticked; header reads "Searching 1 selected document"; the button is highlighted | Not yet run |
| M6 | Course picker, mixed selection | Tick documents from two folders by hand | No course button is highlighted | Not yet run |
| M7 | Weak-match warning | Set Minimum Relevance to its highest value in Settings; ask any question | Weak-match notice shown under **Sources Used** | Not yet run |
| M8 | Citation display | Expand **Sources Used** on any answer | Numbered cards with file name, relevance bar and percentage | Not yet run |

## 5. Threats to validity

- **Small sample.** Ten synthetic questions can reveal clear failures but cannot support
  fine-grained comparisons; differences of one or two questions are not meaningful.
- **Synthetic documents are short and clean.** Real course materials (long PDFs, slides,
  tables) are harder to retrieve from, so the private course set (Phase 6) matters more
  for real-world quality.
- **Answers vary between runs.** Generation uses temperature 0.3; repeated runs are needed
  before concluding that one configuration is better.
- **Lexical proxies.** Key-point coverage and abstention detection match words, not
  meaning; they guide review and do not replace it.
- **Single reviewer.** Human scores from one reviewer are subjective; a second,
  independent reviewer would improve reliability.
- **Latency vantage point.** Latency measured from a laptop includes the network path to
  each provider and is not the latency users see through the deployed app.
