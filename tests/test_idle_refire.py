"""Regression guard: idle auto-blank must not re-fire while the display is off.

Root cause (through v1.7.28): the idle watcher treated "user still idle after
the cooldown" as "the previous blank didn't stick" and re-ran the whole
powercfg write/restore cycle every minute for as long as the user was away.
Being idle is exactly what is expected after a successful blank. The retry now
asks Windows whether the display is really still on.

Nothing here touches the real displays or power settings.
"""
import os
import sys
import time
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import displayoff as do  # noqa: E402


def _run_watcher(phases, idle=9999):
    """Run the watcher through [(display_state, seconds), ...].

    Returns the number of blanks fired in each phase.
    """
    fired = []
    enabled = [True]
    counts = []
    with mock.patch.multiple(
        do,
        turn_off_monitors=lambda *a, **k: fired.append(1),
        _idle_seconds=lambda: idle,
        _IDLE_REFIRE_COOLDOWN_SECS=0.05,
        _display_state=None,
    ):
        do._start_idle_watcher(
            lambda: {"idle_blank_minutes": 10 if enabled[0] else 0}, poll_secs=0.01)
        for state, secs in phases:
            do._display_state = state
            before = len(fired)
            time.sleep(secs)
            counts.append(len(fired) - before)
        enabled[0] = False  # park the daemon thread before the patches unwind
        time.sleep(0.1)
    return counts


def test_no_refire_while_display_is_off():
    first, away = _run_watcher([(do._DISPLAY_ON, 0.03), (do._DISPLAY_OFF, 0.6)])
    assert first == 1, first
    assert away == 0, f"re-fired {away}x with the display already off"


def test_retries_while_display_stays_on():
    assert _run_watcher([(do._DISPLAY_ON, 0.6)])[0] >= 3


def test_refires_if_display_wakes_while_still_idle():
    counts = _run_watcher([(do._DISPLAY_ON, 0.03), (do._DISPLAY_OFF, 0.3),
                           (do._DISPLAY_ON, 0.04)])
    assert counts[1] == 0 and counts[2] >= 1, counts


def test_unknown_state_keeps_retrying():
    """If Windows never reports a state, keep the old always-retry behaviour."""
    assert _run_watcher([(None, 0.6)])[0] >= 3


def test_monitor_reports_real_display_state():
    """Windows sends the current state on registration; it must be decoded."""
    if sys.platform != "win32":
        return
    assert do._start_display_state_monitor()
    deadline = time.monotonic() + 3
    while do._display_state is None and time.monotonic() < deadline:
        time.sleep(0.02)
    assert do._display_state in (0, 1, 2), do._display_state


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError as e:
                failures += 1
                print(f"FAIL {name}: {e}")
            except Exception as e:  # noqa: BLE001
                failures += 1
                print(f"ERROR {name}: {type(e).__name__}: {e}")
    print(f"\n{failures} failure(s)")
    sys.exit(1 if failures else 0)
