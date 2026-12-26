# Braille Figure Tools

[![tests](https://github.com/OmarAmin103/braille-figure-tools/actions/workflows/tests.yml/badge.svg)](https://github.com/OmarAmin103/braille-figure-tools/actions/workflows/tests.yml)

**Turn a picture or an equation into a page of raised dots**, so a figure can be read by touch. It's free and runs in the browser.

It's a rebuild of my final-year university project. The original was tested on a real braille embosser, the printer that punches raised dots into paper. This rebuild hasn't been printed yet.

### [▶ Try it in your browser](https://omaramin103.github.io/braille-figure-tools/)

Type an equation or add a picture. Your pictures stay on your device.

![The app showing a parabola and a straight line drawn as braille dots, with a written description](media/app.png)

## What it does

| You give it | You get |
|---|---|
| `y = x^2 - 4` | A graph in raised dots, plus a second page in braille that explains it |
| A picture | Dots in one of four styles: outline, line art, solid or shaded |

![A house, a triangle diagram and a bar chart next to their braille dot versions](media/pictures.png)

This is the braille page for the graph above, with the same words in print:

![A page of braille text beside its English version, which names each equation, where it turns and where it crosses the axes](media/explanation.png)

The browser app saves an embosser file (`.dat`), a preview picture, or braille text to copy. The Python version also makes a PDF of both pages.

## What I learned building the original

- **The file format was the hard part.** My first files were plain grids of ones and zeros, and weeks of prints failed. The Index Basic-D V4 embosser needed braille ASCII with exact line and page endings.
- **Thin lines worked better.** I expected thicker lines to be easier to feel. But thinner ones were easier for the student volunteers who read the prints by touch, so I switched to lines one dot wide. They weren't blind readers, so this still needs checking.

## How it works

1. **Simplify the picture.** Find its edges (Canny), wear each drawn line down to a single line (Zhang–Suen), split dark from light (Otsu) or shade it with dots (Floyd–Steinberg).
2. **Fit it to real paper.** Braille dots aren't evenly spaced, so shapes are placed using dot positions in millimetres. That way a circle should keep its shape on paper.
3. **Build the braille cells.** Each cell is two dots wide and three high. In pictures, a dot is raised when enough of a line crosses its patch of paper. In graphs, the dot nearest the curve is raised in each column or row.
4. **Explain it.** The axes are dotted, so they feel different from the curves. Braille labels mark x, y, the scale and each curve. A second page in uncontracted Unified English Braille (UEB) gives each equation, its turning point, where it crosses both axes, where two graphs meet, and the scale.
5. **Write the file.** Braille ASCII, 40 cells by 25 lines. Set the embosser to single-sided, so the text doesn't print on the back of the graph.

## Run it on your computer

```bash
git clone https://github.com/OmarAmin103/braille-figure-tools
cd braille-figure-tools
pip install -r requirements.txt   # Python 3.10 or newer

python -m braille_figures graph "y = x^2 - 4" "y = -0.5x + 3"
python -m braille_figures picture examples/triangle.png --style lines
python -m pytest        # 69 checks (some need Node.js or Chrome)
```

Each run saves three files: `.dat` for the embosser, `.pdf` and `.png`.

| Folder | What's inside |
|---|---|
| `docs/` | The browser app |
| `braille_figures/` | The Python version |
| `examples/` | A drawing to try |
| `tests/` | Checks on the braille codes, the graphs, the file layout and the command line |

One test compares 300 random graphs and their braille pages between the Python and browser versions, dot for dot. Pictures go through the same steps, but browsers resize images in their own way. That moves a few dots in outline, line art and solid pictures, and changes the dot pattern in shaded ones.

## Limits

- Straight lines and quadratics only, on axes from −10 to 10. Brackets have to be multiplied out first.
- A dot can sit up to 2.5 mm from the true curve, which is about 0.2 units.
- Two graphs that run close together merge into one thick line. Print those on separate pages.
- Words and numbers inside a picture don't become braille. Remove them first.
- Busy photos turn into clutter. Simple drawings work best.
- Solid style only keeps dark areas, so pale colours can disappear. Outline keeps them.
- This version hasn't been printed on an embosser yet, so its spacing is checked by calculation only.
- No blind reader or braille professional has checked either version. That is the most important next step.

## How it was made

**The original (2026):** my final-year project at Universiti Teknologi Malaysia, a desktop app. It included getting files to print on the embosser and testing the prints with student volunteers.

**This version (December 2026):** I no longer had the original code to hand, so I rebuilt the tool from the project's specification with Claude, an AI assistant. Claude wrote the code. My part was the original project, whose lessons shaped this design, and deciding what this version should do. The browser app, the braille explanation page, the line art style and the tests are new.

Before publishing, I had this version checked over several rounds by AI reviewers. They found wrong descriptions of small numbers, drawings that came out with doubled lines, and phone layouts that hid the result. All of those are fixed.

**Omar Amin** · [LinkedIn](https://www.linkedin.com/in/omar-amin-990b91358)
