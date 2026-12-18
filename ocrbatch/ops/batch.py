"""Batch: OCR every image in a directory, one .txt per image.

Prints a summary table: file, chars, words, status. A file that fails
is marked in the table and the batch continues; the exit code is
non-zero when any file failed.
"""

from __future__ import annotations

from pathlib import Path

from ..core import ensure_new_output, is_image, ocr_image, require_tesseract, write_new_output
from ..errors import OcrBatchError


def run_batch(
    directory: str,
    out_dir: str | None,
    lang: str,
    psm: int | None,
    quiet: bool = False,
) -> int:
    """OCR all images in directory. Returns the number of files done."""
    root = Path(directory)
    if not root.is_dir():
        raise OcrBatchError(f"directory not found: {directory}")
    require_tesseract()
    images = sorted(p for p in root.iterdir() if is_image(p))
    if not images:
        raise OcrBatchError(f"no image files in: {directory}")
    out = Path(out_dir) if out_dir else root / "ocr-out"
    planned = [(img, out / (img.stem + ".txt")) for img in images]
    seen = set()
    for _, target in planned:
        if target in seen:
            raise OcrBatchError(f"multiple images use the same output: {target}")
        seen.add(target)
        ensure_new_output(target)
    try:
        out.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise OcrBatchError(f"cannot create output folder {out}: {exc}") from exc

    rows = []
    failures = 0
    for img, target in planned:
        try:
            text = ocr_image(img, lang=lang, psm=psm)
            write_new_output(target, text)
        except OcrBatchError as exc:
            failures += 1
            rows.append((img.name, 0, 0, f"error: {exc}"))
            continue
        rows.append((img.name, len(text), len(text.split()), "ok"))

    if not quiet:
        name_w = max(len(r[0]) for r in rows)
        print(f"{'FILE':<{name_w}}  {'CHARS':>6}  {'WORDS':>6}  STATUS")
        for name, chars, words, status in rows:
            print(f"{name:<{name_w}}  {chars:>6}  {words:>6}  {status}")
        print(f"wrote {len(rows) - failures} file(s) to {out}")
    if failures:
        raise OcrBatchError(f"{failures} file(s) failed")
    return len(rows)
