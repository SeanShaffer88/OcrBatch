"""Run: OCR one image, print the text or write it to a file."""

from __future__ import annotations

from pathlib import Path

from ..core import ensure_new_output, ocr_image, write_new_output


def run(image: str, output: str | None, lang: str, psm: int | None) -> None:
    target = Path(output) if output else None
    if target is not None:
        ensure_new_output(target)
    text = ocr_image(image, lang=lang, psm=psm)
    if target is not None:
        write_new_output(target, text)
        print(f"{image} -> {output}")
    else:
        print(text, end="" if text.endswith("\n") or not text else "\n")
