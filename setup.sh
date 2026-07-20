#!/usr/bin/env bash
# setup.sh - Unix / macOS installation helper for mkjournal

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

chmod +x "$SCRIPT_DIR/mkj" "$SCRIPT_DIR/mkj.py" "$SCRIPT_DIR/setup.sh" 2>/dev/null || true

LOCAL_BIN="$HOME/.local/bin"
SYS_BIN="/usr/local/bin"

if [ -d "$LOCAL_BIN" ] && [ -w "$LOCAL_BIN" ]; then
    ln -sf "$SCRIPT_DIR/mkj" "$LOCAL_BIN/mkj"
    echo "✓ Successfully installed symlink 'mkj' into $LOCAL_BIN/mkj"
    echo "You can now run 'mkj' from any terminal!"
    exit 0
elif [ -d "$SYS_BIN" ] && [ -w "$SYS_BIN" ]; then
    ln -sf "$SCRIPT_DIR/mkj" "$SYS_BIN/mkj"
    echo "✓ Successfully installed symlink 'mkj' into $SYS_BIN/mkj"
    echo "You can now run 'mkj' from any terminal!"
    exit 0
fi

# Fallback to shell RC file PATH configuration
SHELL_RC=""
if [[ "$SHELL" == */zsh ]]; then
    SHELL_RC="$HOME/.zshrc"
    [ ! -f "$SHELL_RC" ] && SHELL_RC="$HOME/.zprofile"
elif [[ "$SHELL" == */fish ]]; then
    SHELL_RC="$HOME/.config/fish/config.fish"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    SHELL_RC="$HOME/.zshrc"
    [ ! -f "$SHELL_RC" ] && SHELL_RC="$HOME/.bash_profile"
else
    SHELL_RC="$HOME/.bashrc"
fi

if [ -f "$SHELL_RC" ] && grep -q "mkjournal" "$SHELL_RC"; then
    echo "✓ PATH configuration already exists in $SHELL_RC"
else
    if [[ "$SHELL" == */fish ]]; then
        mkdir -p "$(dirname "$SHELL_RC")"
        echo "fish_add_path \"$SCRIPT_DIR\" # mkjournal" >> "$SHELL_RC"
    else
        echo "" >> "$SHELL_RC"
        echo "# mkjournal path" >> "$SHELL_RC"
        echo "export PATH=\"\$PATH:$SCRIPT_DIR\"" >> "$SHELL_RC"
    fi
    echo "✓ Added $SCRIPT_DIR to PATH in $SHELL_RC"
    echo "Please restart your terminal or run: source $SHELL_RC"
fi
