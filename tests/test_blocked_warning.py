"""Regression guard: the "something is keeping the screen on" warning.

The user pressing the hotkey or double-clicking the icon must always get an
answer when the blank is blocked. Idle retries must not repeat it every minute.
Blanking and the tray icon are stubbed, so nothing on screen changes.
"""
import os
import sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import displayoff as do  # noqa: E402


def _toasts(calls, enabled=True):
    """Make one blank per (blocked, user_triggered); return toasts per call."""
    icon, counts, blanks = mock.Mock(), [], []
    state = [False]
    with mock.patch.multiple(
        do,
        load_config=lambda: {"warn_on_blocked_blank": enabled},
        is_remote_session=lambda: False,
        _check_display_blocked=lambda: (state[0], "reason" if state[0] else ""),
        _fire_native_idle_blank=lambda *a: blanks.append(1),
        _tray_icon_ref=icon,
        _last_warn_ts=0.0,
        _last_warn_was_blocked=False,
    ):
        for blocked, user in calls:
            state[0] = blocked
            before = icon.notify.call_count
            do.turn_off_monitors(user_triggered=user)
            counts.append(icon.notify.call_count - before)
    assert len(blanks) == len(calls), "the blank must still be attempted"
    return counts


def test_every_user_press_warns():
    assert _toasts([(True, True)] * 3) == [1, 1, 1]


def test_idle_retries_warn_once():
    assert _toasts([(True, False)] * 3) == [1, 0, 0]


def test_idle_stays_quiet_after_a_user_press():
    assert _toasts([(True, True), (True, False)]) == [1, 0]


def test_no_warning_when_not_blocked_or_turned_off():
    assert _toasts([(False, True), (False, False)]) == [0, 0]
    assert _toasts([(True, True)], enabled=False) == [0]


def test_hotkey_counts_as_a_user_press():
    """Feed the hotkey thread one fake WM_HOTKEY, without registering anything."""
    replies, seen = [1, 0], []

    def _get(ref, *_):
        ref._obj.message = do._WM_HOTKEY
        return replies.pop(0)

    with mock.patch.multiple(do, PeekMessageW=lambda *a: 0, RegisterHotKey=lambda *a: True,
                             UnregisterHotKey=lambda *a: True, GetMessageW=_get,
                             turn_off_monitors=lambda **k: seen.append(k)), \
            mock.patch.object(do.threading.Thread, "start", lambda t: t.run()):
        do._HotkeyThread(0, 0).run()
    assert seen == [{"release_focus": True, "user_triggered": True}], seen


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
