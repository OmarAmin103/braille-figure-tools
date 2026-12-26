import json
import math
import pathlib
import shutil
import subprocess

import cv2
import numpy as np
import pytest

from PIL import Image, ImageDraw

from braille_figures import (Page, cells_to_dots, describe, describe_meeting, describe_page, dots_to_cells, draw_graph, equation_text, is_visible,
                             parse_equation, picture_to_dots, text_pages, text_to_cells, to_ascii, to_dat, to_unicode)
from braille_figures.__main__ import load_gray, main
from braille_figures.braille import ASCII

ROOT = pathlib.Path(__file__).parents[1]


def test_braille_ascii_covers_all_64_patterns_once():
    assert len(ASCII) == 64 and set(ASCII) == {chr(c) for c in range(0x20, 0x60)}


def test_every_pattern_round_trips_from_dots_to_cell():
    for v in range(64):
        dots = np.array([[v >> (r + 3 * c) & 1 for c in range(2)] for r in range(3)])
        assert dots_to_cells(dots)[0, 0] == v
        assert (cells_to_dots([[v]]) == dots).all()


def test_text_uses_number_capital_and_letter_signs():
    assert to_unicode([text_to_cells("Ab 12")]) == ["⠠⠁⠃⠀⠼⠁⠃"]
    assert to_ascii([text_to_cells("x = -3.5")])[0].startswith("X \"7 ")
    assert to_unicode([text_to_cells("2a")]) == ["⠼⠃⠰⠁"]


def test_embosser_file_layout():
    page = Page(40, 25)
    data = to_dat([dots_to_cells(draw_graph([(1, 0, -4)], page))] * 2)
    pages = data.split(b"\f")
    assert len(pages) == 3 and pages[-1] == b""
    lines = pages[0].split(b"\r\n")
    assert len(lines) == 26 and all(len(x) == 40 for x in lines[:-1])
    assert all(0x20 <= c <= 0x5F for x in lines for c in x)


@pytest.mark.parametrize("text, want", [("y = 2x + 1", (0, 2, 1)), ("y = x^2 - 4", (1, 0, -4)), ("y=-x²+3x", (-1, 3, 0)),
                                        ("-0.5x^2 - x + 2.5", (-0.5, -1, 2.5)), ("y = 7", (0, 0, 7)), ("y = 2x – 1", (0, 2, -1)), ("y = 1 + x + x", (0, 2, 1))])
def test_equations_that_should_parse(text, want):
    assert parse_equation(text) == want


@pytest.mark.parametrize("text", ["", "y =", "y = banana", "y = x^3", "y = 2 3 x", "y = 2x +", "y = (x-2)^2", "y = 0.0001x", "y = 5000", "y = sin(x)", "y = 1/x", "y = ２x"])
def test_equations_that_should_be_refused(text):
    with pytest.raises(ValueError):
        parse_equation(text)


def test_graph_points_are_as_close_to_the_curve_as_the_dots_allow():
    page = Page()
    X, Y = page.x_mm, page.y_mm
    axes = draw_graph([], page)
    curve = draw_graph([(0, 0.5, 2)], page) & ~axes
    scale = min(X[-1], Y[-1]) / 2 / 10
    r0, c0 = np.abs(Y - Y[-1] / 2).argmin(), np.abs(X - X[-1] / 2).argmin()
    for i, j in np.argwhere(curve):
        assert abs((Y[r0] - Y[i]) - (0.5 * (X[j] - X[c0]) + 2 * scale)) <= 2.51   # half the widest gap between dots
    assert curve.sum() > 60


def test_descriptions():
    assert describe((1, -4, 3)) == ("Curve opens up. Turning point at x = 2, y = −1. Crosses the x axis at 1 and 3. "
                                    "Crosses the y axis at 3.")
    assert "Never crosses the x axis." in describe((1, 0, 4))
    assert "Touches the x axis at 1." in describe((1, -2, 1))


def test_perfect_squares_always_touch_the_axis():
    for k in range(1, 26):
        for r in range(-40, 41):
            p, q = k / 10 * 2, r / 10                                       # y = (p x + q)²
            assert "Touches the x axis" in describe(tuple(round(v, 4) for v in (p * p, 2 * p * q, q * q)), math.inf)
    assert "Touches the x axis at about 1.38." in describe((36, -99.6, 68.89))


@pytest.mark.parametrize("pair, want", [
    (((1, 0, -4), (0, 1, 2)), "The graphs meet at x = −2, y = 0 and at x = 3, y = 5."), (((0, 1, 1), (0, -1, 3)), "The graphs meet at x = 1, y = 2."),
    (((0, 2, 1), (0, 2, 3)), "The graphs never meet."), (((0, 2, 1), (0, 2, 1)), "Both equations give the same graph."),
    (((1, 0, 0), (0, 2, -1)), "The graphs meet at x = 1, y = 1."), (((0, 1, 0), (0, 0.5, 20)), "The graphs meet at x = 40, y = 40 (off this graph).")])
def test_two_graphs_say_where_they_meet(pair, want):
    assert describe_meeting(*pair) == want and want in describe_page(pair)


def test_rounded_points_say_about():
    assert "Crosses the x axis at about −1.41 and about 1.41." in describe((1, 0, -2)) and "about" not in describe((1, 0, -4))


def test_small_numbers_are_not_rounded_away():
    assert equation_text((0, 0.001, 0)) == "y = 0.001x" and "slope 0.001." in describe((0, 0.001, 0))


def test_points_beyond_the_axes_are_marked():
    assert "Crosses the x axis at −50 (off this graph). Crosses the y axis at 5." in describe((0, 0.1, 5))
    assert describe((0, 0, 50)) == "Flat line at y = 50. All of it is off this graph."


def test_a_circle_stays_round_on_paper():
    img = np.full((400, 400), 255, np.uint8)
    cv2.circle(img, (200, 200), 150, 0, -1)
    page = Page()
    rows, cols = np.nonzero(picture_to_dots(img, page, "outline"))
    width, height = np.ptp(page.x_mm[cols]), np.ptp(page.y_mm[rows])
    assert abs(width - height) <= 4


def test_picture_styles():
    img = np.full((200, 200), 255, np.uint8)
    img[60:140, 60:140] = 0
    assert picture_to_dots(img, style="solid").sum() > picture_to_dots(img, style="outline").sum() > 20
    grey = np.full((200, 200), 128, np.uint8)
    share = picture_to_dots(grey, style="shaded").mean()
    assert 0.3 < share < 0.6
    assert picture_to_dots(np.full((50, 50), 255, np.uint8), style="shaded").sum() == 0


@pytest.mark.parametrize("stroke", [3, 6, 10, 16])
def test_line_art_keeps_each_line_single_and_complete(stroke):
    img = np.full((600, 800), 255, np.uint8)
    cv2.rectangle(img, (100, 100), (700, 500), 0, stroke)
    dots = picture_to_dots(img, style="lines")
    middle_row, middle_col = dots[dots.shape[0] // 2], dots[:, dots.shape[1] // 2]
    assert middle_row.sum() == 2 and middle_col.sum() == 2                    # one dot where each side is crossed
    rows, cols = np.nonzero(dots)
    assert dots[rows.min(), cols.min():cols.max() + 1].all() and dots[rows.max(), cols.min():cols.max() + 1].all()
    solid = picture_to_dots(img, style="solid")
    assert (solid | ~dots).all()                                              # thin strokes survive in solid style too


def test_axes_are_dotted_so_they_feel_different_from_a_curve():
    page = Page()
    axis_only, with_line = draw_graph([], page), draw_graph([(0, 0, 0)], page)
    assert with_line.sum() > axis_only.sum() + 25


def test_the_page_text_gives_the_scale_and_warns_about_hidden_curves():
    lines = describe_page([(1, 0, -4), (1, 0, 20)]).split("\n")
    assert lines[0] == "P: y = x² − 4" and lines[1].startswith("Curve opens up")
    assert lines[3].endswith("All of it is off this graph.") and lines[-1].startswith("Axes run from −10 to 10, one tick every 2.")
    assert is_visible((1, 0, 10)) and not is_visible((0, 0, 50)) and not is_visible((0, 1, 30))


def test_two_curves_are_labelled_and_named_the_same_on_both_pages():
    for pair in [((1, 0, -4), (0, -0.5, 3)), ((0, 2, 1), (0, 2, 3)), ((0, 1, 0), (0, -1, 0)), ((0, 0, 1), (0, 0, 9))]:
        sheet, text = "".join(to_unicode(dots_to_cells(draw_graph(pair, Page())))), describe_page(pair)
        for name, eq in zip("PQ", pair):
            assert to_unicode([text_to_cells(name)])[0] in sheet and f"{name}: {equation_text(eq)}" in text
    assert "⠠⠏" not in "".join(to_unicode(dots_to_cells(draw_graph([(1, 0, -4)], Page()))))


def test_the_axes_are_labelled_on_clear_paper():
    page = Page()
    x, y = to_unicode([text_to_cells("x")])[0], to_unicode([text_to_cells("y")])[0]
    for eq in [(1, 0, -4), (0, 1, 0), (0, 0, 0), (0, 20, 0), (0, -0.05, -1), (3, 0, 1)]:
        sheet = to_unicode(dots_to_cells(draw_graph([eq], page)))
        assert y in "".join(line[16:23] for line in sheet[:3]), eq
        assert x in "".join(line[36:] for line in (sheet[11], sheet[13])), eq


@pytest.mark.parametrize("eq, want", [((1, 0, -4), "y = x² − 4"), ((-0.5, -1, 2.5), "y = −0.5x² − x + 2.5"), ((0, 0, 0), "y = 0"), ((0, -3, 0), "y = −3x")])
def test_equations_are_written_back_correctly(eq, want):
    assert equation_text(eq) == want
    assert parse_equation(want) == eq


def test_long_text_flows_onto_more_pages_without_losing_words():
    page, text = Page(20, 5), " ".join(["curve"] * 60)
    joined = " ".join(row.strip() for sheet in text_pages(text, page) for row in to_ascii(sheet))
    assert joined.split().count("CURVE") == 60


def test_the_braille_page_starts_each_equation_on_its_own_unbroken_line():
    equations = [(1, -4, 3), (-0.25, 1.5, 7.75)]
    rows = [row.strip() for sheet in text_pages(describe_page(equations), Page()) for row in to_ascii(sheet)]
    assert rows[0] == ",GRAPH DESCRIPTION" and rows[1] == ""
    for eq in equations:
        assert "".join(to_ascii([text_to_cells(f"{'P' if eq is equations[0] else 'Q'}: {equation_text(eq)}")])) in rows


def test_transparent_pictures_get_a_white_background(tmp_path):
    im = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([100, 100, 200, 200], fill=(0, 0, 0, 255))
    im.save(tmp_path / "logo.png")
    assert picture_to_dots(load_gray(tmp_path / "logo.png"), style="solid").mean() < 0.2


def test_a_white_logo_on_a_clear_background_shows_up(tmp_path):
    im = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([100, 100, 200, 200], fill=(255, 255, 255, 255))
    im.save(tmp_path / "white.png")
    assert 0.02 < picture_to_dots(load_gray(tmp_path / "white.png"), style="solid").mean() < 0.2


def test_16_bit_pictures_match_8_bit_ones(tmp_path):
    a = np.full((200, 200), 255, np.uint8)
    a[60:140, 60:140] = 40
    Image.fromarray(a).save(tmp_path / "8.png")
    Image.fromarray(a.astype(np.uint16) * 257).save(tmp_path / "16.png")
    assert (load_gray(tmp_path / "8.png") == load_gray(tmp_path / "16.png")).all()


def test_command_line_never_overwrites_the_picture(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Image.new("L", (60, 60), 0).save("photo.png")
    before = pathlib.Path("photo.png").read_bytes()
    main(["picture", "photo.png", "--style", "solid", "--out", "photo"])
    assert pathlib.Path("photo.png").read_bytes() == before
    assert {p.name for p in tmp_path.iterdir()} == {"photo.png", "photo-braille.dat", "photo-braille.pdf", "photo-braille.png"}


@pytest.mark.parametrize("args", [["picture", "missing.png"], ["graph", "y = banana"], ["graph", "y = x", "--cells", "2"], ["graph", "y = x", "--lines", "5"], ["graph", *["y = x"] * 9], ["picture", "notes.txt"],
                                  ["picture", "huge.png"], ["picture", "small.png", "--detail", "-0.5"]])
def test_command_line_mistakes_get_one_clear_line(args, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    pathlib.Path("notes.txt").write_text("hello")
    Image.new("1", (14000, 14000)).save("huge.png")
    Image.new("L", (60, 60), 0).save("small.png")
    with pytest.raises(SystemExit) as stop:
        main(args)
    assert str(stop.value).startswith("Error: ")


def test_command_line_accepts_a_leading_minus(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    main(["graph", "-x^2 + 4"])
    assert "y = −x² + 4" in capsys.readouterr().out


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_browser_version_matches_python_on_300_random_graphs():
    rng = np.random.default_rng(7)
    eqs = [[round(float(v), 2) for v in rng.uniform(-3, 3, 3) * (rng.random() < .6, 1, 3)] for _ in range(300)]
    pairs = [[e] for e in eqs] + [list(p) for p in zip(eqs, eqs[1:])]
    js = """const B = require("./docs/braille.js"), p = B.page(40, 25), eqs = JSON.parse(require("fs").readFileSync(0));
    console.log(JSON.stringify(eqs.map(e => [B.toAscii(B.cellsOf(B.graph(e, p))), B.describePage(e), B.textPages(B.describePage(e), p).map(B.toAscii)])));"""
    got = json.loads(subprocess.run(["node", "-e", js], cwd=ROOT, input=json.dumps(pairs), capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    page = Page()
    for e, (graph, text, pages) in zip(pairs, got):
        assert graph == to_ascii(dots_to_cells(draw_graph(e, page))), e
        assert text == describe_page(e)
        assert pages == [to_ascii(sheet) for sheet in text_pages(text, page)]


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_browser_pictures_match_python_when_no_resizing_is_needed():
    size = json.loads(subprocess.check_output(["node", "-p", 'JSON.stringify(require("./docs/braille.js").sheetSize(require("./docs/braille.js").page(40, 25)))'], cwd=ROOT))
    sheet = np.full((size["h"], size["w"]), 255, np.uint8)
    cv2.circle(sheet, (300, 300), 180, 90, -1)
    cv2.polylines(sheet, [np.array([[500, 850], [880, 850], [650, 420]])], True, 0, 11)
    js = """const B = require("./docs/braille.js"), p = B.page(40, 25), a = Float32Array.from(require("fs").readFileSync(0));
    console.log(JSON.stringify(["outline", "lines", "solid", "shaded"].map(s => B.picture(a, p, s).map(r => [...r]))));"""
    got = json.loads(subprocess.run(["node", "-e", js], cwd=ROOT, input=sheet.tobytes(), capture_output=True, check=True).stdout)
    for style, browser in zip(("outline", "lines", "solid", "shaded"), got):
        python = picture_to_dots(sheet, style=style)
        assert python.sum() > 100 and (python != np.array(browser, bool)).sum() <= 0.03 * python.sum(), style
