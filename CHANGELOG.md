# Changelog

All notable changes to **mkjournal** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
