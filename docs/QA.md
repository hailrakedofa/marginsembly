# Marginsembly · verification report

Release candidate 0.2.2. All sample material is original, fictional text. No private research material, credentials or source files from the user were accessed. These checks run locally; they do not publish a release.

## What actually ran
- **Linux, Python 3.12.16:** 13 automated domain, HTTP and SQLite tests, all passed. The tests run real loopback HTTP servers backed by temporary SQLite files. Covered source and theme reference integrity; schema and text limits; unwanted URL schemes; duplicate names; malformed TSV; Markdown literal escaping; stale writes; transactional rollback; rolling 15-version retention; restore; an independently reopened SQLite connection; a two-writer race with one success and one conflict. Changed ordinary Markdown punctuation escaping after the first suite exposed an unnecessarily escaped sentence ending; reran the suite.
- **Headless Chromium 158.0.8127.0 on Linux:** launched the user's real `run.py` executable path with a temporary port and profile. Opened the first-run screen, tried the fixture, selected a matrix cell and verified its specific card, reset and searched the evidence list, pasted a TSV sheet, inspected the preview and applied it, then imported it twice to prove no duplicates. Edited a draft, downloaded and inspected its real Markdown file, prevented removal of a cited source, restored an older version, created a blank notebook with Unicode title, captured new material and displayed literal markup as text, reloaded, tested two tabs attempting conflicting edits, downloaded an actual backup, restored a separate copy and rejected invalid JSON data. Screen width 375 CSS pixels did not leak horizontal page overflow. No off-origin requests in these scenarios; no uncaught JavaScript errors in the primary page. The redesign screenshots were captured at 1360×910 and 390×844 on synthetic sample data. These were not native phone tests.
- **Independent data oracle:** 100 deterministic randomized notebooks. Shuffled the sources, sections and evidence independently, derived expected reference numbers and section placement without the exporter, and checked 4,300 individual cards. Replaying 5,400 rows was a no-op for every notebook.
- **Source syntax:** Python compilation and `node --check web/app.js` passed. No npm package, Python wheel, font file, OCR model, server or API key is required at runtime. Build artifacts contain only allowlisted app files, docs, tests and original screenshots.

## Independent review: 0.1.0 regressions corrected
The reviewer's reproduction found a real defect: stale tab B could save a JSON backup that omitted three cards committed by tab A. Direct Markdown content was read from disk but its filename could use an earlier title; a Markdown preview could silently become stale. Also, two identically named sources had indistinguishable selector labels.

The 0.1.1 app fetches one current committed notebook before backup or Markdown export; the Markdown snapshot's document, title, content, and revision come from the same SQLite read. Exported filenames include the revision, and stale views are updated where appropriate. If a revision changes while a Markdown preview is open, the preview and its revision are refreshed and another explicit download action is required. Local edits are not silently discarded: an open editor prevents background export, a write conflict retains unsaved form text, and a failed snapshot request produces no file. The exported version is a snapshot at the read, not a promise that no one can save a later change. Same-title sources show the supplied author/context and current source key in selectors, filters, catalog, evidence attribution and matrix. The key also distinguishes two sources with identical title and context.

New automated HTTP test: exact document and Markdown match one saved revision, export does not change history, restore is reflected in subsequent export. New real Chromium two-tab regression (tests/export_regressions.py): B initially sees the empty notebook while A creates two identically titled sources and saves three evidence cards; B's actual JSON download contains all three with the correct source links, latest title and version. All duplicate-label locations and relevant accessible controls verified. Actual Markdown includes both source-key entries and exact source/page citations. Preview update requires another click, direct Markdown follows new title/revision, API errors during backup/direct export/preview download cause no new download, unsaved conflict retains form input, and importing the successful backup retains the evidence in a separate notebook.

## 0.2.0 reading-desk checks

The three real Chromium suites use fresh notebook stores and the actual Python launcher. All existing application, randomized data and two-tab export tests were rerun. New `tests/reading_desk.py` tests the provenance and relationship of both paired notes; theme filtering, source drill-down, keyboard dialog open/cancel/focus, editing a synthesis and reading it back from Draft; failed initial and history fetches with successful retries; and the six notebook views at 320, 390, 660, 850 and 1360 CSS px with an unbroken 220-character research question. The table scrolls locally. Responsive-width tests address reflow; they are not full platform zoom or assistive-technology certification. Empty capture was regression-tested against a real blank notebook; the desk keeps recent unfiled notes visible before any theme exists.

Key text tokens (ink, muted text, burgundy action, relationship labels) were numerically checked against white and the pale filter background: all exceed 4.5:1; focus and form outlines exceed 3:1. Links have non-color cues; the reading and relationship labels do not rely on hue. The slim controls are keyboard-accessible, with no drag-only task. Native OS fonts and select menus may differ. This is not a completed WCAG audit.

The real first-run and populated screens were compared to the 0.1.1 images; there are no static placeholder views or external asset requests. The resource directory is read from SQLite, not a fetched catalogue.

## 0.2.1 reading-context correction

Independent review identified an attribution defect: capturing evidence from the
Desk used the last-used Evidence filter rather than the theme shown in the
Desk itself. A fresh Desk also defaulted to Unfiled even while displaying a
named theme. The Desk now passes the rendered theme as a specific capture
action; it does not inherit source filters from another screen. The author can
still choose a different source or theme. Evidence capture retains its own
filter defaults, and editing an existing note retains that note's stored values.

New `tests/desk_capture.py` failed on the previous release at the fresh Desk
theme assertion. On 0.2.1 it covers fresh capture, switching between the two
sample themes with unrelated source and theme filters in Evidence, Evidence
capture under those filters, editing an existing note, unchanged filters on
return to Evidence, actual JSON downloads before and after reload, and both
initial and later unfiled capture in a new notebook. All original suites were
rerun. No schema change or migration is required.

## 0.2.2 notebook identity and filter recovery

The native notebook selector continues to show the open notebook while another
one loads. A failed read now leaves the selector, editor and saved notebook in
agreement; selecting the destination again retries. In Evidence, deleting a
selected source or section clears only the filter that no longer exists.
Removing a section keeps its notes in Unfiled; other filters and search text
remain in effect.

The five checks in `tests/workspace_context.py` use temporary stores and real
Chromium. Four failed on 0.2.1: a failed notebook switch, a switch held in
flight, deleting the filtered section, and deleting the filtered source. The
two-tab refresh check already passed and remains covered. The tests check a
keyboard retry after a 503, focus, persisted notebook selection, actual backups
from both notebooks, and that opening an editor while a switch is pending
does not allow a write. After removing the sample's first section, All themes
shows 5/5 notes and Unfiled shows 3/5; a separate case keeps the valid source
search, theme and relationship choices when an unused source disappears. The
error state fits at 320 CSS pixels. All four earlier Chromium scripts, the 13
unit tests, and the 100-notebook oracle were rerun. No schema changes.

## Known limits
No actual Windows, macOS, Firefox, Safari, screen-reader user study, formal accessibility certification, signed installer, disk-failure injection, or independent human adoption study was run. This is a local single-user application, not a hosted multi-user service. Do not infer protection against a compromised local OS. Browser form contents are not saved until the form is submitted. No claim is made that citations are academically correct or that an absence of notes disproves a claim. Reference numbers are generated for the exported notebook, not stable cross-document citation keys.
