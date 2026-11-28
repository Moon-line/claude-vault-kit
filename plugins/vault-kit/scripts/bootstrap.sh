#!/usr/bin/env bash
# claude-vault-kit bootstrap for macOS (zsh or bash).
# Makes sure Homebrew, Git and Python 3.12+ exist, then hands over to preflight.py, which reads manifests/tools.json.
# Usage: bash bootstrap.sh [--check] [--out results.json]
set -u
here="$(cd "$(dirname "$0")" && pwd)"
check=0
args=()
while [ $# -gt 0 ]; do
  case "$1" in
    --check) check=1; args+=("--check") ;;
    --out) args+=("--out" "$2"); shift ;;
  esac
  shift
done

# Homebrew lives in /opt/homebrew on Apple silicon, /usr/local on Intel; put it on PATH for this run.
for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do
  [ -x "$b" ] && eval "$("$b" shellenv)" && break
done

if ! command -v brew >/dev/null 2>&1; then
  # The Homebrew installer asks for the user's password, so a person runs it.
  echo 'HUMAN STEP: install Homebrew. Type this in Claude Code and enter your Mac password when asked:'
  echo '! /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
  exit 2
fi

if ! command -v git >/dev/null 2>&1; then
  if [ $check -eq 1 ]; then echo "git: missing"; else brew install git >/dev/null; fi
fi

python_ok() {
  command -v python3 >/dev/null 2>&1 &&
    python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null
}

if ! python_ok; then
  if [ $check -eq 1 ]; then echo "python 3.12+: missing"; exit 1; fi
  brew install python@3.13 >/dev/null
  hash -r
  python_ok || { echo "python install failed: open a new terminal and rerun"; exit 1; }
fi

exec python3 "$here/preflight.py" ${args[@]+"${args[@]}"}
