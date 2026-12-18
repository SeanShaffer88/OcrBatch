# Changelog

## [Unreleased]

## [1.0.1] - 2026-12-18

### Added
- Select a Tesseract executable by absolute path without changing PATH.

### Fixed
- Refuse to replace existing files, including source scans.
- Detect duplicate batch output names before writing text.

## [1.0.0] - 2026-12-18

### Added
- `run` command: OCR one image with tesseract, print the text to stdout or write it to a file with `-o`.
- `batch` command: OCR every image in a directory (png, jpg, jpeg, tif, tiff, bmp, gif, webp), write one .txt per image into an output dir (`--out`, default `<dir>/ocr-out`), and print a summary table with file, chars, words, and status per image.
- `info` command: report whether tesseract is found, its version, and the installed languages from `tesseract --list-langs`.
- Global `--lang` (default eng, passed to `tesseract -l`), `--psm` (passed to `tesseract --psm`), and `--quiet`.
- Plain error on stderr with a non-zero exit code when tesseract is missing; no tracebacks for expected errors.
- Python standard library only at runtime; tesseract is driven as an external binary via subprocess.

### Changed
-

### Deprecated
-

### Removed
-

### Fixed
-

### Security
-
