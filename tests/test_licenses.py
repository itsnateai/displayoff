"""The download has to carry the licences of everything inside it (v1.7.35).

Until v1.7.34 the zip had none, although pystray and pynput (LGPL), Pillow,
Python and others ask for their licence to travel with every copy.

Run:  python -X utf8 tests/test_licenses.py           checks the source
      python -X utf8 tests/test_licenses.py <zip>     also checks a built zip
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_ONLY = {"packaging", "setuptools", "wheel"}  # never compiled into the app


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def test_every_part_is_listed_with_the_version_we_ship():
    listed = dict(re.findall(r"^  (\w+) ([\d.]+) ", read("licenses", "README.txt"), re.M))
    for name, version in re.findall(r"^([\w-]+)==([\d.]+)", read("requirements.txt"), re.M):
        if name not in BUILD_ONLY:
            assert listed.get(name) == version, f"licenses/README.txt says {name} {listed.get(name)}, requirements.txt says {version}"
    release = read(".github", "workflows", "release.yml")
    assert f'python-version: "{listed["Python"]}"' in release, "Python version differs from release.yml"
    assert f'nuitka=={listed["Nuitka"]}' in release, "Nuitka version differs from release.yml"


def test_every_licence_named_in_the_list_is_there():
    named = set(re.findall(r"[\w.-]+\.txt", read("licenses", "README.txt"))) - {"LICENSE.txt", "requirements.txt"}
    there = set(os.listdir(os.path.join(ROOT, "licenses"))) - {"README.txt"}
    assert named == there, f"named {sorted(named)}, there {sorted(there)}"
    for name, words in (("LGPL-3.0.txt", "GNU LESSER GENERAL PUBLIC LICENSE"), ("GPL-3.0.txt", "GNU GENERAL PUBLIC LICENSE"), ("Pillow.txt", "Python Imaging Library"),
                        ("Python.txt", "PYTHON SOFTWARE FOUNDATION LICENSE"), ("six.txt", "Benjamin Peterson"), ("Nuitka-runtime.txt", "Runtime Library Exception")):
        assert words in read("licenses", name), name


def test_the_build_puts_them_in_the_bundle_before_zipping():
    script = read("build-release.sh")
    zipped = script.index("python -m zipfile -c")
    for line in ("cp LICENSE build/displayoff/LICENSE.txt", "cp -r licenses build/displayoff/licenses"):
        assert -1 < script.find(line) < zipped, line


def check_zip(path):
    with zipfile.ZipFile(path) as z:
        names = {n.replace("\\", "/") for n in z.namelist()}
        for f in ["LICENSE.txt"] + ["licenses/" + n for n in os.listdir(os.path.join(ROOT, "licenses"))]:
            assert "displayoff/" + f in names, f"{f} is missing from the zip"
            assert z.read("displayoff/" + f), f"{f} is empty"


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("PASS", name)
    if len(sys.argv) > 1:
        check_zip(sys.argv[1])
        print("PASS the zip has every licence")
