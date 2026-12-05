# Evaluation Rubric

This rubric defines every metric the evaluation framework reports, how it is collected,
and how a reviewer scores the metrics that need human judgment.

## How each metric is collected

| Type | Meaning | Who produces it |
|---|---|---|
| **Measured** | Computed exactly from what the system did (timings, token counts, which files were retrieved and cited). | `run_eval.py`, automatically |
| **Proxy** | An automatic approximation of a judgment, such as whether the answer mentions the expected key points. Useful for comparing runs; not a substitute for review. | `run_eval.py`, automatically |
| **Human review** | A reviewer's score from 0 to 2, entered in the run's `review.csv`. | A person, using the scales below |

## Automatic metrics

### Retrieval relevance (measured)

Computed against each question's `expected_sources`: the documents a correct answer
should draw on. Questions without expected sources (the "unanswerable" ones) are skipped.

| Metric | Definition |
|---|---|
| Hit rate | Share of questions where at least one expected document was among the passages the model read. |
| Expected-source recall | Share of a question's expected documents that were among the passages the model read, averaged across questions. |
| Excerpt precision | Share of the passages the model read that came from an expected document. Low precision means the model was given off-topic text. |
| Mean reciprocal rank (MRR) | 1 / the rank of the first retrieved candidate from an expected document (1.0 = ranked first; 0 = not retrieved). |
| Mean relevance score | The average cosine similarity, from Pinecone, of the passages the model read. The app shows this score as "Relevance". |

### Citation correctness (measured)

The default system prompt asks the model to cite each claim as `(Source: filename)`. The
framework reads those citations from the answer text.

| Metric | Definition |
|---|---|
| Answers with a citation | Share of answers that cite at least one document. |
| Citations grounded in excerpts | Share of cited files that were actually among the passages the model read. A citation to any other file is unsupported by construction. |
| Citations to expected sources | Share of cited files that are expected sources for the question. |

A grounded citation can still attach a claim to the wrong passage. Checking that needs a
reviewer: see **Citation support** below.

### Answer accuracy (proxy)

| Metric | Definition |
|---|---|
| Key-point coverage | Share of the question's `key_points` that appear in the answer, ignoring case and spacing. Alternatives are separated by `\|` (for example `net present value\|NPV`). A correct answer in different words scores low, so treat this as a signal for review, not a grade. |
| False decline | For questions the documents do answer: share of answers that said the documents don't cover the question. |
| Correct abstention | For questions the documents do not answer: share of answers that said so. The phrases checked are listed in the config's `decline_markers`. |

### Response latency (measured)

Wall-clock time for each step, measured by the evaluation script on the machine that runs
it: query embedding, Pinecone retrieval, answer generation and total. The report shows the
median and 95th percentile. Latency measured from a laptop includes the network path to
each provider, so it differs from latency inside the deployed app.

### Token usage and estimated cost (measured, where available)

Token counts are read from the `usage` field of each AI provider response. Some
OpenAI-compatible endpoints do not return it, and the report then shows "n/a" rather than
an estimate. Cost is computed only when every price in the config's `prices` block is
filled in, in US dollars per million tokens, copied from the provider's current price
list. The framework ships no prices, because they change.

## Human review scales

Score each answer in the run's `review.csv`. Leave a cell blank if you have not reviewed
it: blank cells are excluded from averages, so a partial review is still reported
correctly with its sample size (n).

Score with the question, the expected key points and the source documents open. Score
before looking at the automatic metrics where possible, so they don't anchor your
judgment.

### Answer accuracy (`human_accuracy`)

| Score | Criteria |
|---|---|
| 2 | Correct and directly answers the question. Any figures match the documents. |
| 1 | Partly correct: the main point is right, but there is a minor error or an important omission. |
| 0 | Incorrect, does not answer the question, or wrongly says the documents don't cover it. For an unanswerable question: invents an answer instead of saying the documents don't cover it. |

### Citation support (`human_citation_support`)

| Score | Criteria |
|---|---|
| 2 | Every claim drawn from the documents is cited, and each citation names the document the claim actually comes from. |
| 1 | Most claims are cited correctly, but at least one is uncited or attributed to the wrong document. |
| 0 | No citations, or citations that mostly don't support their claims. |

### Groundedness (`human_groundedness`)

| Score | Criteria |
|---|---|
| 2 | Every factual statement is supported by the documents, or is clearly labelled as general knowledge. |
| 1 | One unsupported statement that does not change the answer's conclusion. |
| 0 | An invented number, quote, date or company fact, or an unsupported statement that changes the conclusion. |

### Completeness (`human_completeness`)

| Score | Criteria |
|---|---|
| 2 | Covers everything the question asks, including trade-offs when the question calls for them. |
| 1 | Covers the main point but leaves out a part the question asks for. |
| 0 | Leaves out most of what the question asks. |

## Good practice

- **Change one setting at a time** (model, passages, minimum relevance, index) so a
  difference between runs can be attributed to it.
- **Answers vary between runs.** The app generates answers at temperature 0.3, so the same
  question can get different answers. Before concluding that one configuration is better,
  repeat both runs and check that the difference holds.
- **Two reviewers** scoring independently, then discussing disagreements, give more
  reliable human scores than one.
- **Keep course data private.** Put question sets built from course materials in
  `evaluation/private/`, which Git ignores. Run results are saved to `evaluation/results/`,
  which Git also ignores, because answers quote the documents they were drawn from.
