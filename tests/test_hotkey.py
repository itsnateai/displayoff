"""The global hotkey uses RegisterHotKey, not a keyboard hook.

A pynput hook saw every keystroke, and if Windows hid the Ctrl/Alt release
from it (lock screen, Ctrl+Alt+Del) the bare trigger key then fired a blank.

Registers real hotkeys and sends real key events, using F23/F24 combos that
nothing else listens for. Blanking is stubbed. Windows-only.
"""
import ctypes
import inspect
import os
import sys
import time
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import displayoff as do  # noqa: E402

CTRL, ALT, F23, F24 = 0x11, 0x12, 0x86, 0x87


def _cfg(key="f24"):
    return {"hotkey": {"modifiers": ["alt", "ctrl"], "key": key}}


def _press(*vks, repeat=1):
    send = ctypes.WinDLL("user32").keybd_event
    for vk in vks[:-1]:
        send(vk, 0, 0, 0)
    for _ in range(repeat):
        send(vks[-1], 0, 0, 0)
    for vk in reversed(vks):
        send(vk, 0, 2, 0)
    time.sleep(0.25)


class _Hotkey:
    """Start the listener with blanking stubbed; always unregister after."""
    def __init__(self, cfg):
        self.fired = []
        self.patch = mock.patch.object(
            do, "turn_off_monitors", lambda *a, **k: self.fired.append(1))
        self.cfg = cfg

    def __enter__(self):
        self.patch.start()
        self.ok = do.start_hotkey_listener(self.cfg)
        return self

    def __exit__(self, *exc):
        do._stop_hotkey_listener()
        self.patch.stop()


def test_combo_fires_once_even_when_held():
    with _Hotkey(_cfg()) as h:
        assert h.ok
        _press(CTRL, ALT, F24, repeat=5)
        assert len(h.fired) == 1, h.fired


def test_bare_key_after_combo_does_not_fire():
    with _Hotkey(_cfg()) as h:
        _press(CTRL, ALT, F24)
        _press(F24)
        assert len(h.fired) == 1, h.fired


def test_no_fire_while_dialog_open():
    with _Hotkey(_cfg()) as h, mock.patch.object(do, "_dialog_active", True):
        _press(CTRL, ALT, F24)
        assert not h.fired


def test_changing_hotkey_releases_the_old_one():
    with _Hotkey(_cfg("f24")) as h:
        assert do.start_hotkey_listener(_cfg("f23"))
        _press(CTRL, ALT, F24)
        assert not h.fired
        _press(CTRL, ALT, F23)
        assert len(h.fired) == 1, h.fired


def test_conflict_is_reported_then_recovers():
    user32 = ctypes.WinDLL("user32")
    assert user32.RegisterHotKey(None, 99, 0x4003, F24)
    try:
        with _Hotkey(_cfg()) as h:
            assert h.ok is False
            user32.UnregisterHotKey(None, 99)
            with mock.patch.object(do, "load_config", _cfg):
                assert do.start_hotkey_listener(force=False)  # watchdog path
            _press(CTRL, ALT, F24)
            assert len(h.fired) == 1, h.fired
    finally:
        user32.UnregisterHotKey(None, 99)


def test_watchdog_leaves_a_working_hotkey_alone():
    with _Hotkey(_cfg()):
        before = do._active_listener
        assert do.start_hotkey_listener(force=False)
        assert do._active_listener is before


def test_key_names_resolve():
    for name, vk in {"f12": 0x7B, "space": 0x20, "b": 0x42, "1": 0x31,
                     "vk183": 183, "\x02": 0x42, "nonsense": None}.items():
        assert do._hotkey_vk(name) == vk, (name, do._hotkey_vk(name))


def test_captured_ctrl_letter_gets_readable_name():
    from pynput import keyboard as kb
    assert do._pynput_key_to_name(kb.KeyCode(vk=0x43, char="\x03")) == "c"
    assert do._pynput_key_to_name(kb.KeyCode(vk=0x42)) == "b"
    assert do._pynput_key_to_name(kb.KeyCode(vk=0x61, char="1")) == "vk97"  # numpad
    assert do._pynput_key_to_name(kb.Key.f12) == "f12"
    warned = do._validate_hotkey_safety({"modifiers": ["ctrl"], "key": "c"})
    assert warned and warned[0] == "warn"


def test_old_config_names_are_cleaned_up():
    assert do._clean_key_name("\x02") == "b"
    assert do._clean_key_name("vk66") == "b"
    assert do._clean_key_name("vk183") == "vk183"
    assert do._clean_key_name("f12") == "f12"


def test_settings_rejects_a_taken_combo_and_keeps_the_old_one():
    user32 = ctypes.WinDLL("user32")
    assert user32.RegisterHotKey(None, 99, 0x4003, F23)
    saved, dialogs, parts = [], [], {}
    real_row, real_footer = do._build_hotkey_row, do._build_footer

    def row(*a, **k):
        bound = inspect.signature(real_row).bind(*a, **k)
        parts["captured"] = bound.arguments["captured"]
        return real_row(*a, **k)

    def footer(root, *a, **k):
        def drive():
            parts["captured"]["key"] = "f23"   # taken
            k["on_apply"]()
            parts["after_reject"] = (len(saved), len(dialogs))
            user32.UnregisterHotKey(None, 99)
            k["on_apply"]()                    # now free
            root.destroy()
        real_loop = root.mainloop
        root.mainloop = lambda: (root.after(50, drive), real_loop())
        return real_footer(root, *a, **k)

    try:
        with _Hotkey(_cfg("f24")) as h, mock.patch.multiple(
                do, _build_hotkey_row=row, _build_footer=footer,
                load_config=lambda: dict(do._DEFAULT_CONFIG, **_cfg("f24")),
                save_config=lambda c: saved.append(c["hotkey"]["key"]),
                autostart_enabled=lambda: False, set_autostart=mock.Mock(),
                _themed_dialog=lambda *a, **k: dialogs.append(a[2])):
            do._open_settings_impl(None, None)
            assert parts["after_reject"] == (0, 1), (parts["after_reject"], dialogs)
            assert saved == ["f23"], saved
            _press(CTRL, ALT, F23)
            assert len(h.fired) == 1, h.fired
    finally:
        user32.UnregisterHotKey(None, 99)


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
