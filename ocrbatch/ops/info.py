"""Info: report tesseract presence, version, and installed languages."""

from __future__ import annotations

from ..core import find_tesseract, get_languages, get_version


def run() -> int:
    path = find_tesseract()
    if path is None:
        print("tesseract: not found on PATH")
        return 1
    print(f"tesseract: {path}")
    print(f"version: {get_version()}")
    langs = get_languages()
    print(f"languages ({len(langs)}): {', '.join(langs)}")
    return 0
