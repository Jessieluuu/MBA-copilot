# Product Demo Script (60-90 seconds)

**Purpose:** a short screen recording for a portfolio site, LinkedIn or an interview.
**Data:** use only the fictional documents in `evaluation/sample-docs/`, never course
materials. Record on the public demo deployment, or on your own copilot with only the
sample folder ticked.

## Before recording

- [ ] The sample documents are uploaded in folders, so the course picker shows several
      courses. For example, put each file in its own folder: *Marketing*
      (`harbor-coffee-pricing.md`), *Finance* (`capital-budgeting-notes.md`) and
      *Operations* (`clinic-operations-memo.md`).
- [ ] You're already signed in: never show the password being typed.
- [ ] Course documents are deleted or out of view; browser bookmarks and other tabs are
      hidden (use a clean browser profile or full-screen mode).
- [ ] Ask both demo questions once beforehand, so you know the answers are good. Don't
      describe an answer in the voice-over that the recording doesn't show.

## Script

| Time | Screen | Voice-over |
|---|---|---|
| 0:00-0:10 | Welcome screen: "Ready to study?" | "MBA students juggle dozens of cases, slides and readings. General chatbots don't know those materials, and they don't show where an answer came from. This is CBS Study Copilot." |
| 0:10-0:22 | Sidebar: the course folders; hover over the upload area | "I upload my course documents, a whole folder at a time. The copilot splits them into passages and indexes them by meaning, not just keywords." |
| 0:22-0:30 | Click **Finance** in the course picker; the header changes to the selected documents | "One click limits the search to a single course, so a finance question isn't answered from marketing slides." |
| 0:30-0:48 | Type "What is the NPV of the NovaFab machine, and should NovaFab buy it?"; the answer appears | "The answer cites the documents it draws on. Here it works through the NPV from the course notes and gives a recommendation." |
| 0:48-0:58 | Expand **Sources Used**: numbered cards with relevance bars | "I can check exactly which passages it used, and how closely each one matched the question." |
| 0:58-1:10 | Click **All courses**; ask "Who is the CEO of NovaFab?" | "And when my documents don't cover something, it's designed to say so rather than guess. Citations make answers checkable, not automatically correct, which is why I built an evaluation framework." |
| 1:10-1:25 | Cut to `docs/evaluation-report.md` or the rubric in the repository | "I built on an open-source course project: I redesigned the interface, added the course picker, and built an evaluation framework that measures retrieval relevance, citation correctness, answer accuracy, latency and cost, so changes are driven by evidence." |

**Approximate length:** 75-85 seconds at a natural speaking pace.

## Recording tips

- Record at 1440 x 900 or 1920 x 1080, in a single browser window.
- On a Mac, **Shift-Command-5** opens the screen recorder; choose **Record Selected
  Portion**.
- Keep the cursor still while answers are generated, and trim any waiting in editing.
- Add captions: many viewers watch without sound.
- Don't show response times, accuracy figures or costs unless they come from an actual
  evaluation run (see `docs/evaluation-report.md`).
