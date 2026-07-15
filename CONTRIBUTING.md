# Contributing to mkjournal

Thank you for your interest in contributing to **mkjournal**! 🎉

## 🚀 Getting Started

1. **Fork** this repository
2. **Clone** your fork locally:
   ```bash
   git clone https://github.com/<your-username>/mkjournal.git
   cd mkjournal
   ```
3. **Run** the tool to verify it works:
   ```bash
   python mkj.py help
   ```

## 📋 Guidelines

### Code Style
- Keep dependencies at **zero** — `mkjournal` uses only Python standard library modules.
- Follow PEP 8 conventions for Python code.
- Use descriptive variable names and add comments for non-obvious logic.

### Commit Messages
Use clear, descriptive commit messages following this format:
```
<type>: <short description>

<optional longer description>
```

**Types:** `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

**Examples:**
- `feat: add weekly summary command`
- `fix: handle UTF-8 encoding on Windows terminal`
- `docs: update README with new config options`

### Pull Requests
1. Create a feature branch from `main`:
   ```bash
   git checkout -b feat/my-feature
   ```
2. Make your changes and test them on your platform.
3. Ensure the tool runs without errors:
   ```bash
   python mkj.py help
   python mkj.py stats
   python mkj.py search "test"
   ```
4. Submit a pull request with a clear description of what changed and why.

## 🐛 Reporting Bugs

Open an [Issue](../../issues) with:
- Your **OS** and **Python version** (`python --version`)
- Steps to **reproduce** the bug
- **Expected** vs. **actual** behavior
- Terminal **screenshot** if relevant

## 💡 Feature Requests

We welcome ideas! Open an [Issue](../../issues) tagged with `enhancement` and describe:
- What problem the feature solves
- How you envision it working
- Any alternatives you've considered

## 🏗️ Project Structure

```
mkjournal/
├── mkj.py          # Core CLI engine and interactive TUI dashboard
├── mkj.cmd         # Windows command wrapper
├── mkj.bat         # Windows batch wrapper
├── setup.ps1       # Windows PATH installer
├── setup.sh        # Unix PATH installer
├── README.md       # Project documentation
├── CONTRIBUTING.md  # This file
├── CHANGELOG.md    # Version history
├── LICENSE         # MIT License
└── .gitignore      # Git exclusions
```

## 📜 License

By contributing, you agree that your contributions will be licensed under the [MIT License](LICENSE).
