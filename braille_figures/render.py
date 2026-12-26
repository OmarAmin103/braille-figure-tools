"""Preview picture and print-ready PDF."""
import numpy as np
from PIL import Image, ImageDraw

MARGIN = 14


def preview(dots, page, px_per_mm=4):
    w, h = page.size_mm
    s = 3
    k = px_per_mm * s
    im = Image.new("RGB", (int((w + 2 * MARGIN) * k), int((h + 2 * MARGIN) * k)), "#f1e6cb")
    d, r = ImageDraw.Draw(im), 0.8 * k
    for i, j in np.argwhere(dots):
        x, y = (page.x_mm[j] + MARGIN) * k, (page.y_mm[i] + MARGIN) * k
        d.ellipse([x - r + .25 * k, y - r + .3 * k, x + r + .25 * k, y + r + .3 * k], fill="#b7a680")
        d.ellipse([x - r, y - r, x + r, y + r], fill="#5c4a2a")
    return im.resize((im.width // s, im.height // s), Image.LANCZOS)


def save_pdf(path, sheets, page, title="Braille figure"):
    """One PDF page for each dot grid in sheets, at real size."""
    from reportlab.lib.units import mm
    from reportlab.pdfgen.canvas import Canvas
    w, h = page.size_mm
    size = ((w + 2 * MARGIN) * mm, (h + 2 * MARGIN) * mm)
    c = Canvas(str(path), pagesize=size)
    c.setTitle(title)
    for dots in sheets:
        for i, j in np.argwhere(dots):
            c.circle((page.x_mm[j] + MARGIN) * mm, size[1] - (page.y_mm[i] + MARGIN) * mm, 0.75 * mm, stroke=0, fill=1)
        c.showPage()
    c.save()
