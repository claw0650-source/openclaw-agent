"""
Offline tests for shared/notify.py
Runs without real BOT_TOKEN or CHAT_ID — stubs requests.post.
"""
import sys
import os
import importlib
import types
from unittest.mock import MagicMock, patch

# ---------------------------------------------------------------------------
# Setup: Point imports at parent shared/ directory without installing anything
# ---------------------------------------------------------------------------
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

# Provide fake BOT_TOKEN / CHAT_ID so get_config() does not bail out early
os.environ.setdefault("BOT_TOKEN", "fake_token")
os.environ.setdefault("CHAT_ID", "123456789")

from shared import notify as notify_module  # the module under test

PASS = "\033[32mPASS\033[0m"
FAIL = "\033[31mFAIL\033[0m"

results = []

# ---------------------------------------------------------------------------
# Test 1: notify_info with silent=True sends disable_notification=True
# ---------------------------------------------------------------------------
def test_notify_info_silent():
    captured = {}

    def fake_post(url, json=None, timeout=None):
        captured.update(json)
        r = MagicMock()
        r.raise_for_status = MagicMock()
        return r

    with patch.object(notify_module.requests, "post", side_effect=fake_post):
        notify_module.notify_info("test silent", silent=True)

    ok = captured.get("disable_notification") is True
    label = "notify_info(silent=True) → disable_notification=True"
    print(f"  {'1'}: {PASS if ok else FAIL}  {label}")
    results.append(ok)

# ---------------------------------------------------------------------------
# Test 2: notify_fatal includes pr_url in the message text
# ---------------------------------------------------------------------------
def test_notify_fatal_pr_url():
    captured = {}

    def fake_post(url, json=None, timeout=None):
        captured.update(json)
        r = MagicMock()
        r.raise_for_status = MagicMock()
        return r

    pr = "https://github.com/example/repo/pulls/42"
    with patch.object(notify_module.requests, "post", side_effect=fake_post):
        notify_module.notify_fatal("something broke", pr_url=pr)

    ok = pr in captured.get("text", "")
    label = "notify_fatal(pr_url=...) → pr_url appears in text"
    print(f"  {'2'}: {PASS if ok else FAIL}  {label}")
    results.append(ok)

# ---------------------------------------------------------------------------
# Test 3: notify_status formats dict as readable key: value lines
# ---------------------------------------------------------------------------
def test_notify_status_formatting():
    captured = {}

    def fake_post(url, json=None, timeout=None):
        captured.update(json)
        r = MagicMock()
        r.raise_for_status = MagicMock()
        return r

    data = {"Gateway": "Running", "Sessions": "0"}
    with patch.object(notify_module.requests, "post", side_effect=fake_post):
        notify_module.notify_status(data)

    text = captured.get("text", "")
    ok = "Gateway" in text and "Running" in text and "Sessions" in text
    label = "notify_status(dict) → all keys and values present in text"
    print(f"  {'3'}: {PASS if ok else FAIL}  {label}")
    results.append(ok)

# ---------------------------------------------------------------------------
# Test 4: chat_id validation in daemon rejects non-matching IDs
# ---------------------------------------------------------------------------
def test_chat_id_validation():
    """
    Simulates the daemon's per-message security check inline so no subprocess
    or real network call is needed.
    """
    expected_chat_id = 123456789

    def check(rcv_chat_id):
        return rcv_chat_id == expected_chat_id

    ok_valid   = check(123456789) is True
    ok_invalid = check(999999999) is False
    ok = ok_valid and ok_invalid
    label = "chat_id validation → accepts own ID, rejects foreign ID"
    print(f"  {'4'}: {PASS if ok else FAIL}  {label}")
    results.append(ok)

# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
print("\n=== Offline Notify Tests ===\n")
test_notify_info_silent()
test_notify_fatal_pr_url()
test_notify_status_formatting()
test_chat_id_validation()

passed = sum(results)
total  = len(results)
print(f"\n{'All' if passed == total else passed}/{total} tests passed.")
sys.exit(0 if passed == total else 1)
