"""Regression guard: a hotkey blank must not leave a game as the active window.

Some games stop Windows' idle display-off while they have focus. Focus calls
and blanking are stubbed, so nothing on screen changes. Windows-only.
"""
import os
import sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import displayoff as do  # noqa: E402
import native_blank  # noqa: E402

GAME, SHELL, OTHER = 11, 22, 33


def _blank(start=GAME, during=None, allow=True, error=None, release=True):
    """Run one native blank; return (focus while blanking, focus afterwards)."""
    fg, seen = [start], []

    def _set(hwnd):
        if allow:
            fg[0] = hwnd
        return allow

    def _fake_blank(**_):
        seen.append(fg[0])
        if during:
            fg[0] = during
        if error:
            raise error
        return True

    with mock.patch.multiple(do, GetForegroundWindow=lambda: fg[0], SetForegroundWindow=_set,
                             GetShellWindow=lambda: SHELL, _NATIVE_PROD_SETTLE_SECS=0), \
            mock.patch.object(native_blank, "blank_via_idle_path", _fake_blank):
        do._fire_native_idle_blank(release)
    return seen[0], fg[0]


def test_focus_leaves_the_game_and_comes_back():
    assert _blank() == (SHELL, GAME)


def test_focus_comes_back_when_blanking_fails():
    assert _blank(error=RuntimeError("boom")) == (SHELL, GAME)


def test_window_the_user_switched_to_keeps_focus():
    assert _blank(during=OTHER) == (SHELL, OTHER)


def test_still_blanks_when_focus_cannot_move():
    assert _blank(allow=False) == (GAME, GAME)


def test_other_triggers_leave_focus_alone():
    assert _blank(release=False) == (GAME, GAME)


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
