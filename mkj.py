#!/usr/bin/env python3
import os
import sys
import re
import json
import shutil
import datetime
import subprocess
from pathlib import Path

# Version Info
VERSION = "1.0.0"

# Force UTF-8 stdout/stderr encoding to prevent Windows UnicodeEncodeErrors
try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except AttributeError:
    pass

# Set up ANSI escape code support on Windows
if os.name == 'nt':
    import ctypes
    try:
        kernel32 = ctypes.windll.kernel32
        hOut = kernel32.GetStdHandle(-11) # STD_OUTPUT_HANDLE
        mode = ctypes.c_ulong()
        if kernel32.GetConsoleMode(hOut, ctypes.byref(mode)):
            mode.value |= 0x0004 # ENABLE_VIRTUAL_TERMINAL_PROCESSING
            kernel32.SetConsoleMode(hOut, mode)
    except Exception:
        pass

# Setup cross-platform keyboard reading
try:
    import msvcrt
    def get_key():
        ch = msvcrt.getch()
        if ch in (b'\x00', b'\xe0'): # arrow keys prefix on Windows
            ch2 = msvcrt.getch()
            if ch2 == b'H': return 'up'
            if ch2 == b'P': return 'down'
            if ch2 == b'K': return 'left'
            if ch2 == b'M': return 'right'
        if ch == b'\r': return 'enter'
        if ch == b'\x1b': return 'esc'
        if ch == b'\x08': return 'backspace'
        if ch == b'\xe0': return None
        try:
            return ch.decode('utf-8')
        except UnicodeDecodeError:
            return None
except ImportError:
    import termios
    import tty
    import select
    def get_key():
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == '\x1b':
                # Check for arrow keys escape sequence
                r, _, _ = select.select([sys.stdin], [], [], 0.05)
                if r:
                    ch2 = sys.stdin.read(1)
                    if ch2 == '[':
                        ch3 = sys.stdin.read(1)
                        if ch3 == 'A': return 'up'
                        if ch3 == 'B': return 'down'
                        if ch3 == 'D': return 'left'
                        if ch3 == 'C': return 'right'
                return 'esc'
            elif ch in ('\r', '\n'):
                return 'enter'
            elif ch == '\x7f':
                return 'backspace'
            return ch
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

# Configuration Management
def get_config_path():
    return Path.home() / '.mkjconfig.json'

def read_config():
    config_path = get_config_path()
    default_config = {
        "journal_dir": str(Path.home() / "journals"),
        "editor": "cli",
        "git_sync": True
    }
    if config_path.exists():
        try:
            user_config = json.loads(config_path.read_text(encoding='utf-8'))
            # Auto-migrate old default 'notepad' to 'cli' for console editing
            if user_config.get('editor') == 'notepad':
                user_config['editor'] = 'cli'
                config_path.write_text(json.dumps(user_config, indent=2), encoding='utf-8')
            default_config.update(user_config)
        except Exception:
            pass
    return default_config

def save_config(config):
    try:
        get_config_path().write_text(json.dumps(config, indent=2), encoding='utf-8')
    except Exception as e:
        print(f"Error saving config: {e}")

# Helper to resolve journal directory
def get_journal_path():
    config = read_config()
    path = Path(config['journal_dir']).expanduser().resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path

# Helper to get preferred editor
def get_editor():
    config = read_config()
    if config.get('editor'):
        return config['editor']
    for env_var in ('VISUAL', 'EDITOR'):
        val = os.environ.get(env_var)
        if val:
            return val
    return 'cli'

# Git Integration Helpers
def get_git_status(journal_path):
    if not (journal_path / '.git').exists():
        return "Not Initiated"
    try:
        # Get active branch name
        res = subprocess.run(['git', 'symbolic-ref', '--short', 'HEAD'], cwd=journal_path, capture_output=True, text=True, check=True)
        branch = res.stdout.strip()
        # Check if dirty
        status_res = subprocess.run(['git', 'status', '--porcelain'], cwd=journal_path, capture_output=True, text=True)
        is_dirty = len(status_res.stdout.strip()) > 0
        return f"Connected ({branch})" + (" [Dirty]" if is_dirty else " [Clean]")
    except Exception:
        return "Connected (Unknown branch)"

def init_git_repo(journal_path):
    if (journal_path / '.git').exists():
        return True
    try:
        subprocess.run(['git', 'init'], cwd=journal_path, capture_output=True, check=True)
        # Configure initial branch name
        subprocess.run(['git', 'checkout', '-b', 'main'], cwd=journal_path, capture_output=True)
        # Create gitignore
        gitignore = journal_path / '.gitignore'
        if not gitignore.exists():
            gitignore.write_text("*.tmp\n.DS_Store\nThumbs.db\n", encoding='utf-8')
            subprocess.run(['git', 'add', '.gitignore'], cwd=journal_path, capture_output=True)
            subprocess.run(['git', 'commit', '-m', 'Initial commit: setup mkjournal'], cwd=journal_path, capture_output=True)
        return True
    except Exception as e:
        print(f"Failed to initialize git repository: {e}")
        return False

def git_commit(journal_path, filepath, message):
    if not (journal_path / '.git').exists():
        # Auto-init if not already done
        init_git_repo(journal_path)
    try:
        # Add the specific file
        subprocess.run(['git', 'add', str(filepath)], cwd=journal_path, capture_output=True, check=True)
        # Commit with message
        subprocess.run(['git', 'commit', '-m', message], cwd=journal_path, capture_output=True, check=True)
        return True
    except Exception:
        return False

def git_sync(journal_path):
    print("\n\033[1;36m=== Git Auto-Syncing Journals ===\033[0m")
    if not (journal_path / '.git').exists():
        print("Git is not initialized. Initializing now...")
        if not init_git_repo(journal_path):
            return
            
    # Auto commit any untracked or modified files
    try:
        status_res = subprocess.run(['git', 'status', '--porcelain'], cwd=journal_path, capture_output=True, text=True, check=True)
        if status_res.stdout.strip():
            print("Changes detected. Committing...")
            subprocess.run(['git', 'add', '-A'], cwd=journal_path, check=True)
            now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            subprocess.run(['git', 'commit', '-m', f"Sync journal: {now}"], cwd=journal_path, check=True)
            print("✓ Changes committed.")
        else:
            print("✓ No uncommitted changes.")
    except Exception as e:
        print(f"Error during git commit: {e}")
        return

    # Check for remotes
    try:
        remote_res = subprocess.run(['git', 'remote'], cwd=journal_path, capture_output=True, text=True, check=True)
        remotes = remote_res.stdout.strip().split()
        if not remotes:
            print("No Git remote configured. Skipping push/pull.")
            print("\033[2mTip: Configure a remote using: git remote add origin <url>\033[0m")
            return
            
        # Get current branch
        branch_res = subprocess.run(['git', 'symbolic-ref', '--short', 'HEAD'], cwd=journal_path, capture_output=True, text=True, check=True)
        branch = branch_res.stdout.strip()
        
        # Pull latest
        print(f"Pulling from remote '{remotes[0]}' ({branch})...")
        subprocess.run(['git', 'pull', '--rebase', remotes[0], branch], cwd=journal_path, check=True)
        
        # Push
        print(f"Pushing to remote '{remotes[0]}' ({branch})...")
        subprocess.run(['git', 'push', remotes[0], branch], cwd=journal_path, check=True)
        print("\033[1;32m✓ Synchronized successfully!\033[0m")
    except Exception as e:
        print(f"Error syncing with remote: {e}")

# Streak calculation
def calculate_streak(journal_path):
    files = sorted(journal_path.glob("????-??-??.md"), reverse=True)
    if not files:
        return 0
        
    dates = []
    for f in files:
        try:
            d = datetime.datetime.strptime(f.stem, "%Y-%m-%d").date()
            # Verify file has content
            if len(f.read_text(encoding='utf-8').strip()) > 5:
                dates.append(d)
        except ValueError:
            continue
            
    if not dates:
        return 0
        
    today = datetime.date.today()
    yesterday = today - datetime.timedelta(days=1)
    
    # Streak starts today or yesterday
    if dates[0] == today:
        streak_start = today
        idx = 0
    elif dates[0] == yesterday:
        streak_start = yesterday
        idx = 0
    else:
        return 0
        
    streak = 1
    current_date = streak_start
    
    while idx < len(dates) - 1:
        next_expected = current_date - datetime.timedelta(days=1)
        if dates[idx + 1] == next_expected:
            streak += 1
            current_date = next_expected
            idx += 1
        elif dates[idx + 1] > next_expected:
            idx += 1
        else:
            break
            
    return streak

# Get Recent Journal Entries
def get_recent_entries(journal_path, count=5):
    files = sorted(journal_path.glob("????-??-??.md"), reverse=True)
    recent = []
    for f in files[:count]:
        try:
            date_str = f.stem
            date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
            weekday = date_obj.strftime("%a")
            content = f.read_text(encoding='utf-8')
            words = len(content.split())
            
            # Find tags in the file
            tags = []
            for line in content.splitlines():
                if line.lower().startswith('tags:'):
                    tags = [t.strip() for t in line[5:].split() if t.strip()]
                    break
            recent.append({
                "date": f"{date_str} ({weekday})",
                "words": words,
                "tags": " ".join(tags) if tags else "-"
            })
        except Exception:
            continue
    return recent

# Heatmap Calculation and Formatting
def get_heatmap_grid(journal_path):
    today = datetime.date.today()
    def get_sun_to_sat_index(d):
        return (d.weekday() + 1) % 7
        
    today_idx = get_sun_to_sat_index(today)
    end_date = today + datetime.timedelta(days=(6 - today_idx))
    start_date = end_date - datetime.timedelta(days=90) # 91 days total (13 weeks)
    
    grid = [[None for _ in range(13)] for _ in range(7)]
    
    current_date = start_date
    while current_date <= end_date:
        col = (current_date - start_date).days // 7
        row = get_sun_to_sat_index(current_date)
        
        if current_date > today:
            grid[row][col] = ('future', 0)
        else:
            filename = f"{current_date.strftime('%Y-%m-%d')}.md"
            filepath = journal_path / filename
            if filepath.exists():
                try:
                    content = filepath.read_text(encoding='utf-8')
                    words = len(content.split())
                    grid[row][col] = ('entry', words)
                except Exception:
                    grid[row][col] = ('none', 0)
            else:
                grid[row][col] = ('none', 0)
                
        current_date += datetime.timedelta(days=1)
        
    return grid, start_date

def get_block_char(status, words):
    if status == 'future':
        return ' '
    elif status == 'none':
        return '\033[90m■\033[0m' # Dark Gray
    elif words < 50:
        return '\033[38;2;14;68;32m■\033[0m' # Deep Green
    elif words < 150:
        return '\033[38;2;37;145;61m■\033[0m' # Medium Green
    elif words < 300:
        return '\033[38;2;83;213;107m■\033[0m' # Light Green
    else:
        return '\033[38;2;57;255;20m■\033[0m' # Neon Green

# Safe String Padding for Box Layouts with ANSI Colors
ANSI_ESCAPE = re.compile(r'\x1b\[[0-9;]*[a-zA-Z]')
def get_visible_len(s):
    return len(ANSI_ESCAPE.sub('', s))

def pad_str(s, width, fill_char=' '):
    v_len = get_visible_len(s)
    if v_len >= width:
        stripped = ANSI_ESCAPE.sub('', s)
        return stripped[:width]
    return s + fill_char * (width - v_len)

# Built-in CLI Editor for writing notes inline in the terminal
def create_journal_entry_cli(filepath, date_label):
    title_text = f"  📝 WRITING JOURNAL ENTRY FOR {date_label.upper()}"
    box_w = 78
    print("╔" + "═" * box_w + "╗")
    print("║" + title_text + " " * (box_w - get_visible_len(title_text)) + "║")
    print("╚" + "═" * box_w + "╝")
    print("Instructions:")
    print("  • Type your entry line by line.")
    print("  • Type :wq on a new line (or press Enter on an empty line) to SAVE.")
    print("  • Press Ctrl+C at any time to DISCARD.")
    print("═" * 80)
    
    existing_content = ""
    if filepath.exists():
        existing_content = filepath.read_text(encoding='utf-8')
        print("\033[90mExisting content:\033[0m")
        print(existing_content.strip())
        print("═" * 80)
        
    lines = []
    try:
        while True:
            line = input("  > ")
            if line.strip() == ":wq":
                break
            if line == "" and len(lines) > 0:
                break
            if line == "" and len(lines) == 0:
                break
            lines.append(line)
    except (KeyboardInterrupt, EOFError):
        print("\n\033[1;31mDiscarded changes.\033[0m")
        return False
        
    if not lines:
        return True # Exit without modifying
        
    # Format each line as a bullet point if it doesn't already start with one
    formatted_lines = []
    for l in lines:
        l_strip = l.strip()
        if l_strip and not (l_strip.startswith('-') or l_strip.startswith('*') or l_strip.startswith('#') or re.match(r'^\d+\.', l_strip)):
            formatted_lines.append(f"- {l}")
        else:
            formatted_lines.append(l)
    new_text = "\n".join(formatted_lines)
    
    if existing_content:
        if new_text in existing_content:
            return True
            
        content_lines = existing_content.splitlines()
        
        # Remove empty template bullet points under Standup & Notes
        for idx, cl in enumerate(content_lines):
            if cl.strip() == "-":
                if idx > 0 and "standup & notes" in content_lines[idx - 1].lower():
                    content_lines.pop(idx)
                    break
                    
        tags_idx = -1
        for idx, cl in enumerate(content_lines):
            if cl.lower().startswith("tags:"):
                tags_idx = idx
                break
        if tags_idx != -1:
            content_lines.insert(tags_idx, new_text)
            if tags_idx > 0 and content_lines[tags_idx - 1].strip():
                content_lines.insert(tags_idx, "")
            final_content = "\n".join(content_lines) + "\n"
        else:
            final_content = existing_content.rstrip() + "\n\n" + new_text + "\n"
    else:
        now_time = datetime.datetime.now().strftime('%I:%M %p')
        final_content = f"# {date_label}\nCreated: {now_time}\n\n## Standup & Notes\n{new_text}\n\nTags:\n"
        
    filepath.write_text(final_content, encoding='utf-8')
    return True

# Create Journal Entry
def create_journal_entry(journal_path, date_str=None):
    if not date_str:
        today = datetime.date.today()
        date_str = today.strftime('%Y-%m-%d')
        date_label = today.strftime('%Y-%m-%d (%A)')
    else:
        try:
            d = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
            date_label = d.strftime('%Y-%m-%d (%A)')
        except ValueError:
            print(f"Error: Invalid date format '{date_str}'. Use YYYY-MM-DD.")
            return
            
    filepath = journal_path / f"{date_str}.md"
    is_new = not filepath.exists()
        
    import shlex
    editor = get_editor()
    
    saved = True
    if editor.lower() == 'cli':
        # CLI editor handles template creation internally — don't pre-write
        saved = create_journal_entry_cli(filepath, date_label)
    else:
        # External editor — pre-write the template for new entries
        if is_new:
            now_time = datetime.datetime.now().strftime('%I:%M %p')
            template = f"# {date_label}\nCreated: {now_time}\n\n## Standup & Notes\n- \n\nTags:\n"
            filepath.write_text(template, encoding='utf-8')
        try:
            editor_parts = shlex.split(editor)
        except Exception:
            editor_parts = editor.split()
            
        if editor_parts:
            editor_cmd = os.path.basename(editor_parts[0]).lower().replace('"', '').replace("'", "")
            if editor_cmd in ('code', 'code.cmd', 'code.bat', 'code.exe') and '--wait' not in editor_parts:
                editor_parts.append('--wait')
            elif editor_cmd in ('subl', 'subl.exe', 'sublime_text', 'sublime_text.exe') and '-w' not in editor_parts:
                editor_parts.append('-w')
                
            exe = editor_parts[0]
            if ' ' in exe and not (exe.startswith('"') or exe.startswith("'")):
                exe = f"\"{exe}\""
            args = editor_parts[1:]
            cmd_str = " ".join([exe] + args + [f"\"{filepath}\""])
        else:
            cmd_str = f"notepad \"{filepath}\"" if os.name == 'nt' else f"nano \"{filepath}\""

        print(f"\nOpening {filepath.name} with command: {cmd_str}...")
        try:
            subprocess.run(cmd_str, shell=True)
        except Exception as e:
            print(f"Failed to open editor: {e}")
            return
            
    if saved and filepath.exists():
        content = filepath.read_text(encoding='utf-8').strip()
        has_content = False
        if content:
            lines = content.splitlines()
            substance_lines = 0
            for l in lines:
                l_strip = l.strip()
                if not l_strip:
                    continue
                if l_strip.startswith("#") or l_strip.startswith("Created:") or l_strip.startswith("Tags:"):
                    continue
                if l_strip == "-":
                    continue
                substance_lines += 1
            if substance_lines > 0:
                has_content = True
                
        if has_content:
            action = "Create" if is_new else "Update"
            timestamp = datetime.datetime.now().strftime('%H:%M:%S')
            committed = git_commit(journal_path, filepath, f"{action} journal entry for {date_str} at {timestamp}")
            if committed:
                print(f"\033[1;32m✓ Journal entry saved and auto-committed to Git!\033[0m")
            else:
                print(f"\033[1;33m✓ Journal entry saved (Git commit skipped / no changes).\033[0m")
        else:
            if is_new:
                try:
                    filepath.unlink()
                except Exception:
                    pass
                print("Empty entry discarded.")

# Add tag to today's entry
def add_tag(journal_path, tag):
    today_str = datetime.date.today().strftime('%Y-%m-%d')
    filepath = journal_path / f"{today_str}.md"
    
    tag = tag.strip()
    if not tag.startswith('#'):
        tag = f"#{tag}"
        
    if not filepath.exists():
        print(f"No journal entry for today ({today_str}) exists yet. Creating one...")
        create_journal_entry(journal_path)
        if not filepath.exists():
            print("Aborted tag attachment since no entry was saved.")
            return
            
    content = filepath.read_text(encoding='utf-8')
    lines = content.splitlines()
    tag_line_index = -1
    
    for idx, line in enumerate(lines):
        if line.lower().startswith('tags:'):
            tag_line_index = idx
            break
            
    if tag_line_index != -1:
        existing = lines[tag_line_index]
        if tag.lower() not in existing.lower():
            lines[tag_line_index] = f"{existing} {tag}".strip()
            new_content = "\n".join(lines) + "\n"
        else:
            print(f"Tag {tag} already exists on today's entry.")
            return
    else:
        new_content = content.rstrip() + f"\n\nTags: {tag}\n"
        
    filepath.write_text(new_content, encoding='utf-8')
    git_commit(journal_path, filepath, f"Add tag {tag} to journal {today_str}")
    print(f"\033[1;32m✓ Tag {tag} successfully added and committed to Git!\033[0m")

# Search Journals
def search_journals(journal_path, query):
    print(f"\n\033[1;36m=== Search Results for: '{query}' ===\033[0m\n")
    files = sorted(journal_path.glob("????-??-??.md"))
    matches_count = 0
    
    try:
        pattern = re.compile(query, re.IGNORECASE)
    except re.error:
        pattern = re.compile(re.escape(query), re.IGNORECASE)
        
    for filepath in files:
        try:
            content = filepath.read_text(encoding='utf-8')
            lines = content.splitlines()
            file_printed = False
            for idx, line in enumerate(lines):
                if pattern.search(line):
                    if not file_printed:
                        print(f"\033[1;35m--- {filepath.name} ---\033[0m")
                        file_printed = True
                    highlighted = pattern.sub(lambda m: f"\033[1;33m{m.group(0)}\033[0m", line)
                    print(f"  \033[90mLine {idx+1}:\033[0m {highlighted.strip()}")
                    matches_count += 1
            if file_printed:
                print()
        except Exception as e:
            print(f"Error reading {filepath.name}: {e}")
            
    if matches_count == 0:
        print("No matching lines found.")
    else:
        print(f"\033[1;32m✓ Found {matches_count} matches total.\033[0m")

# List All Journal Entries
def list_journals(journal_path, page=1, page_size=15):
    files = sorted(journal_path.glob("????-??-??.md"), reverse=True)
    if not files:
        print("\n\033[1;33mNo journal entries found.\033[0m")
        print("Create your first entry with: mkj new\n")
        return

    total = len(files)
    total_pages = (total + page_size - 1) // page_size
    page = max(1, min(page, total_pages))

    print(f"\n\033[1;36m=== Journal Entries ({total} total) — Page {page}/{total_pages} ===\033[0m\n")
    print(f"  \033[1;37m{'#':<4} {'Date':<20} {'Words':>6}  {'Tags'}\033[0m")
    print(f"  {'─'*4} {'─'*20} {'─'*6}  {'─'*30}")

    start_idx = (page - 1) * page_size
    end_idx = min(start_idx + page_size, total)

    for i, f in enumerate(files[start_idx:end_idx], start=start_idx + 1):
        try:
            date_str = f.stem
            date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
            day_name = date_obj.strftime("%A")
            content = f.read_text(encoding='utf-8')
            words = len(content.split())

            tags = []
            for line in content.splitlines():
                if line.lower().startswith('tags:'):
                    tags = [t.strip() for t in line[5:].split() if t.strip()]
                    break
            tag_str = " ".join(tags) if tags else "\033[90m—\033[0m"

            today = datetime.date.today()
            if date_obj == today:
                date_display = f"\033[1;32m{date_str} ({day_name})\033[0m"
            elif date_obj == today - datetime.timedelta(days=1):
                date_display = f"\033[1;33m{date_str} ({day_name})\033[0m"
            else:
                date_display = f"{date_str} ({day_name})"

            # Pad visible length for alignment
            vis_len = get_visible_len(date_display)
            date_padded = date_display + " " * max(0, 20 - vis_len)

            print(f"  \033[90m{i:<4}\033[0m {date_padded} {words:>5}w  {tag_str}")
        except Exception:
            continue

    print()
    if total_pages > 1:
        print(f"  \033[90mPage {page}/{total_pages}. Use: mkj list <page_number>\033[0m")
    print(f"  \033[90mView an entry: mkj view YYYY-MM-DD | Edit: mkj edit YYYY-MM-DD\033[0m\n")

# View / Read a Journal Entry
def view_journal(journal_path, date_str=None):
    if not date_str:
        # Show today's entry
        date_str = datetime.date.today().strftime('%Y-%m-%d')

    filepath = journal_path / f"{date_str}.md"
    if not filepath.exists():
        print(f"\n\033[1;31mNo entry found for {date_str}.\033[0m")
        # Suggest closest dates
        files = sorted(journal_path.glob("????-??-??.md"), reverse=True)
        if files:
            suggestions = []
            try:
                target = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                for f in files:
                    try:
                        d = datetime.datetime.strptime(f.stem, "%Y-%m-%d").date()
                        suggestions.append((abs((d - target).days), d.strftime('%Y-%m-%d')))
                    except ValueError:
                        continue
                suggestions.sort()
                if suggestions:
                    closest = [s[1] for s in suggestions[:3]]
                    print(f"  \033[90mClosest entries: {', '.join(closest)}\033[0m")
            except ValueError:
                pass
        print()
        return

    try:
        content = filepath.read_text(encoding='utf-8')
    except Exception as e:
        print(f"\033[1;31mError reading {filepath.name}: {e}\033[0m")
        return

    try:
        date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        date_label = date_obj.strftime('%Y-%m-%d (%A)')
    except ValueError:
        date_label = date_str

    words = len(content.split())
    lines_count = len(content.splitlines())

    # Render the entry with a nice box
    box_w = 78
    title = f"  📖 {date_label}"
    meta = f"  {words} words · {lines_count} lines"

    print()
    print("╔" + "═" * box_w + "╗")
    print("║" + title + " " * (box_w - get_visible_len(title)) + "║")
    print("║" + meta + " " * (box_w - get_visible_len(meta)) + "║")
    print("╠" + "═" * box_w + "╣")

    for line in content.splitlines():
        # Colorize markdown elements
        display_line = line
        if line.startswith("# "):
            display_line = f"\033[1;36m{line}\033[0m"
        elif line.startswith("## "):
            display_line = f"\033[1;35m{line}\033[0m"
        elif line.startswith("### "):
            display_line = f"\033[1;34m{line}\033[0m"
        elif line.lower().startswith("tags:"):
            tag_parts = line[5:].strip()
            display_line = f"\033[90mTags:\033[0m \033[1;33m{tag_parts}\033[0m"
        elif line.lower().startswith("created:"):
            display_line = f"\033[90m{line}\033[0m"
        elif line.startswith("- "):
            display_line = f"  \033[32m•\033[0m {line[2:]}"
        elif line.startswith("* "):
            display_line = f"  \033[32m•\033[0m {line[2:]}"

        vis_len = get_visible_len(display_line)
        if vis_len <= box_w - 2:
            print("║ " + display_line + " " * (box_w - 1 - vis_len) + "║")
        else:
            # Wrap long lines
            stripped = ANSI_ESCAPE.sub('', display_line)
            while stripped:
                chunk = stripped[:box_w - 2]
                stripped = stripped[len(chunk):]
                print("║ " + chunk + " " * (box_w - 1 - len(chunk)) + "║")

    print("╚" + "═" * box_w + "╝")
    print()

# Edit a Past Journal Entry
def edit_journal(journal_path, date_str=None):
    if not date_str:
        date_str = datetime.date.today().strftime('%Y-%m-%d')

    filepath = journal_path / f"{date_str}.md"
    if not filepath.exists():
        print(f"\n\033[1;33mNo entry found for {date_str}. Creating a new one...\033[0m")

    create_journal_entry(journal_path, date_str)

# Delete a Journal Entry
def delete_journal(journal_path, date_str=None):
    if not date_str:
        print("\n\033[1;31mError: Please specify a date. Usage: mkj delete YYYY-MM-DD\033[0m\n")
        return

    filepath = journal_path / f"{date_str}.md"
    if not filepath.exists():
        print(f"\n\033[1;31mNo entry found for {date_str}.\033[0m\n")
        return

    # Show a preview before deleting
    try:
        content = filepath.read_text(encoding='utf-8')
        words = len(content.split())
        preview_lines = content.splitlines()[:5]
    except Exception:
        words = 0
        preview_lines = []

    print(f"\n\033[1;31m⚠ DELETE JOURNAL ENTRY\033[0m")
    print(f"  File: {filepath.name}")
    print(f"  Words: {words}")
    if preview_lines:
        print(f"  Preview:")
        for pl in preview_lines:
            print(f"    \033[90m{pl}\033[0m")
    print()

    try:
        confirm = input("\033[1;33mAre you sure you want to delete this entry? (yes/no): \033[0m").strip().lower()
    except (KeyboardInterrupt, EOFError):
        print("\n  Cancelled.")
        return

    if confirm in ('yes', 'y'):
        try:
            filepath.unlink()
            git_commit(journal_path, filepath, f"Delete journal entry for {date_str}")
            print(f"\n\033[1;32m✓ Entry {date_str} deleted and change committed.\033[0m\n")
        except Exception as e:
            print(f"\n\033[1;31mError deleting file: {e}\033[0m\n")
    else:
        print("\n  Deletion cancelled.\n")

# Export Journals
def export_journals(journal_path, output_file=None, fmt="md"):
    files = sorted(journal_path.glob("????-??-??.md"))
    if not files:
        print("\n\033[1;33mNo journal entries to export.\033[0m\n")
        return

    if not output_file:
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        if fmt == "txt":
            output_file = journal_path / f"mkjournal_export_{timestamp}.txt"
        else:
            output_file = journal_path / f"mkjournal_export_{timestamp}.md"
    else:
        output_file = Path(output_file).expanduser().resolve()

    total_words = 0
    lines_out = []

    if fmt == "md":
        lines_out.append(f"# mkjournal — Complete Export")
        lines_out.append(f"")
        lines_out.append(f"Exported on {datetime.datetime.now().strftime('%Y-%m-%d at %I:%M %p')}")
        lines_out.append(f"Total entries: {len(files)}")
        lines_out.append("")
        lines_out.append("---")
        lines_out.append("")

    for f in files:
        try:
            content = f.read_text(encoding='utf-8')
            total_words += len(content.split())

            if fmt == "md":
                lines_out.append(content.strip())
                lines_out.append("")
                lines_out.append("---")
                lines_out.append("")
            else:
                # Plain text format
                date_str = f.stem
                lines_out.append(f"{'='*60}")
                lines_out.append(f" {date_str}")
                lines_out.append(f"{'='*60}")
                # Strip markdown formatting for txt
                for line in content.splitlines():
                    clean = line.lstrip('#').strip()
                    if clean:
                        lines_out.append(clean)
                lines_out.append("")
        except Exception:
            continue

    if fmt == "md":
        lines_out.append(f"*Total words across all entries: {total_words}*")

    try:
        output_file.write_text("\n".join(lines_out), encoding='utf-8')
        print(f"\n\033[1;32m✓ Exported {len(files)} entries ({total_words} words) to:\033[0m")
        print(f"  {output_file}\n")
    except Exception as e:
        print(f"\n\033[1;31mExport failed: {e}\033[0m\n")

# Interactive Browse — paginated list with inline view
def browse_journals_interactive(journal_path):
    files = sorted(journal_path.glob("????-??-??.md"), reverse=True)
    if not files:
        print("\n\033[1;33mNo journal entries found.\033[0m")
        print("Create your first entry with: mkj new\n")
        return

    page = 1
    page_size = 10

    while True:
        total = len(files)
        total_pages = (total + page_size - 1) // page_size
        page = max(1, min(page, total_pages))
        start_idx = (page - 1) * page_size
        end_idx = min(start_idx + page_size, total)

        os.system('cls' if os.name == 'nt' else 'clear')
        print(f"\033[1;36m╔══════════════════════════════════════════════════════════════════════════════╗\033[0m")
        print(f"\033[1;36m║  📚 BROWSE JOURNAL ENTRIES                          Page {page}/{total_pages} ({total} total)  ║\033[0m")
        print(f"\033[1;36m╠══════════════════════════════════════════════════════════════════════════════╣\033[0m")
        print(f"\033[1;36m║\033[0m  \033[1;37m{'#':<4} {'Date':<22} {'Words':>6}  {'Tags':<30}\033[0m        \033[1;36m║\033[0m")
        print(f"\033[1;36m║\033[0m  {'─'*4} {'─'*22} {'─'*6}  {'─'*30}        \033[1;36m║\033[0m")

        entries_on_page = []
        for i, f in enumerate(files[start_idx:end_idx], start=1):
            try:
                date_str = f.stem
                date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                day_name = date_obj.strftime("%A")
                content = f.read_text(encoding='utf-8')
                words = len(content.split())

                tags = []
                for line in content.splitlines():
                    if line.lower().startswith('tags:'):
                        tags = [t.strip() for t in line[5:].split() if t.strip()]
                        break
                tag_str = " ".join(tags) if tags else "\033[90m—\033[0m"
                if get_visible_len(tag_str) > 28:
                    tag_str = ANSI_ESCAPE.sub('', tag_str)[:25] + "..."

                today = datetime.date.today()
                if date_obj == today:
                    marker = "\033[1;32m●\033[0m"
                elif date_obj == today - datetime.timedelta(days=1):
                    marker = "\033[1;33m●\033[0m"
                else:
                    marker = "\033[90m○\033[0m"

                line_text = f"  {marker} \033[1m{i:<3}\033[0m {date_str} ({day_name[:3]:<3})       {words:>5}w  {tag_str}"
                entries_on_page.append((f, date_str))
                # Pad to box width
                vis = get_visible_len(line_text)
                pad = max(0, 77 - vis)
                print(f"\033[1;36m║\033[0m{line_text}{' '*pad}\033[1;36m║\033[0m")
            except Exception:
                entries_on_page.append((f, f.stem))
                continue

        # Fill remaining rows to keep box clean
        for _ in range(page_size - len(entries_on_page)):
            print(f"\033[1;36m║\033[0m{' '*78}\033[1;36m║\033[0m")

        print(f"\033[1;36m╠══════════════════════════════════════════════════════════════════════════════╣\033[0m")
        print(f"\033[1;36m║\033[0m  \033[90mType a number (1-{len(entries_on_page)}) to READ an entry.                                 \033[0m\033[1;36m║\033[0m")
        nav_hints = []
        if page > 1:
            nav_hints.append("'p' = prev page")
        if page < total_pages:
            nav_hints.append("'n' = next page")
        nav_hints.append("'q' = back")
        nav_str = "  " + "  |  ".join(nav_hints)
        vis = get_visible_len(nav_str)
        pad = max(0, 78 - vis)
        print(f"\033[1;36m║\033[0m{nav_str}{' '*pad}\033[1;36m║\033[0m")
        print(f"\033[1;36m╚══════════════════════════════════════════════════════════════════════════════╝\033[0m")

        try:
            choice = input("\n\033[1;36m[browse]>\033[0m ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            break

        if choice in ('q', 'quit', 'back', 'exit', ''):
            break
        elif choice in ('n', 'next'):
            page += 1
        elif choice in ('p', 'prev', 'previous'):
            page -= 1
        elif choice.isdigit():
            num = int(choice)
            if 1 <= num <= len(entries_on_page):
                _, ds = entries_on_page[num - 1]
                os.system('cls' if os.name == 'nt' else 'clear')
                view_journal(journal_path, ds)
                try:
                    sub = input("\033[90m[e]dit  [d]elete  [Enter] back to list: \033[0m").strip().lower()
                except (KeyboardInterrupt, EOFError):
                    sub = ''
                if sub in ('e', 'edit'):
                    edit_journal(journal_path, ds)
                elif sub in ('d', 'delete'):
                    delete_journal(journal_path, ds)
                    files = sorted(journal_path.glob("????-??-??.md"), reverse=True)
            else:
                pass
        else:
            pass

# Render Heatmap and Detailed Stats
def show_stats(journal_path):
    print(f"\n\033[1;36m=== Journal Statistics & Activity ===\033[0m\n")
    
    # 1. Heatmap
    grid, start_date = get_heatmap_grid(journal_path)
    col_months = []
    last_month = ""
    for col in range(13):
        col_sunday = start_date + datetime.timedelta(days=col*7)
        month_name = col_sunday.strftime("%b")
        if month_name != last_month:
            col_months.append(month_name)
            last_month = month_name
        else:
            col_months.append("")
            
    months_row = "     "
    col = 0
    while col < 13:
        if col_months[col]:
            months_row += f"{col_months[col]:<4}"
            col += 2
        else:
            months_row += "  "
            col += 1
            
    print(months_row)
    row_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    for row in range(7):
        label = row_labels[row] if row % 2 == 1 else "   "
        line = f" {label} "
        for col in range(13):
            status, words = grid[row][col]
            line += get_block_char(status, words) + " "
        print(line)
        
    print("\n      Less \033[90m■\033[0m \033[38;2;14;68;32m■\033[0m \033[38;2;37;145;61m■\033[0m \033[38;2;83;213;107m■\033[0m \033[38;2;57;255;20m■\033[0m More")
    
    # 2. General Stats
    files = sorted(journal_path.glob("????-??-??.md"))
    total_entries = len(files)
    streak = calculate_streak(journal_path)
    
    total_words = 0
    tag_counts = {}
    
    for f in files:
        try:
            content = f.read_text(encoding='utf-8')
            total_words += len(content.split())
            for line in content.splitlines():
                if line.lower().startswith('tags:'):
                    tags = [t.strip() for t in line[5:].split() if t.strip()]
                    for t in tags:
                        tag_counts[t] = tag_counts.get(t, 0) + 1
        except Exception:
            continue
            
    avg_words = int(total_words / total_entries) if total_entries > 0 else 0
    
    print(f"\n\033[1;37mGeneral Metrics:\033[0m")
    print(f"  Writing Streak: \033[1;32m{streak} days\033[0m")
    print(f"  Total Journals: {total_entries} entries")
    print(f"  Total Word Count: {total_words} words")
    print(f"  Average Entry Size: {avg_words} words/day")
    
    print(f"\n\033[1;37mTop Tags:\033[0m")
    if tag_counts:
        sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)
        for tag, count in sorted_tags[:8]:
            print(f"  {tag:<15} ({count} entries)")
    else:
        print("  No tags found. (Add tags using: mkj tag <name>)")
    print()

# Command line Help
def print_help():
    print(f"""\033[1;36mmkjournal (mkj) - Offline Markdown Journaling CLI v{VERSION}\033[0m

\033[1mUsage:\033[0m
  mkj                  Open the interactive dashboard
  mkj new              Create/edit today's journal entry
  mkj new YYYY-MM-DD   Create/edit entry for a specific date
  mkj list             List all journal entries (paginated)
  mkj list <page>      Show a specific page of entries
  mkj view             View today's journal entry in the terminal
  mkj view YYYY-MM-DD  View a specific entry with formatted output
  mkj edit YYYY-MM-DD  Edit a past journal entry
  mkj delete YYYY-MM-DD Delete a journal entry (with confirmation)
  mkj search <term>    Full-text case-insensitive search across entries
  mkj tag <tag>        Append a tag to today's entry (e.g. mkj tag projectX)
  mkj stats            Display writing heatmap and detailed statistics
  mkj sync             Git commit and push/pull updates
  mkj export           Export all journals to a single Markdown file
  mkj export txt       Export all journals as plain text
  mkj config           Show current configurations
  mkj config set <key> <value>  Set config option (e.g. editor "code --wait")
  mkj help             Display this help information
""")

# Interactive Dashboard TUI Loop
def run_interactive_tui(journal_path):
    selected_idx = 0
    menu_options = ["New Entry", "Browse Entries", "Search", "View Stats", "Add Tag", "Git Sync", "Export", "Exit"]
    command_buffer = ""
    status_msg = ""
    status_is_err = False
    
    logo = [
        "███╗   ███╗██╗  ██╗     ██╗ ██████╗ ██╗   ██╗██████╗ ███╗   ██╗ █████╗ ██╗",
        "████╗ ████║██║ ██╔╝     ██║██╔═══██╗██║   ██║██╔══██╗████╗  ██║██╔══██╗██║",
        "██╔████╔██║█████╔╝      ██║██║   ██║██║   ██║██████╔╝██╔██╗ ██║███████║██║",
        "██║╚██╔╝██║██╔═██╗ ╚██╗ ██║██║   ██║██║   ██║██╔══██╗██║╚██╗██║██╔══██║██║",
        "██║ ╚═╝ ██║██║  ██╗ ╚█████╔╝╚██████╔╝╚██████╔╝██║  ██║██║ ╚████║██║  ██║███████╗",
        "╚═╝     ╚═╝╚═╝  ╚═╝  ╚════╝  ╚═════╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═══╝╚═╝  ╚═╝╚══════╝"
    ]

    while True:
        streak = calculate_streak(journal_path)
        total_entries = len(list(journal_path.glob("????-??-??.md")))
        git_status = get_git_status(journal_path)
        
        today_str = datetime.date.today().strftime('%Y-%m-%d')
        today_file = journal_path / f"{today_str}.md"
        today_status = "\033[91mNot Created\033[0m"
        if today_file.exists():
            w_count = len(today_file.read_text(encoding='utf-8').split())
            today_status = f"\033[92mCreated ({w_count} words)\033[0m"
            
        recent_entries = get_recent_entries(journal_path, count=5)
        
        screen = []
        
        screen.append("\033[36m")
        for line in logo:
            screen.append(line)
        screen.append("\033[0m")
        screen.append(f"  \033[1;36mmkjournal v{VERSION}\033[0m | Offline Version-Controlled Markdown Diary\n")
        
        # 1. Status Box
        screen.append("╔══════════════════════════════════════════════════════════════════════════════╗")
        screen.append("║ STATUS & METRICS                                                             ║")
        screen.append("╠══════════════════════════════════════════════════════════════════════════════╣")
        
        dir_label = f"Dir:   {read_config()['journal_dir']}"
        if len(dir_label) > 74:
            dir_label = dir_label[:71] + "..."
        screen.append(f"║ {pad_str(dir_label, 76)} ║")
        
        git_lbl = f"Git:   {git_status}"
        streak_lbl = f"Streak: {streak} days"
        screen.append(f"║ {pad_str(git_lbl, 45)} {pad_str(streak_lbl, 30)} ║")
        
        today_lbl = f"Today: {today_status}"
        total_lbl = f"Total:  {total_entries} entries"
        screen.append(f"║ {pad_str(today_lbl, 45)} {pad_str(total_lbl, 30)} ║")
        screen.append("╚══════════════════════════════════════════════════════════════════════════════╝")
        
        # 2. Side-by-side: Heatmap and Recents
        screen.append("╔══════════════════════════════════╦═══════════════════════════════════════════╗")
        screen.append("║ WRITING ACTIVITY (LAST 90 DAYS)  ║ RECENT JOURNAL ENTRIES                    ║")
        screen.append("╠══════════════════════════════════╬═══════════════════════════════════════════╣")
        
        heatmap_lines = []
        grid, start_date = get_heatmap_grid(journal_path)
        col_months = []
        last_month = ""
        for col in range(13):
            col_sunday = start_date + datetime.timedelta(days=col*7)
            month_name = col_sunday.strftime("%b")
            if month_name != last_month:
                col_months.append(month_name)
                last_month = month_name
            else:
                col_months.append("")
                
        months_row = "     "
        col = 0
        while col < 13:
            if col_months[col]:
                months_row += f"{col_months[col]:<4}"
                col += 2
            else:
                months_row += "  "
                col += 1
        heatmap_lines.append(months_row[:32])
        
        row_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        for row in range(7):
            label = row_labels[row] if row % 2 == 1 else "   "
            line = f" {label} "
            for col in range(13):
                status, words = grid[row][col]
                line += get_block_char(status, words) + " "
            heatmap_lines.append(line)
        heatmap_lines.append(" Less \033[90m■\033[0m \033[38;2;14;68;32m■\033[0m \033[38;2;37;145;61m■\033[0m \033[38;2;83;213;107m■\033[0m \033[38;2;57;255;20m■\033[0m More")
        
        recent_lines = []
        for idx in range(9):
            if idx < len(recent_entries):
                entry = recent_entries[idx]
                tags = entry['tags']
                if len(tags) > 15:
                    tags = tags[:12] + "..."
                tag_str = f"\033[95m{tags}\033[0m" if tags != "-" else "-"
                line = f" {entry['date']}: {entry['words']:>3}w | {tag_str}"
                recent_lines.append(line)
            else:
                recent_lines.append("")
                
        for i in range(9):
            left_part = pad_str(heatmap_lines[i], 32)
            right_part = pad_str(recent_lines[i], 41)
            screen.append(f"║ {left_part} ║ {right_part} ║")
            
        screen.append("╚══════════════════════════════════╩═══════════════════════════════════════════╝")
        
        # 3. Interactive Menu
        screen.append("╔══════════════════════════════════════════════════════════════════════════════╗")
        screen.append("║ COMMAND MENU                                                                 ║")
        screen.append("╠══════════════════════════════════════════════════════════════════════════════╣")
        
        menu_items = []
        for idx, opt in enumerate(menu_options):
            num = idx + 1
            if idx == selected_idx:
                menu_items.append(f"\033[7m➔ [{num}] {opt}\033[0m")
            else:
                menu_items.append(f"  [{num}] {opt}")
                
        row1_str = "  ".join(menu_items[:4])
        row2_str = "  ".join(menu_items[4:])
        screen.append(f"║ {pad_str(row1_str, 76)} ║")
        screen.append(f"║ {pad_str(row2_str, 76)} ║")
        screen.append("║  Use arrow keys or [1-8] to select. Press Enter to execute.                  ║")
        screen.append("║  Or type commands below (e.g., 'search bug', 'view 2026-07-10').             ║")
        screen.append("╚══════════════════════════════════════════════════════════════════════════════╝")
        
        if status_msg:
            color = "\033[1;31m" if status_is_err else "\033[1;32m"
            screen.append(f" {color}{status_msg}\033[0m\n")
        else:
            screen.append("\n")
            
        screen.append(f"[mkj]> {command_buffer}█")
        
        os.system('cls' if os.name == 'nt' else 'clear')
        sys.stdout.write("\n".join(screen))
        sys.stdout.flush()
        
        key = get_key()
        if not key:
            continue
            
        status_msg = ""
        status_is_err = False
        
        if key == 'up':
            selected_idx = (selected_idx - 1) % len(menu_options)
        elif key == 'down':
            selected_idx = (selected_idx + 1) % len(menu_options)
        elif key == 'left':
            selected_idx = (selected_idx - 1) % len(menu_options)
        elif key == 'right':
            selected_idx = (selected_idx + 1) % len(menu_options)
        elif key in [str(i) for i in range(1, len(menu_options) + 1)]:
            selected_idx = int(key) - 1
            action = menu_options[selected_idx]
            if action == "Exit":
                break
            else:
                sys.stdout.write("\033[H\033[J")
                sys.stdout.flush()
                
                if action == "New Entry":
                    create_journal_entry(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif action == "Browse Entries":
                    browse_journals_interactive(journal_path)
                elif action == "Search":
                    query = input("\nEnter search query: ").strip()
                    if query:
                        search_journals(journal_path, query)
                    input("\nPress Enter to return to Dashboard...")
                elif action == "View Stats":
                    show_stats(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif action == "Add Tag":
                    tag = input("\nEnter tag name: ").strip()
                    if tag:
                        add_tag(journal_path, tag)
                    input("\nPress Enter to return to Dashboard...")
                elif action == "Git Sync":
                    git_sync(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif action == "Export":
                    export_journals(journal_path)
                    input("\nPress Enter to return to Dashboard...")
        elif key == 'enter':
            if command_buffer.strip():
                cmd_parts = command_buffer.strip().split(maxsplit=1)
                cmd = cmd_parts[0].lower()
                arg = cmd_parts[1] if len(cmd_parts) > 1 else ""
                
                sys.stdout.write("\033[H\033[J")
                sys.stdout.flush()
                
                if cmd == 'new':
                    create_journal_entry(journal_path, arg if arg else None)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd in ('browse', 'list', 'ls'):
                    browse_journals_interactive(journal_path)
                elif cmd == 'view':
                    view_journal(journal_path, arg if arg else None)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'edit':
                    edit_journal(journal_path, arg if arg else None)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'search':
                    if arg:
                        search_journals(journal_path, arg)
                    else:
                        print("Error: search command requires a search term. e.g. search bug")
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'stats':
                    show_stats(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'tag':
                    if arg:
                        add_tag(journal_path, arg)
                    else:
                        print("Error: tag command requires a tag name. e.g. tag work")
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'sync':
                    git_sync(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'delete':
                    if arg:
                        delete_journal(journal_path, arg)
                    else:
                        print("Error: delete command requires a date. e.g. delete 2026-07-01")
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'export':
                    export_journals(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'exit':
                    break
                else:
                    print(f"Unknown command: '{cmd}'. Try: new, browse, view, edit, search, stats, tag, sync, delete, export, exit")
                    input("\nPress Enter to return to Dashboard...")
                    
                command_buffer = ""
            else:
                action = menu_options[selected_idx]
                if action == "Exit":
                    break
                    
                sys.stdout.write("\033[H\033[J")
                sys.stdout.flush()
                
                if action == "New Entry":
                    create_journal_entry(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif action == "Browse Entries":
                    browse_journals_interactive(journal_path)
                elif action == "Search":
                    query = input("\nEnter search query: ").strip()
                    if query:
                        search_journals(journal_path, query)
                    input("\nPress Enter to return to Dashboard...")
                elif action == "View Stats":
                    show_stats(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif action == "Add Tag":
                    tag = input("\nEnter tag name: ").strip()
                    if tag:
                        add_tag(journal_path, tag)
                    input("\nPress Enter to return to Dashboard...")
                elif action == "Git Sync":
                    git_sync(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif action == "Export":
                    export_journals(journal_path)
                    input("\nPress Enter to return to Dashboard...")
        elif key == 'backspace':
            command_buffer = command_buffer[:-1]
        elif key == 'esc':
            command_buffer = ""
        elif len(key) == 1:
            command_buffer += key

    sys.stdout.write("\033[H\033[J\nGoodbye!\n")
    sys.stdout.flush()

# Command line parser
def main():
    journal_path = get_journal_path()
    
    if len(sys.argv) == 1:
        run_interactive_tui(journal_path)
        return
        
    cmd = sys.argv[1].lower()
    
    if cmd == 'new':
        date_arg = sys.argv[2] if len(sys.argv) > 2 else None
        create_journal_entry(journal_path, date_arg)
    elif cmd in ('list', 'ls'):
        page = 1
        if len(sys.argv) > 2:
            try:
                page = int(sys.argv[2])
            except ValueError:
                page = 1
        list_journals(journal_path, page=page)
    elif cmd == 'view':
        date_arg = sys.argv[2] if len(sys.argv) > 2 else None
        view_journal(journal_path, date_arg)
    elif cmd == 'edit':
        date_arg = sys.argv[2] if len(sys.argv) > 2 else None
        edit_journal(journal_path, date_arg)
    elif cmd == 'delete':
        if len(sys.argv) < 3:
            print("Error: Please specify a date. Usage: mkj delete YYYY-MM-DD")
            sys.exit(1)
        delete_journal(journal_path, sys.argv[2])
    elif cmd == 'search':
        if len(sys.argv) < 3:
            print("Error: Please provide a search query. Usage: mkj search <query>")
            sys.exit(1)
        query = sys.argv[2]
        search_journals(journal_path, query)
    elif cmd == 'stats':
        show_stats(journal_path)
    elif cmd == 'tag':
        if len(sys.argv) < 3:
            print("Error: Please provide a tag name. Usage: mkj tag <tag_name>")
            sys.exit(1)
        tag = sys.argv[2]
        add_tag(journal_path, tag)
    elif cmd == 'sync':
        git_sync(journal_path)
    elif cmd == 'export':
        fmt = "md"
        if len(sys.argv) > 2 and sys.argv[2].lower() in ('txt', 'text'):
            fmt = "txt"
        output_path = None
        if len(sys.argv) > 3:
            output_path = sys.argv[3]
        export_journals(journal_path, output_file=output_path, fmt=fmt)
    elif cmd == 'config':
        config = read_config()
        if len(sys.argv) == 2:
            print(f"Current configuration:")
            for k, v in config.items():
                print(f"  {k}: {v}")
        elif len(sys.argv) >= 5 and sys.argv[2].lower() == 'set':
            key = sys.argv[3]
            val = " ".join(sys.argv[4:])
            if key == 'git_sync':
                val = val.lower() in ('true', 'yes', '1')
            config[key] = val
            save_config(config)
            print(f"Set config '{key}' to '{val}'.")
        else:
            print("Usage: mkj config OR mkj config set <key> <value>")
    elif cmd in ('help', '--help', '-h'):
        print_help()
    else:
        print(f"Unknown command '{cmd}'. Type 'mkj help' for usage.")
        sys.exit(1)

if __name__ == "__main__":
    main()
