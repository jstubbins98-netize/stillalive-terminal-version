#!/usr/bin/env bash
# Local setup for macOS/Linux. No system-wide packages or sudo required.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
VENV_PYTHON="$VENV_DIR/bin/python"

# Pygame 2.6.x cannot build against Python 3.15. Prefer interpreters with
# established prebuilt wheels rather than compiling against local SDL libraries.
SUPPORTED_VERSION='import sys; sys.exit(not ((3, 10) <= sys.version_info[:2] <= (3, 12)))'

if [[ -e "$VENV_DIR" ]]; then
    if [[ ! -f "$VENV_DIR/pyvenv.cfg" || ! -x "$VENV_PYTHON" ]]; then
        printf 'Error: %s exists but is not a usable virtual environment.\n' "$VENV_DIR" >&2
        printf 'Move or repair that directory, then rerun this script.\n' >&2
        exit 1
    fi
    if ! "$VENV_PYTHON" -c "$SUPPORTED_VERSION"; then
        printf 'Error: the existing .venv uses an unsupported Python version.\n' >&2
        "$VENV_PYTHON" --version >&2 || true
        printf 'Install Python 3.12, then extract this project into a fresh folder and rerun setup.sh.\n' >&2
        printf 'Alternatively, move .venv aside yourself before rerunning. It has not been changed.\n' >&2
        exit 1
    fi
    printf 'Reusing the existing virtual environment.\n'
else
    PYTHON=""
    for candidate in python3.12 python3.11 python3.10 \
        /Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12 \
        /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12 \
        python3 python; do
        if command -v "$candidate" >/dev/null 2>&1 &&
            "$candidate" -c "$SUPPORTED_VERSION" 2>/dev/null; then
            PYTHON="$candidate"
            break
        fi
    done
    if [[ -z "$PYTHON" ]]; then
        printf 'Error: install Python 3.12 (recommended), 3.11 or 3.10, then rerun this script.\n' >&2
        printf 'This setup does not use Python 3.13 or newer; it requires prebuilt audio packages.\n' >&2
        exit 1
    fi
    printf 'Creating a virtual environment in %s\n' "$VENV_DIR"
    if ! "$PYTHON" -m venv "$VENV_DIR"; then
        printf 'Error: could not create the environment. Ensure Python venv/ensurepip support is installed.\n' >&2
        exit 1
    fi
fi

if ! "$VENV_PYTHON" -c "$SUPPORTED_VERSION"; then
    printf 'Error: the virtual environment requires Python 3.10 through 3.12.\n' >&2
    exit 1
fi

printf 'Updating pip in the virtual environment...\n'
if ! "$VENV_PYTHON" -m pip install --disable-pip-version-check --only-binary=:all: --upgrade pip; then
    printf 'Error: could not update pip. Check your internet connection and retry.\n' >&2
    exit 1
fi
printf 'Installing prebuilt dependencies into the virtual environment...\n'
if ! "$VENV_PYTHON" -m pip install --disable-pip-version-check --only-binary=:all: -r "$SCRIPT_DIR/requirements.txt"; then
    printf 'Error: dependency installation failed. The program has not been started.\n' >&2
    printf 'Check your connection and use a Python 3.12 installation matching your computer architecture.\n' >&2
    printf 'No source compilation was attempted; system SDL/Homebrew libraries are not needed.\n' >&2
    exit 1
fi

printf '\nSetup is complete. Playback requires speakers and a terminal at least 80 by 25.\n'
printf 'Run Still Alive now? [y/N] '
answer=""
if ! IFS= read -r answer; then
    printf '\nNo confirmation received. The program was not started.\n'
    exit 0
fi
case "$answer" in
    y|Y|[Yy][Ee][Ss])
        exec "$VENV_PYTHON" "$SCRIPT_DIR/still_alive.py" "$@"
        ;;
    *)
        printf 'The program was not started. Run this script again when you are ready.\n'
        ;;
esac
