"""Info: report tesseract presence, version, and installed languages."""

from __future__ import annotations

from .. import core


def run() -> int:
    path = core.find_tesseract()
    if path is None:
        print("tesseract: not found on PATH")
        return 1
    print(f"tesseract: {path}")
    print(f"version: {core.get_version()}")
    langs = core.get_languages()
    print(f"languages ({len(langs)}): {', '.join(langs)}")
    return 0
