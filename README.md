# OcrBatch

A small, fast, CLI-first batch OCR tool. It is a purpose-built slice of Tesseract: OCR one image, or a whole folder of scans, without a GUI and without ceremony.

OcrBatch drives the real `tesseract` binary. It does not reimplement OCR, and it has no runtime dependencies beyond Python itself.

## Install

```sh
pip install .
```

You also need tesseract on your PATH. That is a system package, not a pip package:

- Debian / Ubuntu: `sudo apt install tesseract-ocr`
- macOS: `brew install tesseract`
- Windows: the UB Mannheim tesseract build, added to PATH

Set `OCRBATCH_TESSERACT` to an absolute executable path to select an existing installation without changing PATH.

Extra languages come from tesseract language packs, for example `tesseract-ocr-deu` on Debian / Ubuntu.

## Commands

### run — OCR one image

```sh
ocrbatch run scan.png
ocrbatch run scan.png -o scan.txt
ocrbatch --lang deu run seite.png
ocrbatch --psm 6 run form.jpg
```

Prints the recognized text to stdout, or writes it to the file given with `-o`.

### batch — OCR a folder of images

```sh
ocrbatch batch ~/scans
ocrbatch batch ~/scans --out ~/text
ocrbatch --lang eng+deu batch ~/scans
```

Handles `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.bmp`, `.gif`, and `.webp` files. Writes one `.txt` per image into the output directory (default `<dir>/ocr-out`) and prints a summary table: file, chars, words, status. A file that fails is marked in the table, the batch continues, and the exit code is non-zero if any file failed.

### info — check the tesseract install

```sh
ocrbatch info
```

Reports whether tesseract was found, its version, and the installed languages.

## Global options

- `--lang`: tesseract language code(s), passed to `tesseract -l`. Default `eng`. Combine with `+`, as in `eng+deu`.
- `--psm`: tesseract page segmentation mode, passed to `tesseract --psm`.
- `--quiet`: less output.

## Scope and safety notes

- OcrBatch reads images and writes new text files. It refuses existing output files.
- If two images would use the same batch output name, the batch stops before writing. Rename one image or run the files separately.
- The only external program it runs is `tesseract`.
- Batch output goes to a separate directory, never over the images.
- Errors are plain messages on stderr with a non-zero exit code. No tracebacks for expected failures, such as a missing tesseract or a missing file.

## Known limits

- `batch` reads one directory level. Subfolders are out of scope.
- OCR quality is tesseract's quality. OcrBatch adds no preprocessing.

## Design rules

- Small: one job, the OCR loop.
- Fast: one tesseract call per image, no startup weight.
- Scriptable: text on stdout or in files, `--quiet`, non-zero exit codes, errors on stderr.

## License

MIT, copyright Sean Shaffer.
