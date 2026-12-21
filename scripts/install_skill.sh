#!/usr/bin/env bash
set -euo pipefail

TARGET="all"
MODE="copy"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target|-t)
      TARGET="$2"
      shift 2
      ;;
    --mode|-m)
      MODE="$2"
      shift 2
      ;;
    --help|-h)
      echo "Usage: $0 [--target all|antigravity|claude|codex|agents] [--mode copy|symlink]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SKILL_NAME="ieee-paper-writing"
SOURCE_DIR="$REPO_ROOT/$SKILL_NAME"

if [[ ! -f "$SOURCE_DIR/SKILL.md" ]]; then
  echo "Skill source not found at $SOURCE_DIR" >&2
  exit 1
fi

install_one() {
  local name="$1"
  local dest="$2"
  mkdir -p "$(dirname "$dest")"
  rm -rf "$dest"
  if [[ "$MODE" == "symlink" ]]; then
    ln -s "$SOURCE_DIR" "$dest"
    echo "[OK] Linked ($name): $dest -> $SOURCE_DIR"
  elif [[ "$MODE" == "copy" ]]; then
    cp -R "$SOURCE_DIR" "$dest"
    find "$dest" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    echo "[OK] Copied ($name): $dest"
  else
    echo "Invalid mode: $MODE (expected copy or symlink)" >&2
    exit 1
  fi
}

case "$TARGET" in
  all)
    install_one "antigravity" "$HOME/.gemini/config/skills/$SKILL_NAME"
    install_one "claude" "$HOME/.claude/skills/$SKILL_NAME"
    install_one "codex" "$HOME/.codex/skills/$SKILL_NAME"
    ;;
  antigravity)
    install_one "antigravity" "$HOME/.gemini/config/skills/$SKILL_NAME"
    ;;
  claude)
    install_one "claude" "$HOME/.claude/skills/$SKILL_NAME"
    ;;
  codex)
    install_one "codex" "$HOME/.codex/skills/$SKILL_NAME"
    ;;
  agents)
    install_one "agents" "$HOME/.agents/skills/$SKILL_NAME"
    ;;
  *)
    echo "Invalid target: $TARGET (expected all, antigravity, claude, codex, or agents)" >&2
    exit 1
    ;;
esac
