"""OcrBatch tests: a fake tesseract shell script on PATH.

No real tesseract is needed. The fake mimics the real CLI:
--version, --list-langs, and `tesseract input outputbase ...`
writing fixed text to outputbase.txt.
"""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import pytest

from ocrbatch import cli

FAKE_TESSERACT = """#!/bin/sh
if [ "$1" = "--version" ]; then
  echo "tesseract 5.3.4"
  echo " leptonica-1.82.0"
  exit 0
fi
if [ "$1" = "--list-langs" ]; then
  echo "List of available languages (2):"
  echo "eng"
  echo "deu"
  exit 0
fi
input="$1"
output="$2"
if [ ! -f "$input" ]; then
  echo "Error, cannot read input file $input" >&2
  exit 1
fi
printf 'Hello OCR world\\n' > "$output.txt"
exit 0
"""

FAKE_TEXT = "Hello OCR world\n"


@pytest.fixture()
def fake_tesseract(tmp_path, monkeypatch):
    """Put the fake tesseract on PATH. Returns the bin dir."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    script = bin_dir / "tesseract"
    script.write_text(FAKE_TESSERACT)
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv(
        "PATH", str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
    )
    return bin_dir


@pytest.fixture()
def no_tesseract(tmp_path, monkeypatch):
    """PATH with nothing on it: tesseract cannot be found."""
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    return empty


def make_image(path: Path) -> Path:
    path.write_bytes(b"not a real image, the fake does not care")
    return path


# ---------- run ----------

def test_run_to_stdout(fake_tesseract, tmp_path, capsys):
    img = make_image(tmp_path / "page.png")
    assert cli.main(["run", str(img)]) == 0
    assert capsys.readouterr().out == FAKE_TEXT


def test_run_to_file(fake_tesseract, tmp_path, capsys):
    img = make_image(tmp_path / "page.png")
    out = tmp_path / "page.txt"
    assert cli.main(["run", str(img), "-o", str(out)]) == 0
    assert out.read_text() == FAKE_TEXT
    assert str(out) in capsys.readouterr().out


def test_run_missing_image(fake_tesseract, tmp_path, capsys):
    assert cli.main(["run", str(tmp_path / "nope.png")]) == 1
    assert "image not found" in capsys.readouterr().err


def test_run_with_lang_and_psm(fake_tesseract, tmp_path, capsys):
    img = make_image(tmp_path / "seite.jpg")
    assert cli.main(["--lang", "deu", "--psm", "6", "run", str(img)]) == 0
    assert capsys.readouterr().out == FAKE_TEXT


# ---------- batch ----------

def test_batch_default_out(fake_tesseract, tmp_path, capsys):
    scans = tmp_path / "scans"
    scans.mkdir()
    make_image(scans / "a.png")
    make_image(scans / "b.jpg")
    (scans / "notes.md").write_text("not an image")
    assert cli.main(["batch", str(scans)]) == 0
    out_dir = scans / "ocr-out"
    assert (out_dir / "a.txt").read_text() == FAKE_TEXT
    assert (out_dir / "b.txt").read_text() == FAKE_TEXT
    assert not (out_dir / "notes.txt").exists()
    out = capsys.readouterr().out
    assert "a.png" in out and "b.jpg" in out and "ok" in out


def test_batch_custom_out(fake_tesseract, tmp_path, capsys):
    scans = tmp_path / "scans"
    scans.mkdir()
    make_image(scans / "a.tif")
    dest = tmp_path / "text"
    assert cli.main(["batch", str(scans), "--out", str(dest)]) == 0
    assert (dest / "a.txt").read_text() == FAKE_TEXT


def test_batch_no_images(fake_tesseract, tmp_path, capsys):
    empty = tmp_path / "empty"
    empty.mkdir()
    assert cli.main(["batch", str(empty)]) == 1
    assert "no image files" in capsys.readouterr().err


def test_batch_missing_dir(fake_tesseract, tmp_path, capsys):
    assert cli.main(["batch", str(tmp_path / "ghost")]) == 1
    assert "directory not found" in capsys.readouterr().err


# ---------- info ----------

def test_info(fake_tesseract, capsys):
    assert cli.main(["info"]) == 0
    out = capsys.readouterr().out
    assert "tesseract 5.3.4" in out
    assert "eng" in out and "deu" in out


# ---------- missing binary ----------

def test_missing_binary_run(no_tesseract, tmp_path, capsys):
    img = make_image(tmp_path / "page.png")
    assert cli.main(["run", str(img)]) == 1
    err = capsys.readouterr().err
    assert "tesseract not found" in err
    assert "Traceback" not in err


def test_missing_binary_info(no_tesseract, capsys):
    assert cli.main(["info"]) == 1
    assert "not found" in capsys.readouterr().out


# ---------- module entry point ----------

def test_python_m_ocrbatch(fake_tesseract, tmp_path):
    img = make_image(tmp_path / "page.png")
    env = dict(os.environ)
    proc = subprocess.run(
        ["python3", "-m", "ocrbatch", "run", str(img)],
        capture_output=True, text=True, env=env,
        cwd=str(Path(__file__).resolve().parent.parent),
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == FAKE_TEXT
