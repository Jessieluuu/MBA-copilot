# Product Requirements: CBS Study Copilot

| | |
|---|---|
| Product | CBS Study Copilot, a customized fork of MBA Copilot |
| Owner | Jiexi Lu |
| Status | Live as a private deployment; evaluation planned |
| Related | [Architecture](architecture.md) · [Evaluation report](evaluation-report.md) · [Contributions](contributions.md) |

Requirements marked **Original** are implemented in the original MBA Copilot project.
**Added** marks those I implemented, and **Planned** those not yet built. "Implemented"
means the feature exists; how well the answer-quality requirements (F3-F5) are met in
practice has not yet been formally measured.

## 1. Problem

MBA students work across several courses at once, each with cases, slides, readings and
notes. Finding the passage that answers a question means searching many files by hand.
General-purpose chatbots don't have the course materials, and their answers mix document
content with general knowledge without saying which is which. In coursework, an
unattributed or invented figure is worse than no answer.

## 2. Target users

| User | Context | Primary need |
|---|---|---|
| **MBA student (primary)** | Preparing for class discussion, cold calls, exams and group projects; limited time; not necessarily technical | Fast, trustworthy answers from their own course materials, with sources they can check |
| **Study group member** | Uses a classmate's shared copilot through its password | Same as above, without setting anything up |
| **Course instructor** | Teaches generative AI for business; wants students to build and direct AI tools | A template that students can deploy themselves and learn from |

## 3. User needs and stories

1. *As a student, I want to upload a whole course folder at once, so that setup takes
   minutes, not hours.*
2. *As a student, I want every claim tied to a named document, so that I can verify it
   before I repeat it in class.*
3. *As a student, I want to be told when my documents don't cover a question, so that I
   don't mistake general knowledge for the assigned reading.*
4. *As a student taking several courses, I want to search one course at a time, so that a
   Finance question isn't answered from Marketing slides.*
5. *As a student, I want the tool to look and feel like a focused study product, so that
   it's pleasant to use every day.*
6. *As a product owner, I want to measure answer quality, so that I can change settings
   based on evidence rather than impressions.*

## 4. Functional requirements

| ID | Requirement | Status |
|---|---|---|
| F1 | Upload PDF, DOCX, PPTX, TXT, MD and CSV files, individually or as folders | Original |
| F2 | Upload files larger than the 4.5 MB serverless request limit | Original |
| F3 | Answer questions from the uploaded documents using retrieval-augmented generation | Original |
| F4 | Cite the source document for each claim, and list the passages used with a relevance score | Original |
| F5 | Say clearly when the documents don't answer a question; flag weak matches | Original |
| F6 | Organize documents in folders; limit the search to ticked documents | Original |
| F7 | Let the user adjust answer instructions, model, passage count and minimum relevance | Original |
| F8 | Protect the deployment with a password; require a token for every backend request | Original |
| F9 | Limit the search to one course in a single click | **Added** (course picker) |
| F10 | A branded, welcoming interface: product name, colour system, welcome screen, readable citations | **Added** (CBS Study Copilot design) |
| F11 | Measure answer accuracy, retrieval relevance, citation correctness, latency and cost, and compare configurations | **Added** (evaluation framework); first run **Planned** |
| F12 | A public demo that contains no course materials | **Planned** |
| F13 | Quick actions for common study tasks ("Quiz me", "Summarize", "Key terms") | **Planned** |
| F14 | Conversation history kept across page reloads | **Planned** |

## 5. Non-functional requirements

| Area | Requirement |
|---|---|
| Privacy | Keys must not be committed or shown in chat or logs; documents are stored in the owner's own Pinecone index and private Blob store; course data is kept out of the public repository |
| Security | Backend requests require a token that only the signed-in app adds; errors return generic messages, not tracebacks; document text is presented to the model as material, with an instruction not to follow commands in it (a mitigation for prompt injection, not a guarantee) |
| Cost | Runs on free tiers of Vercel, Pinecone and Blob storage; AI usage is the only variable cost, and the original project's guide estimates it at $1-5 per semester |
| Reliability | Every request stays within Vercel's free-tier limits (4.5 MB body, 300 s duration) through batching |
| Usability | Setup by a non-technical student directing an AI agent; plain-English health checks |
| Maintainability | Changes pass lint, a production build and the automated tests before release; customizations stay small so course updates can still be merged |

## 6. Success metrics

These are the metrics the evaluation framework measures. **Targets will be set after the
first baseline run**; no baseline exists yet, so none is stated here.

| Goal | Metric | Source |
|---|---|---|
| Answers are correct | Human-rated answer accuracy (0-2); key-point coverage as a proxy | Evaluation framework |
| Answers are grounded | Human-rated groundedness; share of citations pointing at retrieved documents | Evaluation framework |
| The right material is found | Hit rate, recall and mean reciprocal rank of the expected sources | Evaluation framework |
| The product is honest about gaps | Correct-abstention rate on unanswerable questions; false-decline rate on answerable ones | Evaluation framework |
| Responses are fast enough | Median and 95th-percentile total response time | Evaluation framework |
| Usage is affordable | Estimated cost per question | Evaluation framework, with the provider's current prices |

## 7. Out of scope

- Per-user accounts and document separation within one deployment.
- Reading text inside images (OCR).
- Grading, plagiarism detection, or submitting work on a student's behalf.

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| The model states something the documents don't support, or cites a document that doesn't support the claim | The system prompt asks for citations and a "General knowledge" label, which reduces but does not eliminate this; the evaluation measures groundedness and citation support; users are encouraged to check the cited passage |
| Gaps in the uploaded documents lead to wrong answers | Weak-match warnings; questions the documents don't answer are part of the test set; students are encouraged to upload the authoritative source for a topic |
| The shared password gives every holder full access to documents and AI credit | The password is shared only with trusted classmates; changing it signs everyone out |
| Course materials or university credentials exposed through a public demo | A separate demo deployment with synthetic documents and a personal key (F12) |
| Customizations conflict with course updates | Changes kept small and isolated; the original guide preserved separately |
| Decisions based on unrepresentative tests | Evaluation runs labelled with configuration, code version and sample size; human review recorded separately from automatic proxies |
