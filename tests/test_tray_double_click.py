"""Regression guard: double-clicking the tray icon must blank the displays.

Root cause (v1.7.9 - v1.7.28): the menu header's dynamic-text callable also
cleared the pending-click timestamp, on the assumption that pystray evaluates
menu text only when the right-click menu opens. pystray actually rebuilds the
menu after EVERY activation (including each left-click), so the first click of
a pair erased itself and the second always looked like a first click.

Drives run_tray()'s real menu through a real pystray Icon (real HMENU rebuild,
no message loop). Blanking, config and background threads are stubbed, so no
display turns off. Windows-only.
"""
import os
import sys
import threading
import time
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import displayoff as do  # noqa: E402


def _blanks_after(drive):
    """Run the tray with `drive(icon)` in place of the message loop; count blanks."""
    import native_blank
    import pystray
    import tray_promoter

    fired = []

    def _run(icon, setup=None):
        drive(icon)
        for t in threading.enumerate():
            if t.name.startswith("displayoff-blank-"):
                t.join(2)

    noop = mock.Mock(return_value=None)
    cfg = dict(do.load_config(), _frozen_promoted_pinged=True)
    with mock.patch.multiple(
        do,
        turn_off_monitors=lambda *a, **k: fired.append(k),
        load_config=lambda: dict(cfg),
        save_config=noop,
        start_hotkey_listener=noop,
        _start_listener_watchdog=noop,
        _start_idle_watcher=noop,
        _create_quit_event=noop,
    ), mock.patch.object(native_blank, "recover_stale_sentinel", noop), \
            mock.patch.object(tray_promoter, "promote_in_background", noop), \
            mock.patch.object(pystray.Icon, "notify", noop), \
            mock.patch.object(pystray.Icon, "run", _run):
        do.run_tray()
    # A click is the user asking, so a blocked blank must always warn.
    assert all(k == {"user_triggered": True} for k in fired), fired
    return len(fired)


def test_double_click_blanks_once():
    def drive(icon):
        icon()
        time.sleep(0.1)
        icon()
    assert _blanks_after(drive) == 1


def test_single_click_does_not_blank():
    assert _blanks_after(lambda icon: icon()) == 0


def test_two_slow_clicks_do_not_blank():
    def drive(icon):
        icon()
        time.sleep(do._DOUBLE_CLICK_WINDOW_SECS + 0.2)
        icon()
    assert _blanks_after(drive) == 0


def test_triple_click_blanks_once():
    def drive(icon):
        for _ in range(3):
            icon()
            time.sleep(0.05)
    assert _blanks_after(drive) == 1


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
