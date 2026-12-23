"""Regression guard: native blanking must work on non-English Windows (issue #4).

powercfg translates its output, so matching its English labels raised before
every native blank on e.g. Spanish Windows. Values are now read through the
Win32 power API. Reads only; never changes a power setting. Windows-only.
"""
import os
import re
import subprocess
import sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import native_blank as nb  # noqa: E402

GUID = "381b4222-f694-41f0-9685-ff5bb260df2e"
SPANISH = f"GUID de plan de energ\u00a1a: {GUID}  (Equilibrado)\n"


def test_read_works_when_powercfg_output_is_translated():
    with mock.patch.object(nb, "_run_powercfg", return_value=(0, SPANISH, "")):
        ac, dc, scheme = nb._read_display_timeouts()
    assert isinstance(ac, int) and isinstance(dc, int)
    assert re.fullmatch(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", scheme), scheme


def test_read_matches_powercfg():
    ac, dc, scheme = nb._read_display_timeouts()
    _, out, _ = nb._run_powercfg(["/query", "SCHEME_CURRENT", "SUB_VIDEO", "VIDEOIDLE"])
    # Only the last two hex values are the current AC/DC indexes, in any language.
    values = [int(v, 16) for v in re.findall(r"0x([0-9a-fA-F]+)", out)]
    assert values[-2:] == [ac, dc], (values, ac, dc)
    assert scheme in out.lower()


def test_undecodable_powercfg_output_does_not_raise():
    real_run = subprocess.run

    def _emit_bad_bytes(cmd, **kwargs):
        # 0x81 is undefined in cp1252 and invalid as UTF-8.
        code = r"import sys; sys.stdout.buffer.write(b'\x81ok')"
        return real_run([sys.executable, "-c", code], **kwargs)

    with mock.patch.object(nb.subprocess, "run", _emit_bad_bytes):
        _, out, _ = nb._run_powercfg(["/setactive", "SCHEME_CURRENT"])
    assert out and out.endswith("ok"), repr(out)


def test_powercfg_is_started_by_full_path():
    """A powercfg.exe in the working directory must never be picked up."""
    with mock.patch.object(nb.subprocess, "run") as run:
        run.return_value = mock.Mock(returncode=0, stdout="", stderr="")
        nb._run_powercfg(["/setactive", "SCHEME_CURRENT"])
    exe = run.call_args[0][0][0]
    assert os.path.isabs(exe) and os.path.isfile(exe), exe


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
