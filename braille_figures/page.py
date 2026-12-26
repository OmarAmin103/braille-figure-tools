"""Where every dot physically sits on the paper.

Braille dots are not evenly spaced: the gap inside a cell is smaller than the gap between cells.
Working in millimetres keeps shapes in proportion on paper.
"""
from dataclasses import dataclass

import numpy as np

DOT_MM, CELL_MM, LINE_MM = 2.5, 6.0, 10.0


@dataclass(frozen=True)
class Page:
    cells: int = 40   # characters per line
    lines: int = 25   # lines per page

    @property
    def shape(self):
        """Dot rows and dot columns: each cell is 3 dots high and 2 dots wide."""
        return self.lines * 3, self.cells * 2

    @property
    def x_mm(self):
        c = np.arange(self.cells * 2)
        return (c // 2) * CELL_MM + (c % 2) * DOT_MM

    @property
    def y_mm(self):
        r = np.arange(self.lines * 3)
        return (r // 3) * LINE_MM + (r % 3) * DOT_MM

    @property
    def size_mm(self):
        return self.x_mm[-1], self.y_mm[-1]
