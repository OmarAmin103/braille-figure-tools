"""Command line.

python -m braille_figures graph "y = x^2 - 4"
python -m braille_figures picture photo.png --style outline
"""
import argparse
import pathlib
import re
import sys
import textwrap
import warnings

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from . import (STYLES, Page, cells_to_dots, describe_page, dots_to_cells, draw_graph, parse_equation, picture_to_dots,
               text_pages, to_dat)
from .render import preview, save_pdf


warnings.simplefilter("ignore", Image.DecompressionBombWarning)      # large pictures are fine; huge ones still stop


def load_gray(path):
    """Read a picture as grey on white paper. A light picture on a clear background, like a white logo, is turned dark."""
    im = ImageOps.exif_transpose(Image.open(path))
    if im.mode.startswith(("I", "F")):                         # 16-bit and wider: scale to 8 bits
        a = np.asarray(im, dtype=float)
        top = 65535 if a.max() > 255 else 255
        im = Image.fromarray((np.clip(a / top, 0, 1) * 255).round().astype(np.uint8))
    im = im.convert("RGBA")
    gray, seen = np.asarray(im.convert("L"), dtype=float), np.asarray(im.getchannel("A"), dtype=float) / 255
    if seen.mean() < 0.99 and (gray * seen).sum() > 200 * seen.sum():
        gray = 255 - gray
    return (gray * seen + 255 * (1 - seen)).round().astype(np.uint8)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="braille_figures", description="Turn pictures and equations into braille graphics.",
                                 epilog=textwrap.dedent(__doc__), formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="kind", required=True)
    p = sub.add_parser("picture", help="convert a picture")
    p.add_argument("file")
    p.add_argument("--style", choices=STYLES, default="outline")
    p.add_argument("--detail", type=float, default=0.5, help="0 to 1, for outlines")
    p.add_argument("--invert", action="store_true", help="swap light and dark")
    g = sub.add_parser("graph", help='draw equations, for example "y = 2x + 1"')
    g.add_argument("equation", nargs="+")
    for q in (p, g):
        q.add_argument("--cells", type=int, default=40, help="characters per line")
        q.add_argument("--lines", type=int, default=25, help="lines per page")
        q.add_argument("--out", help="name for the saved files, without an extension")
    argv = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")          # Windows would otherwise stop at the minus sign
    a = ap.parse_args(["y = " + s if argv[0] == "graph" and re.match(r"-[\d.x]", s) else s for s in argv])   # let "-x^2 + 4" through

    try:
        if not (20 <= a.cells <= 100 and 5 <= a.lines <= 100):
            raise ValueError("use 20 to 100 cells and 5 to 100 lines")
        page = Page(a.cells, a.lines)
        if a.kind == "picture":
            if not 0 <= a.detail <= 1:
                raise ValueError("detail must be between 0 and 1")
            dots = picture_to_dots(load_gray(a.file), page, a.style, a.detail, a.invert)
            pages, name = [dots_to_cells(dots)], pathlib.Path(a.file).stem
            if not dots.any():
                print("Warning: the page is blank. Try another style, more detail or --invert.")
        else:
            if a.lines < 15:
                raise ValueError("a graph needs at least 15 lines")
            if len(a.equation) > 8:
                raise ValueError("use at most 8 equations")
            equations = [parse_equation(e) for e in a.equation]
            dots, text = draw_graph(equations, page), describe_page(equations)
            pages, name = [dots_to_cells(dots), *text_pages(text, page)], "graph"
            print(text)
        out = a.out or name
        files = [f"{out}-braille.dat", f"{out}-braille.pdf", f"{out}-braille.png"]
        pathlib.Path(files[0]).write_bytes(to_dat(pages))
        save_pdf(files[1], [cells_to_dots(p) for p in pages], page)
        preview(dots, page).save(files[2])
    except FileNotFoundError as e:
        sys.exit(f"Error: cannot find {e.filename}")
    except UnidentifiedImageError:
        sys.exit(f"Error: {a.file} is not a picture I can read.")
    except Image.DecompressionBombError:
        sys.exit(f"Error: {a.file} is too large. Make it smaller and try again.")
    except (OSError, ValueError) as e:
        sys.exit(f"Error: {e}")
    print("Saved", ", ".join(files))


if __name__ == "__main__":
    main()
