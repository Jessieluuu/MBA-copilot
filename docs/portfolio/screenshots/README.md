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
| `01-home.png` | "Ready to study?" welcome screen with the sample documents loaded | Customized home page, status line, suggested questions (README preview) |
| `02-course-picker.png` | A course selected in the course picker; the sidebar shows the course folders | One-click course scoping (README preview) |
| `03-answer-with-citations.png` | The answer to the NovaFab NPV question, with `(Source: ...)` citations and **Sources Used** expanded | Cited answer and relevance bars (README preview) |
| `04-unanswerable.png` | The answer to "Who is the CEO of NovaFab?" | Handling of questions the documents don't cover |
| `05-sign-in.png` | Sign-in page, empty password field | Branding; password protection |
| `06-settings.png` | The Settings panel | Configurable answer behaviour |
| `07-evaluation-report.png` *(only after a real evaluation run)* | The comparison table from `report.md` | Evaluation framework |

Capture what the application actually shows. If an answer is wrong or incomplete, don't
edit the image or retake it until it looks right without saying so; an honest screenshot
of a limitation can be useful in the case study.

## Adding them to the README

Save the images in this folder with the names above. The main README's **Product
preview** section already contains the image links for the first three, inside an HTML
comment: replace the placeholder table with them. For example:

```markdown
![Answer with citations](docs/portfolio/screenshots/03-answer-with-citations.png)
```

Images are committed to the public repository, so check each against the privacy
checklist before adding it.
