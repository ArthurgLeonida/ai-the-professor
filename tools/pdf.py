"""Extract a short PDF page range or render one page for an isolated reader."""

import argparse
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int, nargs="?")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    try:
        import pymupdf
    except ImportError:
        parser.error("Install PyMuPDF or use pdftotext. See tutor/readers/pdf.md.")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    last = args.first if args.last is None else args.last
    try:
        with pymupdf.open(args.path) as doc:
            if not doc.is_pdf or doc.needs_pass:
                parser.error("expected a readable PDF")
            if not 1 <= args.first <= last <= len(doc) or last - args.first >= 20:
                parser.error(f"choose 1 to 20 consecutive pages within 1..{len(doc)}")
            if args.render:
                if last != args.first:
                    parser.error("render one page at a time")
                root = Path(__file__).resolve().parents[1]
                folder = args.path.resolve().parent / ".pdf-pages"
                if not any(folder.resolve().is_relative_to(path) for path in
                           (root / "papers", root / "learner" / "sources")):
                    parser.error("render only inside papers or learner/sources")
                folder.mkdir(exist_ok=True)
                out = folder / f"{args.path.name}-{args.first}.png"
                doc[args.first - 1].get_pixmap(dpi=150).save(str(out))
                print(out)
            else:
                for i in range(args.first, last + 1):
                    print(f"--- PDF page {i} of {len(doc)} ---")
                    print(doc[i - 1].get_text())
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
