#!/usr/bin/env python3
import os
import sys
import re
import json
import shutil
import datetime
import subprocess
import base64
from pathlib import Path
import time
import calendar

# Version Info
VERSION = "1.0.0"

# Force UTF-8 stdout/stderr encoding to prevent Windows UnicodeEncodeErrors
try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except AttributeError:
    pass

# Clean terminal screen across Windows, macOS, and Linux
def clear_screen():
    if os.name == 'nt':
        os.system('cls')
    else:
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()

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
if os.name == 'nt':
    import msvcrt
    def get_key():
        try:
            ch = msvcrt.getwch()
            if ch in ('\x00', '\xe0'): # arrow keys prefix on Windows
                ch2 = msvcrt.getwch()
                if ch2 == 'H': return 'up'
                if ch2 == 'P': return 'down'
                if ch2 == 'K': return 'left'
                if ch2 == 'M': return 'right'
                if ch2 == 'G': return 'home'
                if ch2 == 'O': return 'end'
                if ch2 == 'S': return 'delete'
                return None
            if ch in ('\r', '\n'): return 'enter'
            if ch == '\x1b': return 'esc'
            if ch in ('\x08', '\x7f'): return 'backspace'
            if ch == '\x03': raise KeyboardInterrupt()
            return ch
        except KeyboardInterrupt:
            raise
        except Exception:
            return None
else:
    def get_key():
        if not sys.stdin.isatty():
            try:
                ch = sys.stdin.read(1)
                return ch if ch else None
            except Exception:
                return None
        import termios
        import tty
        import select
        try:
            fd = sys.stdin.fileno()
            old_settings = termios.tcgetattr(fd)
        except Exception:
            try:
                return sys.stdin.read(1)
            except Exception:
                return None
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == '\x03':
                raise KeyboardInterrupt()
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
                        if ch3 == 'H': return 'home'
                        if ch3 == 'F': return 'end'
                        if ch3 == '3':
                            sys.stdin.read(1) # swallow ~
                            return 'delete'
                        if ch3 in ('5', '6'):
                            sys.stdin.read(1) # swallow ~
                            return 'page'
                    elif ch2 == 'O':
                        ch3 = sys.stdin.read(1)
                        if ch3 == 'H': return 'home'
                        if ch3 == 'F': return 'end'
                return 'esc'
            elif ch in ('\r', '\n'):
                return 'enter'
            elif ch in ('\x7f', '\x08'):
                return 'backspace'
            return ch
        except KeyboardInterrupt:
            raise
        except Exception:
            return None
        finally:
            try:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
            except Exception:
                pass

# Cross-platform system uptime detection
def get_system_uptime():
    if os.name == 'nt':
        try:
            import ctypes
            lib = ctypes.windll.kernel32
            t = lib.GetTickCount64()
            secs = t // 1000
            days = secs // 86400
            hours = (secs % 86400) // 3600
            mins = (secs % 3600) // 60
            return f"{days}d, {hours}h, {mins}m"
        except Exception:
            return "Unknown"
    elif sys.platform == 'darwin':
        try:
            res = subprocess.run(['sysctl', '-n', 'kern.boottime'], capture_output=True, text=True)
            if res.returncode == 0 and res.stdout:
                match = re.search(r'sec\s*=\s*(\d+)', res.stdout)
                if match:
                    boot_time = int(match.group(1))
                    secs = int(datetime.datetime.now().timestamp() - boot_time)
                    days = secs // 86400
                    hours = (secs % 86400) // 3600
                    mins = (secs % 3600) // 60
                    return f"{days}d, {hours}h, {mins}m"
        except Exception:
            pass
    # Linux and Unix proc uptime
    try:
        proc_uptime = Path("/proc/uptime")
        if proc_uptime.exists():
            up_text = proc_uptime.read_text(encoding='utf-8').split()[0]
            secs = int(float(up_text))
            days = secs // 86400
            hours = (secs % 86400) // 3600
            mins = (secs % 3600) // 60
            return f"{days}d, {hours}h, {mins}m"
    except Exception:
        pass

    # Generic uptime command fallback
    try:
        res = subprocess.run(['uptime'], capture_output=True, text=True)
        if res.returncode == 0 and res.stdout:
            out = res.stdout.strip()
            if 'up' in out:
                part = out.split('up')[1].split(',')[0].strip()
                return part
    except Exception:
        pass
    return "Unknown"

# Configuration Management
def get_config_path():
    return Path.home() / '.mkjconfig.json'

def read_config():
    config_path = get_config_path()
    default_config = {
        "journal_dir": str(Path.home() / "journals"),
        "editor": "cli",
        "git_sync": True,
        "projects": {
            "default": str(Path.home() / "journals")
        },
        "current_project": "default"
    }
    if config_path.exists():
        try:
            user_config = json.loads(config_path.read_text(encoding='utf-8'))
            # Auto-migrate old default 'notepad' to 'cli' for console editing
            if user_config.get('editor') == 'notepad':
                user_config['editor'] = 'cli'
            if 'projects' not in user_config:
                user_config['projects'] = {"default": user_config.get('journal_dir', str(Path.home() / "journals"))}
            if 'current_project' not in user_config:
                user_config['current_project'] = "default"
            default_config.update(user_config)
            # Write back configuration changes to ensure consistency
            config_path.write_text(json.dumps(default_config, indent=2), encoding='utf-8')
        except Exception:
            pass
    return default_config

def save_config(config):
    try:
        get_config_path().write_text(json.dumps(config, indent=2), encoding='utf-8')
    except Exception as e:
        print(f"Error saving config: {e}")

# Cryptographic XOR Helpers & Encryption Layer
DECRYPT_KEY = None

# Custom Script Hooks System
def get_hooks_dirs(journal_path):
    dirs = []
    if journal_path:
        dirs.append(journal_path / '.mkj' / 'hooks')
    dirs.append(Path.home() / '.mkj' / 'hooks')
    return dirs

def run_hook(journal_path, hook_name, *args):
    hooks_dirs = get_hooks_dirs(journal_path)
    for h_dir in hooks_dirs:
        if not h_dir.exists():
            continue
        for candidate in (hook_name, f"{hook_name}.sh", f"{hook_name}.bat", f"{hook_name}.cmd", f"{hook_name}.ps1", f"{hook_name}.py"):
            hook_file = h_dir / candidate
            if hook_file.exists() and hook_file.is_file():
                try:
                    if candidate.endswith('.py'):
                        cmd = [sys.executable, str(hook_file)] + list(args)
                    elif candidate.endswith('.ps1'):
                        cmd = ['powershell', '-ExecutionPolicy', 'Bypass', '-File', str(hook_file)] + list(args)
                    else:
                        cmd = [str(hook_file)] + list(args)
                    subprocess.run(cmd, check=False)
                    return True
                except Exception as e:
                    print(f"Hook '{hook_name}' error: {e}")
                    return False
    return False

def manage_hooks(journal_path):
    h_dir = journal_path / '.mkj' / 'hooks'
    h_dir.mkdir(parents=True, exist_ok=True)
    global_h_dir = Path.home() / '.mkj' / 'hooks'
    global_h_dir.mkdir(parents=True, exist_ok=True)
    
    print("\033[1;36m=== Custom Script Hooks System ===\033[0m")
    print(f"Project Hooks Dir: {h_dir}")
    print(f"Global Hooks Dir:  {global_h_dir}\n")
    print("Available Hook Events:")
    print("  • post-save   : Fired after saving a journal entry (arg1: filepath)")
    print("  • post-sync   : Fired after 'mkj sync' completes")
    print("  • pre-commit  : Fired before git auto-commit")
    
    sample_hook = h_dir / "post-save.sh.template"
    if not sample_hook.exists():
        sample_content = (
            "#!/usr/bin/env bash\n"
            "# Sample post-save hook script for mkjournal\n"
            "# Received arguments: $1 = filepath of saved journal entry\n"
            "echo \"[Hook] Journal entry saved: $1\"\n"
        )
        sample_hook.write_text(sample_content, encoding='utf-8')
        try:
            os.chmod(sample_hook, 0o755)
        except Exception:
            pass
        print(f"\n✓ Created sample hook template at {sample_hook.name}")
    
    found_any = False
    print("\nActive Hook Scripts:")
    for d in (h_dir, global_h_dir):
        if d.exists():
            for f in d.iterdir():
                if f.is_file() and not f.name.endswith('.template'):
                    print(f"  • {f} [{d.name}]")
                    found_any = True
    if not found_any:
        print("  No active hooks installed. To create a hook, place an executable script")
        print(f"  (e.g., 'post-save.sh' or 'post-save.bat') inside:\n  {h_dir}")

def xor_cipher(data_str, key):
    if not key:
        return data_str
    key_bytes = key.encode('utf-8')
    data_bytes = data_str.encode('utf-8') if isinstance(data_str, str) else data_str
    cipher_bytes = bytearray(b ^ key_bytes[i % len(key_bytes)] for i, b in enumerate(data_bytes))
    return cipher_bytes

def encrypt_string(s, key):
    if not key:
        return s
    cipher = xor_cipher(s, key)
    return "MKJ_ENC_V1:" + base64.b64encode(cipher).decode('utf-8')

def decrypt_string(s, key):
    if not s.startswith("MKJ_ENC_V1:"):
        return s
    if not key:
        return "=== ENCRYPTED ENTRY (Password Required) ==="
    try:
        encoded = s[11:]
        cipher = base64.b64decode(encoded.encode('utf-8'))
        decrypted_bytes = xor_cipher(cipher, key)
        return decrypted_bytes.decode('utf-8')
    except Exception:
        return "=== ERROR DECRYPTING (Invalid password) ==="

def read_journal_file(filepath, key=None):
    if not filepath.exists():
        return ""
    try:
        content = filepath.read_text(encoding='utf-8')
        if content.startswith("MKJ_ENC_V1:"):
            if not key:
                key = DECRYPT_KEY
            return decrypt_string(content, key)
        return content
    except Exception as e:
        return f"Error reading file: {e}"

def write_journal_file(filepath, content, key=None):
    try:
        if not key:
            key = DECRYPT_KEY
        if key:
            final_content = encrypt_string(content, key)
        else:
            final_content = content
        filepath.write_text(final_content, encoding='utf-8')
        return True
    except Exception as e:
        print(f"Error writing file: {e}")
        return False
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
    run_hook(journal_path, "pre-commit", str(filepath))
    try:
        # Add the specific file
        subprocess.run(['git', 'add', str(filepath)], cwd=journal_path, capture_output=True, check=True)
        # Commit with message
        subprocess.run(['git', 'commit', '-m', message], cwd=journal_path, capture_output=True, check=True)
        run_hook(journal_path, "post-save", str(filepath))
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
        run_hook(journal_path, "post-sync")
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
            if len(read_journal_file(f).strip()) > 5:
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
            content = read_journal_file(f)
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
                    content = read_journal_file(filepath)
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
def get_all_tags(journal_path, key=None):
    tags = set()
    for f in journal_path.glob("????-??-??.md"):
        try:
            content = read_journal_file(f, key)
            for line in content.splitlines():
                if line.lower().startswith('tags:'):
                    for t in line[5:].split():
                        t_strip = t.strip()
                        if t_strip.startswith('#'):
                            tags.add(t_strip)
        except Exception:
            pass
    return sorted(list(tags))

# Built-in CLI Editor for writing notes inline in the terminal
def create_journal_entry_cli(journal_path, filepath, date_label, template=""):
    # Clear screen and enable terminal cursor
    sys.stdout.write("\033[2J\033[H\033[?25h")
    sys.stdout.flush()
    
    # Load content
    if filepath.exists():
        try:
            content = read_journal_file(filepath)
            lines = content.splitlines()
        except Exception:
            lines = []
    else:
        lines = []
        
    if not lines:
        lines = template.splitlines()
        cursor_row = len(lines) - 1
        cursor_col = len(lines[cursor_row])
        for idx, l in enumerate(lines):
            if l.endswith("- ") or l.endswith("-"):
                cursor_row = idx
                cursor_col = len(l)
                break
    else:
        cursor_row = 0
        cursor_col = 0
        for idx, l in enumerate(lines):
            if "standup & notes" in l.lower() or "retrospective" in l.lower() or "reflection" in l.lower():
                if idx + 1 < len(lines):
                    cursor_row = idx + 1
                    cursor_col = len(lines[cursor_row])
                else:
                    cursor_row = idx
                    cursor_col = len(l)
                break
        else:
            cursor_row = len(lines) - 1
            cursor_col = len(lines[cursor_row])
            
    scroll_row = 0
    scroll_col = 0
    box_h = 16
    box_w = 78
    
    all_tags = get_all_tags(journal_path)

    while True:
        # Check boundary scroll
        if cursor_row < scroll_row:
            scroll_row = cursor_row
        elif cursor_row >= scroll_row + box_h:
            scroll_row = cursor_row - box_h + 1
            
        if cursor_col < scroll_col:
            scroll_col = cursor_col
        elif cursor_col >= scroll_col + (box_w - 4):
            scroll_col = cursor_col - (box_w - 4) + 1
            
        # Check matching tags for display
        tag_match = re.search(r'#\w*$', lines[cursor_row][:cursor_col])
        autocomplete_hint = ""
        matching_tags = []
        if tag_match:
            prefix_val = tag_match.group(0)
            matching_tags = [t for t in all_tags if t.lower().startswith(prefix_val.lower())]
            if matching_tags:
                autocomplete_hint = f" | Tab to complete: {matching_tags[0]}"
                if len(matching_tags) > 1:
                    autocomplete_hint += f" (or: {', '.join(matching_tags[1:4])})"

        screen = []
        # Header
        screen.append("╔" + "═" * box_w + "╗")
        title_text = f"  📝 WRITING JOURNAL ENTRY: {date_label.upper()}"
        screen.append("║" + title_text + " " * (box_w - get_visible_len(title_text)) + "║")
        help_text = "  [Esc] Save/Exit  ·  [Ctrl+S] Save  ·  [Arrows] Move  ·  [Home/End] Start/End"
        screen.append("║" + help_text + " " * (box_w - get_visible_len(help_text)) + "║")
        screen.append("╠" + "═" * box_w + "╣")
        
        # Body lines
        for i in range(box_h):
            idx = scroll_row + i
            if idx < len(lines):
                line_text = lines[idx]
                # Scroll substring
                sub_text = line_text[scroll_col : scroll_col + (box_w - 4)]
                padded = sub_text + " " * ((box_w - 4) - len(sub_text))
                screen.append(f"║  {padded}  ║")
            else:
                screen.append("║" + " " * box_w + "║")
                
        # Footer
        screen.append("╚" + "═" * box_w + "╝")
        footer_info = f"  Row {cursor_row+1}/{len(lines)}  Col {cursor_col+1}{autocomplete_hint}  |  Press Esc to Finish/Save"
        screen.append(pad_str(footer_info, box_w + 2))
        
        # Position terminal cursor and redraw
        sys.stdout.write("\033[2J\033[H" + "\n".join(screen) + "\n")
        
        # Move cursor to editor position
        # Start row of text area is row 5 (1-based terminal coordinate)
        screen_row = 5 + (cursor_row - scroll_row)
        screen_col = 4 + (cursor_col - scroll_col)
        sys.stdout.write(f"\033[{screen_row};{screen_col}H")
        sys.stdout.flush()
        
        key = get_key()
        if not key:
            continue
            
        if key == 'up':
            if cursor_row > 0:
                cursor_row -= 1
                cursor_col = min(cursor_col, len(lines[cursor_row]))
        elif key == 'down':
            if cursor_row < len(lines) - 1:
                cursor_row += 1
                cursor_col = min(cursor_col, len(lines[cursor_row]))
        elif key == 'left':
            if cursor_col > 0:
                cursor_col -= 1
            elif cursor_row > 0:
                cursor_row -= 1
                cursor_col = len(lines[cursor_row])
        elif key == 'right':
            if cursor_col < len(lines[cursor_row]):
                cursor_col += 1
            elif cursor_row < len(lines) - 1:
                cursor_row += 1
                cursor_col = 0
        elif key == 'home':
            cursor_col = 0
        elif key == 'end':
            cursor_col = len(lines[cursor_row])
        elif key == 'enter':
            prev_line = lines[cursor_row]
            left = prev_line[:cursor_col]
            right = prev_line[cursor_col:]
            
            # Smart bullet check
            prefix = ""
            if left.strip().startswith("- "):
                prefix = "- "
            elif left.strip().startswith("* "):
                prefix = "* "
                
            lines[cursor_row] = left
            lines.insert(cursor_row + 1, prefix + right)
            cursor_row += 1
            cursor_col = len(prefix)
        elif key == 'backspace':
            if cursor_col > 0:
                l_text = lines[cursor_row]
                lines[cursor_row] = l_text[:cursor_col - 1] + l_text[cursor_col:]
                cursor_col -= 1
            elif cursor_row > 0:
                # Merge with previous line
                prev_len = len(lines[cursor_row - 1])
                lines[cursor_row - 1] += lines[cursor_row]
                lines.pop(cursor_row)
                cursor_row -= 1
                cursor_col = prev_len
        elif key == 'delete':
            if cursor_col < len(lines[cursor_row]):
                l_text = lines[cursor_row]
                lines[cursor_row] = l_text[:cursor_col] + l_text[cursor_col + 1:]
            elif cursor_row < len(lines) - 1:
                # Merge next line
                lines[cursor_row] += lines[cursor_row + 1]
                lines.pop(cursor_row + 1)
        elif key == 'tab':
            # Auto-complete tag check
            if tag_match and matching_tags:
                prefix_val = tag_match.group(0)
                completed_tag = matching_tags[0] + " "
                left_part = lines[cursor_row][:cursor_col - len(prefix_val)]
                right_part = lines[cursor_row][cursor_col:]
                lines[cursor_row] = left_part + completed_tag + right_part
                cursor_col = len(left_part) + len(completed_tag)
            else:
                lines[cursor_row] = lines[cursor_row][:cursor_col] + "    " + lines[cursor_row][cursor_col:]
                cursor_col += 4
        elif key in ('esc', 'ctrl_s'):
            # Prompt menu
            sys.stdout.write("\033[?25l") # Hide cursor for prompt
            sys.stdout.flush()
            
            # Draw exit popup at bottom
            print(f"\n\033[1;36m║  Save changes? (y/n/c) [y: Save, n: Discard, c: Continue]: \033[0m", end="")
            sys.stdout.flush()
            
            choice = ""
            while choice not in ('y', 'n', 'c'):
                c_key = get_key()
                if c_key:
                    choice = c_key.lower()
                    
            if choice == 'y':
                write_journal_file(filepath, "\n".join(lines) + "\n")
                sys.stdout.write("\033[?25l")
                sys.stdout.flush()
                return True
            elif choice == 'n':
                sys.stdout.write("\033[?25l")
                sys.stdout.flush()
                return False
            else:
                # Continue editing
                sys.stdout.write("\033[?25h")
                sys.stdout.flush()
                continue
        elif len(key) == 1:
            lines[cursor_row] = lines[cursor_row][:cursor_col] + key + lines[cursor_row][cursor_col:]
            cursor_col += 1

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
    
    # Prompt for template type if it's new
    template = ""
    if is_new:
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()
        print("╔══════════════════════════════════════════════════════════════════════════════╗")
        print("║ 🎭 SELECT WRITING PROMPTS / TEMPLATE                                         ║")
        print("╠══════════════════════════════════════════════════════════════════════════════╣")
        print("║  [1] Standard Developer Standup (Created, Standup & Notes)                    ║")
        print("║  [2] Agile Retrospective (What went well, what went wrong, blockers)         ║")
        print("║  [3] Deep Work Focus (Deep work focus score, key learnings, target wins)     ║")
        print("║  [4] Blank Note (Start completely fresh)                                     ║")
        print("╚══════════════════════════════════════════════════════════════════════════════╝")
        
        template_choice = "1"
        try:
            ch = input("\nSelect template [1-4] (Default: 1): ").strip()
            if ch in ('1', '2', '3', '4'):
                template_choice = ch
        except (KeyboardInterrupt, EOFError):
            pass
            
        now_time = datetime.datetime.now().strftime('%I:%M %p')
        if template_choice == '1':
            template = f"# {date_label}\nCreated: {now_time}\n\n## Standup & Notes\n- \n\nTags:\n"
        elif template_choice == '2':
            template = f"# {date_label}\nCreated: {now_time}\n\n## Retrospective\n### What Went Well:\n- \n\n### What Didn't Go So Well:\n- \n\n### Blockers & Challenges:\n- \n\nTags:\n"
        elif template_choice == '3':
            template = f"# {date_label}\nCreated: {now_time}\n\n## Deep Work Reflection\n- Focus Score (1-10): \n- Highlight Win of the Day: \n- Key Technical Learnings:\n  - \n\nTags:\n"
        else:
            template = f"# {date_label}\n\n"
        
    import shlex
    editor = get_editor()
    
    saved = True
    if editor.lower() == 'cli':
        saved = create_journal_entry_cli(journal_path, filepath, date_label, template)
    else:
        # External editor — pre-write the template for new entries
        if is_new:
            write_journal_file(filepath, template)
        import shlex
        try:
            editor_parts = shlex.split(editor, posix=(os.name != 'nt'))
        except Exception:
            editor_parts = editor.split()
            
        if editor_parts:
            editor_cmd = os.path.basename(editor_parts[0]).lower().replace('"', '').replace("'", "")
            if editor_cmd in ('code', 'code.cmd', 'code.bat', 'code.exe') and '--wait' not in editor_parts:
                editor_parts.append('--wait')
            elif editor_cmd in ('subl', 'subl.exe', 'sublime_text', 'sublime_text.exe') and '-w' not in editor_parts:
                editor_parts.append('-w')
                
            found_exe = shutil.which(editor_parts[0])
            if found_exe:
                cmd_args = [found_exe] + editor_parts[1:] + [str(filepath)]
            else:
                cmd_args = editor_parts + [str(filepath)]
        else:
            default_editor = 'notepad' if os.name == 'nt' else ('nano' if shutil.which('nano') else 'vim')
            cmd_args = [default_editor, str(filepath)]

        print(f"\nOpening {filepath.name} with command: {' '.join(cmd_args)}...")
        try:
            subprocess.run(cmd_args, check=False)
        except FileNotFoundError:
            print(f"Configured editor '{editor_parts[0] if editor_parts else editor}' not found in PATH.")
            print("Falling back to built-in CLI editor...")
            saved = create_journal_entry_cli(journal_path, filepath, date_label, template)
        except Exception as e:
            print(f"Failed to open editor: {e}")
            return
            
    if saved and filepath.exists():
        content = read_journal_file(filepath).strip()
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
            
    content = read_journal_file(filepath)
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
        
    write_journal_file(filepath, new_content)
    git_commit(journal_path, filepath, f"Add tag {tag} to journal {today_str}")
    print(f"\033[1;32m✓ Tag {tag} successfully added and committed to Git!\033[0m")

# Search Journals
def search_journals(journal_path, query):
    # Parse query filters
    import shlex
    parts = []
    try:
        parts = shlex.split(query)
    except Exception:
        parts = query.split()

    search_term = []
    filter_tag = None
    filter_words = None  # e.g., (operator, count)

    i = 0
    while i < len(parts):
        p = parts[i]
        if p == '--tag' and i + 1 < len(parts):
            filter_tag = parts[i+1].strip()
            if not filter_tag.startswith('#'):
                filter_tag = f"#{filter_tag}"
            i += 2
        elif p == '--words' and i + 1 < len(parts):
            word_expr = parts[i+1].strip()
            m_w = re.match(r'([><=]+)?\s*(\d+)', word_expr)
            if m_w:
                op = m_w.group(1) or '>'
                cnt = int(m_w.group(2))
                filter_words = (op, cnt)
            i += 2
        else:
            search_term.append(p)
            i += 1

    query_term = " ".join(search_term)

    print(f"\n\033[1;36m=== Search Results for: '{query_term or '*'}' ===\033[0m")
    if filter_tag:
        print(f"\033[90mFilter: Tag must match '{filter_tag}'\033[0m")
    if filter_words:
        print(f"\033[90mFilter: Words count must be '{filter_words[0]} {filter_words[1]}'\033[0m")
    print()

    files = sorted(journal_path.glob("????-??-??.md"))
    matches_count = 0
    
    try:
        pattern = re.compile(query_term, re.IGNORECASE) if query_term else None
    except re.error:
        pattern = re.compile(re.escape(query_term), re.IGNORECASE) if query_term else None
        
    for filepath in files:
        try:
            content = read_journal_file(filepath)
            
            # Apply tag filter
            if filter_tag:
                # Find tags in the file
                tags = []
                for line in content.splitlines():
                    if line.lower().startswith('tags:'):
                        tags = [t.strip().lower() for t in line[5:].split() if t.strip()]
                        break
                if filter_tag.lower() not in tags:
                    continue
                    
            # Apply words count filter
            if filter_words:
                w_cnt = len(content.split())
                op, limit = filter_words
                matched = False
                if op == '>': matched = w_cnt > limit
                elif op == '<': matched = w_cnt < limit
                elif op == '>=': matched = w_cnt >= limit
                elif op == '<=': matched = w_cnt <= limit
                else: matched = w_cnt == limit
                if not matched:
                    continue

            lines = content.splitlines()
            file_printed = False
            
            if not pattern:
                # No search term, just print matching files (e.g. searching only by tags/words)
                print(f"\033[1;35m--- {filepath.name} ({len(content.split())} words) ---\033[0m")
                print("  Matches criteria.")
                matches_count += 1
                continue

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
        print("No matching entries found.")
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
            content = read_journal_file(f)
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
        content = read_journal_file(filepath)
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

# htop-style Resource Bar Helper
def get_resource_bar(val, max_val, width=16):
    percent = (val / max_val) * 100 if max_val > 0 else 0
    percent = min(100.0, max(0.0, percent))
    filled_len = int(round(width * percent / 100))
    bar = "█" * filled_len + "░" * (width - filled_len)
    return f"[\033[32m{bar[:filled_len]}\033[0m\033[90m{bar[filled_len:]}\033[0m {percent:4.1f}%]"

# Directory Explorer Tree Helper
def get_sidebar_tree(journal_path, max_rows=13):
    files = sorted(journal_path.glob("????-??-??.md"), reverse=True)
    tree_lines = []
    tree_lines.append("📂 journals")
    
    if not files:
        tree_lines.append(" └── \033[90m(No entries yet)\033[0m")
        return tree_lines
        
    by_month = {}
    for f in files:
        ym = f.stem[:7] # YYYY-MM
        by_month.setdefault(ym, []).append(f)
        
    sorted_months = sorted(by_month.keys(), reverse=True)
    
    for m_idx, ym in enumerate(sorted_months):
        if len(tree_lines) >= max_rows:
            break
        try:
            m_date = datetime.datetime.strptime(ym, "%Y-%m")
            m_lbl = m_date.strftime("%b %Y")
        except ValueError:
            m_lbl = ym
            
        is_last_month = (m_idx == len(sorted_months) - 1)
        m_prefix = "└── " if is_last_month else "├── "
        tree_lines.append(f" {m_prefix}📂 {m_lbl}")
        
        m_files = by_month[ym]
        for f_idx, f in enumerate(m_files):
            if len(tree_lines) >= max_rows:
                break
            is_last_file = (f_idx == len(m_files) - 1)
            f_prefix = " " if is_last_month else "│"
            f_branch = "└── " if is_last_file else "├── "
            
            day = f.stem[8:]
            try:
                date_obj = datetime.datetime.strptime(f.stem, "%Y-%m-%d").date()
                day_w = date_obj.strftime("%a")
            except ValueError:
                day_w = ""
                
            try:
                words = len(f.read_text(encoding='utf-8').split())
            except Exception:
                words = 0
                
            tree_lines.append(f" {f_prefix}   {f_branch}📄 {day} ({day_w}) \033[2m[{words}w]\033[0m")
            
    if len(tree_lines) > max_rows:
        tree_lines = tree_lines[:max_rows]
        tree_lines[-1] = tree_lines[-1][:4] + "... (more)"
    return tree_lines

# Import Journals Logic
def import_journals(journal_path, src_path_str):
    src_path = Path(src_path_str).expanduser().resolve()
    if not src_path.exists():
        print(f"\n\033[1;31mError: Source path '{src_path_str}' does not exist.\033[0m\n")
        return
        
    imported_count = 0
    
    def import_single_file(filepath):
        date_str = None
        match = re.match(r'^(\d{4}-\d{2}-\d{2})', filepath.stem)
        if match:
            date_str = match.group(1)
        else:
            try:
                first_line = filepath.read_text(encoding='utf-8').splitlines()[0]
                match_header = re.search(r'(\d{4}-\d{2}-\d{2})', first_line)
                if match_header:
                    date_str = match_header.group(1)
            except Exception:
                pass
                
        if not date_str:
            date_str = datetime.date.today().strftime('%Y-%m-%d')
            print(f"No date parsed from {filepath.name}. Using today's date: {date_str}")
            
        dest = journal_path / f"{date_str}.md"
        try:
            content = filepath.read_text(encoding='utf-8')
            dest.write_text(content, encoding='utf-8')
            git_commit(journal_path, dest, f"Import journal entry for {date_str}")
            return True
        except Exception as e:
            print(f"Failed to import {filepath.name}: {e}")
            return False

    if src_path.is_file():
        if import_single_file(src_path):
            imported_count += 1
    elif src_path.is_dir():
        md_files = list(src_path.glob("*.md"))
        for f in md_files:
            if import_single_file(f):
                imported_count += 1
                
    if imported_count > 0:
        print(f"\n\033[1;32m✓ Successfully imported {imported_count} journal entry/entries to {journal_path}!\033[0m\n")
    else:
        print("\n\033[1;33mNo entries were imported.\033[0m\n")

# Import wrapper for TUI
def run_tui_import(journal_path):
    print("\n\033[1;36m=== Import Journals ===\033[0m\n")
    try:
        path_str = input("Source folder or file path to import: ").strip()
        if path_str:
            import_journals(journal_path, path_str)
        else:
            print("No path specified. Import cancelled.")
    except (KeyboardInterrupt, EOFError):
        print("\nImport cancelled.")

# Reset Data Logic
def reset_data(journal_path):
    print("\n\033[1;31m⚠ RESET DATA WARNING ⚠\033[0m")
    print("This will permanently delete all journal entries and configuration files.")
    print("This action cannot be undone.")
    print()
    try:
        confirm = input("\033[1;33mType 'RESET' to confirm deletion: \033[0m").strip()
    except (KeyboardInterrupt, EOFError):
        print("\n  Cancelled.")
        return
        
    if confirm == 'RESET':
        files = list(journal_path.glob("????-??-??.md"))
        for f in files:
            try:
                f.unlink()
            except Exception:
                pass
                
        git_dir = journal_path / ".git"
        if git_dir.exists():
            try:
                shutil.rmtree(git_dir)
            except Exception:
                pass
                
        config_path = get_config_path()
        if config_path.exists():
            try:
                config_path.unlink()
            except Exception:
                pass
                
        print("\033[1;32m✓ All journal entries and configuration have been reset to clean slate.\033[0m")
    else:
        print("\n  Incorrect confirmation phrase. Reset aborted.")

# Export Journals Logic
def export_journals(journal_path, output_file=None, fmt="md"):
    files = sorted(journal_path.glob("????-??-??.md"))
    if not files:
        print("\n\033[1;33mNo journal entries to export.\033[0m\n")
        return

    if not output_file:
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        if fmt == "txt":
            output_file = journal_path / f"mkjournal_export_{timestamp}.txt"
        elif fmt == "json":
            output_file = journal_path / f"mkjournal_export_{timestamp}.json"
        elif fmt == "csv":
            output_file = journal_path / f"mkjournal_export_{timestamp}.csv"
        else:
            output_file = journal_path / f"mkjournal_export_{timestamp}.md"
    else:
        output_file = Path(output_file).expanduser().resolve()

    total_words = 0
    
    if fmt == "md":
        lines_out = []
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
                lines_out.append(content.strip())
                lines_out.append("")
                lines_out.append("---")
                lines_out.append("")
            except Exception:
                continue
        lines_out.append(f"*Total words across all entries: {total_words}*")
        try:
            output_file.write_text("\n".join(lines_out), encoding='utf-8')
            print(f"\n\033[1;32m✓ Exported {len(files)} entries ({total_words} words) to:\033[0m")
            print(f"  {output_file}\n")
        except Exception as e:
            print(f"\n\033[1;31mExport failed: {e}\033[0m\n")
        
    elif fmt == "txt":
        lines_out = []
        for f in files:
            try:
                content = f.read_text(encoding='utf-8')
                total_words += len(content.split())
                date_str = f.stem
                lines_out.append(f"{'='*60}")
                lines_out.append(f" {date_str}")
                lines_out.append(f"{'='*60}")
                for line in content.splitlines():
                    clean = line.lstrip('#').strip()
                    if clean:
                        lines_out.append(clean)
                lines_out.append("")
            except Exception:
                continue
        try:
            output_file.write_text("\n".join(lines_out), encoding='utf-8')
            print(f"\n\033[1;32m✓ Exported {len(files)} entries ({total_words} words) to:\033[0m")
            print(f"  {output_file}\n")
        except Exception as e:
            print(f"\n\033[1;31mExport failed: {e}\033[0m\n")
        
    elif fmt == "json":
        data_out = {}
        for f in files:
            try:
                content = f.read_text(encoding='utf-8')
                words = len(content.split())
                total_words += words
                
                tags = []
                for line in content.splitlines():
                    if line.lower().startswith('tags:'):
                        tags = [t.strip() for t in line[5:].split() if t.strip()]
                        break
                data_out[f.stem] = {
                    "content": content,
                    "tags": tags,
                    "word_count": words
                }
            except Exception:
                continue
        try:
            output_file.write_text(json.dumps(data_out, indent=2), encoding='utf-8')
            print(f"\n\033[1;32m✓ Exported {len(files)} entries ({total_words} words) to:\033[0m")
            print(f"  {output_file}\n")
        except Exception as e:
            print(f"\n\033[1;31mExport failed: {e}\033[0m\n")
        
    elif fmt == "csv":
        import csv
        try:
            with open(output_file, mode='w', newline='', encoding='utf-8') as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(['Date', 'WordCount', 'Tags', 'Content'])
                for f in files:
                    try:
                        content = f.read_text(encoding='utf-8')
                        words = len(content.split())
                        total_words += words
                        
                        tags = []
                        for line in content.splitlines():
                            if line.lower().startswith('tags:'):
                                tags = [t.strip() for t in line[5:].split() if t.strip()]
                                break
                        writer.writerow([f.stem, words, ",".join(tags), content])
                    except Exception:
                        continue
            print(f"\n\033[1;32m✓ Exported {len(files)} entries ({total_words} words) to:\033[0m")
            print(f"  {output_file}\n")
        except Exception as e:
            print(f"\n\033[1;31mExport failed: {e}\033[0m\n")

# Export wrapper for TUI
def run_tui_export(journal_path):
    print("\n\033[1;36m=== Export Journals ===\033[0m\n")
    try:
        fmt = input("Export format (md, txt, json, csv) [md]: ").strip().lower()
        if not fmt:
            fmt = "md"
        if fmt not in ('md', 'txt', 'json', 'csv'):
            print("Invalid format. Defaulting to md.")
            fmt = "md"
            
        path_str = input(f"Destination folder path [{read_config()['journal_dir']}]: ").strip()
        if not path_str:
            output_file = None
        else:
            output_folder = Path(path_str).expanduser().resolve()
            output_folder.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = output_folder / f"mkjournal_export_{timestamp}.{fmt}"
            
        export_journals(journal_path, output_file, fmt)
    except (KeyboardInterrupt, EOFError):
        print("\nExport cancelled.")

# Interactive Browse — paginated dual-pane live preview viewer
def browse_journals_interactive(journal_path):
    files = sorted(journal_path.glob("????-??-??.md"), reverse=True)
    if not files:
        print("\n\033[1;33mNo journal entries found.\033[0m")
        print("Create your first entry with: mkj new\n")
        input("Press Enter to continue...")
        return

    page = 1
    page_size = 10
    selected_idx = 0

    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()

    while True:
        total = len(files)
        total_pages = (total + page_size - 1) // page_size
        page = max(1, min(page, total_pages))
        start_idx = (page - 1) * page_size
        end_idx = min(start_idx + page_size, total)
        page_files = files[start_idx:end_idx]
        
        if selected_idx >= len(page_files):
            selected_idx = max(0, len(page_files) - 1)

        preview_lines = []
        if page_files:
            selected_file = page_files[selected_idx]
            try:
                content = selected_file.read_text(encoding='utf-8')
                raw_lines = content.splitlines()
                for rl in raw_lines[:15]:
                    if rl.startswith("# "):
                        preview_lines.append(f"\033[1;36m{rl}\033[0m")
                    elif rl.startswith("## "):
                        preview_lines.append(f"\033[1;35m{rl}\033[0m")
                    elif rl.lower().startswith("tags:"):
                        preview_lines.append(f"\033[90mTags:\033[0m \033[1;33m{rl[5:]}\033[0m")
                    elif rl.startswith("- "):
                        preview_lines.append(f"  \033[32m•\033[0m {rl[2:]}")
                    else:
                        preview_lines.append(rl)
                if len(raw_lines) > 15:
                    preview_lines.append("\033[90m... [Enter for full entry]\033[0m")
            except Exception as e:
                preview_lines.append(f"\033[1;31mError loading preview: {e}\033[0m")
        else:
            preview_lines.append("(No files on page)")

        sys.stdout.write("\033[H")
        print(f"\033[1;36m╔══════════════════════════════════════════════════════════════════════════════╗\033[0m")
        print(f"\033[1;36m║  📚 BROWSE JOURNAL ENTRIES (DUAL PANE)                  Page {page}/{total_pages} ({total} total)  ║\033[0m")
        print(f"\033[1;36m╠══════════════════════════════════╦═══════════════════════════════════════════╣\033[0m")
        print(f"\033[1;36m║\033[0m  \033[1;37m{'Date (Day)':<17} {'Words':>5}\033[0m      \033[1;36m║\033[0m  \033[1;37mPREVIEW PANEL\033[0m                            \033[1;36m║\033[0m")
        print(f"\033[1;36m║\033[0m  {'─'*17} {'─'*5}      \033[1;36m║\033[0m  {'─'*41} \033[1;36m║\033[0m")

        left_rows = []
        for i, f in enumerate(page_files):
            try:
                date_str = f.stem
                date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                day_name = date_obj.strftime("%A")
                content = f.read_text(encoding='utf-8')
                words = len(content.split())
                
                label = f"{date_str} ({day_name[:3]})"
                
                if i == selected_idx:
                    row_str = f"\033[7m➔ {label:<17} {words:>5}w\033[0m"
                else:
                    row_str = f"  {label:<17} {words:>5}w"
                left_rows.append(row_str)
            except Exception:
                left_rows.append(f"  {f.name:<23}")

        for r in range(page_size):
            left_part = left_rows[r] if r < len(left_rows) else ""
            right_part = preview_lines[r] if r < len(preview_lines) else ""
            
            lp_padded = pad_str(left_part, 30)
            rp_padded = pad_str(right_part, 41)
            print(f"\033[1;36m║\033[0m {lp_padded} \033[1;36m║\033[0m {rp_padded} \033[1;36m║\033[0m")

        print(f"\033[1;36m╠══════════════════════════════════╩═══════════════════════════════════════════╣\033[0m")
        footer_shortcuts = "  [↑/↓] Select  ·  [Enter] Full  ·  [E] Edit  ·  [D] Delete  ·  [P/N] Page  ·  [Q] Back"
        footer_padded = pad_str(footer_shortcuts, 76)
        print(f"\033[1;36m║\033[0m {footer_padded} \033[1;36m║\033[0m")
        print(f"\033[1;36m╚══════════════════════════════════════════════════════════════════════════════╝\033[0m")

        key = get_key()
        if not key:
            continue

        if key == 'up':
            if selected_idx > 0:
                selected_idx -= 1
        elif key == 'down':
            if selected_idx < len(page_files) - 1:
                selected_idx += 1
        elif key in ('n', 'right'):
            if page < total_pages:
                page += 1
                selected_idx = 0
        elif key in ('p', 'left'):
            if page > 1:
                page -= 1
                selected_idx = 0
        elif key in ('q', 'esc'):
            break
        elif key == 'enter':
            if page_files:
                selected_file = page_files[selected_idx]
                clear_screen()
                view_journal(journal_path, selected_file.stem)
                input("Press Enter to return...")
        elif key.lower() == 'e':
            if page_files:
                selected_file = page_files[selected_idx]
                edit_journal(journal_path, selected_file.stem)
                files = sorted(journal_path.glob("????-??-??.md"), reverse=True)
        elif key.lower() == 'd':
            if page_files:
                selected_file = page_files[selected_idx]
                delete_journal(journal_path, selected_file.stem)
                files = sorted(journal_path.glob("????-??-??.md"), reverse=True)
                if selected_idx >= len(files) - start_idx:
                    selected_idx = max(0, len(files) - start_idx - 1)

# Project/Notebook Switcher Logic
def switch_project(journal_path, project_name):
    config = read_config()
    project_name = project_name.strip().lower()
    
    if project_name not in config['projects']:
        print(f"Project '{project_name}' does not exist.")
        try:
            path_str = input(f"Enter directory path for project '{project_name}': ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nCancelled.")
            return
        if not path_str:
            print("Cancelled.")
            return
        path = Path(path_str).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        config['projects'][project_name] = str(path)
        
    config['current_project'] = project_name
    config['journal_dir'] = config['projects'][project_name]
    save_config(config)
    print(f"\033[1;32m✓ Switched to project '{project_name}' -> {config['journal_dir']}\033[0m")

# Project selection TUI Submenu
def show_projects_tui(journal_path):
    while True:
        config = read_config()
        projects = config['projects']
        curr = config['current_project']
        
        sys.stdout.write("\033[H\033[2J")
        sys.stdout.flush()
        print("╔══════════════════════════════════════════════════════════════════════════════╗")
        print("║ 📂 SWITCH PROJECT / NOTEBOOK                                                 ║")
        print("╠══════════════════════════════════════════════════════════════════════════════╣")
        
        project_names = list(projects.keys())
        for idx, name in enumerate(project_names, start=1):
            path = projects[name]
            marker = "➔ \033[1;32m[Active]\033[0m" if name == curr else "  "
            line = f" {marker} [{idx}] {name:<15} -> {path}"
            print(f"║ {pad_str(line, 76)} ║")
            
        print("╠══════════════════════════════════════════════════════════════════════════════╣")
        print("║ Options:                                                                     ║")
        print("║   Type number to switch to that project                                      ║")
        print("║   Type 'add <name>' to configure and switch to a new project                 ║")
        print("║   Type 'back' or 'q' to return to dashboard                                  ║")
        print("╚══════════════════════════════════════════════════════════════════════════════╝")
        
        try:
            choice = input("\n[projects]> ").strip()
        except (KeyboardInterrupt, EOFError):
            break
            
        if not choice:
            continue
            
        choice_lower = choice.lower()
        if choice_lower in ('q', 'back', 'quit', 'exit'):
            break
        elif choice_lower.startswith('add '):
            name = choice[4:].strip().lower()
            if name:
                switch_project(journal_path, name)
                input("\nPress Enter to continue...")
        elif choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(project_names):
                switch_project(journal_path, project_names[idx - 1])
                input("\nPress Enter to continue...")

# User Manual
def show_manual():
    sys.stdout.write("\033[H\033[2J")
    sys.stdout.flush()
    print("""╔══════════════════════════════════════════════════════════════════════════════╗
║ 📖 USER MANUAL & COMMAND REFERENCE                                           ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  COMMANDS:                                                                   ║
║    mkj                  Open the interactive dashboard                       ║
║    mkj new              Create/edit today's journal entry                    ║
║    mkj new YYYY-MM-DD   Create/edit entry for a specific date                ║
║    mkj list             List all journal entries (paginated)                 ║
║    mkj view YYYY-MM-DD  View a specific entry with formatted output          ║
║    mkj edit YYYY-MM-DD  Edit a past journal entry                            ║
║    mkj delete YYYY-MM-DD Delete a journal entry                              ║
║    mkj search <term>    Search terms across entries                          ║
║    mkj tag <tag>        Append tag to today's entry                          ║
║    mkj sync             Git commit and push/pull updates                     ║
║    mkj import <path>    Import from folder or file                           ║
║    mkj export <format>  Export to md, txt, json, or csv                      ║
║    mkj reset-data       Wipe all data and config                             ║
║                                                                              ║
║  KEYBOARD SHORTCUTS (BUILT-IN TERMINAL EDITOR):                              ║
║    Arrow Keys           Move cursor around the character grid                ║
║    Enter                Insert a new line (auto-bullet if bulleted)          ║
║    Backspace / Delete   Delete characters / merge lines                      ║
║    Tab                  Insert 4 spaces indentation                          ║
║    Home / End           Move cursor to start / end of current line           ║
║    Esc / Ctrl+S         Open Save / Discard prompt menu                      ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝""")
    input("\nPress Enter to return...")

# Project Description
def show_about():
    sys.stdout.write("\033[H\033[2J")
    sys.stdout.flush()
    print("""╔══════════════════════════════════════════════════════════════════════════════╗
║ 📓 ABOUT MKJOURNAL                                                           ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  Philosophy:                                                                 ║
║    Notion and Obsidian are feature-rich, but opening a GUI app to jot down   ║
║    a standup update disrupts workflow. mkjournal provides a minimalist,      ║
║    blazing-fast command-line interface.                                      ║
║                                                                              ║
║  Offline First:                                                              ║
║    All journal files are saved locally on your drive as simple Markdown      ║
║    files, giving you full control over your thoughts.                        ║
║                                                                              ║
║  Git Integration:                                                            ║
║    Every time you save or modify an entry, mkjournal auto-commits the changes║
║    to a local Git repository, providing free version history out-of-the-box.║
║                                                                              ║
║  Zero Dependencies:                                                          ║
║    Built entirely using the Python standard library, requiring no pip        ║
║    package installations.                                                    ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝""")
    input("\nPress Enter to return...")

# Changelog
def show_changelog():
    sys.stdout.write("\033[H\033[2J")
    sys.stdout.flush()
    print("""╔══════════════════════════════════════════════════════════════════════════════╗
║ 📜 VERSION CHANGELOG HISTORY                                                 ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  v1.2.0 - Premium Upgrades                                                   ║
║    • Added fully interactive character-buffer terminal text editor.          ║
║    • Redesigned layout with htop metric monitors and directory tree.         ║
║    • Dual pane preview browser.                                              ║
║    • Consolidator Export to md, txt, json, csv and file/folder Import.       ║
║                                                                              ║
║  v1.1.0 - Navigation & Browsing                                              ║
║    • Added command line and TUI entries list browser.                        ║
║    • Added formatted terminal viewer.                                        ║
║    • Safe deletion with metadata preview and confirmation.                   ║
║                                                                              ║
║  v1.0.0 - Initial Release                                                    ║
║    • Main interactive TUI loop.                                              ║
║    • Heatmap calculations, streak, and tag counters.                         ║
║    • Git commits wrapper hooks.                                              ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝""")
    input("\nPress Enter to return...")

# Manual Submenu
def show_manual_sub_tui():
    while True:
        sys.stdout.write("\033[H\033[2J")
        sys.stdout.flush()
        print("╔══════════════════════════════════════════════════════════════════════════════╗")
        print("║ 📖 MANUAL, ABOUT & HISTORY                                                   ║")
        print("╠══════════════════════════════════════════════════════════════════════════════╣")
        print("║  [1] User Manual / Guide                                                     ║")
        print("║  [2] About mkjournal                                                         ║")
        print("║  [3] Version Changelog                                                       ║")
        print("║  [4] Back to Dashboard                                                       ║")
        print("╚══════════════════════════════════════════════════════════════════════════════╝")
        
        try:
            choice = input("\n[manual]> ").strip()
        except (KeyboardInterrupt, EOFError):
            break
            
        if choice == '1':
            show_manual()
        elif choice == '2':
            show_about()
        elif choice == '3':
            show_changelog()
        elif choice in ('4', 'q', 'back', 'exit'):
            break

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
            content = read_journal_file(f)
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

    # 3. Last 10 Days Word Volume Chart
    print(f"\033[1;37mWriting Volume (Last 10 Entries):\033[0m")
    chart_files = sorted(files, reverse=True)[:10]
    if chart_files:
        chart_data = []
        max_words = 0
        for cf in reversed(chart_files):
            w = len(read_journal_file(cf).split())
            chart_data.append((cf.stem, w))
            max_words = max(max_words, w)
            
        max_bar_width = 30
        for date_str, w in chart_data:
            bar_len = int((w / max_words) * max_bar_width) if max_words > 0 else 0
            bar = "█" * bar_len + "░" * (max_bar_width - bar_len)
            print(f"  {date_str} | \033[36m{bar}\033[0m {w:>4} words")
    else:
        print("  No entries to chart.")
    print()

# Command line Help
def generate_git_standup(journal_path):
    print("\n\033[1;36m=== Git Auto-Standup Ingest ===\033[0m")
    commits_today = []
    
    repos_to_check = [journal_path, Path.cwd()]
    unique_repos = []
    for r in repos_to_check:
        try:
            r_resolved = r.resolve()
            if (r_resolved / '.git').exists() and r_resolved not in unique_repos:
                unique_repos.append(r_resolved)
        except Exception:
            pass
            
    if not unique_repos:
        print("No Git repositories found in current directory or journal path.")
        return

    author_filter = []
    try:
        res = subprocess.run(['git', 'config', 'user.email'], capture_output=True, text=True, check=True)
        email = res.stdout.strip()
        if email:
            author_filter = [f'--author={email}']
    except Exception:
        pass

    for r in unique_repos:
        try:
            cmd = ['git', 'log', '--since=midnight', '--oneline', '--no-merges'] + author_filter
            res = subprocess.run(cmd, cwd=r, capture_output=True, text=True, check=True)
            output = res.stdout.strip()
            if output:
                for line in output.splitlines():
                    commits_today.append(f"[{r.name}] {line}")
        except Exception:
            pass

    today_str = datetime.date.today().strftime("%Y-%m-%d")
    date_label = datetime.date.today().strftime("%Y-%m-%d (%A)")
    filepath = journal_path / f"{today_str}.md"
    
    if not commits_today:
        print("✓ No Git commits found for today in checked repositories.")
        return

    print(f"Found {len(commits_today)} Git commit(s) for today:")
    for c in commits_today:
        print(f"  • {c}")
        
    standup_section = f"\n\n## 🐙 Git Activity ({today_str})\n"
    for c in commits_today:
        standup_section += f"- {c}\n"

    if filepath.exists():
        content = read_journal_file(filepath)
        if f"## 🐙 Git Activity ({today_str})" in content:
            print("✓ Today's entry already contains Git Activity section. Skipped duplicate append.")
            return
        content += standup_section
        write_journal_file(filepath, content)
    else:
        initial_content = f"# {date_label}\n{standup_section}"
        write_journal_file(filepath, initial_content)
        git_commit(journal_path, filepath, f"Add git standup entry: {today_str}")

    print(f"\033[1;32m✓ Successfully appended {len(commits_today)} commit(s) to today's entry ({filepath.name})!\033[0m")
    run_hook(journal_path, "post-save", str(filepath))

def run_focus_timer(journal_path, duration_str="25m", task_name="Focus Session"):
    total_seconds = 25 * 60
    d_str = duration_str.lower().strip()
    if d_str.endswith('m'):
        try: total_seconds = int(d_str[:-1]) * 60
        except ValueError: pass
    elif d_str.endswith('s'):
        try: total_seconds = int(d_str[:-1])
        except ValueError: pass
    elif d_str.endswith('h'):
        try: total_seconds = int(d_str[:-1]) * 3600
        except ValueError: pass
    else:
        try: total_seconds = int(d_str) * 60
        except ValueError: pass

    if not task_name:
        task_name = "Focus Session"

    start_time = datetime.datetime.now()
    end_time = start_time + datetime.timedelta(seconds=total_seconds)
    
    print("\n\033[1;36m=== ⏱️ CLI Focus Timer ===\033[0m")
    print(f"Task: \033[1m{task_name}\033[0m")
    print(f"Duration: {total_seconds // 60}m {total_seconds % 60}s | Ending at: {end_time.strftime('%H:%M:%S')}")
    print("Press Ctrl+C to pause/exit timer early.\n")

    try:
        remaining = total_seconds
        while remaining > 0:
            mins = remaining // 60
            secs = remaining % 60
            elapsed = total_seconds - remaining
            pct = int((elapsed / total_seconds) * 20)
            bar = "█" * pct + "░" * (20 - pct)
            sys.stdout.write(f"\r⏱️  [{bar}] {mins:02d}:{secs:02d} remaining | {task_name}")
            sys.stdout.flush()
            time.sleep(1)
            remaining -= 1
        sys.stdout.write("\r" + " " * 80 + "\r")
        print("\033[1;32m🎉 Focus Timer Finished! Great work!\033[0m\n")
        completed = True
    except KeyboardInterrupt:
        sys.stdout.write("\033[0m\r" + " " * 80 + "\r")
        print("\n\033[1;33m⚠️ Focus Timer stopped early.\033[0m\n")
        completed = False

    today_str = datetime.date.today().strftime("%Y-%m-%d")
    date_label = datetime.date.today().strftime("%Y-%m-%d (%A)")
    filepath = journal_path / f"{today_str}.md"
    
    now_time = datetime.datetime.now().strftime("%H:%M")
    duration_label = f"{total_seconds // 60}m"
    entry_line = f"- {now_time} - {task_name} ({duration_label})" + (" [Completed]" if completed else " [Partial]")
    
    if filepath.exists():
        content = read_journal_file(filepath)
        if "## ⏱️ Focus Sessions" in content:
            content += f"\n{entry_line}"
        else:
            content += f"\n\n## ⏱️ Focus Sessions\n{entry_line}"
        write_journal_file(filepath, content)
    else:
        initial_content = f"# {date_label}\n\n## ⏱️ Focus Sessions\n{entry_line}"
        write_journal_file(filepath, initial_content)
        git_commit(journal_path, filepath, f"Log focus session: {today_str}")

    print(f"✓ Logged focus session to today's journal entry ({filepath.name})")
    run_hook(journal_path, "post-save", str(filepath))

def show_calendar_tui(journal_path):
    today = datetime.date.today()
    curr_year = today.year
    curr_month = today.month
    selected_day = today.day

    while True:
        entry_map = {}
        for f in journal_path.glob("????-??-??.md"):
            try:
                dt = datetime.datetime.strptime(f.stem, "%Y-%m-%d").date()
                if dt.year == curr_year and dt.month == curr_month:
                    words = len(read_journal_file(f).split())
                    entry_map[dt.day] = (f, words)
            except Exception:
                pass

        clear_screen()
        month_name = calendar.month_name[curr_month]
        cal_matrix = calendar.monthcalendar(curr_year, curr_month)
        max_days = calendar.monthrange(curr_year, curr_month)[1]
        if selected_day > max_days:
            selected_day = max_days

        print("╔══════════════════════════════════════════════════════════════════════════════╗")
        header_text = f"📅 {month_name.upper()} {curr_year}"
        print(f"║ {pad_str(header_text, 76)} ║")
        print("╠══════════════════════════════════════════════════════════════════════════════╣")
        print("║   Sun     Mon     Tue     Wed     Thu     Fri     Sat                        ║")
        
        for week in cal_matrix:
            row_str = "║ "
            for day in week:
                if day == 0:
                    row_str += "        "
                else:
                    is_sel = (day == selected_day)
                    has_entry = day in entry_map
                    
                    day_str = f"{day:2d}"
                    if has_entry:
                        day_str += "★"
                    else:
                        day_str += " "
                        
                    if is_sel:
                        cell = f"\033[7;1;36m[{day_str}]\033[0m"
                    elif has_entry:
                        cell = f"\033[1;32m {day_str} \033[0m"
                    else:
                        cell = f" {day_str} "
                    row_str += f"{cell:^7} "
            clean_len = len(re.sub(r'\033\[[0-9;]*m', '', row_str))
            row_str += " " * (78 - clean_len) + "║"
            print(row_str)

        print("╠══════════════════════════════════════════════════════════════════════════════╣")
        
        sel_date_str = f"{curr_year:04d}-{curr_month:02d}-{selected_day:02d}"
        if selected_day in entry_map:
            f_path, w_count = entry_map[selected_day]
            lines = read_journal_file(f_path).splitlines()
            first_line = lines[0] if lines else ""
            line_info = f"Selected: {sel_date_str} | Entry: {w_count} words ({first_line[:35]})"
        else:
            line_info = f"Selected: {sel_date_str} | No entry for this date."
        print(f"║ {pad_str(line_info, 76)} ║")

        print("╠══════════════════════════════════════════════════════════════════════════════╣")
        print("║ Nav: Arrow Keys | Month: [ / ] or PgUp/PgDn | Enter: View | e: Edit | q: Exit║")
        print("╚══════════════════════════════════════════════════════════════════════════════╝")

        key = get_key()
        if not key:
            continue
        if key in ('q', 'esc'):
            break
        elif key == 'left':
            if selected_day > 1:
                selected_day -= 1
        elif key == 'right':
            if selected_day < max_days:
                selected_day += 1
        elif key == 'up':
            if selected_day > 7:
                selected_day -= 7
        elif key == 'down':
            if selected_day + 7 <= max_days:
                selected_day += 7
        elif key in ('page', '[', '<'):
            if curr_month > 1:
                curr_month -= 1
            else:
                curr_month = 12
                curr_year -= 1
        elif key in (']', '>'):
            if curr_month < 12:
                curr_month += 1
            else:
                curr_month = 1
                curr_year += 1
        elif key == 'enter':
            clear_screen()
            view_journal(journal_path, sel_date_str)
            input("\nPress Enter to return to calendar...")
        elif key.lower() == 'e':
            edit_journal(journal_path, sel_date_str)

def show_tag_graph(journal_path):
    print("\n\033[1;36m=== Tag Relationship Network Graph ===\033[0m\n")
    
    tag_counts = {}
    co_occurrences = {}
    
    files = list(journal_path.glob("????-??-??.md"))
    if not files:
        print("No journal entries found to generate tag graph.")
        return

    for f in files:
        content = read_journal_file(f)
        tags = set(re.findall(r'#(\w+)', content))
        for t in tags:
            tag_counts[t] = tag_counts.get(t, 0) + 1
            if t not in co_occurrences:
                co_occurrences[t] = {}
            for t2 in tags:
                if t != t2:
                    co_occurrences[t][t2] = co_occurrences[t].get(t2, 0) + 1

    if not tag_counts:
        print("No tags found across journal entries. Add tags using: mkj tag <name>")
        return

    sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    top_tag_names = [t[0] for t in sorted_tags]

    print("Top Hashtags & Frequency:")
    for tag, count in sorted_tags:
        bar = "█" * min(count, 15)
        print(f"  #{tag:<15} {bar} ({count})")
        
    print("\nTag Co-occurrence Connections:")
    printed_pairs = set()
    connections_found = False
    for tag in top_tag_names:
        peers = co_occurrences.get(tag, {})
        for peer, strength in sorted(peers.items(), key=lambda x: x[1], reverse=True):
            pair = tuple(sorted([tag, peer]))
            if pair not in printed_pairs:
                printed_pairs.add(pair)
                connections_found = True
                link_str = "═══" * min(strength, 4)
                print(f"  #{tag:<12} ──({strength})──{link_str} #{peer}")
                
    if not connections_found:
        print("  No tag co-occurrences found yet (tags appearing in the same entry).")
    print()

def print_help():
    print(f"""\033[1;36mmkjournal (mkj) - Offline Markdown Journaling CLI v{VERSION}\033[0m

\033[1mUsage:\033[0m
  mkj                  Open the interactive dashboard
  mkj new              Create/edit today's journal entry
  mkj new YYYY-MM-DD   Create/edit entry for a specific date
  mkj standup          Auto-ingest today's Git commits into today's journal
  mkj focus <duration> [task]  Run CLI Pomodoro focus timer (e.g. mkj focus 25m "Feature dev")
  mkj calendar / cal   Open interactive monthly TUI calendar grid
  mkj graph            Display tag relationship network graph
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
  mkj hooks            Manage custom script hooks system (.mkj/hooks/)
  mkj import <path>    Import entry file or folder containing .md files
  mkj export <format>  Export to md, txt, json, or csv
  mkj project <name>   Switch current active project/notebook directory
  mkj guide            Show the offline User Manual and Guide
  mkj about            About the mkjournal design and philosophy
  mkj changelog        Show version history releases log
  mkj reset-data       Wipe all journal entries and configurations
  mkj config           Show current configurations
  mkj config set <key> <value>  Set config option (e.g. editor "code --wait")
  mkj help             Display this help information
""")

# Interactive Dashboard TUI Loop
def run_interactive_tui(journal_path):
    selected_idx = 0
    menu_options = [
        "New Entry", "Git Standup", "Focus Timer", "Calendar",
        "Browse Entries", "Search", "Tag Graph", "View Stats",
        "Git Sync", "Hooks System", "Import/Export", "Projects",
        "Manual/About", "Exit"
    ]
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

    # Clean clear screen on startup
    clear_screen()

    # Encryption unlock check
    config = read_config()
    global DECRYPT_KEY
    if config.get("encrypted") and not DECRYPT_KEY:
        print("╔══════════════════════════════════════════════════════════════════════════════╗")
        print("║ 🔒 ENTER DECRYPTION KEY / PASSWORD                                           ║")
        print("╠══════════════════════════════════════════════════════════════════════════════╣")
        print("║  This notebook is encrypted. Please enter the decryption password to unlock. ║")
        print("╚══════════════════════════════════════════════════════════════════════════════╝")
        
        tries = 3
        while tries > 0:
            import getpass
            try:
                p = getpass.getpass("\nPassword: ")
            except Exception:
                p = input("\nPassword: ")
                
            stored_hash = config.get("password_verification")
            if stored_hash:
                dec = decrypt_string(stored_hash, p)
                if dec == "MKJ_VERIFY":
                    DECRYPT_KEY = p
                    break
            else:
                DECRYPT_KEY = p
                break
                
            tries -= 1
            print(f"\033[1;31mInvalid password. {tries} attempts remaining.\033[0m")
            
        if not DECRYPT_KEY:
            print("\nFailed to unlock notebook. Exiting.")
            sys.exit(1)
            
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()

    while True:
        # Re-resolve journal path inside loop in case project changes
        journal_path = get_journal_path()

        # 1. Calculate metrics
        streak = calculate_streak(journal_path)
        total_entries = len(list(journal_path.glob("????-??-??.md")))
        git_status = get_git_status(journal_path)
        
        total_words = 0
        for f in journal_path.glob("????-??-??.md"):
            try:
                total_words += len(f.read_text(encoding='utf-8').split())
            except Exception:
                pass

        today_str = datetime.date.today().strftime('%Y-%m-%d')
        today_file = journal_path / f"{today_str}.md"
        words_today = 0
        today_status = "\033[91mNot Created\033[0m"
        if today_file.exists():
            try:
                words_today = len(today_file.read_text(encoding='utf-8').split())
                today_status = f"\033[92mCreated ({words_today}w)\033[0m"
            except Exception:
                pass

        entries_month = 0
        thirty_days_ago = datetime.date.today() - datetime.timedelta(days=30)
        for f in journal_path.glob("????-??-??.md"):
            try:
                f_date = datetime.datetime.strptime(f.stem, "%Y-%m-%d").date()
                if f_date >= thirty_days_ago:
                    entries_month += 1
            except ValueError:
                pass

        uptime_str = get_system_uptime()

        shell_name = os.path.basename(os.environ.get('SHELL', os.environ.get('COMSPEC', 'unknown'))).lower()

        screen = []
        screen.append("\033[36m")
        for line in logo:
            screen.append(line)
        screen.append("\033[0m")
        screen.append(f"  \033[1;36mmkjournal v{VERSION}\033[0m | Offline Version-Controlled Markdown Diary\n")
        
        # 1. Metrics Panel (3-row layout to save space)
        screen.append("╔══════════════════════════════════════════════════════════════════════════════╗")
        screen.append("║ METRICS & RESOURCE MONITOR                                                   ║")
        screen.append("╠══════════════════════════════════════════════════════════════════════════════╣")
        
        bar_str = get_resource_bar(streak, 7, width=16)
        bar_w = get_resource_bar(words_today, 500, width=16)
        line1_l = f" STR {bar_str} {streak}/7d streak"
        line1_r = f" WRD {bar_w} {words_today}/500w today"
        screen.append(f"║ {pad_str(line1_l, 38)}║{pad_str(line1_r, 38)} ║")
        
        bar_e = get_resource_bar(entries_month, 20, width=16)
        bar_m = get_resource_bar(total_words, 10000, width=16)
        line2_l = f" ENT {bar_e} {entries_month}/20d entries"
        line2_r = f" MIL {bar_m} {total_words}/10kw total"
        screen.append(f"║ {pad_str(line2_l, 38)}║{pad_str(line2_r, 38)} ║")
        
        line3_text = f" Git: {git_status}  |  Uptime: {uptime_str}  |  Py: {sys.version.split()[0]}  |  Sh: {shell_name}"
        screen.append(f"║ {pad_str(line3_text, 76)} ║")
        screen.append("╚══════════════════════════════════════════════════════════════════════════════╝")

        # 2. Side-by-side tree & heatmap grid (11 rows total)
        screen.append("╔═══════════════════════════╦══════════════════════════════════════════════════╗")
        screen.append(f"║ {pad_str('  DIRECTORY EXPLORER', 25)} ║ {pad_str('  JOURNAL HEALTH & RECENTS', 48)} ║")
        screen.append("╠═══════════════════════════╬══════════════════════════════════════════════════╣")

        # Sidebar tree rows (up to 7 rows)
        sidebar_lines = get_sidebar_tree(journal_path, max_rows=7)
        while len(sidebar_lines) < 7:
            sidebar_lines.append("")

        # Right rows (up to 7 rows)
        right_lines = []
        
        # Month Label Row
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
        right_lines.append(months_row[:48])
        
        # Grid rows
        row_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        for row in range(5): # Print 5 rows of heatmap to keep TUI compact
            label = row_labels[row] if row % 2 == 1 else "   "
            grid_line = f" {label} "
            for col in range(13):
                status, words = grid[row][col]
                grid_line += get_block_char(status, words) + " "
            right_lines.append(grid_line)
            
        right_lines.append(" Less \033[90m■\033[0m \033[38;2;14;68;32m■\033[0m \033[38;2;37;145;61m■\033[0m \033[38;2;83;213;107m■\033[0m \033[38;2;57;255;20m■\033[0m More")

        while len(right_lines) < 7:
            right_lines.append("")

        for i in range(7):
            left_p = pad_str(sidebar_lines[i], 25)
            right_p = pad_str(right_lines[i], 48)
            screen.append(f"║ {left_p} ║ {right_p} ║")

        screen.append("╚═══════════════════════════╩══════════════════════════════════════════════════╝")

        # 3. Interactive Menu (3 rows of options to guarantee it never cuts off)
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
        row2_str = "  ".join(menu_items[4:8])
        row3_str = "  ".join(menu_items[8:12])
        row4_str = "  ".join(menu_items[12:])
        screen.append(f"║ {pad_str(row1_str, 76)} ║")
        screen.append(f"║ {pad_str(row2_str, 76)} ║")
        screen.append(f"║ {pad_str(row3_str, 76)} ║")
        screen.append(f"║ {pad_str(row4_str, 76)} ║")
        screen.append("║  Use arrow keys or [1-14] to select. Press Enter to execute.                ║")
        screen.append("║  Or type commands below (e.g., 'standup', 'focus 25m', 'cal', 'graph').      ║")
        screen.append("╚══════════════════════════════════════════════════════════════════════════════╝")
        
        if status_msg:
            color = "\033[1;31m" if status_is_err else "\033[1;32m"
            screen.append(f" {color}{status_msg}\033[0m\n")
        else:
            screen.append("\n")
            
        screen.append(f"[mkj]> {command_buffer}█")
        
        # Redraw in-place instantly (completely eliminates flashing/flickering)
        sys.stdout.write("\033[2J\033[H" + "\n".join(screen) + "\n")
        sys.stdout.flush()
        
        key = get_key()
        if not key:
            continue
            
        status_msg = ""
        status_is_err = False
        
        if key == 'up':
            selected_idx = (selected_idx - 4) % len(menu_options)
        elif key == 'down':
            selected_idx = (selected_idx + 4) % len(menu_options)
        elif key == 'left':
            selected_idx = (selected_idx - 1) % len(menu_options)
        elif key == 'right':
            selected_idx = (selected_idx + 1) % len(menu_options)
        elif key in [str(i) for i in range(1, 15)]:
            selected_idx = int(key) - 1
            action = menu_options[selected_idx]
            if action == "Exit":
                break
            else:
                sys.stdout.write("\033[H\033[2J")
                sys.stdout.flush()
                
                if action == "New Entry":
                    create_journal_entry(journal_path)
                    input("\n[Nav] Press Enter to return to Dashboard...")
                elif action == "Git Standup":
                    generate_git_standup(journal_path)
                    input("\n[Nav] Press Enter to return to Dashboard...")
                elif action == "Focus Timer":
                    run_focus_timer(journal_path)
                    input("\n[Nav] Press Enter to return to Dashboard...")
                elif action == "Calendar":
                    show_calendar_tui(journal_path)
                elif action == "Browse Entries":
                    browse_journals_interactive(journal_path)
                elif action == "Search":
                    query = input("\nEnter search query: ").strip()
                    if query:
                        search_journals(journal_path, query)
                    input("\n[Nav] Press Enter to return to Dashboard...")
                elif action == "Tag Graph":
                    show_tag_graph(journal_path)
                    input("\n[Nav] Press Enter to return to Dashboard...")
                elif action == "View Stats":
                    show_stats(journal_path)
                    input("\n[Nav] Press Enter to return to Dashboard...")
                elif action == "Git Sync":
                    git_sync(journal_path)
                    input("\n[Nav] Press Enter to return to Dashboard...")
                elif action == "Hooks System":
                    manage_hooks(journal_path)
                    input("\n[Nav] Press Enter to return to Dashboard...")
                elif action == "Import/Export":
                    sys.stdout.write("\033[H\033[2J")
                    sys.stdout.flush()
                    print("╔══════════════════════════════════════════════════════════════════════════════╗")
                    print("║ 📤 IMPORT / EXPORT DATA MANAGER                                              ║")
                    print("╠══════════════════════════════════════════════════════════════════════════════╣")
                    print("║  [1] Import journals from folder or file                                     ║")
                    print("║  [2] Export journals (Markdown, plain text, JSON, CSV)                       ║")
                    print("╚══════════════════════════════════════════════════════════════════════════════╝")
                    sub_ch = input("\n[import/export]> ").strip()
                    if sub_ch == '1':
                        run_tui_import(journal_path)
                    elif sub_ch == '2':
                        run_tui_export(journal_path)
                    input("\n[Nav] Press Enter to return to Dashboard...")
                elif action == "Projects":
                    show_projects_tui(journal_path)
                elif action == "Manual/About":
                    show_manual_sub_tui()
                # Redraw cleanly on return
                sys.stdout.write("\033[2J\033[H")
                sys.stdout.flush()
        elif key == 'enter':
            if command_buffer.strip():
                cmd_parts = command_buffer.strip().split(maxsplit=1)
                cmd = cmd_parts[0].lower()
                arg = cmd_parts[1] if len(cmd_parts) > 1 else ""
                
                sys.stdout.write("\033[H\033[2J")
                sys.stdout.flush()
                
                if cmd == 'new':
                    create_journal_entry(journal_path, arg if arg else None)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'standup':
                    generate_git_standup(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'focus':
                    parts = arg.split(maxsplit=1) if arg else []
                    d_str = parts[0] if len(parts) > 0 else "25m"
                    t_str = parts[1] if len(parts) > 1 else "Focus Session"
                    run_focus_timer(journal_path, d_str, t_str)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd in ('calendar', 'cal'):
                    show_calendar_tui(journal_path)
                elif cmd == 'graph':
                    show_tag_graph(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'hooks':
                    manage_hooks(journal_path)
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
                elif cmd == 'import':
                    if arg:
                        import_journals(journal_path, arg)
                    else:
                        print("Error: import command requires a source path. e.g. import C:\\MyNotes")
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'export':
                    parts = arg.split() if arg else []
                    fmt = parts[0] if len(parts) > 0 else "md"
                    path = parts[1] if len(parts) > 1 else None
                    export_journals(journal_path, path, fmt)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd == 'delete':
                    if arg:
                        delete_journal(journal_path, arg)
                    else:
                        print("Error: delete command requires a date. e.g. delete 2026-07-01")
                    input("\nPress Enter to return to Dashboard...")
                elif cmd in ('reset', 'reset-data'):
                    reset_data(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd in ('project', 'projects'):
                    if arg:
                        switch_project(journal_path, arg)
                    else:
                        show_projects_tui(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif cmd in ('guide', 'manual'):
                    show_manual()
                elif cmd == 'about':
                    show_about()
                elif cmd == 'changelog':
                    show_changelog()
                elif cmd == 'exit':
                    break
                else:
                    print(f"Unknown command: '{cmd}'. Try: new, browse, view, edit, search, stats, tag, sync, delete, export, reset, project, guide, about, changelog, exit")
                    input("\nPress Enter to return to Dashboard...")
                    
                command_buffer = ""
                sys.stdout.write("\033[2J\033[H")
                sys.stdout.flush()
            else:
                action = menu_options[selected_idx]
                if action == "Exit":
                    break
                    
                sys.stdout.write("\033[H\033[2J")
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
                elif action == "Import/Export":
                    sys.stdout.write("\033[H\033[2J")
                    sys.stdout.flush()
                    print("╔══════════════════════════════════════════════════════════════════════════════╗")
                    print("║ 📤 IMPORT / EXPORT DATA MANAGER                                              ║")
                    print("╠══════════════════════════════════════════════════════════════════════════════╣")
                    print("║  [1] Import journals from folder or file                                     ║")
                    print("║  [2] Export journals (Markdown, plain text, JSON, CSV)                       ║")
                    print("╚══════════════════════════════════════════════════════════════════════════════╝")
                    sub_ch = input("\n[import/export]> ").strip()
                    if sub_ch == '1':
                        run_tui_import(journal_path)
                    elif sub_ch == '2':
                        run_tui_export(journal_path)
                    input("\nPress Enter to return to Dashboard...")
                elif action == "Projects":
                    show_projects_tui(journal_path)
                elif action == "Manual/About":
                    show_manual_sub_tui()
                # Redraw cleanly on return
                sys.stdout.write("\033[2J\033[H")
                sys.stdout.flush()
        elif key == 'backspace':
            command_buffer = command_buffer[:-1]
        elif key == 'esc':
            command_buffer = ""
        elif len(key) == 1:
            command_buffer += key

    sys.stdout.write("\033[H\033[J\nGoodbye!\n")
    sys.stdout.flush()

def enable_journal_encryption(journal_path):
    config = read_config()
    if config.get("encrypted"):
        print("Encryption is already enabled.")
        return
    import getpass
    print("\n🔒 Enable Notebook Encryption")
    if not sys.stdin.isatty():
        # Piped input support (e.g. testing automation)
        p1 = input("Choose password: ").strip()
        p2 = input("Confirm password: ").strip()
    else:
        try:
            p1 = getpass.getpass("Choose password: ")
            p2 = getpass.getpass("Confirm password: ")
        except Exception:
            p1 = input("Choose password: ")
            p2 = input("Confirm password: ")
    if p1 != p2:
        print("Passwords do not match. Aborting.")
        return
    if len(p1) < 4:
        print("Password must be at least 4 characters. Aborting.")
        return
        
    # Encrypt all files in journals/
    print("Encrypting journal entries...")
    files = list(journal_path.glob("????-??-??.md"))
    for f in files:
        try:
            # Read plain content
            content = f.read_text(encoding='utf-8')
            if not content.startswith("MKJ_ENC_V1:"):
                encrypted = encrypt_string(content, p1)
                f.write_text(encrypted, encoding='utf-8')
        except Exception as e:
            print(f"Error encrypting file {f.name}: {e}")
            
    config["encrypted"] = True
    config["password_verification"] = encrypt_string("MKJ_VERIFY", p1)
    save_config(config)
    global DECRYPT_KEY
    DECRYPT_KEY = p1
    print("✓ Encryption successfully enabled and entries secured!")

def disable_journal_encryption(journal_path):
    config = read_config()
    if not config.get("encrypted"):
        print("Encryption is not enabled.")
        return
    import getpass
    print("\n🔓 Disable Notebook Encryption")
    if not sys.stdin.isatty():
        p = input("Enter current password: ").strip()
    else:
        try:
            p = getpass.getpass("Enter current password: ")
        except Exception:
            p = input("Enter current password: ")
        
    stored_hash = config.get("password_verification")
    if stored_hash:
        dec = decrypt_string(stored_hash, p)
        if dec != "MKJ_VERIFY":
            print("Invalid password. Aborting.")
            return
    else:
        # Verify by trying to decrypt one file
        files = list(journal_path.glob("????-??-??.md"))
        if files:
            test_dec = read_journal_file(files[0], p)
            if test_dec.startswith("=== ERROR DECRYPTING"):
                print("Invalid password. Aborting.")
                return
                
    # Decrypt all files
    print("Decrypting journal entries...")
    files = list(journal_path.glob("????-??-??.md"))
    for f in files:
        try:
            content = f.read_text(encoding='utf-8')
            if content.startswith("MKJ_ENC_V1:"):
                decrypted = decrypt_string(content, p)
                f.write_text(decrypted, encoding='utf-8')
        except Exception as e:
            print(f"Error decrypting file {f.name}: {e}")
            
    config["encrypted"] = False
    if "password_verification" in config:
        del config["password_verification"]
    save_config(config)
    global DECRYPT_KEY
    DECRYPT_KEY = None
    print("✓ Encryption disabled. Journal files stored as plain text.")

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
    elif cmd == 'standup':
        generate_git_standup(journal_path)
    elif cmd == 'focus':
        d_str = sys.argv[2] if len(sys.argv) > 2 else "25m"
        t_str = " ".join(sys.argv[3:]) if len(sys.argv) > 3 else "Focus Session"
        run_focus_timer(journal_path, d_str, t_str)
    elif cmd in ('calendar', 'cal'):
        show_calendar_tui(journal_path)
    elif cmd == 'graph':
        show_tag_graph(journal_path)
    elif cmd == 'hooks':
        manage_hooks(journal_path)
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
        query = " ".join(sys.argv[2:])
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
    elif cmd == 'import':
        if len(sys.argv) < 3:
            print("Error: Please provide source path to import. Usage: mkj import <path>")
            sys.exit(1)
        import_journals(journal_path, sys.argv[2])
    elif cmd == 'export':
        fmt = "md"
        if len(sys.argv) > 2:
            fmt = sys.argv[2].lower()
        output_path = None
        if len(sys.argv) > 3:
            output_path = sys.argv[3]
        export_journals(journal_path, output_file=output_path, fmt=fmt)
    elif cmd in ('reset', 'reset-data'):
        reset_data(journal_path)
    elif cmd in ('project', 'projects'):
        if len(sys.argv) > 2:
            switch_project(journal_path, sys.argv[2])
        else:
            show_projects_tui(journal_path)
    elif cmd in ('guide', 'manual'):
        show_manual()
    elif cmd == 'about':
        show_about()
    elif cmd == 'changelog':
        show_changelog()
    elif cmd == 'config':
        config = read_config()
        if len(sys.argv) == 2:
            print(f"Current configuration:")
            for k, v in config.items():
                if k != 'projects': # hide projects map to keep print clean
                    print(f"  {k}: {v}")
            # print configured projects list
            print("  configured projects:")
            for p_name, p_path in config.get('projects', {}).items():
                p_marker = " *" if p_name == config.get('current_project') else ""
                print(f"    {p_name}{p_marker}: {p_path}")
        elif len(sys.argv) >= 5 and sys.argv[2].lower() == 'set':
            key = sys.argv[3]
            val = " ".join(sys.argv[4:])
            if key == 'git_sync':
                val = val.lower() in ('true', 'yes', '1')
                config[key] = val
                save_config(config)
                print(f"Set config '{key}' to '{val}'.")
            elif key == 'encrypted':
                encrypt_val = val.lower() in ('true', 'yes', '1')
                if encrypt_val:
                    enable_journal_encryption(journal_path)
                else:
                    disable_journal_encryption(journal_path)
            else:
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
