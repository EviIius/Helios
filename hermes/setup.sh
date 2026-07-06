#!/usr/bin/env bash
# Hermes agent setup for Linux / macOS / WSL2 / Termux.
# Usage:
#   ./setup.sh             # run the official NousResearch installer
#   ./setup.sh --source    # also shallow-clone the source into ../vendor/hermes-agent
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLONE_SOURCE=false
SKIP_INSTALL=false

for arg in "$@"; do
    case "$arg" in
        --source) CLONE_SOURCE=true ;;
        --skip-install) SKIP_INSTALL=true ;;
        *) echo "Unknown option: $arg" >&2; exit 2 ;;
    esac
done

if [ "$SKIP_INSTALL" = false ]; then
    echo ">> Installing hermes-agent via the official installer..."
    curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
fi

if [ "$CLONE_SOURCE" = true ]; then
    TARGET="$REPO_ROOT/vendor/hermes-agent"
    if [ -d "$TARGET/.git" ]; then
        echo ">> Source already present at $TARGET — pulling latest..."
        git -C "$TARGET" pull --ff-only
    else
        mkdir -p "$REPO_ROOT/vendor"
        echo ">> Shallow-cloning hermes-agent source to $TARGET ..."
        git clone --depth 1 https://github.com/NousResearch/hermes-agent "$TARGET"
    fi
fi

echo
echo "Done. Next steps:"
echo "  hermes setup    # configuration wizard (provider, model, tools)"
echo "  hermes          # start the terminal UI"
echo "  See hermes/README.md for how the shared skills/ directory plugs in."
