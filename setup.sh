#!/bin/bash
# setup.sh - Unix installation helper
# Creates a symlink or prompts user to add to their path

CURRENT_DIR=$(pwd)
BIN_DIR="/usr/local/bin"

if [ -d "$BIN_DIR" ] && [ -w "$BIN_DIR" ]; then
    ln -sf "$CURRENT_DIR/mkj.py" "$BIN_DIR/mkj"
    chmod +x "$CURRENT_DIR/mkj.py"
    echo "✓ Successfully symlinked mkj to $BIN_DIR/mkj"
else
    echo "Writing export PATH to ~/.bashrc or ~/.zshrc..."
    SHELL_RC=""
    if [[ "$SHELL" == */zsh ]]; then
        SHELL_RC="$HOME/.zshrc"
    else
        SHELL_RC="$HOME/.bashrc"
    fi
    
    if grep -q "mkjournal" "$SHELL_RC"; then
        echo "✓ PATH configuration already exists in $SHELL_RC"
    else
        echo "export PATH=\"\$PATH:$CURRENT_DIR\"" >> "$SHELL_RC"
        chmod +x "$CURRENT_DIR/mkj.py"
        # Also create a symlink to mkj inside this folder for Unix
        ln -sf "$CURRENT_DIR/mkj.py" "$CURRENT_DIR/mkj"
        echo "✓ Added $CURRENT_DIR to PATH in $SHELL_RC"
        echo "Please run: source $SHELL_RC"
    fi
fi
