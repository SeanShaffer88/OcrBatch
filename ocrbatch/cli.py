"""Command line entry point. Parsing only; work lives in ocrbatch.ops."""

from __future__ import annotations

import argparse
import sys

from .errors import OcrBatchError
from .ops import batch as batch_op
from .ops import info, run as run_op


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ocrbatch",
        description="Small, fast batch OCR tool driving the tesseract binary.",
    )
    p.add_argument("--lang", default="eng", help="tesseract language(s), default eng")
    p.add_argument("--psm", type=int, help="tesseract page segmentation mode")
    p.add_argument("--quiet", action="store_true", help="less output")
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("run", help="OCR one image")
    r.add_argument("image")
    r.add_argument("-o", "--output", help="write text to this file instead of stdout")

    b = sub.add_parser("batch", help="OCR every image in a directory")
    b.add_argument("directory")
    b.add_argument("--out", help="output directory (default <dir>/ocr-out)")

    sub.add_parser("info", help="show tesseract version and languages")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "run":
            run_op.run(args.image, args.output, lang=args.lang, psm=args.psm)
        elif args.command == "batch":
            batch_op.run_batch(
                args.directory, args.out,
                lang=args.lang, psm=args.psm, quiet=args.quiet,
            )
        elif args.command == "info":
            return info.run()
    except OcrBatchError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
