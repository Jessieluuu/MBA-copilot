# Case Study: CBS Study Copilot

*Deploying, customizing and building an evaluation framework for a retrieval-augmented
AI study assistant.*

| | |
|---|---|
| Role | Product owner and implementer (AI-assisted), on a fork of an open-source course project |
| Timeline | December 2026 |
| Tools | Next.js, FastAPI, Pinecone, OpenAI-compatible models, Vercel; Claude Code as the AI coding agent |
| Original project | [MBA Copilot](https://github.com/malekbensliman/mba-copilot) by Malek Ben Sliman |

## Summary

MBA Copilot is an open-source study assistant from Columbia Business School's *Generative
AI for Business* course: students upload course documents and ask questions answered from
them, with citations. I deployed my own instance and turned it into **CBS Study Copilot**:
a redesigned interface, a one-click course picker, and an **evaluation framework** for
measuring answer quality, retrieval relevance, citation correctness, latency and cost.
This case study covers the product decisions, the process, and what I learned. The
original project's functionality and my additions are separated in
[`contributions.md`](contributions.md).

## 1. The problem

MBA students juggle several courses, each with cases, slides and readings. Two problems
recur:

1. **Finding the answer is slow.** The relevant passage may sit anywhere across dozens of
   files.
2. **General chatbots are hard to trust for coursework.** They don't have the materials,
   and they blend document facts with general knowledge without saying which is which. In
   a cold call or an exam, an invented figure is costly.

A useful tool must therefore do more than answer. It should **show where each answer came
from** and **say when the documents don't cover a question**, and its users still need a
way to check that the answer is right.

## 2. Target users

- **Primary: an MBA student** preparing for class, exams and group work. Time-poor and
  not necessarily technical. Needs fast answers they can verify.
- **Secondary: study-group members** using a classmate's shared copilot.
- **Stakeholder: the course instructor**, whose template students deploy and extend.

## 3. Starting point

The original project already solved the core problem well: retrieval-augmented answers
with citations, a relevance score for each passage, weak-match warnings, folder
organization, password protection, and setup tooling designed for non-technical
students. My aim was not to rebuild it, but to (1) get it running for my own coursework,
(2) improve the daily experience where I saw friction, and (3) add the capability a
product team would need before trusting or tuning it: **measurement**.

## 4. Product decisions

| Decision | Alternatives considered | Rationale |
|---|---|---|
| Keep customizations small and presentation-focused | A deeper rewrite of the interface | Every change to a fork can conflict with course updates. A small, isolated change set keeps updates mergeable and leaves the proven retrieval logic untouched. |
| Define a "course" as a top-level folder | A new course field stored with each document | Folders already existed and students already organize by course. Reusing them needed no data-model or backend change, so the feature carried little risk. |
| Build the course picker on the existing tick-to-search mechanism | A separate filter sent to the backend | One source of truth for "what is searched". The picker and the folder tree read and write the same selection, so they stay consistent, and the highlighted button reflects the actual selection. |
| Show retrieval quality in the interface (rank badges, relevance bars) | Show percentages only | A bar is faster to scan. Making evidence quality visible supports the product's core promise: answers the student can verify. |
| Measure before tuning | Change the default settings based on impressions | Settings such as passage count and minimum relevance trade off recall against noise. Without measurement, a change could quietly make answers worse. |
| Label every metric as *measured*, *proxy* or *human-reviewed* | Report a single "accuracy" number | Automatic text matching approximates correctness but doesn't establish it. Keeping the labels prevents overstating quality. |
| Keep the live deployment private; plan a separate synthetic-data demo | Share the live link and password with reviewers | The live instance holds course materials and draws on a university-issued key. A demo built from fictional documents and a personal key shows the product with neither exposed. |

## 5. Implementation process

I worked as the product owner directing an AI coding agent (Claude Code). For each piece
of work:

1. **Requirements:** I stated the goal and constraints, for example "redesign the
   interface without changing upload, search or sign-in behaviour".
2. **Plan review:** the agent inspected the codebase and proposed a plan. I approved it
   or chose between the options it presented (for example, how to handle the existing
   README, and whether to automate evaluation or keep it manual).
3. **Implementation in small steps**, each explained before it ran.
4. **Verification gate:** lint, a production build and the automated test suites had to
   pass before anything was committed.
5. **Approval to ship:** I reviewed a plain-English summary of the changes before they
   were committed and pushed. Pushing to the main branch deploys automatically, and
   Vercel's Instant Rollback provides a way back.

**Deployment.** I set up the accounts, linked a Vercel project to my fork, created the
Pinecone index and a private file store, entered keys through a local key-entry page
(no keys were typed into the chat), and confirmed the configuration with the project's
health check.

**Interface redesign.** I built a navy and Columbia Blue colour system, a "Ready to
study?" welcome screen that shows how many documents are loaded and what will be
searched, a clearer sidebar, and citation cards with rank badges and relevance bars.

**Course picker.** I added a row of course buttons, backed by two small, pure functions
with unit tests.

**Evaluation framework.** I built a configurable runner that calls the same backend
functions as the live chat endpoint, along with scoring functions, a 0-2 human-review
rubric, fictional sample documents, a synthetic question set that includes questions the
documents deliberately do not answer, and a command that loads the sample documents into
a separate evaluation index (it refuses to write to the app's own index).

## 6. Testing methodology

- **Regression safety:** every change passed lint, a production build and the
  JavaScript test suite (137 tests after the course picker, including two new ones).
- **Deployment verification:** the project's health check confirmed keys, index, storage
  and site.
- **Evaluation design:** five dimensions (answer accuracy, retrieval relevance, citation
  correctness, latency and cost), each tied to a defined metric. Each question carries
  *expected sources* and *key points*, so retrieval can be scored objectively and answers
  checked against what a correct answer must contain. Unanswerable questions test whether
  the system says when the documents don't cover a question rather than inventing an
  answer. Comparisons are repeated, because generated answers vary between runs.
- **Software tests versus quality evaluation:** the framework's own code is unit-tested
  (16 tests), which shows the scoring logic works, not that the copilot's answers are
  good. **The answer-quality evaluation has not yet been run against the live system, and
  no quality results are claimed.** The plan and empty result tables are in
  [`evaluation-report.md`](evaluation-report.md).

## 7. Preliminary qualitative findings

While using the copilot for my coursework, I made three informal observations. They are
manual observations, not benchmark results: they were not recorded systematically, their
frequency was not counted, and the course materials involved are not disclosed.

1. **Incomplete knowledge coverage could lead to incorrect answers.** When my uploaded
   documents didn't fully cover a topic, some answers were wrong. Retrieval can only find
   what has been indexed.
2. **Adding a more authoritative document improved an answer.** The same question got a
   better answer once a stronger source was uploaded: the knowledge base matters as much
   as the model or the settings.
3. **Citations did not guarantee correctness.** Some answers cited a source document and
   were still wrong. A citation shows where retrieved text came from, not that it supports
   the claim.

**How they shaped the product and the evaluation:**

| Observation | Response |
|---|---|
| Coverage gaps cause wrong answers | Unanswerable questions in the test set; a proposed experiment comparing a knowledge base with and without an authoritative document |
| The knowledge base drives quality | The framework compares knowledge bases (Pinecone indexes) as well as model and retrieval settings |
| Citations aren't proof | Citations scored twice, automatically (was the cited file retrieved?) and by a reviewer (does it support the claim?), separately from accuracy; documentation advises checking the cited passage |

## 8. Challenges and how they were handled

| Challenge | Resolution |
|---|---|
| The deployment required a newer Node.js than the one installed, and the package manager's install failed because the Mac's developer tools were out of date | Switched to the official installer rather than a lengthy system update, then restarted the editor so it found the new version |
| The first Vercel import was left unfinished, so the command line found no project | Checked the account's projects, identified the unfinished import from a screenshot, and completed it |
| A broad file search was blocked by the project's safety rule, which protects the key file | Narrowed the search to specific source folders. The guardrail blocked the command as designed, before any secret could be read |
| I couldn't confirm from the command line that the newest build had gone live | Reported it as unconfirmed and verified it in the Vercel dashboard instead |
| Measuring quality honestly without results to show | Separated measured, proxy and human metrics; documented what is tested and what is planned; published no numbers that weren't produced |
| Showing the product publicly without exposing course materials | Wrote fictional sample documents for demos and evaluation, and kept course question sets and run outputs out of the repository |

## 9. What I learned

- **Directing an AI agent is product management.** The quality of the outcome depended on
  clear requirements, reviewing plans before implementation, and insisting on verification
  gates, the same disciplines as working with an engineering team.
- **For AI products, measurement is a feature.** A retrieval-augmented system can look
  impressive in a demo and still fail quietly on real questions. Expected sources,
  unanswerable questions and human review make quality visible.
- **Evidence supports trust, but doesn't replace checking.** Citations, relevance scores
  and "not in your documents" answers help users judge an answer, yet a cited answer can
  still be wrong, so users and evaluators still need to check it.
- **Privacy has to be designed in.** Deciding what stays private (course materials, keys,
  evaluation outputs) shaped the repository structure, the demo plan and the evaluation
  design.

## 10. Enterprise applications

The same architecture applies wherever people need answers they can verify from a
controlled body of documents:

| Use case | Documents | What would need to change |
|---|---|---|
| Consulting knowledge base | Past proposals, case studies, methodologies | Single sign-on; per-practice access control enforced in the retrieval filter |
| Policy and HR assistant | Handbooks, benefits guides, policies | Per-user identity; audit logging; escalation to a person for sensitive topics |
| Sales enablement | Product sheets, pricing rules, competitor briefs | Ownership and freshness of content; flagging out-of-date documents |
| Due diligence support | Data-room contracts and financials | Document-level permissions; strict citation requirements; no general-knowledge fallback |
| Customer support | Help-centre articles, internal runbooks | Integration with ticketing; deflection and resolution metrics |

Across all of them, the evaluation framework becomes a **release gate**: a configuration
or model change ships only if retrieval relevance, groundedness and cost stay within
agreed limits on a representative question set.

## 11. Next steps

1. Run the evaluation: a three-question smoke test, then the synthetic baseline with
   human review, then a comparison of retrieval settings.
2. Build a private course question set and report aggregate results only.
3. Launch the public demo with synthetic documents.
4. Based on the results, tune the default passage count and minimum relevance, and
   consider quick actions and saved conversation history.
