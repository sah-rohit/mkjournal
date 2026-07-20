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
  <img src="https://img.shields.io/badge/version-1.2.0-blue" alt="v1.2.0">
  <img src="https://img.shields.io/badge/python-3.7+-blue?logo=python&logoColor=white" alt="Python 3.7+">
  <img src="https://img.shields.io/badge/platform-Windows%20|%20macOS%20|%20Linux-brightgreen" alt="Cross-Platform">
  <img src="https://img.shields.io/badge/dependencies-zero-orange" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/license-MIT-purple" alt="MIT License">
</p>

---

## 📍 Table of Contents

- [✨ Features](#-features)
- [🛠️ Installation & OS Setup](#️-installation--os-setup)
  - [🪟 Windows Setup](#-windows-setup-powershell--cmd--windows-terminal)
  - [🍎 macOS Setup](#-macos-setup-terminalapp--iterm2)
  - [🐧 Linux Setup](#-linux-setup-ubuntu-debian-fedora-arch-alpine-etc)
  - [📦 Universal Pip / Pipx Setup](#-universal-pip--pipx-setup)
- [🚀 Quick Start & Practical Workflows](#-quick-start--practical-workflows)
- [🎮 TUI Navigation Guide](#-tui-navigation-guide)
- [📖 Command Reference](#-command-reference)
- [🪝 Custom Script Hooks System](#-custom-script-hooks-system)
- [⚙️ Configuration](#️-configuration)
- [❓ Troubleshooting & FAQ](#-troubleshooting--faq)
- [📜 License](#-license)

---

`mkjournal` (`mkj`) is a feather-light, lightning-fast CLI journaling tool built for developers who want to capture daily standup notes without ever leaving the terminal. Every entry is auto-committed to Git, giving you a **free, version-controlled diary** with zero effort.

> **No GUI. No Electron. No dependencies.** Just Python + Git + your terminal.

---

## ✨ Features

| # | Feature | Description |
|:-:|:---|:---|
| 1 | **📝 Daily Journaling** | Creates `~/journals/YYYY-MM-DD.md` with timestamped headers & built-in CLI editor |
| 2 | **🐙 Auto-Git Standup Ingest** | `mkj standup` automatically pulls today's Git commits from local repos into your entry |
| 3 | **⏱️ CLI Focus Timer** | `mkj focus 25m` runs a Pomodoro timer and logs completed focus sessions into today's entry |
| 4 | **📅 Interactive TUI Calendar** | `mkj calendar` presents a visual monthly calendar grid with entry presence indicators |
| 5 | **📊 Activity Heatmap & Graph** | GitHub-style 90-day activity heatmap + `mkj graph` tag co-occurrence network chart |
| 6 | **🔍 Full-Text Search** | Blazing-fast regex search across all journal entries with syntax-highlighted matches |
| 7 | **🏷️ Tagging System** | Append `#hashtags` to entries for instant categorisation & analytics |
| 8 | **🪝 Event Script Hooks** | Trigger custom scripts (`post-save`, `post-sync`, `pre-commit`) in `.mkj/hooks/` |
| 9 | **🔒 Encryption Layer** | Built-in password-protected XOR encryption for sensitive journal notebooks |
| 10| **🔄 Git Auto-Sync** | Auto-commits every save; `mkj sync` pushes and pulls to remote Git repositories |
| 11| **📁 Multi-Project Selector**| Configure and switch between separate journal directories (`mkj project`) |
| 12| **📤 Export & Import** | Export to Markdown, JSON, CSV, or TXT; import existing `.md` files or folders |

---

## 🛠️ Installation & OS Setup

### 🪟 Windows Setup (PowerShell / CMD / Windows Terminal)

1. Open PowerShell or Command Prompt and clone the repo:
   ```powershell
   git clone https://github.com/sah-rohit/mkjournal.git
   cd mkjournal
   ```
2. Run the automated Windows installer script:
   ```powershell
   .\setup.ps1
   ```
3. Restart your PowerShell / Command Prompt window. You can now type `mkj` anywhere!

> **ExecutionPolicy Tip:** If PowerShell displays a script execution error, run:
> ```powershell
> Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
> .\setup.ps1
> ```

---

### 🍎 macOS Setup (Terminal.app / iTerm2)

1. Open Terminal and clone the repo:
   ```bash
   git clone https://github.com/sah-rohit/mkjournal.git
   cd mkjournal
   ```
2. Run the Unix/macOS installer script:
   ```bash
   chmod +x setup.sh && ./setup.sh
   ```
3. Restart your terminal window or run `source ~/.zshrc`. Type `mkj` to start!

---

### 🐧 Linux Setup (Ubuntu, Debian, Fedora, Arch, Alpine, etc.)

1. Open your terminal (`bash`, `zsh`, or `fish`) and clone the repo:
   ```bash
   git clone https://github.com/sah-rohit/mkjournal.git
   cd mkjournal
   ```
2. Make scripts executable and run the setup installer:
   ```bash
   chmod +x setup.sh && ./setup.sh
   ```
3. Open a new terminal tab or run `source ~/.bashrc` (or `source ~/.config/fish/config.fish`).

---

### 📦 Universal Pip / Pipx Setup (Any OS)

If you have Python 3 installed on Windows, macOS, or Linux:
```bash
git clone https://github.com/sah-rohit/mkjournal.git
cd mkjournal
pip install -e .
```
*(or `pipx install .` for isolated environment installation)*

---

## 🚀 Quick Start & Practical Workflows

### Workflow 1: Launch Interactive TUI Dashboard
Simply run:
```bash
mkj
```
Navigate the 14-item grid menu using **Arrow Keys** or press hotkeys **`[1]`** to **`[14]`**.

---

### Workflow 2: Daily Standup Ingestion
Finished coding for the day? Automatically pull your Git commits into today's journal entry:
```bash
mkj standup
```

---

### Workflow 3: Start a 25-Minute Focus Session
```bash
mkj focus 25m "Refactor database indexing"
```
A live countdown progress bar runs in your terminal. Upon completion, the focus session is automatically recorded in today's entry!

---

### Workflow 4: Visual Monthly Calendar Navigation
```bash
mkj calendar
```
- **Arrow Keys**: Navigate dates.
- **`[` / `]`**: Switch months.
- **Enter**: View journal entry for selected date.
- **`e`**: Edit journal entry for selected date.

---

### Workflow 5: Git Auto-Sync
```bash
mkj sync
```
Stages, auto-commits all changes, pulls remote updates with `--rebase`, and pushes to your Git remote.

---

## 🎮 TUI Navigation Guide

When running `mkj`, the interactive dashboard features a 14-item command grid with double navigation support:

```
╔══════════════════════════════════════════════════════════════════════════════╗
║ COMMAND MENU                                                                ║
╠══════════════════════════════════════════════════════════════════════════════╣
║   [1] New Entry       [2] Git Standup     [3] Focus Timer     [4] Calendar   ║
║   [5] Browse Entries  [6] Search          [7] Tag Graph       [8] Stats      ║
║   [9] Git Sync        [10] Hooks System   [11] Import/Export  [12] Projects  ║
║   [13] Guide/About    [14] Exit                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
```

- **Arrow Key Grid**: Move Up / Down / Left / Right across the options. Press `Enter` to select.
- **Direct Hotkeys**: Press numbers `1` through `14` to launch any feature instantly.
- **Subscreen Breadcrumbs**: Every subscreen includes a footer hint:
  `[Nav: Arrow Keys | Enter: Select | b: Back to Menu | q: Exit]`

---

## 📖 Command Reference

| Command | Description |
|:---|:---|
| `mkj` | Launch the interactive TUI dashboard |
| `mkj new` | Create/edit today's journal entry |
| `mkj new YYYY-MM-DD` | Create/edit entry for a specific date |
| `mkj standup` | Auto-ingest today's Git commits into today's entry |
| `mkj focus <duration> [task]` | Run CLI Pomodoro focus timer (e.g. `mkj focus 25m "Feature dev"`) |
| `mkj calendar` / `cal` | Open interactive monthly TUI calendar grid |
| `mkj graph` | Render tag relationship network graph & co-occurrence matrix |
| `mkj hooks` | Manage event-driven script hooks (`.mkj/hooks/`) |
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

## 🪝 Custom Script Hooks System

`mkjournal` allows you to attach custom executable scripts (`.sh`, `.bat`, `.cmd`, `.ps1`, or `.py`) that run automatically on events:

1. Run `mkj hooks` to view active hooks and create the `.mkj/hooks/` directory.
2. Place your script inside `~/.mkj/hooks/` or `<journal_path>/.mkj/hooks/`:
   - `post-save`: Executed after saving an entry (passes filepath as `$1`).
   - `post-sync`: Executed after `mkj sync` finishes.
   - `pre-commit`: Executed before auto-committing.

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

---

## ❓ Troubleshooting & FAQ

| Problem | Cause | Solution |
|:---|:---|:---|
| **`mkj: command not found`** | Terminal `PATH` hasn't refreshed yet | Open a new terminal tab/window, or run `source ~/.bashrc` / `source ~/.zshrc`. |
| **Windows PowerShell Error** | Script execution restricted by Windows policy | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` before `.\setup.ps1`. |
| **`python` not found on Windows** | Python installed as `py` launcher | `mkj` automatically handles `py -3` fallback. Ensure Python 3 is installed. |
| **Mac/Linux Permission Denied** | Execution bits missing | Run `chmod +x mkj setup.sh` inside the project folder. |

---

## 📜 License

[MIT](LICENSE) — Use it, fork it, make it yours.
