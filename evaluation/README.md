# Evaluation Framework

A reusable framework for measuring the quality, speed and cost of the copilot's answers,
and for comparing configurations: retrieval settings, chat models and knowledge bases
(Pinecone indexes).

> **Status.** The framework is built, and its own code is covered by offline unit tests.
> **It has not yet been run against the live AI provider or Pinecone, so no evaluation
> results exist yet.** See [`docs/evaluation-report.md`](../docs/evaluation-report.md) for
> what has and has not been tested.

## Software tests versus answer-quality evaluation

These are different activities, and passing one says nothing about the other:

| | Software tests | Answer-quality evaluation |
|---|---|---|
| Question answered | Does the framework's code compute what it should? | How good are the copilot's answers? |
| Where | `tests/test_eval_metrics.py` (16 tests), run by `npm test` | `run_eval.py run` on a question set, plus human review |
| Calls AI or Pinecone | No: fixed inputs, offline | Yes: uses API credit |
| Example | "A citation to a file that wasn't retrieved lowers the grounded share" | "On the synthetic set, X% of answers cited a retrieved file" |
| Status | 16 passing | Not yet run |

The unit tests use made-up inputs to check the scoring logic; their inputs are never
reported as results.

## What's here

```text
evaluation/
├── README.md                     This guide
├── rubric.md                     Metric definitions and human scoring scales
├── run_eval.py                   Command-line runner: validate, ingest, run, report
├── metrics.py                    Scoring functions (standard library only, no network)
├── configs/
│   ├── baseline.json             The app's default settings
│   └── strict-relevance.json     An example variant to compare against the baseline
├── datasets/
│   └── sample-synthetic.jsonl    10 questions about the synthetic sample documents
├── sample-docs/                  3 fictional business documents (safe to share publicly)
├── templates/
│   └── manual-evaluation.csv     Score sheet for testing by hand on the live site
├── private/                      (Git-ignored) your course-specific question sets
└── results/                      (Git-ignored) run outputs, which quote your documents
```

## Two ways to evaluate

| | Manual | Automated |
|---|---|---|
| How | Ask each question on the live site and fill in `templates/manual-evaluation.csv` | `run_eval.py run` asks every question through the backend and saves scored results |
| Needs | The deployed site | `uv` (installs Python), the keys in `.env`, API credit |
| Best for | A first quality check; demonstrating the product | Repeatable comparisons between configurations |
| Human review | All four scales | All four scales, in the generated `review.csv` |

Both use the same rubric ([`rubric.md`](rubric.md)), so their scores can be compared.

## What gets measured

| Dimension | Metrics | Collected |
|---|---|---|
| Answer accuracy | Key-point coverage, false decline, correct abstention | Proxy (automatic) + human review |
| Retrieval relevance | Hit rate, expected-source recall, excerpt precision, MRR, mean relevance score | Measured (automatic) |
| Citation correctness | Citation rate, citations grounded in excerpts, citations to expected sources | Measured (automatic) + human review |
| Response latency | Embedding, retrieval, generation and total time (median, 95th percentile) | Measured (automatic) |
| Token usage and cost | Prompt, completion and embedding tokens; estimated cost | Measured where the provider reports usage; cost only when prices are configured |

## Running the automated evaluation

> **Cost and data.** `run` sends each question to your AI provider and Pinecone using the
> keys in `.env`, which uses API credit: one embedding call, one Pinecone query and one chat
> call per question. It shows how many questions it will ask and waits for confirmation.
> It doesn't print keys; if a question fails, it records only the error type.

### 1. Prepare a knowledge base

The questions must be asked of an index that holds the documents they refer to. For the
sample dataset, that means the three files in `sample-docs/`.

- **Recommended: an isolated evaluation index** that holds only the sample documents.
  The shipped configs point at `mba-copilot-eval`, and the `ingest` command loads the
  documents into it (see [Isolated knowledge base](#isolated-knowledge-base)). Your own
  copilot and its documents are untouched, and course documents can't affect the scores.
- **Alternative: your own copilot.** Upload the `sample-docs` folder with **Upload
  Folder**, and set `pinecone_index` to `null` in the config. Your course documents are
  searched too, which can lower excerpt precision. Delete the folder afterwards if you
  don't want it there.

### 2. Validate (offline, free)

```bash
uv run python -m evaluation.run_eval validate --config evaluation/configs/baseline.json
```

This checks the config and the dataset and lists any metrics that will be skipped, without
calling any service.

### 3. Run (uses API credit)

The backend's Python packages are needed, so run it with `uv` from the repository root
(`npm run setup` installs them):

```bash
uv run --env-file .env python -m evaluation.run_eval run --config evaluation/configs/baseline.json
```

`--limit 3` asks only the first three questions, which is a cheap first test. Results are
saved to `evaluation/results/<timestamp>_<config name>/`:

| File | Contents |
|---|---|
| `results.jsonl` | One record per question: the answer, retrieved passages, metrics, latency and tokens |
| `summary.json` | The config used, the code version (Git commit) and aggregate metrics |
| `review.csv` | One row per answer, with empty columns for the human scores |

### 4. Review by hand

Open `review.csv` in a spreadsheet and score each answer from 0 to 2 on the four scales in
[`rubric.md`](rubric.md). Leave a cell blank if you haven't reviewed it.

### 5. Report and compare (offline, free)

```bash
uv run python -m evaluation.run_eval report evaluation/results/<run>
uv run python -m evaluation.run_eval report evaluation/results/<run A> evaluation/results/<run B>
```

The report shows each run in its own column, so different settings can be compared side by
side. It is printed and saved as `report.md` in the first run's folder. Every value shows
its sample size (n).

## Isolated knowledge base

An isolated index keeps the evaluation separate from your copilot: the sample documents
never appear in your app, and your course documents never affect the scores.

1. **Create the index (a new Pinecone resource, free within plan limits).** At
   [app.pinecone.io](https://app.pinecone.io), open **Database > Indexes** and create an
   index with these settings, which match the app's own index:
   - Name: `mba-copilot-eval`
   - Dimension: `1024` (if Pinecone offers an embedding-model preset, choose to set the
     dimension yourself)
   - Metric: `cosine`
   - Type: serverless, AWS, `us-east-1`

   Pinecone's free plan limits how many indexes you can have; check that there is room.
2. **Load the sample documents** (uses a little API credit: one embedding call per
   passage, a handful in total for the three short documents):

   ```bash
   uv run --env-file .env python -m evaluation.run_eval ingest --config evaluation/configs/baseline.json
   ```

   `ingest` refuses to write to the index your app uses (`PINECONE_INDEX` in `.env`),
   checks that the target index exists with 1,024 dimensions, and asks before sending
   anything. Each file is stored under a stable ID in a folder named `Sample`, so running
   it again replaces the earlier copy rather than duplicating it.
3. **When you're finished,** delete `mba-copilot-eval` in the Pinecone console. It holds
   only the sample documents.

## Smoke test, then comparison

Run these from the repository root, in order. Steps 3-6 use API credit; stop after any
step whose output looks wrong.

| Step | Command | Calls | What to check |
|---|---|---|---|
| 0. One-time setup | Install [uv](https://docs.astral.sh/uv/), then `npm run setup` | None | Finishes without errors |
| 1. Validate both configs | `uv run python -m evaluation.run_eval validate --config evaluation/configs/baseline.json` (and the same for `strict-relevance.json`) | None | "Config OK", 10 questions, `pinecone_index=mba-copilot-eval` |
| 2. Create the index | Pinecone console, as above | None | `mba-copilot-eval` listed with 1,024 dimensions |
| 3. Load the sample documents | `uv run --env-file .env python -m evaluation.run_eval ingest --config evaluation/configs/baseline.json` | One embedding call per passage | Three files listed with their passage counts |
| 4. Smoke test (3 questions) | `uv run --env-file .env python -m evaluation.run_eval run --config evaluation/configs/baseline.json --limit 3` | 3 embedding calls, 3 Pinecone queries, 3 chat calls | Three lines with a time and no error type; open the run's `review.csv` and read the three answers |
| 5. Full baseline | the same `run` command without `--limit` | 10 of each | `Saved to evaluation/results/<timestamp>_baseline` |
| 6. Strict-relevance variant | `uv run --env-file .env python -m evaluation.run_eval run --config evaluation/configs/strict-relevance.json` | 10 of each | `Saved to evaluation/results/<timestamp>_strict-relevance` |
| 7. Human review | Score `review.csv` in both run folders (0-2 scales in [`rubric.md`](rubric.md)) | None | Every row scored, or blanks left for unreviewed rows |
| 8. Compare | `uv run python -m evaluation.run_eval report evaluation/results/<baseline run> evaluation/results/<strict run>` | None | One column per run; each value shows its sample size |

**Reading the comparison.** The strict variant changes two settings at once (4 passages
instead of 8, 45% minimum relevance instead of 30%), so the comparison shows their
combined effect. Answers vary between runs, so repeat steps 5 and 6 before concluding that
one configuration is better; with 10 questions, a difference of one or two answers is not
meaningful.

## Configuring a run

A config is a JSON file. Keys starting with `_` are comments; any other unknown key is an
error, so a misspelled setting can't silently fall back to its default.

| Key | Default | Meaning |
|---|---|---|
| `name` | required | Names the results folder (letters, digits, `.`, `_`, `-`) |
| `dataset` | required | Path to a `.jsonl` question set, relative to the repository root |
| `chat_model` | `gpt-4o-mini` | The model that writes answers |
| `top_k` | `8` | Passages the model reads (the app's "Passages to Use") |
| `min_score` | `0.3` | Relevance a passage needs (the app's "Minimum Relevance") |
| `retrieval_top_k` | `20` | Candidate passages retrieved from Pinecone before filtering |
| `pinecone_index` | `null` | Index to search (and, for `ingest`, to load). `null` searches `PINECONE_INDEX` from `.env`, read-only; `ingest` requires a separate index. The shipped configs use `mba-copilot-eval`. |
| `system_prompt_file` | `null` | A text file of answer instructions; `null` uses the app's default prompt |
| `decline_markers` | see `metrics.py` | Phrases that mean "the documents don't cover this" |
| `prices` | all `null` | US dollars per million tokens: `chat_input_per_million`, `chat_output_per_million`, `embedding_per_million`. Copy current prices from your provider; cost is left blank while any is `null`. |
| `max_questions` | `null` | Ask only the first N questions |

The embedding model is fixed by the index: an index built with one embedding model can't
be searched with another. To compare embedding models or chunk sizes, build a separate
index for each and point `pinecone_index` at it.

## Writing a question set

One JSON object per line:

```json
{"id": "finance-01", "question": "What is the NPV of the NovaFab machine?", "expected_sources": ["capital-budgeting-notes.md"], "key_points": ["68,618|68618", "positive"], "tags": ["finance"]}
{"id": "unanswerable-01", "question": "Who is the CEO of NovaFab?", "answerable": false}
```

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Unique identifier |
| `question` | yes | The question, as a student would ask it |
| `expected_sources` | no | Documents a correct answer draws on. A file name matches the same file in any folder. |
| `key_points` | no | Facts a correct answer includes; alternatives separated by `\|` |
| `answerable` | no (default `true`) | `false` for questions the documents do not answer |
| `document_ids` | no | Limit the search to these document IDs, like ticking documents in the app |
| `tags` | no | Labels for grouping, such as `calculation` or `cross-document` |

**Course materials stay private.** Save question sets built from course documents in
`evaluation/private/` (Git-ignored), and point a config there, for example
`"dataset": "evaluation/private/marketing.jsonl"`. Keep configs that name private datasets
in `evaluation/private/` as well.

## Design notes

- **Same code path as the app.** `run` calls the backend functions the app's `/chat`
  endpoint uses (`generate_embedding`, `query_similar`, `pick_excerpts`,
  `generate_answer`), so a change to the backend is evaluated as deployed. Each question is
  asked on its own, without chat history.
- **Measured versus judged.** Automatic metrics are labelled *measured* or *proxy*, and
  human scores are reported separately, each with its sample size.
- **No invented numbers.** Token counts come only from provider responses, and costs only
  from prices the evaluator enters.
