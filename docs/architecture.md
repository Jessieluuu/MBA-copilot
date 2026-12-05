# Architecture

This document describes how CBS Study Copilot is built and why. The architecture is the
original MBA Copilot project's; my changes (interface, course picker, evaluation
framework) are listed in [Section 7](#7-what-my-changes-touch).

## 1. Overview

One Vercel project hosts two parts:

- a **Next.js 16 / React 19 frontend** (`app/`, `lib/`), which also hosts the
  authentication and forwarding routes; and
- a **FastAPI backend on Python 3.12** (`serverless/backend/index.py`), deployed as a
  serverless function behind `/backend/*`.

Two external services hold the AI and data layers: an OpenAI-compatible API (Columbia's
CBS AI gateway or OpenAI) for embeddings and answers, and a Pinecone serverless index for
the passages and their embeddings. A private Vercel Blob store holds upload parts
temporarily.

```mermaid
flowchart TB
    subgraph Browser
        UI["Chat, sidebar, Settings<br/>app/page.tsx"]
    end
    subgraph Vercel["Vercel project"]
        MW["proxy.ts<br/>redirects signed-out pages"]
        AUTH["/api/auth<br/>NextAuth v5"]
        FWD["/api/backend/[...path]<br/>session check + backend token"]
        UP["/api/upload-chunk<br/>Blob parts, signed links"]
        PY["FastAPI backend<br/>/backend/*"]
    end
    BLOB[("Vercel Blob<br/>private")]
    LLM["OpenAI-compatible API"]
    PC[("Pinecone serverless")]

    UI --> MW
    UI --> AUTH
    UI --> FWD --> PY
    UI --> UP --> BLOB
    UP -->|"extract request with signed links"| PY
    BLOB -.->|"download parts"| PY
    PY --> LLM
    PY --> PC
```

## 2. Components

| Component | Location | Responsibility |
|---|---|---|
| Chat page | `app/page.tsx` | Chat, upload orchestration, document selection, course picker, citations |
| Document tree | `app/components/DocumentTree.tsx` | Folders: create, rename, move, delete; tick-to-search |
| Settings | `app/components/SettingsModal.tsx` | Per-browser instructions, model, passage count, minimum relevance |
| Selection logic | `lib/selection.ts` | Which documents a question searches; course grouping for the picker |
| Sign-in | `auth.ts`, `app/auth/signin/` | Password check, 30-day session |
| Page gate | `proxy.ts` | Redirects signed-out visitors to sign-in (Next.js 16's renamed middleware) |
| Backend forwarding | `app/api/backend/[...path]`, `lib/backend.ts` | Checks the session, adds a token derived from `AUTH_SECRET`, forwards to Python |
| Large uploads | `app/api/upload-chunk/route.ts` | Stores file parts in private Blob and issues short-lived signed links |
| Backend | `serverless/backend/index.py` | Parsing, chunking, embeddings, Pinecone operations, answer generation, diagnostics |
| Setup tooling | `scripts/` | Key-entry page, health check, environment push (Node, Windows and macOS) |

## 3. Data model

Each passage is one Pinecone vector:

| Field | Value |
|---|---|
| ID | `{document_id}_chunk_{i}` |
| Vector | 1,024-dimension embedding from `text-embedding-3-large` |
| Metadata | `text`, `document_id`, `filename` (the folder path, e.g. `Finance/week3.pdf`), `chunk_index`, `total_chunks`, `uploaded_at`, `is_first_chunk` |

Folders are not stored separately: a document's folder is the path in its `filename`.
Empty folders, the unticked documents and Settings live in the browser's local storage.

## 4. Data flows

### Indexing a document

```mermaid
sequenceDiagram
    participant B as Browser
    participant N as Next.js routes
    participant S as Vercel Blob (private)
    participant P as FastAPI backend
    participant O as Embedding API
    participant V as Pinecone

    alt File up to 4 MB
        B->>N: POST /api/backend/extract (file)
        N->>P: forward with backend token
    else Larger file
        loop each 3.5 MB part
            B->>N: POST /api/upload-chunk (part)
            N->>S: store part (private)
        end
        B->>N: extract request
        N->>P: signed links to the parts
        P->>S: download and join the parts
    end
    P->>P: parse text, split into 800-token passages (150 overlap)
    P-->>B: passages
    loop batches of 25 passages
        B->>N: POST /api/backend/embed-batch
        N->>P: forward
        P->>O: embed each passage (at most 8 at a time)
        P->>V: upsert vectors with metadata
    end
```

The browser drives the batches, so a long document is indexed through many short requests
rather than one that would exceed the serverless time limit. If indexing fails partway,
the browser deletes the partly stored document.

### Answering a question

```mermaid
sequenceDiagram
    participant B as Browser
    participant P as FastAPI backend (/chat)
    participant O as OpenAI-compatible API
    participant V as Pinecone

    B->>P: question, settings, ticked document IDs (via the forwarding route)
    P->>O: embed the question
    P->>V: query the 20 nearest passages, filtered to the ticked documents
    P->>P: keep the best top_k (default 8) at or above min_score (default 0.3)
    Note over P: none qualify: send the closest few, flagged as weak matches
    P->>O: chat completion (instructions as system message, passages quoted in the question)
    P-->>B: answer, passages used, weak-match flag
```

## 5. Key design decisions

| Decision | Reason |
|---|---|
| Browser-orchestrated batching for indexing | Designed to keep each request within Vercel's free-tier limits (4.5 MB body, 300 s duration) |
| Private Blob with signed links; no Blob credential in Python | Upload parts can't be fetched without a short-lived signed link, and the Python function needs no storage key |
| Delete by ID, listing by ID prefix | Pinecone serverless does not support delete-by-metadata-filter |
| Move documents by updating metadata by filter | One call per document rewrites its path without re-embedding |
| Passages quoted inside the user turn, not the system message | Lowers the chance that text planted in an uploaded file is treated as an instruction; it does not fully prevent prompt injection (Section 8) |
| Retrieve 20 candidates, then filter by count and relevance | Lets Settings adjust what the model reads without a second search |
| Embeddings requested one per call, at most 8 concurrent | The CBS gateway blocks batch embedding requests and rate-limits bursts |
| One shared password, sessions signed with `AUTH_SECRET` | Simple enough for students to share with a study group; changing the password signs everyone out |

## 6. Configuration

Environment variables (template: `.env.example`): `AUTH_SECRET`, `AUTH_PASSWORD`,
`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `PINECONE_API_KEY`, `PINECONE_INDEX`. Connecting the
Blob store adds `BLOB_STORE_ID` and `VERCEL_OIDC_TOKEN` automatically. Default answer
settings are defined in `app/types.ts` (`DEFAULT_SETTINGS`) and repeated in the backend
(`ChatSettings`, `DEFAULT_SYSTEM_PROMPT`); a test checks that the default instructions
match.

## 7. What my changes touch

| Change | Layer | Effect on the architecture |
|---|---|---|
| CBS Study Copilot design | Frontend presentation (`app/`, `tailwind.config.ts`) | None: styling and copy only |
| Course picker | Frontend (`app/page.tsx`, `lib/selection.ts`) | None: it sets the same ticked-document list the folder tree sets |
| Evaluation framework | New, outside the deployed app (`evaluation/`) | None at runtime. It imports the backend module and calls its functions directly, so it evaluates the same code path as `/chat`. Its `ingest` command writes only to a separately named evaluation index and refuses the index the app uses |

## 8. Limits of the safeguards

The design reduces several risks without eliminating them:

| Risk | What the design does | What remains |
|---|---|---|
| Unsupported or invented answers | The system prompt asks for citations, a "General knowledge" label and no invented figures; passages below the minimum relevance are flagged as weak matches | The model can still misread or over-generalize from a passage, or answer wrongly when the documents are incomplete. Instructions are followed most of the time, not always. |
| Incorrect citations | Answers name a source file, and the app shows the passages that were retrieved | A citation shows which document a passage came from, not that it supports the claim; the model can attach a claim to the wrong document. The evaluation checks both automatically (was the cited file retrieved?) and by human review (does it support the claim?). |
| Prompt injection | Document text is placed in the user turn, marked as material, with an instruction to ignore commands in it; `<excerpts>` tags inside documents are neutralized | Instructions embedded in a document may still influence an answer. Prompting reduces this risk but cannot rule it out. |
| Unauthorized access | Password sign-in; the backend requires a token derived from `AUTH_SECRET`; private Blob storage | Everyone with the password has full access. Security depends on keeping the password and `AUTH_SECRET` secret. No formal security review or penetration test has been carried out. |
