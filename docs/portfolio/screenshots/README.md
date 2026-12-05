# Screenshots

This folder will hold screenshots of the running application for the README and
portfolio. None have been captured yet. Capture them from the actual application,
following the checklist below.

## Privacy checklist (before every capture)

- [ ] Only the fictional documents from `evaluation/sample-docs/` are visible: no course
      materials, file names or excerpts.
- [ ] No password, key, `.env` file, or Vercel or Pinecone dashboard showing keys.
- [ ] The private deployment's web address is not visible (crop out the address bar, or
      use the public demo deployment).
- [ ] No personal browser tabs, bookmarks, email or notifications.

## Setup

1. Use the public demo deployment if it exists. Otherwise, on your own copilot, upload the
   sample documents into course folders (*Marketing*, *Finance*, *Operations*; see the
   demo script) and untick everything else.
2. Use a clean browser window about 1440 pixels wide, at 100% zoom.
3. On a Mac, **Shift-Command-4**, then **Space**, then click the window to capture just
   that window.

## Shot list

| File name | Screen | What it shows |
|---|---|---|
| `01-sign-in.png` | Sign-in page, empty password field | Branding; password protection |
| `02-welcome.png` | "Ready to study?" welcome screen with documents loaded | Welcome screen, status line, suggested questions |
| `03-course-picker.png` | A course selected in the course picker; the sidebar shows the folders | One-click course scoping |
| `04-answer-with-citations.png` | An answer to the NovaFab NPV question with inline `(Source: ...)` citations | Grounded answers |
| `05-sources-used.png` | **Sources Used** expanded: numbered cards with relevance bars | Evidence transparency |
| `06-unanswerable.png` | The answer to "Who is the CEO of NovaFab?" | Honest handling of gaps |
| `07-settings.png` | The Settings panel | Configurable answer behaviour |
| `08-evaluation-report.png` *(after an evaluation run)* | The comparison table from `report.md` | Evaluation framework |

## Adding them to the README

Save the images in this folder with the names above, then reference them from the main
README, for example:

```markdown
![Answer with citations](docs/portfolio/screenshots/04-answer-with-citations.png)
```

Images are committed to the public repository, so check each against the privacy
checklist before adding it.
