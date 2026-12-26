"""Open the app in a real browser. Needs Playwright and Chrome, and is skipped without them."""
import pathlib

import pytest

from braille_figures import Page, describe_page, dots_to_cells, draw_graph, text_pages, to_dat

playwright = pytest.importorskip("playwright.sync_api")
APP = (pathlib.Path(__file__).parents[1] / "docs" / "index.html").as_uri()


@pytest.fixture
def page():
    with playwright.sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome")
        except playwright.Error:
            pytest.skip("needs Chrome")
        page, errors = browser.new_page(), []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(APP)
        yield page
        assert not errors
        browser.close()


def download(page):
    with page.expect_download() as d:
        page.click("#dat")
    return pathlib.Path(d.value.path()).read_bytes()


def test_the_downloaded_file_is_the_one_python_makes(page):
    page.fill("#e1", "y = x^2 - 4x + 3")
    page.fill("#e2", "y = 0.5x")
    equations = [(1, -4, 3), (0, 0.5, 0)]
    want = [dots_to_cells(draw_graph(equations, Page())), *text_pages(describe_page(equations), Page())]
    assert download(page) == to_dat(want)


def test_nothing_can_be_downloaded_from_an_equation_it_cannot_read(page):
    page.fill("#e1", "y = sin(x)")
    assert page.is_disabled("#dat")
    page.wait_for_selector("#err:has-text('straight lines and quadratics')")


def test_every_picture_style_gives_a_page(page):
    page.click("#tabPic")
    for style in ("outline", "lines", "solid", "shaded"):
        page.click(f"[data-v={style}]")
        assert download(page).count(b"\f") == 1
