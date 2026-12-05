# Résumé Bullets

Three versions, one per target role. Every statement below is true as of December 2026
and contains no performance figures, because no evaluation results exist yet. After the
evaluation has been run, add a measured outcome using the template at the end. Use
numbers only from actual runs.

**Project line (all versions):**
CBS Study Copilot: AI study assistant (retrieval-augmented generation) · Next.js, FastAPI,
Pinecone, OpenAI · Dec 2026

## AI Product Manager

- Deployed and customized a retrieval-augmented AI study assistant (Next.js, FastAPI,
  Pinecone, OpenAI) built on an open-source course project, acting as product owner and
  directing an AI coding agent from requirements through release.
- Designed an evaluation framework covering answer accuracy, retrieval relevance,
  citation correctness, latency and cost, separating automated measurements from
  human-reviewed judgments to prevent overstated quality claims.
- Shipped a course-scoped search feature and an interface redesign that makes evidence
  visible (ranked citations, relevance bars), reusing existing selection logic so search
  behaviour stayed unchanged.
- Defined product requirements, success metrics and a privacy plan, including a
  synthetic-data public demo that keeps course materials and university credentials out
  of view.

## Business Analyst

- Built an evaluation framework for an AI question-answering tool, defining 5 quality
  dimensions, a 0-2 human scoring rubric, and a configurable runner that compares
  retrieval settings, models and knowledge bases side by side.
- Created a synthetic test set (10 questions over 3 fictional business documents,
  including unanswerable questions) designed to measure retrieval hit rate, citation
  grounding and invented answers.
- Documented requirements, architecture and an evaluation plan that separates completed
  tests from proposed ones, with sample sizes and threats to validity.
- Added a cost model that estimates per-question spend from reported token usage and
  current provider prices.

## Technology Consultant

- Deployed a serverless AI application on Vercel, with Pinecone vector search, private
  Blob storage and an OpenAI-compatible university gateway, verifying configuration with
  automated health checks.
- Assessed the application's security posture: confirmed that no credentials or private
  documents were committed across the repository's history, and documented access
  control, data flows to third-party services and a privacy-safe demo plan.
- Delivered a client-ready package: architecture diagrams, product requirements, an
  evaluation framework and a case study mapping the solution to enterprise use cases
  (consulting knowledge bases, policy assistants, due diligence).
- Managed AI-assisted development with a release gate: lint, a production build and 137
  automated tests had to pass before changes were deployed.

## After the evaluation is run: a template for a measured bullet

> Evaluated the assistant on a [N]-question test set: [expected source retrieved for X% of
> questions], [Y% of citations grounded in retrieved passages], [median response time Z s];
> tuned [setting] based on the results.

Fill the brackets only with values from `report.md` of an actual run, keep the sample
size in your notes, and be ready to explain how each metric was measured.
