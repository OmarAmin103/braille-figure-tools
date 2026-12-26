"""Pictures to dots: outline (Canny edges), line art (Zhang-Suen thinning), solid (Otsu threshold) or shaded (dither)."""
import cv2
import numpy as np

from .page import Page

CROSSING_MM = 1.2   # how much line must cross a dot's patch of paper to raise it, so clipped corners don't
STYLES = ("outline", "lines", "solid", "shaded")


def _edges(centres):
    """Edges of the patch of paper that belongs to each dot."""
    mid = (centres[1:] + centres[:-1]) / 2
    return np.concatenate([[centres[0] - 1.25], mid, [centres[-1] + 1.25]])


def picture_to_dots(gray, page=Page(), style="outline", detail=0.5, invert=False, px_per_mm=4):
    """Convert an 8-bit grayscale picture to a dot grid that fills as much of the page as fits."""
    if style not in STYLES:
        raise ValueError(f"style must be one of {STYLES}")
    gray = np.asarray(gray, dtype=np.uint8)
    if invert:
        gray = 255 - gray
    ye, xe = _edges(page.y_mm), _edges(page.x_mm)
    W, H = int((xe[-1] - xe[0]) * px_per_mm), int((ye[-1] - ye[0]) * px_per_mm)
    s = min(W / gray.shape[1], H / gray.shape[0])
    w, h = max(1, round(gray.shape[1] * s)), max(1, round(gray.shape[0] * s))
    small = cv2.resize(gray, (w, h), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    sheet = np.full((H, W), 255, np.uint8)
    top, left = (H - h) // 2, (W - w) // 2
    sheet[top:top + h, left:left + w] = small
    rows = ((ye - ye[0]) * px_per_mm).round().astype(int)
    cols = ((xe - xe[0]) * px_per_mm).round().astype(int)

    if style == "shaded":
        return _dither(_block(sheet.astype(float), rows, cols, np.mean))
    smooth = cv2.GaussianBlur(sheet, (0, 0), px_per_mm * 0.6)
    if style in ("lines", "solid"):
        level, _ = cv2.threshold(smooth, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        dark = smooth <= level
        lines = _block(_thin(dark).astype(float), rows, cols, np.sum) >= CROSSING_MM * px_per_mm
        if style == "lines":
            return lines
        return lines | (_block(dark.astype(float), rows, cols, np.mean) >= 0.5)   # so thin strokes never vanish
    high = 30 + (1 - detail) * 170
    lines = cv2.Canny(smooth, high * 0.4, high) > 0
    return _block(lines.astype(float), rows, cols, np.sum) >= CROSSING_MM * px_per_mm


def _thin(mask):
    """Zhang-Suen thinning: wear every stroke down to a line one pixel wide. Only pixels near a change are checked."""
    a = np.pad(mask, 1).astype(np.uint8)
    f, w = a.ravel(), a.shape[1]
    around = np.array([-w, 1 - w, 1, w + 1, w, w - 1, -1, -w - 1])       # clockwise from north
    ink = np.flatnonzero(f)
    active, checked, second = ink[f[ink[:, None] + around].min(axis=1) == 0], np.zeros(f.size, np.uint8), False
    while active.size:
        p = f[active[:, None] + around]
        n, e, s, west = p[:, 0], p[:, 2], p[:, 4], p[:, 6]
        count, steps = p.sum(axis=1), ((p == 0) & (np.roll(p, -1, axis=1) == 1)).sum(axis=1)
        side = (n * e * west == 0) & (n * s * west == 0) if second else (n * e * s == 0) & (e * s * west == 0)
        remove = (count >= 2) & (count <= 6) & (steps == 1) & side
        gone, stay = active[remove], active[~remove]
        f[gone] = 0
        checked[stay] += 1
        near = np.unique(gone[:, None] + around)
        near = near[f[near] == 1]
        checked[near] = 0
        active = np.union1d(stay[checked[stay] < 2], near)
        second = not second
    return a[1:-1, 1:-1]


def _block(a, rows, cols, how):
    return np.array([[how(a[r0:max(r1, r0 + 1), c0:max(c1, c0 + 1)]) for c0, c1 in zip(cols, cols[1:])]
                     for r0, r1 in zip(rows, rows[1:])])


def _dither(a):
    a, out = a.copy(), np.zeros(a.shape, bool)
    rows, cols = a.shape
    for r in range(rows):
        for c in range(cols):
            out[r, c] = a[r, c] < 128
            err = a[r, c] - (0 if out[r, c] else 255)
            for dr, dc, f in ((0, 1, 7), (1, -1, 3), (1, 0, 5), (1, 1, 1)):
                if r + dr < rows and 0 <= c + dc < cols:
                    a[r + dr, c + dc] += err * f / 16
    return out
