# Changelog

All notable changes to **mkjournal** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] - 2026-07-16

### Added
- **Full Character-Buffer CLI Text Editor** — Navigate using arrow keys, jump to start/end (`Home`/`End`), edit any line, indent with `Tab`, and trigger Save/Discard prompt on `Esc` or `Ctrl+S`.
- **Project/Notebook Switcher** — Switch active journal directory using TUI project switcher (`[8] Projects`) or CLI `mkj project <name>`.
- **Internal Manual & Guides** — Added offline Guide (`mkj guide`), About (`mkj about`), and Changelog (`mkj changelog`) rendered directly inside TUI.
- **htop-Style Metric progress bars** — Color-coded metrics panel representing streak, word goal, monthly stats, uptime, and shell name.
- **Consolidator Export/Import** — Support exporting in Markdown, plain text, JSON, and CSV formats. Support importing notes/folders.

### Fixed
- **Flicker-Free Rendering** — Replaced subprocess console clears with in-place terminal overwrite (`\033[H`), eliminating visual refreshing.
- **Menu Option Splitting** — Moved menu options to 3 rows of options (Row 1: New Entry, Browse Entries, Search; Row 2: View Stats, Add Tag, Git Sync; Row 3: Import/Export, Projects, Manual/About, Exit) to prevent option truncation.

## [1.1.0] - 2026-07-15

### Added
- **`mkj list`** — Paginated listing of all journal entries with date, word count, tags, and color-coded markers for today/yesterday. Supports `mkj list <page>`.
- **`mkj view [YYYY-MM-DD]`** — Read any past journal entry directly in the terminal with a beautifully formatted box layout, syntax-highlighted Markdown (headings, bullet points, tags), and word/line count metadata. Suggests closest entries when a date is not found.
- **`mkj edit [YYYY-MM-DD]`** — Edit any past journal entry (opens it in the configured editor).
- **`mkj delete YYYY-MM-DD`** — Delete a journal entry with a preview and confirmation prompt. Change is auto-committed to Git.
- **`mkj export [txt]`** — Export all journal entries into a single consolidated Markdown or plain text file with timestamped filenames.
- **Interactive Browse (`[2] Browse Entries`)** — New dashboard option that opens a paginated, boxed entry browser. Select an entry by number to read it, then optionally edit or delete it inline.
- Dashboard menu expanded from 6 to 8 options (2 rows of 4): New Entry, Browse Entries, Search, View Stats, Add Tag, Git Sync, Export, Exit.
- Dashboard command bar now supports `view`, `edit`, `browse`, `list`, `delete`, and `export` commands in addition to existing ones.

### Changed
- Dashboard command hint text updated to show `view` example.
- Help text expanded with all new commands.

## [1.0.0] - 2026-07-15

### Added
- **Interactive TUI Dashboard** — ASCII art header, boxed status panels, side-by-side layout with writing heatmap and recent entries, and an inline command input bar.
- **Built-in CLI Editor** — Write journal entries directly in the terminal without launching external programs. Type notes line-by-line, save with `:wq` or empty line, cancel with `Ctrl+C`.
- **`mkj new`** — Create or edit today's journal entry (or specify a date with `mkj new YYYY-MM-DD`).
- **`mkj search`** — Full-text regex search across all entries with highlighted matches and line numbers.
- **`mkj stats`** — GitHub-style 90-day writing activity heatmap with streak tracking, word count metrics, and top tags.
- **`mkj tag`** — Append hashtag labels to today's entry.
- **`mkj sync`** — Git auto-commit all changes and push/pull with remote repositories.
- **`mkj config`** — View and update configuration (journal directory, editor, git sync toggle).
- **Git Auto-Commit** — Every save and tag operation is automatically committed with timestamped messages.
- **Auto Git Init** — Journals directory is automatically initialized as a Git repository on first use.
- **Cross-Platform Support** — Works on Windows (CMD, PowerShell), macOS, and Linux with zero external dependencies.
- **Setup Scripts** — `setup.ps1` (Windows) and `setup.sh` (Unix) for one-command PATH configuration.
- **Config Migration** — Automatically upgrades old `notepad` editor setting to the new `cli` default.
