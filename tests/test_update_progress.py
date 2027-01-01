"""Regression guard: the in-app update progress window must actually build.

Bug (pre-v1.7.36): the header and footer Labels passed a ``(top, bottom)``
2-tuple to the *widget* ``pady=`` option. That 2-tuple form is legal only on the
geometry managers (``pack()``/``grid()``/``place()``); on a widget option Tk
stringifies it ("15 4") and raises
``_tkinter.TclError: expected screen distance but got "15 4"``. The exception hit
the very first Label, so the whole window build aborted and the update ran with
no visible progress indicator (see displayoff.log, 2027-01-01 17:16:57). The fix
moved the asymmetric padding onto the ``.pack()`` calls, where a 2-tuple is valid.

This test builds the real production window and asserts it reached the shown
("normal") state rather than dying 'withdrawn' in the advisory except branch.
Windows + a display required (tkinter), same as test_dpi_layout.py.
Runs under pytest OR ``python tests/test_update_progress.py``.
"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import displayoff as do  # noqa: E402


def _toplevels(root):
    return [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]


def test_update_progress_window_builds():
    r = tk.Tk()
    r.withdraw()
    try:
        prog = do._make_update_progress_window(r, "9.9.9")
        tops = _toplevels(r)
        assert tops, "no progress Toplevel was created at all"
        # Pre-fix: the Toplevel is created, then the first Label raises, leaving
        # it stuck 'withdrawn'. A clean build ends 'normal' (deiconified).
        assert tops[0].state() == "normal", (
            "update-progress window did not finish building — regression of the "
            "widget-pady 2-tuple TclError ('expected screen distance')"
        )
        # The returned callables must stay usable (no-op safe) after a real build.
        prog["set"]("Downloading…")
        prog["close"]()
    finally:
        r.destroy()


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as e:  # noqa: BLE001
                fails += 1
                print(f"FAIL {name}: {e}")
    sys.exit(1 if fails else 0)
