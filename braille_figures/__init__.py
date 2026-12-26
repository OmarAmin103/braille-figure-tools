"""Turn pictures and equations into braille graphics that an embosser can print."""
from .braille import cells_to_dots, dots_to_cells, text_pages, text_to_cells, to_ascii, to_dat, to_unicode
from .graph import describe, describe_meeting, describe_page, draw_graph, equation_text, is_visible, parse_equation
from .image import STYLES, picture_to_dots
from .page import Page

__all__ = ["Page", "STYLES", "cells_to_dots", "describe", "describe_meeting", "describe_page", "dots_to_cells", "draw_graph", "equation_text", "is_visible",
           "parse_equation", "picture_to_dots", "text_pages", "text_to_cells", "to_ascii", "to_dat", "to_unicode"]
