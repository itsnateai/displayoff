"""Regression guard: paths must stay plain text inside our PowerShell commands.

PowerShell treats curly single quotes like straight ones, so escaping only the
straight quote let a folder name end the string early. Windows-only.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import displayoff as do  # noqa: E402


def _round_trip(text):
    """Pass text through a real PowerShell literal; return its UTF-16 codes."""
    r = do._ps_run(f"[int[]][char[]]'{do._ps_sq_escape(text)}' -join ','")
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def test_every_quote_style_stays_text():
    text = "C:\\O'Brien" + "".join(f"{q}; echo INJECTED; {q}{q}" for q in "\u2018\u2019\u201a\u201b'") + "$(echo X)"
    assert _round_trip(text) == ",".join(str(ord(c)) for c in text)


if __name__ == "__main__":
    try:
        test_every_quote_style_stays_text()
        print("PASS test_every_quote_style_stays_text\n\n0 failure(s)")
    except AssertionError as e:
        print(f"FAIL test_every_quote_style_stays_text: {e}\n\n1 failure(s)")
        sys.exit(1)
