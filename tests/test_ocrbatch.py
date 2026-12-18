"""OcrBatch CLI checks with a portable in-process Tesseract test double."""

from __future__ import annotations

import sys
import subprocess
from pathlib import Path

import pytest

from ocrbatch import cli, core

FAKE_TEXT = "Hello OCR world\n"


@pytest.fixture()
def fake_tesseract(monkeypatch):
    monkeypatch.setattr(core, "find_tesseract", lambda: "fixture-tesseract")

    def fake(argv, **kwargs):
        arg = argv[1]
        if arg == "--version":
            stdout = "tesseract 5.3.4\n"
        elif arg == "--list-langs":
            stdout = "List of available languages (2):\neng\ndeu\n"
        else:
            Path(argv[2] + ".txt").write_text(FAKE_TEXT, encoding="utf-8")
            stdout = ""
        return subprocess.CompletedProcess(argv, 0, stdout, "")

    monkeypatch.setattr(core.subprocess, "run", fake)


@pytest.fixture()
def no_tesseract(tmp_path, monkeypatch):
    """PATH with nothing on it: tesseract cannot be found."""
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    monkeypatch.delenv("OCRBATCH_TESSERACT", raising=False)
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

def test_python_m_ocrbatch():
    proc = subprocess.run(
        [sys.executable, "-m", "ocrbatch", "--help"],
        capture_output=True, text=True,
        cwd=str(Path(__file__).resolve().parent.parent),
    )
    assert proc.returncode == 0, proc.stderr
    assert "ocrbatch" in proc.stdout


def test_run_output_cannot_be_the_source(fake_tesseract, tmp_path, capsys):
    image = make_image(tmp_path / "page.png")
    before = image.read_bytes()
    assert cli.main(["run", str(image), "-o", str(image)]) == 1
    assert "output already exists" in capsys.readouterr().err
    assert image.read_bytes() == before


def test_run_leaves_existing_text_unchanged(fake_tesseract, tmp_path, capsys):
    image = make_image(tmp_path / "page.png")
    output = tmp_path / "page.txt"
    output.write_bytes(b"earlier transcript")
    assert cli.main(["run", str(image), "-o", str(output)]) == 1
    assert "output already exists" in capsys.readouterr().err
    assert output.read_bytes() == b"earlier transcript"


def test_batch_refuses_duplicate_destinations_before_writing(fake_tesseract, tmp_path, capsys):
    for name in ("a.png", "scan.png", "scan.jpg"):
        make_image(tmp_path / name)
    output = tmp_path / "result"
    assert cli.main(["batch", str(tmp_path), "--out", str(output)]) == 1
    assert "multiple images" in capsys.readouterr().err
    assert not output.exists()


def test_batch_preflights_existing_transcripts(fake_tesseract, tmp_path, capsys):
    for name in ("a.png", "b.png"):
        make_image(tmp_path / name)
    output = tmp_path / "result"
    output.mkdir()
    (output / "b.txt").write_bytes(b"earlier transcript")
    assert cli.main(["batch", str(tmp_path), "--out", str(output)]) == 1
    assert "output already exists" in capsys.readouterr().err
    assert (output / "b.txt").read_bytes() == b"earlier transcript"
    assert not (output / "a.txt").exists()


def test_absolute_tesseract_override(tmp_path, monkeypatch):
    fake_exe = tmp_path / "tesseract.exe"
    fake_exe.touch()
    monkeypatch.setenv("OCRBATCH_TESSERACT", str(fake_exe))
    assert core.find_tesseract() == str(fake_exe)
    monkeypatch.setenv("OCRBATCH_TESSERACT", "relative.exe")
    assert core.find_tesseract() is None
