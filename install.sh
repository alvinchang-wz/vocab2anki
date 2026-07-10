#!/bin/sh
# Sets up vocab2anki: virtualenv, dependencies, and a global `vocab2anki` command.
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
    python3 -m venv .venv
fi
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/pip install --quiet -e .

mkdir -p "$HOME/.local/bin"
ln -sf "$PWD/.venv/bin/vocab2anki" "$HOME/.local/bin/vocab2anki"

echo "Installed. Command: vocab2anki"
case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *)
        echo "Note: ~/.local/bin is not on your PATH. Add this line to ~/.zshrc:"
        echo '  export PATH="$HOME/.local/bin:$PATH"'
        ;;
esac
