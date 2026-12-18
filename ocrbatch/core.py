"""Tesseract wrapper: find the binary, query it, OCR one image.

OcrBatch drives the real `tesseract` binary. It does not reimplement
OCR. All expected failures raise OcrBatchError with a plain message.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from .errors import OcrBatchError

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp"}


def find_tesseract() -> str | None:
    """Path to the tesseract binary, or None when it is not on PATH."""
    return shutil.which("tesseract")


def require_tesseract() -> str:
    path = find_tesseract()
    if path is None:
        raise OcrBatchError(
            "tesseract not found on PATH. Install it first "
            "(for example: apt install tesseract-ocr, brew install tesseract, "
            "or the UB Mannheim build on Windows)."
        )
    return path


def _run_tesseract(args: list[str]) -> subprocess.CompletedProcess[str]:
    exe = require_tesseract()
    proc = subprocess.run(
        [exe, *args], capture_output=True, text=True
    )
    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip()
        raise OcrBatchError(f"tesseract failed: {detail}" if detail else "tesseract failed")
    return proc


def get_version() -> str:
    """First line of `tesseract --version`, e.g. 'tesseract 5.3.4'."""
    proc = _run_tesseract(["--version"])
    for line in proc.stdout.splitlines():
        if line.strip():
            return line.strip()
    raise OcrBatchError("could not read tesseract version")


def get_languages() -> list[str]:
    """Installed language codes from `tesseract --list-langs`."""
    proc = _run_tesseract(["--list-langs"])
    langs = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line or line.startswith("List of available"):
            continue
        langs.append(line)
    return langs


def ocr_image(image_path: str | Path, lang: str = "eng", psm: int | None = None) -> str:
    """OCR one image file and return the recognized text."""
    path = Path(image_path)
    if not path.is_file():
        raise OcrBatchError(f"image not found: {image_path}")
    exe = require_tesseract()
    with tempfile.TemporaryDirectory() as tmp:
        out_base = str(Path(tmp) / "ocr")
        args = [exe, str(path), out_base, "-l", lang]
        if psm is not None:
            args += ["--psm", str(psm)]
        proc = subprocess.run(args, capture_output=True, text=True)
        if proc.returncode != 0:
            detail = proc.stderr.strip()
            raise OcrBatchError(
                f"tesseract failed on {path.name}: {detail}" if detail
                else f"tesseract failed on {path.name}"
            )
        txt_path = Path(tmp) / "ocr.txt"
        if not txt_path.is_file():
            raise OcrBatchError(f"tesseract produced no output for {path.name}")
        return txt_path.read_text(encoding="utf-8", errors="replace")


def is_image(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
