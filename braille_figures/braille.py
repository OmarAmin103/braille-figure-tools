"""Braille cells, braille ASCII, embosser files and uncontracted Unified English Braille (UEB) text."""
import re

import numpy as np

# Braille ASCII, ordered by dot pattern: dot 1 = 1, dot 2 = 2, dot 3 = 4, dot 4 = 8, dot 5 = 16, dot 6 = 32.
ASCII = " A1B'K2L@CIF/MSP\"E3H9O6R^DJG>NTQ,*5<-U8V.%[$+X!&;:4\\0Z7(_?W]#Y)="


def cell(*dots):
    return sum(1 << (d - 1) for d in dots)


LETTERS = {ch: ASCII.index(ch.upper()) for ch in "abcdefghijklmnopqrstuvwxyz"}
DIGITS = dict(zip("1234567890", "abcdefghij"))
NUMBER, CAPITAL, LETTER_SIGN = cell(3, 4, 5, 6), cell(6), cell(5, 6)
SYMBOLS = {" ": [0], "~": [0], ",": [cell(2)], ".": [cell(2, 5, 6)], ":": [cell(2, 5)], "-": [cell(3, 6)],
           "+": [cell(5), cell(2, 3, 5)], "−": [cell(5), cell(3, 6)], "=": [cell(5), cell(2, 3, 5, 6)],
           "(": [cell(5), cell(1, 2, 6)], ")": [cell(5), cell(3, 4, 5)], "²": [cell(3, 5), NUMBER, LETTERS["b"]]}


def dots_to_cells(dots):
    """Group a dot grid (3 rows x 2 columns per cell) into 6-bit braille cells."""
    d = np.asarray(dots, dtype=bool)
    rows, cols = d.shape
    if rows % 3 or cols % 2:
        raise ValueError("the dot grid must be a whole number of cells")
    b = d.reshape(rows // 3, 3, cols // 2, 2).transpose(0, 2, 3, 1).reshape(rows // 3, cols // 2, 6)
    return (b * (1 << np.arange(6))).sum(axis=2)


def cells_to_dots(cells):
    """The reverse of dots_to_cells."""
    c = np.asarray(cells, dtype=int)
    b = c[:, :, None] >> np.arange(6) & 1
    return b.reshape(*c.shape, 2, 3).transpose(0, 3, 1, 2).reshape(c.shape[0] * 3, c.shape[1] * 2).astype(bool)


def text_to_cells(text):
    """Uncontracted (letter by letter) UEB with number, capital and grade 1 signs."""
    out, in_number = [], False
    for ch in text:
        low = ch.lower()
        if ch in DIGITS:
            if not in_number:
                out.append(NUMBER)
            out.append(LETTERS[DIGITS[ch]])
            in_number = True
        elif ch == "." and in_number:
            out.append(cell(2, 5, 6))
        elif low in LETTERS:
            if in_number and low <= "j":
                out.append(LETTER_SIGN)
            if ch.isupper():
                out.append(CAPITAL)
            out.append(LETTERS[low])
            in_number = False
        elif ch in SYMBOLS:
            out.extend(SYMBOLS[ch])
            in_number = False
        else:
            raise ValueError(f"no braille for {ch!r}")
    return out


def text_pages(text, page, title="Graph description"):
    """Set text as braille pages: a centred title, a blank line, then each line of text with later lines indented.

    Braille needs extra cells for signs, so lines are wrapped by cells, not letters. An equation is only broken
    if it is longer than a whole line.
    """
    head = text_to_cells(title)
    rows = [[0] * ((page.cells - len(head)) // 2) + head, []]
    for paragraph in text.split("\n"):
        line = []
        for word in _words(paragraph, page.cells - 2):
            if line and len(line) + 1 + len(word) > page.cells:
                rows.append(line)
                line = [0, 0] + word
            else:
                line = line + [0] + word if line else word
        rows.append(line)
    pages = []
    for start in range(0, len(rows), page.lines):
        sheet = np.zeros((page.lines, page.cells), int)
        for i, row in enumerate(rows[start:start + page.lines]):
            sheet[i, :len(row)] = row
        pages.append(sheet)
    return pages


def _words(text, longest):
    for word in re.sub(r" ([=+−]) ", r"~\1~", text).split():
        whole = text_to_cells(word)
        yield from [whole] if len(whole) <= longest else map(text_to_cells, word.split("~"))


def to_ascii(cells):
    return ["".join(ASCII[c] for c in row) for row in cells]


def to_unicode(cells):
    return ["".join(chr(0x2800 + int(c)) for c in row) for row in cells]


def to_dat(pages):
    """Embosser file: braille ASCII, CR LF after each line and a form feed after each page."""
    return "".join("".join(line + "\r\n" for line in to_ascii(p)) + "\f" for p in pages).encode("ascii")
