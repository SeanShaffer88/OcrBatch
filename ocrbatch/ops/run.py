"""Run: OCR one image, print the text or write it to a file."""

from __future__ import annotations

from pathlib import Path

from ..core import ocr_image


def run(image: str, output: str | None, lang: str, psm: int | None) -> None:
    text = ocr_image(image, lang=lang, psm=psm)
    if output:
        Path(output).write_text(text, encoding="utf-8")
        print(f"{image} -> {output}")
    else:
        print(text, end="" if text.endswith("\n") or not text else "\n")
