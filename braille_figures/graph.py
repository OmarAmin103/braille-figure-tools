"""Straight-line and quadratic equations to touchable graphs with a braille description."""
import math
import re

import numpy as np

from .braille import cells_to_dots, text_to_cells
from .page import Page

_TERM = re.compile(r"([+-]?)([0-9]*\.?[0-9]*)(x\^2|x)?")


def parse_equation(text):
    """'y = 2x^2 - 3x + 1' -> (2.0, -3.0, 1.0). Accepts x² too."""
    if re.search(r"sin|cos|tan|sqrt|log|ln|exp|abs|√", text.lower()):
        raise ValueError("Only straight lines and quadratics work, for example y = x^2 - 4")
    if "/" in text:
        raise ValueError("Write fractions as decimals, for example y = 0.5x + 3")
    if re.search(r"[(){}\[\]]", re.sub(r"^\s*f\(x\)", "", text.lower())):
        raise ValueError("Brackets aren't supported yet. Multiply them out first, for example y = x^2 - 4x + 4")
    if re.search(r"[\dx²]\s+[\dx]", text.lower()):
        raise ValueError(f"cannot read '{text}'. Put + or - between the parts")
    s = re.sub(r"[*\s]", "", text.lower().replace("²", "^2").replace("−", "-").replace("–", "-"))
    s = re.sub(r"^(y|f\(x\))=", "", s)
    if not s:
        raise ValueError("type an equation, for example y = 2x + 1")
    coef, pos = {"x^2": 0.0, "x": 0.0, None: 0.0}, 0
    while pos < len(s):
        m = _TERM.match(s, pos)
        sign, number, power = m.groups()
        if m.end() == pos or (not number and not power) or number == "." or (pos and not sign):
            raise ValueError(f"cannot read '{text}'. Try something like y = 2x + 1 or y = x^2 - 4")
        size = float(number) if number else 1.0
        if size and not 0.001 <= size <= 1000:
            raise ValueError("use numbers from 0.001 to 1000")
        coef[power] += -size if sign == "-" else size
        pos = m.end()
    return tuple(math.copysign(_round(v, 4), v) if _round(v, 4) else 0.0 for v in (coef["x^2"], coef["x"], coef[None]))


NAMES = "PQRSTUVW"   # A would be a single dot in braille, easy to mistake for part of a curve
_ZERO = 5e-9   # typed numbers have at most 4 decimals, so a discriminant that isn't zero is at least 1e-8


def _round(v, places):
    return math.floor(abs(v) * 10**places + 0.5 + 1e-9) / 10**places      # the browser version rounds the same way


def _n(v, places=None):
    """A number as text. Small numbers keep more decimals, so 0.001 never turns into 0."""
    places = places or (2 if abs(v) >= 0.1 else 4)
    size = _round(v, places)
    return ("−" if v < 0 and size else "") + f"{size:.{places}f}".rstrip("0").rstrip(".")


def _about(*values):
    """'about ' if any of the values had to be rounded."""
    return "about " if any(abs(abs(v) - _round(v, 2 if abs(v) >= 0.1 else 4)) > 1e-7 for v in values) else ""


def equation_text(eq):
    """(1, 0, -4) -> 'y = x² − 4'"""
    parts = []
    for value, power in zip(eq, ("x²", "x", "")):
        if value or (not power and not any(eq)):
            size = _n(abs(value), 4)
            sign = ("−" if value < 0 else "") if not parts else (" − " if value < 0 else " + ")
            parts.append(sign + ("" if size == "1" and power else size) + power)
    return "y = " + "".join(parts)


def describe(eq, limit=10):
    """The facts a reader needs to check one curve by touch. Points beyond the axes are marked."""
    a, b, c = eq
    if not is_visible(eq, limit):
        return describe(eq, math.inf) + " All of it is off this graph."
    off = lambda *v: " (off this graph)" if max(map(abs, v)) > limit else ""
    at = lambda v, places=None: _about(v) + _n(v, places) + off(v)
    if a:
        vx, vy, disc = -b / (2 * a), c - b * b / (4 * a), b * b - 4 * a * c
        text = f"Curve opens {'up' if a > 0 else 'down'}. Turning point at {_about(vx, vy)}x = {_n(vx)}, y = {_n(vy)}{off(vx, vy)}. "
        if disc > _ZERO:
            r = sorted(((-b - disc**.5) / (2 * a), (-b + disc**.5) / (2 * a)))
            text += f"Crosses the x axis at {at(r[0])} and {at(r[1])}. "
        else:
            text += f"Touches the x axis at {at(vx)}. " if disc >= -_ZERO else "Never crosses the x axis. "
        return text + f"Crosses the y axis at {at(c, 4)}."
    if b:
        return (f"Straight line going {'up' if b > 0 else 'down'}, slope {_n(b, 4)}. "
                f"Crosses the x axis at {at(-c / b)}. Crosses the y axis at {at(c, 4)}.")
    return f"Flat line at y = {_n(c, 4)}." if c else "Flat line along the x axis."


def is_visible(eq, limit=10):
    """Does any part of the curve fall inside the graph?"""
    a, b, c = eq
    if limit == math.inf:
        return True
    x = [-limit, limit] + ([-b / (2 * a)] if a and abs(b / (2 * a)) <= limit else [])
    y = [a * v * v + b * v + c for v in x]
    return min(y) <= limit and max(y) >= -limit


def describe_meeting(first, second, limit=10):
    """Where two graphs cross, which is often the reason to draw them together."""
    a, b, c = (p - q for p, q in zip(first, second))
    disc = b * b - 4 * a * c
    if abs(a) < 1e-9 and abs(b) < 1e-9:
        return "Both equations give the same graph." if abs(c) < 1e-9 else "The graphs never meet."
    if abs(a) < 1e-9:
        xs = [-c / b]
    elif disc > _ZERO:
        xs = sorted(((-b - disc**.5) / (2 * a), (-b + disc**.5) / (2 * a)))
    else:
        xs = [-b / (2 * a)] if disc >= -_ZERO else []
    points = []
    for x in xs:
        y = first[0] * x * x + first[1] * x + first[2]
        points.append(f"at {_about(x, y)}x = {_n(x)}, y = {_n(y)}" + (" (off this graph)" if max(abs(x), abs(y)) > limit else ""))
    return f"The graphs meet {' and '.join(points)}." if points else "The graphs never meet."


def describe_page(equations, limit=10):
    """The text that goes with a graph, on screen and as a second page in braille. One line for each paragraph.

    Two or more graphs are called P, Q and so on, like the labels beside them on the graph.
    """
    lines = []
    for i, eq in enumerate(equations):
        lines += [(f"{NAMES[i]}: " if len(equations) > 1 else "") + equation_text(eq), describe(eq, limit)]
    if len(equations) == 2:
        lines.append(describe_meeting(*equations, limit))
    return "\n".join(lines + [f"Axes run from {_n(-limit)} to {limit}, one tick every 2. "
                              "The axes are dotted lines, with a 10 at the ends marked x and y. The graphs are solid lines."])


def draw_graph(equations, page=Page(), limit=10):
    """At most len(NAMES) curves. Dotted, labelled axes from -limit to limit, a tick every 2 units, and each curve a solid line one dot wide."""
    rows, cols = page.shape
    X, Y = page.x_mm, page.y_mm
    ox, oy = X[-1] / 2, Y[-1] / 2
    scale = min(ox, oy) / limit                      # mm per unit, the same on both axes
    r0, c0 = _nearest(Y, oy), _nearest(X, ox)
    x_of, y_of = (X - X[c0]) / scale, (Y[r0] - Y) / scale
    dots = np.zeros((rows, cols), bool)
    inside_x, inside_y = np.abs(x_of) <= limit + 1e-9, np.abs(y_of) <= limit + 1e-9
    dots[r0, inside_x & (np.arange(cols) % 2 == c0 % 2)] = True      # one dot per cell: 6 mm apart
    dots[inside_y & (np.arange(rows) % 3 != 1), c0] = True           # two dots per cell: 5 mm apart
    dots[r0, c0] = True
    for u in range(-limit + limit % 2, limit + 1, 2):
        if u:
            dots[max(r0 - 1, 0):r0 + 2, _nearest(x_of, u)] = True
            dots[_nearest(y_of, u), max(c0 - 1, 0):c0 + 2] = True
    curves = []
    for a, b, c in equations:
        curve, slope = np.zeros((rows, cols), bool), lambda x: 2 * a * x + b
        for j in np.flatnonzero(inside_x):            # shallow parts: one dot in each column
            y = a * x_of[j]**2 + b * x_of[j] + c
            if abs(slope(x_of[j])) <= 1 and abs(y) <= limit:
                curve[_nearest(y_of, y), j] = True
        for i in np.flatnonzero(inside_y):            # steep parts: one dot in each row
            for x in _solve(a, b, c - y_of[i]):
                if abs(slope(x)) > 1 and abs(x) <= limit:
                    curve[i, _nearest(x_of, x)] = True
        curves.append(curve)
        dots |= curve
    _add_labels(dots, curves, r0, c0, _nearest(y_of, limit), _nearest(x_of, limit), str(limit))
    return dots


def _add_labels(dots, curves, r0, c0, top, right, number):
    """x, y and the scale at the positive ends of the axes, and P, Q, ... beside the curves if there is more than one."""
    busy = np.any([np.zeros_like(dots), *curves], axis=0)       # the axes may be close to a label, curves may not
    line, col, top, end = r0 // 3, c0 // 2, top // 3, right // 2
    size = len(text_to_cells(number))
    _label(dots, busy, "y", [(top + i, col + s) for i in (0, 1, 2) for s in (2, -2, 3, -3)])
    _label(dots, busy, number, [(top + i, col + s) for i in (0, 1, 2) for s in (-1 - size, 2, -2 - size, 3)])
    _label(dots, busy, "x", [(line + s, end - i) for i in (0, 1, 2) for s in (-1, 1)])
    _label(dots, busy, number, [(line + s, end - size + 1 - i) for i in (0, 1, 2, 3) for s in (1, -1)])
    for k, curve in enumerate(curves if len(curves) > 1 else []):
        at = sorted(zip(*np.nonzero(curve)), key=lambda p: (-max(abs(int(p[0]) - r0), abs(int(p[1]) - c0)), -p[1], p[0]))
        spots = [(i // 3 + down, j // 2 + across) for i, j in at for down, across in ((0, 2), (0, -3), (-1, 1), (1, 1), (-1, -2), (1, -2))]
        others = np.any([np.zeros_like(dots), *(c for c in curves if c is not curve)], axis=0)
        _label(dots, dots.copy(), NAMES[k], spots, others)


def _label(dots, busy, text, spots, others=None):
    """Write a label in the first spot with a clear cell on each side, and add it to the dots that later labels avoid."""
    cells = text_to_cells(text)
    lines, width = dots.shape[0] // 3, dots.shape[1] // 2
    near = lambda grid, i, j, up, side: grid[max(0, i - up) * 3:(i + up + 1) * 3, max(0, j - side) * 2:(j + len(cells) + side) * 2].any()
    for strict in (True, False):
        for i, j in spots:
            if not (0 <= i < lines and 0 <= j and j + len(cells) <= width):
                continue
            if others is None:
                blocked = near(busy, i, j, 1, 1) if strict else near(busy, i, j, 0, 0)
            else:
                blocked = near(busy, i, j, 0, 1) or strict and near(others, i, j, 1, 3)
            if not blocked:
                new = cells_to_dots([cells])
                dots[i * 3:i * 3 + 3, j * 2:(j + len(cells)) * 2] |= new
                busy[i * 3:i * 3 + 3, j * 2:(j + len(cells)) * 2] |= new
                return


def _nearest(values, target):
    """Index of the closest value. Ties go to the first one, with a margin so rounding can't change the answer."""
    gap = np.abs(values - target)
    return int(np.flatnonzero(gap <= gap.min() + 1e-9)[0])


def _solve(a, b, c):
    if not a:
        return [-c / b] if b else []
    disc = b * b - 4 * a * c
    return [] if disc < 0 else [(-b - disc**.5) / (2 * a), (-b + disc**.5) / (2 * a)]
