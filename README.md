# CBS Study Copilot

**A retrieval-augmented AI study assistant for MBA coursework.** Students upload their
course documents and ask questions in plain English; the copilot answers from those
documents and cites the passages it used.

This repository is my customized fork of
[**MBA Copilot**](https://github.com/malekbensliman/mba-copilot), an open-source project by
Malek Ben Sliman built for Columbia Business School's *Generative AI for Business* course.
I deployed my own instance, redesigned the interface, added a course picker, and built an
evaluation framework for measuring answer quality. [What I built, and what came from the
original project](docs/contributions.md) is documented in detail.

> Setting up your own copy as a student? The original step-by-step guide is preserved in
> [`docs/course-setup-guide.md`](docs/course-setup-guide.md).

---

## Contents

- [Problem](#problem)
- [Features](#features)
- [Live demo](#live-demo)
- [Technical stack](#technical-stack)
- [System architecture](#system-architecture)
- [How an answer is produced](#how-an-answer-is-produced-rag-workflow)
- [Evaluation](#evaluation)
- [Installation and deployment](#installation-and-deployment)
- [Security and privacy](#security-and-privacy)
- [Limitations and future improvements](#limitations-and-future-improvements)
- [My contributions](#my-contributions)
- [Attribution and license](#attribution-and-license)
- [Documentation](#documentation)

## Problem

An MBA student reads hundreds of pages each week across cases, lecture slides, readings and
notes from several courses. General-purpose chatbots don't know these materials, and when
they answer course questions from general knowledge, the student can't tell which parts are
grounded in the assigned readings and which are invented.

The copilot answers from the student's own documents, names the document behind each claim,
shows the passages it used with a relevance score, and says so when the documents don't
cover a question.

## Features

| Feature | Origin |
|---|---|
| Upload PDF, Word, PowerPoint, text, Markdown and CSV files, individually or as whole folders | Original |
| Large files (beyond the hosting platform's 4.5 MB request limit) uploaded in parts through private storage | Original |
| Answers grounded in the documents, with `(Source: filename)` citations | Original |
| **Sources Used** panel showing each passage and its relevance score | Original; redesigned by me |
| Weak-match warning when no passage reaches the minimum relevance | Original |
| Folder tree: create, rename and move folders; tick documents to limit the search | Original |
| Answer settings: instructions, model, number of passages, minimum relevance | Original |
| Password sign-in, with the backend reachable only through the signed-in app | Original |
| Plain-English setup checks (`npm run doctor`) and a guided key-entry page | Original |
| **CBS Study Copilot design:** navy and Columbia Blue theme, "Ready to study?" welcome screen, redesigned sidebar and citation cards | **Mine** |
| **Course picker:** one click limits the search to a single course folder | **Mine** |
| **Evaluation framework:** automated runner, scoring rubric, synthetic test set, manual score sheet | **Mine** |

## Live demo

My deployment is **private**: it is password-protected and holds my own course materials,
so it is not linked publicly. A walkthrough is available on request; see the
[demo script](docs/portfolio/demo-script.md) and [screenshots](docs/portfolio/screenshots/).

A separate public demo, loaded only with the synthetic documents in
[`evaluation/sample-docs/`](evaluation/sample-docs/), is planned; see
[Security and privacy](#security-and-privacy).

## Technical stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16 (App Router), React 19, Tailwind CSS, lucide-react icons, react-markdown |
| Authentication | NextAuth v5 (password sign-in, 30-day sessions) |
| Backend | FastAPI on Python 3.12, deployed as a Vercel serverless function |
| Document parsing | PyMuPDF (PDF), python-docx (Word), python-pptx (PowerPoint), tiktoken (token counting) |
| Embeddings | OpenAI `text-embedding-3-large`, requested at 1,024 dimensions |
| Answer generation | OpenAI `gpt-4o-mini` by default, through an OpenAI-compatible endpoint (Columbia's CBS AI gateway or OpenAI) |
| Vector database | Pinecone serverless, cosine similarity |
| File storage | Vercel Blob, private access only, for large-file upload parts |
| Hosting | Vercel (Next.js and Python functions in one project) |
| Quality | ESLint, Ruff, ty, pytest, Node's test runner, GitHub Actions CI on Windows, macOS and Linux |

## System architecture

```mermaid
flowchart LR
    U["Browser<br/>Next.js app"] -->|"password sign-in"| A["NextAuth v5<br/>session cookie"]
    U -->|"/api/backend/*"| F["Next.js forwarding route<br/>checks the session"]
    U -->|"large files, in parts"| B["/api/upload-chunk"]
    B --> S[("Vercel Blob<br/>private store")]
    F -->|"adds a token derived<br/>from AUTH_SECRET"| P["FastAPI backend<br/>Python 3.12"]
    S -.->|"short-lived signed links"| P
    P -->|"embeddings and answers"| O["OpenAI-compatible API<br/>CBS gateway or OpenAI"]
    P -->|"vectors and metadata"| V[("Pinecone serverless<br/>1,024 dimensions, cosine")]
```

The browser never calls the Python backend directly: every request passes through a
Next.js route that checks the user's session and adds a token the backend requires.
Details are in [`docs/architecture.md`](docs/architecture.md).

## How an answer is produced (RAG workflow)

**Indexing a document**

1. The backend extracts the text and splits it into passages of about 800 tokens, each
   overlapping the previous one by 150 tokens so ideas aren't cut in half.
2. The browser sends the passages back in batches of 25; for each batch the backend creates
   embeddings (numeric representations of meaning) and stores them in Pinecone with the
   passage text, file name and document ID. Batching keeps every request well within the
   hosting platform's time and size limits.

**Answering a question**

1. The question is embedded with the same model.
2. Pinecone returns the 20 most similar passages, limited to the documents the student has
   ticked.
3. The backend keeps the best 8 that reach the minimum relevance of 30% (both adjustable
   in Settings). If none qualifies, it sends the closest few and flags them as weak
   matches.
4. The chat model receives the instructions as the system message and the passages as
   quoted material inside the question, so text planted in a document can't override the
   instructions.
5. The answer returns with the passages used, which the app shows under **Sources Used**.

## Evaluation

I built a reusable framework for measuring the copilot's quality and comparing
configurations (retrieval settings, models and knowledge bases). It reports:

- **Answer accuracy:** a key-point proxy, plus human review.
- **Retrieval relevance:** hit rate, recall, precision and mean reciprocal rank.
- **Citation correctness:** whether cited files were actually retrieved, plus human
  review.
- **Response latency:** each step's median and 95th percentile.
- **Token usage and estimated cost:** where the provider reports usage.

Every metric is labelled as measured, proxy or human-reviewed.

**Status:** the framework and its unit tests are complete. **It has not yet been run
against the live system, so no quality results are reported.**
[`docs/evaluation-report.md`](docs/evaluation-report.md) lists what has been tested and
what is planned. See [`evaluation/README.md`](evaluation/README.md) to run it.

## Installation and deployment

The original project's [step-by-step guide](docs/course-setup-guide.md) walks a
non-technical student through every step with an AI coding agent. In brief:

**Prerequisites:** a GitHub account, a Vercel account, a Pinecone account, an AI key
(Columbia's CBS AI gateway or OpenAI; Anthropic keys don't work because the copilot also
needs an embedding model), and Node.js 26.

1. Fork this repository, then import the fork into Vercel (**Add New... > Project**).
2. Clone the fork and install packages: `npm install`.
3. Sign in to Vercel and link the folder: `npx vercel login`, then
   `npx vercel link --yes --project <project-name>`.
4. Enter keys on a local page: `npm run keys`. It writes `.env`, tests both keys, creates
   the Pinecone index and sends the values to Vercel. Keys are never typed into a terminal
   or chat.
5. Create the private file store:
   `npx vercel blob create-store <store-name> --access private --yes`.
6. Deploy: `npx vercel deploy --prod --yes`, then check everything with `npm run doctor`.

**Local development** additionally needs [uv](https://docs.astral.sh/uv/) (it installs
Python 3.12): `npm run setup`, then `npm run dev:all` runs both servers. Tests:
`npm test`; lint: `npm run lint`.

## Security and privacy

- **No secrets in the repository.** Keys live only in `.env` (Git-ignored) and in Vercel's
  environment variables. Only the placeholder template `.env.example` is committed. I
  checked the current files and the full Git history: no `.env` or `.vercel` file has ever
  been committed, and no course documents are tracked.
- **Agent guardrails.** The project blocks AI coding agents from reading `.env` files
  (permission rules plus a hook), and its setup scripts print variable names, never values.
- **Gated backend.** The Python API accepts only requests carrying a token derived from
  `AUTH_SECRET`, which only the signed-in Next.js app adds.
- **Private file storage.** Upload parts go to a private Vercel Blob store, are read
  through short-lived signed links, and are deleted after processing.
- **Shared-password model.** Anyone with the password has full access: they can ask
  questions, read answers drawn from every document, upload and delete documents, and use
  the owner's AI credit. Changing the password signs everyone out.
- **Data leaves the app.** Document text is sent to the AI provider and stored in Pinecone.
  Only upload material you're permitted to send to those services.
- **Evaluation data stays private.** `evaluation/private/` (course-specific question sets)
  and `evaluation/results/` (answers that quote documents) are Git-ignored.

**Recommended public demo.** To show the product publicly without exposing course
materials or university credentials, create a *separate* deployment with its own Vercel
project, its own Pinecone index loaded only with the synthetic documents in
`evaluation/sample-docs/`, a personal OpenAI key with a spending limit (rather than a
university-issued key), and a demo password shared only with reviewers. This has not been
created yet.

## Limitations and future improvements

**Current limitations**

- One shared password, with no per-user accounts or roles.
- Text only: scanned pages and charts saved as images are not read (no OCR).
- Settings and folders are stored per browser, and conversations are not saved after a
  page reload.
- Answer quality has not yet been formally evaluated (see [Evaluation](#evaluation)).
- The course picker treats each top-level folder as a course; documents outside folders
  appear only under **All courses**.
- Pinecone is eventually consistent: a just-uploaded document can take a few seconds to
  become searchable.

**Possible improvements**

- Run the evaluation framework on the synthetic set and a private course set, and tune
  passage count and minimum relevance based on the results.
- Per-user accounts, so a shared deployment can separate classmates' documents.
- Quick actions for common study tasks ("Quiz me", "Summarize", "Key terms").
- Saved conversation history and a mobile-friendly layout.
- OCR for scanned PDFs and slide images.

## My contributions

| Area | What I did |
|---|---|
| Deployment | Deployed and configured my own instance: Vercel project, Pinecone index, private Blob store and the CBS AI gateway. |
| Product design | Rebranded the app as CBS Study Copilot. Redesigned the interface: navy and Columbia Blue theme, "Ready to study?" welcome screen with document status, sidebar, chat bubbles, citation cards with a rank badge and relevance bar, and the sign-in page. |
| Feature | Course picker: one-click scoping of the search to a course folder, with unit-tested selection logic. |
| Evaluation and quality | Evaluation framework: runner, metrics, rubric, synthetic documents and question set, manual score sheet, 13 unit tests. |
| Documentation | This README, the product requirements, architecture, evaluation report and case study. |

**How I worked.** I built these changes with Claude Code, an AI coding agent, acting as
the product owner: I set the requirements, made the product and design decisions,
reviewed each proposed plan, and approved every change before it shipped. Each change was
checked with lint, a production build and the automated tests before release.

The full breakdown, with commit references, is in
[`docs/contributions.md`](docs/contributions.md).

## Attribution and license

- **Original project:** [MBA Copilot](https://github.com/malekbensliman/mba-copilot) by
  Malek Ben Sliman, built for Columbia Business School's *Generative AI for Business*
  course. The retrieval pipeline, document processing, upload system, authentication,
  folder tree, setup tooling and test suite come from that project.
- **License:** the original project states that it is released under the **MIT License**
  (see the license section of the [original guide](docs/course-setup-guide.md#license)).
  My modifications are offered under the same terms.

## Documentation

| Document | Contents |
|---|---|
| [`docs/contributions.md`](docs/contributions.md) | Original functionality versus my modifications |
| [`docs/product-requirements.md`](docs/product-requirements.md) | Users, problems, requirements and success metrics |
| [`docs/architecture.md`](docs/architecture.md) | Components, data flows and design decisions |
| [`docs/evaluation-report.md`](docs/evaluation-report.md) | Completed tests and the planned evaluation |
| [`docs/portfolio-case-study.md`](docs/portfolio-case-study.md) | The project as a product case study |
| [`evaluation/`](evaluation/) | The evaluation framework |
| [`docs/portfolio/`](docs/portfolio/) | Demo script, résumé bullets, portfolio description, screenshot guide |
| [`docs/course-setup-guide.md`](docs/course-setup-guide.md) | The original student setup guide |
