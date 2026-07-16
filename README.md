<p align="center">
  <pre>
███╗   ███╗██╗  ██╗     ██╗ ██████╗ ██╗   ██╗██████╗ ███╗   ██╗ █████╗ ██╗
████╗ ████║██║ ██╔╝     ██║██╔═══██╗██║   ██║██╔══██╗████╗  ██║██╔══██╗██║
██╔████╔██║█████╔╝      ██║██║   ██║██║   ██║██████╔╝██╔██╗ ██║███████║██║
██║╚██╔╝██║██╔═██╗ ╚██╗ ██║██║   ██║██║   ██║██╔══██╗██║╚██╗██║██╔══██║██║
██║ ╚═╝ ██║██║  ██╗ ╚█████╔╝╚██████╔╝╚██████╔╝██║  ██║██║ ╚████║██║  ██║███████╗
╚═╝     ╚═╝╚═╝  ╚═╝  ╚════╝  ╚═════╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═══╝╚═╝  ╚═╝╚══════╝
  </pre>
</p>

<h1 align="center">📓 mkjournal</h1>

<p align="center">
  <strong>Offline, minimalist, version-controlled Markdown journaling — directly from your terminal.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-1.1.0-blue" alt="v1.1.0">
  <img src="https://img.shields.io/badge/python-3.7+-blue?logo=python&logoColor=white" alt="Python 3.7+">
  <img src="https://img.shields.io/badge/platform-Windows%20|%20macOS%20|%20Linux-brightgreen" alt="Cross-Platform">
  <img src="https://img.shields.io/badge/dependencies-zero-orange" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/license-MIT-purple" alt="MIT License">
</p>

---

`mkjournal` (`mkj`) is a feather-light, lightning-fast CLI journaling tool built for developers who want to capture daily standup notes without ever leaving the terminal. Every entry is auto-committed to Git, giving you a **free, version-controlled diary** with zero effort.

> **No GUI. No Electron. No dependencies.** Just Python + Git + your terminal.

---

## ✨ Features

| # | Feature | Description |
|:-:|:---|:---|
| 1 | **📝 New Entry** | Creates `~/journals/YYYY-MM-DD.md` with a timestamped header and opens the built-in CLI editor |
| 2 | **📚 Browse & Read** | Interactive paginated browser with real-time syntax highlighted side-by-side previews |
| 3 | **🔍 Full-Text Search** | Blazing-fast regex search across all entries with highlighted matches and line numbers |
| 4 | **📊 Activity Heatmap** | GitHub-style 90-day calendar showing writing frequency with color-coded intensity |
| 5 | **🏷️ Tagging System** | Append `#hashtags` to entries for organization and filtering |
| 6 | **🔄 Git Auto-Sync** | Every save auto-commits; `mkj sync` pushes/pulls to your remote repository |
| 7 | **📁 Project Selector**| Configure and switch between multiple journal notebooks/directories (`mkj project`) |
| 8 | **📖 Manual & Guides**  | Comprehensive built-in guides: User Guide, About Project, and Version Changelog |
| 9 | **📤 Export / Import** | Export entries to Markdown, JSON, CSV, or TXT; import notes from existing folders |
| 10| **⚙️ Configurable** | Custom journal directory, editor preference, and sync toggle |

---

## 📸 Interactive Dashboard

Running `mkj` without arguments launches a full-screen interactive TUI dashboard:

```
╔══════════════════════════════════════════════════════════════════════════════╗
║ STATUS & METRICS                                                            ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Dir:   C:\Users\you\journals                    Streak: 5 days              ║
║ Git:   Connected (main) [Clean]                 Total:  42 entries          ║
║ Today: Created (127 words)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
╔══════════════════════════════════╦═══════════════════════════════════════════╗
║ WRITING ACTIVITY (LAST 90 DAYS)  ║ RECENT JOURNAL ENTRIES                   ║
╠══════════════════════════════════╬═══════════════════════════════════════════╣
║      Apr May       Jun     Jul   ║ 2026-07-15 (Tue): 127w | #work #code    ║
║      ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ║ 2026-07-14 (Mon):  89w | #life          ║
║  Mon ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ║ 2026-07-13 (Sun):  54w | #health #work  ║
║  Wed ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ■ ║                                          ║
╚══════════════════════════════════╩═══════════════════════════════════════════╝
╔══════════════════════════════════════════════════════════════════════════════╗
║ COMMAND MENU                                                                ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ [1] New Entry  [2] Browse Entries  [3] Search  [4] View Stats              ║
║ [5] Add Tag    [6] Git Sync        [7] Export  [8] Exit                    ║
║ Use arrow keys or [1-8] to select. Press Enter to execute.                 ║
║ Or type commands below (e.g., 'search bug', 'view 2026-07-10').            ║
╚══════════════════════════════════════════════════════════════════════════════╝

[mkj]> █
```

---

## 📚 Browse & Read Old Entries

Use `mkj list` to see all your entries at a glance, or `mkj view` to read one:

```
=== Journal Entries (42 total) — Page 1/3 ===

  #    Date                  Words  Tags
  ──── ──────────────────── ──────  ──────────────────────────────
  1    2026-07-15 (Tuesday)   127w  #work #code
  2    2026-07-14 (Monday)     89w  #life
  3    2026-07-13 (Sunday)     54w  #health #work
  ...

  View an entry: mkj view YYYY-MM-DD | Edit: mkj edit YYYY-MM-DD
```

Use **`[2] Browse Entries`** from the dashboard for an interactive paginated browser where you can select entries by number, then read, edit, or delete them inline.

### Reading an Entry

```
╔══════════════════════════════════════════════════════════════════════════════╗
║  📖 2026-07-15 (Tuesday)                                                    ║
║  127 words · 14 lines                                                       ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ # 2026-07-15 (Tuesday)                                                      ║
║ Created: 09:30 AM                                                           ║
║                                                                             ║
║ ## Standup & Notes                                                          ║
║  • Fixed the API rate limiter bug                                           ║
║  • Paired with Sarah on the new auth flow                                   ║
║  • Tomorrow: finish code review for PR #247                                 ║
║                                                                             ║
║ Tags: #work #code                                                           ║
╚══════════════════════════════════════════════════════════════════════════════╝
```

---

## ✏️ Built-in CLI Editor

`mkjournal` includes a **built-in terminal editor** so you never leave the CLI:

```
╔══════════════════════════════════════════════════════════════════════════════╗
║  📝 WRITING JOURNAL ENTRY FOR 2026-07-15 (TUESDAY)                         ║
╚══════════════════════════════════════════════════════════════════════════════╝
Instructions:
  • Type your entry line by line.
  • Type :wq on a new line (or press Enter on an empty line) to SAVE.
  • Press Ctrl+C at any time to DISCARD.
════════════════════════════════════════════════════════════════════════════════
  > Fixed the API rate limiter bug
  > Paired with Sarah on the new auth flow
  > Tomorrow: finish code review for PR #247
  > :wq
✓ Journal entry saved and auto-committed to Git!
```

Lines are automatically formatted as bullet points in the Markdown file. Want to use an external editor instead? Just configure it:

```bash
mkj config set editor "code --wait"   # VS Code
mkj config set editor "vim"           # Vim
mkj config set editor "nano"          # Nano
```

---

## 🛠️ Installation

### Prerequisites
- **Python 3.7+** — No pip packages needed. Zero external dependencies.
- **Git** — For version control features.

### Windows

```powershell
git clone https://github.com/sah-rohit/mkjournal.git
cd mkjournal
.\setup.ps1
```

### macOS / Linux

```bash
git clone https://github.com/sah-rohit/mkjournal.git
cd mkjournal
chmod +x setup.sh && ./setup.sh
```

After setup, use `mkj` from any terminal window.

---

## 📖 Command Reference

| Command | Description |
|:---|:---|
| `mkj` | Launch the interactive TUI dashboard |
| `mkj new` | Create/edit today's journal entry |
| `mkj new YYYY-MM-DD` | Create/edit entry for a specific date |
| `mkj list` | List all entries (paginated) |
| `mkj list <page>` | View a specific page |
| `mkj view` | View today's entry in the terminal |
| `mkj view YYYY-MM-DD` | View a specific past entry |
| `mkj edit YYYY-MM-DD` | Edit a past entry |
| `mkj delete YYYY-MM-DD` | Delete an entry (with confirmation) |
| `mkj search "query"` | Full-text search with highlighted results |
| `mkj tag <name>` | Append a `#hashtag` to today's entry |
| `mkj stats` | Display 90-day heatmap and writing metrics |
| `mkj sync` | Git commit + push/pull with remote |
| `mkj import <path>` | Import notes from a directory or single file |
| `mkj export <format>`| Export all entries to `md`, `txt`, `json`, or `csv` |
| `mkj project <name>` | Switch current active project or notebook |
| `mkj guide` | Display offline User Manual and Guide |
| `mkj about` | About the mkjournal design and philosophy |
| `mkj changelog` | View version changelog releases log |
| `mkj reset-data` | Wipe all journal entries and configurations |
| `mkj config` | View current configuration |
| `mkj config set <key> <value>` | Update a setting |
| `mkj help` | Show usage information |

---

## ⚙️ Configuration

Settings are stored in `~/.mkjconfig.json` and managed via the CLI:

```bash
mkj config                                    # View all settings
mkj config set editor "code --wait"           # Use VS Code
mkj config set editor "cli"                   # Use built-in terminal editor (default)
mkj config set journal_dir "/path/to/notes"   # Custom journal directory
mkj config set git_sync true                  # Enable/disable auto-sync
```

| Key | Default | Description |
|:---|:---|:---|
| `journal_dir` | `~/journals` | Where journal `.md` files are stored |
| `editor` | `cli` | Editor for writing entries (`cli`, `code --wait`, `vim`, `nano`, etc.) |
| `git_sync` | `true` | Auto-commit on every save |

---

## 💾 How Git Integration Works

1. **Auto-Init** — On first use, `mkj` runs `git init` in your journals directory and creates a `.gitignore`.
2. **Auto-Commit** — Every time you save an entry or add a tag, it commits with a descriptive message:
   ```
   Create journal entry for 2026-07-15 at 20:05:30
   Add tag #projectX to journal 2026-07-15
   ```
3. **Sync** — Running `mkj sync` stages all changes, commits, then pulls (with `--rebase`) and pushes to your remote.
4. **No Remote? No Problem.** — Everything works offline. Add a remote whenever you're ready:
   ```bash
   cd ~/journals
   git remote add origin git@github.com:you/my-journal.git
   mkj sync
   ```

---

## 📁 Project Structure

```
mkjournal/
├── .gitignore          # Git exclusion rules
├── CHANGELOG.md        # Version history
├── CONTRIBUTING.md     # Contribution guidelines
├── LICENSE             # MIT License
├── README.md           # This file
├── mkj.bat             # Windows batch wrapper
├── mkj.cmd             # Windows command wrapper
├── mkj.py              # Core CLI engine & interactive TUI (single-file, zero deps)
├── setup.ps1           # Windows PATH installer (PowerShell)
└── setup.sh            # Unix PATH installer (Bash)
```

---

## 🤝 Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## 📜 License

[MIT](LICENSE) — Use it, fork it, make it yours.
