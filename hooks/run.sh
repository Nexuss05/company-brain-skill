#!/bin/sh
# Runs a Company Brain hook with whatever Python 3 (3.8+) the machine has:
# python3 on macOS and Linux, py or python on Windows (where Claude Code runs hooks through Git Bash).
# Never blocks the agent: if Python or the config is missing, it exits 0 silently.
[ -f "${COMPANY_BRAIN_HOME:-$HOME/.company-brain}/config.json" ] || [ -n "$COMPANY_BRAIN_CONFIG" ] || exit 0
ROOT="${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
SCRIPT="$ROOT/skills/company-brain/scripts/brain.py"
for PY in python3 py python; do
  command -v "$PY" >/dev/null 2>&1 || continue
  # skip the Windows Store stub and Python 2: the interpreter must really run and be 3.8+
  if [ "$PY" = "py" ]; then ARGS="-3"; else ARGS=""; fi
  "$PY" $ARGS -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1 || continue
  "$PY" $ARGS "$SCRIPT" hook "$1"
  exit $?
done
exit 0
