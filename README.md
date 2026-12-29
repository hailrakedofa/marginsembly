# Marginsembly
**A private research desk for turning several sources into one traceable draft.**

Read a source today; remember why it matters tomorrow. Capture a quotation, paraphrase, or observation with a page or timestamp, then compare positions across sources. The synthesis matrix and the draft share the same sections. Every exported piece of evidence carries its source and locator.

![Research desk with a fictional neighborhood tool-library notebook](docs/desk.png)

## Open it
You need **Python 3.9+** and a modern desktop browser. The app has **no runtime dependencies to install**, requires no account, and works without internet.
1. Extract the entire folder. **Windows:** double-click `OPEN-WINDOWS.cmd`. If Python is missing, install Python 3 with its launcher first. **macOS/Linux:** from the extracted directory run `python3 run.py`.
2. The launcher opens your browser at **http://127.0.0.1:8739/**. If the browser does not open, visit the address the console prints. Keep that console open; press Ctrl+C when finished. Do not open `web/index.html` directly.
3. Choose **Try a fictional notebook** for a working example, or **Start a notebook** for your own. On the next launch the same local database is reopened. The last open notebook is remembered when your browser allows site storage.

CLI options: `python3 run.py --port 8740 --no-browser --data-dir "/path/to/private-folder"`. The application listens only on this computer, not your LAN.

## From a source to a paragraph
The **Desk** opens one theme at a time. Read the paired excerpts with their author and locator in the margin. Follow a source key for its other notes, or edit the working synthesis under the pair. Use the full matrix when checking coverage across many sources. Capturing a new note from the Desk preselects its displayed theme; you can change the theme or source in the form.

- **While reading:** enter a source, capture the interesting evidence, and record its precise locator. Can't decide where it fits? Leave it **Unfiled**. Already have a spreadsheet? In **Evidence → Paste from spreadsheet**, preview and import the table below instead of recopying notes.
- **When comparing:** open **Matrix**. Clicking a cell filters Evidence to that specific source/section pair. Inspect whether your own cards support, qualify, challenge, or give context. A blank cell means *you haven't linked a note*, not that a source disagrees. Neither counts nor labels establish the truth of a claim.
- **When writing:** use **Draft** to add your own synthesis, consult the attached evidence, and reorder sections. **Export Markdown** produces a readable outline, source key, locator for every card, and an explicitly separate unfiled section. This is not a citation-style formatter or finished manuscript.

![Matrix linking questions to evidence in each source](docs/matrix.png)

## Bring existing notes
Copy tab-separated cells including the first row; use `docs/example-notes.tsv` to try the format. Columns may be reordered. Required: `source`, `locator`, `evidence`. Optional: `author`, `theme`, `kind`, `role`. Use `Quotation`, `Paraphrase` (default), or `Observation`; and `Supports`, `Qualifies`, `Challenges`, or `Context` (default). Pasted text isn't executed or fetched. Quoted multiline cells are supported.
- Up to 250 data rows / 200,000 characters per batch. The preview shows new source/theme/card counts and duplicates. Changing the pasted table requires another preview.
- Two sources with the same title are labeled by their author/context and the current source key (S1, S2, etc.) throughout the editor. A source is reused by its **exact title and author/context** (edges trimmed). A theme is reused by its exact title. If a name matches multiple records, the whole import stops so you can disambiguate.
- Duplicate evidence is matched on source, section, role, kind, locator and text. Reimporting an unchanged table **adds nothing**. If you change the substance of a row, it's treated as a new card, not an instruction to overwrite an existing card.
- Source and section are each single-valued per card. The app doesn't read the underlying PDF, scrape websites, or generate evidence.

## Data ownership and recovery
The SQLite file defaults to **`~/.marginsembly/notebooks.sqlite3`**, or **`%USERPROFILE%\.marginsembly\notebooks.sqlite3`** on Windows. The app does not upload files. Your notes are plaintext on disk; protect your operating-system account and backups. The explicit “Open original source” link opens a browser tab to a URL you entered and may need internet. Don't expose or reverse-proxy this single-person application.
- Save changes with the form button; unsaved form text is not persistent. Edits are local, transactional, and version-checked. A second tab cannot silently overwrite a saved edit; if a conflict occurs, copy the unsaved text and reload.
- **History** keeps 15 past versions per notebook. Restoring creates a new version; a cited source can't be removed while evidence still points to it. Removing a theme unfiles its evidence. Hard-deleting whole notebooks isn't provided.
- **Back up notebook** downloads a portable JSON copy of the latest committed database revision read at export time, not the revision cached in your tab. Filenames identify the saved version. Direct Markdown export also uses that snapshot, including the title. A Markdown preview is checked again before download; if another tab saved a change, review the refreshed preview and click Download again. Save or cancel any open editor before exporting; unsaved input is never included. A failed read never produces a backup from stale memory. **Import backup** always creates a separate notebook; no existing notebook is replaced. To back up the entire collection with history, quit the launcher before copying the whole data folder. Keep regular backups outside that folder.
- Designed for small-to-medium writing projects (per notebook: ≤250 sources, ≤250 sections, ≤5,000 cards and ≤2 MB of validated JSON). No cloud sync, full-text PDF search, collaboration, OCR, Word integration, or native signed Windows installer.

## Development
Python stdlib HTTP server + SQLite + dependency-free browser UI. `model.py` validates and exports; `intake.py` previews and reconciles tabular data; `store.py` handles transactions, revisions, and recovery; `run.py` serves allowlisted assets and a local API. `web/` contains the English, responsive editor. Runtime uses system fonts and contains no CDN assets or telemetry.

Run `python3 -m unittest discover -s tests -v` and `python3 tests/independent.py`. Optional browser integration: install Playwright for Python and its Chromium on a development machine, then run `python3 tests/browser.py` and `python3 tests/export_regressions.py`, then `python3 tests/reading_desk.py`, `python3 tests/desk_capture.py` and `python3 tests/workspace_context.py`. Alternatively set `BROWSER_BIN` to an installed Chromium executable. Integration tests launch the actual app with a temporary data directory and do not use your real notebooks.

[Design decisions](docs/DESIGN.md) · [Mobile reading view](docs/mobile.png) · [MIT license](LICENSE) · [Documented needs and alternatives](docs/PRODUCT.md) · [Verification and limitations](docs/QA.md). The sample is entirely fictional.
