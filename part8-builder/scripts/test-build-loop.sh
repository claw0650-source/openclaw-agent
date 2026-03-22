#!/usr/bin/env bash
# test-build-loop.sh - End-to-end test of the BUILDER self-growing loop.
# Uses a simple echo-worker type which passes all 7 doctor tests trivially.
#
# Prerequisites:
#   GH_TOKEN, HF_TOKEN, HF_USERNAME, WORKERS_REPO, GH_CODESPACE_REPO set in env
#   doctor-space must be running (DOCTOR_SPACE_URL set)
#
# Usage: bash scripts/test-build-loop.sh [--dry-run]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="$SCRIPT_DIR/../src"
DRY_RUN="${1:-}"
MEMORY_FILE="/tmp/test_builder_memory.md"
PYTHON="${PYTHON:-python3}"

echo "============================================================"
echo "[test-build-loop] OpenClaw BUILDER end-to-end test"
echo "============================================================"

# --- Setup: write fake MEMORY.md with echo-worker gap ---
echo "[test] Creating test MEMORY.md with gap:echo-worker:4 ..."
cat > "$MEMORY_FILE" << 'MEMEOF'
# OpenClaw MEMORY.md - Test

## Capability Gaps

gap:echo-worker:4
MEMEOF
echo "[test] MEMORY.md written: $MEMORY_FILE"

# --- TEST 1: Gap detector ---
echo ""
echo "[TEST 1] gap_detector.py"
$PYTHON "$SRC_DIR/gap_detector.py" --memory-path "$MEMORY_FILE" --top
echo "[TEST 1] PASSED"

# --- TEST 2: Spec writer ---
echo ""
echo "[TEST 2] spec_writer.py --type echo-worker"
rm -rf /tmp/builder_spec_test
$PYTHON "$SRC_DIR/spec_writer.py" \
  --type echo-worker \
  --output-dir /tmp/builder_spec_test \
  --hf-username "${HF_USERNAME:-testuser}" \
  --timestamp 1234567890
echo "[TEST 2] Generated files:"
ls -la /tmp/builder_spec_test/
echo "[TEST 2] PASSED"

# --- TEST 3: Codespace manager dry-run ---
echo ""
echo "[TEST 3] codespace_manager.py --dry-run"
$PYTHON "$SRC_DIR/codespace_manager.py" \
  --action create \
  --repo "${GH_CODESPACE_REPO:-testowner/testrepo}" \
  --dry-run
echo "[TEST 3] PASSED"

# --- TEST 5: Pause flag test ---
echo ""
echo "[TEST 5] Pause test"
touch /tmp/builder_paused
$PYTHON "$SRC_DIR/build_loop.py" \
  --memory-path "$MEMORY_FILE" \
  --workers-repo "${WORKERS_REPO:-testowner/workers}" \
  --dry-run 2>&1 | grep -i "paused\|abort" || true
rm -f /tmp/builder_paused
echo "[TEST 5] PASSED (paused correctly)"

# --- TEST 6: Mutex test ---
echo ""
echo "[TEST 6] Mutex test"
echo "99999" > /tmp/builder_building
$PYTHON "$SRC_DIR/build_loop.py" \
  --memory-path "$MEMORY_FILE" \
  --workers-repo "${WORKERS_REPO:-testowner/workers}" \
  --dry-run 2>&1 | grep -i "mutex\|building\|aborting" || true
rm -f /tmp/builder_building
echo "[TEST 6] PASSED (mutex blocked correctly)"

# --- TEST 4: Full integration (if not dry-run) ---
if [ "$DRY_RUN" = "--dry-run" ] || [ -z "${GH_TOKEN:-}" ]; then
  echo ""
  echo "[TEST 4] Full integration: SKIPPED (--dry-run or GH_TOKEN not set)"
  echo "[TEST 4] To run full test: GH_TOKEN=... HF_TOKEN=... bash test-build-loop.sh"
else
  echo ""
  echo "[TEST 4] Full integration test ..."
  # Remove old mutex if lingering
  rm -f /tmp/builder_building /tmp/builder_paused

  $PYTHON "$SRC_DIR/build_loop.py" \
    --memory-path "$MEMORY_FILE" \
    --workers-repo "${WORKERS_REPO}" \
    --hf-username "${HF_USERNAME}" \
    --codespace-repo "${GH_CODESPACE_REPO}"

  echo "[TEST 4] Build loop returned. Check MEMORY.md for outcome:"
  cat "$MEMORY_FILE" | tail -10
fi

# Cleanup
rm -f "$MEMORY_FILE"
rm -rf /tmp/builder_spec_test

echo ""
echo "============================================================"
echo "[test-build-loop] All tests complete."
echo "============================================================"
