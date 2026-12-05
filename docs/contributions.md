# Contributions: Original Project versus My Modifications

This repository is a fork of [MBA Copilot](https://github.com/malekbensliman/mba-copilot)
by Malek Ben Sliman. This document separates what the original project provides from what
I changed or added, so my work can be assessed accurately.

## Summary

| | Original project | My work |
|---|---|---|
| Author | Malek Ben Sliman | Jiexi Lu |
| Period | December 2025 to December 2026 (57 commits, including one automated dependency update) | December 2026 |
| Scope | The complete application: retrieval pipeline, document processing, uploads, authentication, folder tree, settings, setup tooling, tests, CI | Deployment of my own instance; interface redesign; course picker; evaluation framework; portfolio documentation |

The commit history on GitHub shows the authorship of every change.

## What the original project provides

All of the following was built by the original author, and I have not changed it except
where noted in the next section:

- **Retrieval-augmented answering:** token-based chunking (800 tokens with 150 overlap),
  embeddings with `text-embedding-3-large` at 1,024 dimensions, Pinecone retrieval,
  passage selection by count and minimum relevance, weak-match flagging, and a system
  prompt that asks for citations and tells the model not to follow instructions found in
  documents.
- **Document processing:** PDF, Word, PowerPoint, text, Markdown and CSV parsing.
- **Uploads:** folder uploads, chunked uploads of large files through a private Vercel Blob
  store, and indexing driven from the browser in batches so every request stays within
  serverless limits. Partly failed uploads are cleaned up.
- **Document management:** the folder tree (create, rename, move, delete), tick-to-search
  selection remembered per browser, deletion by ID (Pinecone serverless can't delete by
  metadata filter).
- **Security:** password sign-in with NextAuth, a backend that rejects requests without a
  token derived from `AUTH_SECRET` (which the signed-in app adds), private Blob storage,
  error handling that returns generic messages instead of tracebacks, and guardrails
  configured to stop AI agents from reading key files.
- **Settings:** per-browser answer instructions, model, passage count and minimum relevance.
- **Setup and operations:** the local key-entry page (`npm run keys`), the plain-English
  health check (`npm run doctor`), the agent-led setup skill, and cross-platform scripts.
- **Quality:** the pytest and Node test suites, linting and type checking, and CI on
  Windows, macOS and Linux.

## What I changed or added

### 1. Deployment of my own instance

I deployed and configured a working instance: a Vercel project linked to my fork, a
Pinecone index, a private Vercel Blob store, and Columbia's CBS AI gateway as the model
provider. I followed the original project's setup workflow, directing an AI coding agent
through it. All of the project's health checks passed after deployment.

### 2. Interface redesign: "CBS Study Copilot" (commit `ad8ea13`)

| Change | Files |
|---|---|
| Renamed the product to CBS Study Copilot (header, browser tab, sign-in page) | `app/layout.tsx`, `app/page.tsx`, `app/auth/signin/page.tsx` |
| New colour system: a navy scale plus a Columbia Blue scale built around `#B9D9EB` | `tailwind.config.ts`, `app/globals.css` |
| Navy header bar; context-usage meter recoloured for the dark header | `app/page.tsx` |
| "Ready to study?" welcome screen with a status line (documents loaded, current search scope) and restyled suggested questions | `app/page.tsx` |
| Sidebar: "Course Documents" title with a document count, redesigned upload area, blue folder icons, softer borders | `app/page.tsx`, `app/components/DocumentTree.tsx` |
| Citation cards: numbered rank badge, relevance bar beside the percentage, accent border, truncated long file names | `app/page.tsx` |
| Sign-in page and loading screen in the new palette; new navy app icon | `app/auth/signin/page.tsx`, `app/components/PasswordGate.tsx`, `app/icon.svg` |

The redesign changes presentation only: upload, retrieval and authentication behaviour are
unchanged.

### 3. Course picker (commit `ad8ea13`)

A row of buttons under the header (**All courses** plus one button per top-level folder)
limits the search to one course in a single click. The selection logic is two pure
functions, `coursesOf` and `activeCourse` in `lib/selection.ts`, with unit tests in
`lib/selection.test.ts`. The picker reuses the original tick-to-search mechanism, so search
behaviour itself is unchanged.

### 4. Evaluation framework (`evaluation/`)

- A command-line runner (`evaluation/run_eval.py`) that asks a question set through the
  same backend functions as the live chat endpoint and records retrieval, citation,
  latency and token metrics. It has commands to validate a configuration offline, run an
  evaluation (with a confirmation prompt, because it uses API credit), and compare saved
  runs.
- Scoring functions (`evaluation/metrics.py`), each labelled as *measured* or *proxy*.
- A scoring rubric with four 0-2 human-review scales (`evaluation/rubric.md`).
- Three fictional business documents and a 10-question synthetic test set, safe to publish.
- A manual score sheet for testing on the live site.
- An `ingest` command that loads the sample documents into a separate evaluation index
  and refuses to write to the index the app uses.
- 16 unit tests (`tests/test_eval_metrics.py`), plus Git-ignore rules that keep
  course-specific question sets and run results out of the public repository.

### 5. Documentation

The portfolio README; `docs/product-requirements.md`, `docs/architecture.md`,
`docs/evaluation-report.md` and `docs/portfolio-case-study.md`; and the materials in
`docs/portfolio/`. The original README is preserved unchanged as
`docs/course-setup-guide.md`.

## How the work was done

I made these changes with Claude Code, an AI coding agent. My role was that of a product
owner: I defined the requirements, made the product and design decisions, reviewed the
agent's plans before implementation, and approved each change before it was committed.
Every change was checked with lint, a production build and the automated tests before it
was released.
