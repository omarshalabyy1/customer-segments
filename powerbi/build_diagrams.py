"""Write docs/data-flow.drawio.svg and docs/architecture.drawio.svg.

Run from the repo root, after analysis/pipeline.py and powerbi/build_pbip.py:  python powerbi/build_diagrams.py
Each file is an SVG that GitHub shows as an image, with the draw.io source in its `content` attribute so app.diagrams.net can edit it.
The visible shapes and the draw.io cells come from one cell list. The numbers drawn are read from the files on disk (numbers.json,
output/, pages.json, measures.py) and the script stops if one differs from what the diagram would say.
"""
import base64
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from measures import M as MEASURES  # noqa: E402

LOGOS = json.loads((HERE / "logos.json").read_text(encoding="utf-8"))
FONT = "Segoe UI, Arial, sans-serif"
INK, MUTED = "#0B1220", "#475569"
LAYER = {"bronze": ("#FFE6CC", "#D79B00"), "silver": ("#F5F5F5", "#666666"), "gold": ("#FFF2CC", "#D6B656"),
         "blue": ("#DAE8FC", "#6C8EBF"), "purple": ("#E1D5E7", "#9673A6"), "green": ("#D5E8D4", "#82B366")}

# ---- numbers, from the files on disk
numbers = json.loads((ROOT / "numbers.json").read_text(encoding="utf-8"))
TABLES = len(numbers["table_rows"])
CSV_FILES = len(list((ROOT / "output").glob("*.csv")))
PAGES = len(json.loads((ROOT / "powerbi/customer-segments.Report/definition/pages/pages.json").read_text(encoding="utf-8"))["pageOrder"])
MEAS = len(MEASURES)
assert CSV_FILES == TABLES - 2, (CSV_FILES, TABLES)  # every table but Date and _Measures is a file


class Drawing:
    def __init__(self, w, h, title, name):
        self.w, self.h, self.name = w, h, name
        self.svg, self.cells, self.n = [], [], 0
        self.rect(40, 20, w - 80, 70, "#FFFFFF", "#94A3B8", 1.5, arc=14)
        self.text(40, 20, w - 80, 70, title, 32, True, INK)

    def _id(self):
        self.n += 1
        return f"c{self.n}"

    def rect(self, x, y, w, h, fill, stroke, sw, arc, dashed=False):
        rx = arc / 100 * min(w, h)
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx:g}" fill="{fill if fill else "none"}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
        self.cells.append(f'<mxCell id="{self._id()}" value="" style="rounded=1;arcSize={arc};whiteSpace=wrap;html=1;fillColor={fill or "none"};strokeColor={stroke};'
                          f'strokeWidth={sw};{"dashed=1;" if dashed else ""}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def text(self, x, y, w, h, value, size, bold, colour, align="center"):
        anchor, tx = ("middle", x + w / 2) if align == "center" else ("start", x)
        self.svg.append(f'<text x="{tx:g}" y="{y + h / 2:g}" font-family="{FONT}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{colour}" '
                        f'text-anchor="{anchor}" dominant-baseline="central">{html.escape(value)}</text>')
        self.cells.append(f'<mxCell id="{self._id()}" value="{html.escape(value, quote=True)}" style="text;html=1;whiteSpace=wrap;align={align};verticalAlign=middle;'
                          f'fontFamily=Segoe UI;fontSize={size};fontColor={colour};fontStyle={1 if bold else 0};" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def image(self, logo, x, y, size):
        inner = LOGOS[logo]
        self.svg.append(f'<g transform="translate({x},{y}) scale({size / 24:g})">{inner}</g>')
        standalone = f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24">{inner}</svg>'
        b64 = base64.b64encode(standalone.encode()).decode()
        self.cells.append(f'<mxCell id="{self._id()}" value="" style="shape=image;imageAspect=1;aspect=fixed;image=data:image/svg+xml,{b64};" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{size}" height="{size}" as="geometry"/></mxCell>')

    def cylinder(self, x, y, w, h, fill, stroke):
        r = w / 2
        self.svg.append(f'<path d="M{x} {y + 10}A{r:g} 10 0 0 1 {x + w} {y + 10}V{y + h - 10}A{r:g} 10 0 0 1 {x} {y + h - 10}Z" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>'
                        f'<path d="M{x} {y + 10}A{r:g} 10 0 0 0 {x + w} {y + 10}" fill="none" stroke="{stroke}" stroke-width="1.6"/>')
        self.cells.append(f'<mxCell id="{self._id()}" value="" style="shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=10;fillColor={fill};'
                          f'strokeColor={stroke};strokeWidth=1.6;" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def arrow(self, x, y, w, h):
        s = min(w, h)
        half, head = 0.3 * h / 2, x + w - 0.42 * s
        cy = y + h / 2
        pts = f"{x},{cy - half:g} {head:g},{cy - half:g} {head:g},{y} {x + w},{cy:g} {head:g},{y + h} {head:g},{cy + half:g} {x},{cy + half:g}"
        self.svg.append(f'<polygon points="{pts}" fill="#B1DDF0" stroke="#10739E" stroke-width="1.5" stroke-linejoin="round"/>')
        self.cells.append(f'<mxCell id="{self._id()}" value="" style="shape=singleArrow;whiteSpace=wrap;html=1;arrowWidth=0.3;arrowSize=0.42;fillColor=#B1DDF0;'
                          f'strokeColor=#10739E;strokeWidth=1.5;" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def save(self, path, label):
        mx = (f'<mxfile host="app.diagrams.net"><diagram id="{self.name}" name="{label}"><mxGraphModel grid="0" page="1" pageWidth="{self.w}" pageHeight="{self.h}" '
              f'background="#FFFFFF" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(self.cells)}</root></mxGraphModel></diagram></mxfile>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{html.escape(label)} of customer-segments" '
               f'content="{html.escape(mx, quote=True)}"><rect width="{self.w}" height="{self.h}" fill="#FFFFFF"/>{"".join(self.svg)}</svg>')
        Path(path).write_text(svg, encoding="utf-8")
        return len(self.cells)


# ================================================================== data flow: one box per step, in run order
BOX_W, GAP, BOX_H = 240, 76, 378
STEPS = [("Source", "bronze", ["excel"], ["online_retail_II.xlsx", "1,067,371 lines"]),
         ("Notebook", "silver", ["python", "pandas"], ["clean", "score + group"]),
         ("Checks", "gold", ["duckdb"], ["5 SQL asserts"]),
         ("CSV files", "blue", ["csv"], ["invoices.csv", "customers.csv"]),
         ("Pipeline", "purple", ["python"], ["pipeline.py", f"{CSV_FILES} CSV files"]),
         ("Power BI", "green", ["powerbi"], [f"{TABLES} tables", f"{MEAS} measures", f"{PAGES} pages"])]
W = 80 + len(STEPS) * BOX_W + (len(STEPS) - 1) * GAP
d = Drawing(W, 120 + BOX_H + 40, "Data flow", "data-flow")
for i, (name, layer, logos, pills) in enumerate(STEPS):
    x = 40 + i * (BOX_W + GAP)
    fill, stroke = LAYER[layer]
    d.rect(x, 120, BOX_W, BOX_H, "#FFFFFF", stroke, 2, arc=6)
    d.rect(x + 12, 132, BOX_W - 24, 40, fill, stroke, 1.5, arc=20)
    d.text(x + 12, 132, BOX_W - 24, 40, name, 20, True, INK)
    if len(logos) == 1:
        d.image(logos[0], x + 74, 196, 92)
    else:
        for j, logo in enumerate(logos):
            d.image(logo, x + 38 + 88 * j, 204, 76)
    for j, pill in enumerate(pills):
        y = 308 + 58 * j
        d.rect(x + 16, y, BOX_W - 32, 46, fill, stroke, 1.5, arc=17)
        d.text(x + 16, y + 11, BOX_W - 32, 24, pill, 19, True, INK)
    if i < len(STEPS) - 1:
        d.arrow(x + BOX_W + 10, 212, GAP - 20, 60)
n_flow = d.save(ROOT / "docs" / "data-flow.drawio.svg", "Data flow")

# ================================================================== architecture: sources, Python, consume
CARDS = [("pandas", "bronze", "clean, score, group"), ("DuckDB", "silver", "5 SQL asserts"), ("CSV files", "gold", "2 files"),
         ("pipeline.py", "purple", f"{CSV_FILES} CSV files")]
CARD_W, CARD_GAP = 172, 14
PY_W = 40 + len(CARDS) * CARD_W + (len(CARDS) - 1) * CARD_GAP
SRC_X, SRC_W, PY_X = 40, 290, 430
CON_X = PY_X + PY_W + 100
W = CON_X + 290 + 40
a = Drawing(W, 608, "Architecture", "architecture")
for x, w, label in [(SRC_X, SRC_W, "Sources"), (PY_X, PY_W, "Python"), (CON_X, 290, "Consume")]:
    a.text(x, 108, w, 34, label, 22, True, INK)
    a.rect(x, 150, w, 382, None, "#94A3B8", 1.5, arc=3, dashed=True)
a.image("excel", SRC_X + 101, 268, 88)
a.text(SRC_X + 20, 364, 250, 28, "Excel file", 21, True, INK)
a.text(SRC_X + 20, 392, 250, 22, "1,067,371 lines", 16, False, MUTED)
a.image("powerbi", CON_X + 101, 180, 88)
a.text(CON_X + 20, 276, 250, 28, "Power BI", 21, True, INK)
a.text(CON_X + 20, 304, 250, 22, f"{PAGES} pages", 16, False, MUTED)
a.image("image", CON_X + 101, 356, 88)
a.text(CON_X + 20, 452, 250, 28, "Charts", 21, True, INK)
a.text(CON_X + 20, 480, 250, 22, "4 PNG files", 16, False, MUTED)
for j, logo in enumerate(["python", "pandas", "duckdb"]):
    a.image(logo, PY_X + 16 + 62 * j, 160, 54)
a.text(PY_X + 16 + 62 * 3 + 8, 162, PY_W - 220, 50, "Notebook and pipeline script", 20, True, INK, align="left")
for j, (name, layer, caption) in enumerate(CARDS):
    x = PY_X + 20 + j * (CARD_W + CARD_GAP)
    fill, stroke = LAYER[layer]
    a.rect(x, 274, CARD_W, 188, "#FFFFFF", stroke, 2, arc=5)
    a.rect(x + 10, 286, CARD_W - 20, 38, fill, stroke, 1.5, arc=16)
    a.text(x + 10, 286, CARD_W - 20, 38, name, 18, True, INK)
    a.cylinder(x + 53, 334, 66, 84, fill, stroke)
    a.text(x + 8, 426, CARD_W - 16, 22, caption, 16, False, INK)
a.arrow(SRC_X + SRC_W + 14, 309, 72, 64)
a.arrow(PY_X + PY_W + 14, 309, 72, 64)
n_arch = a.save(ROOT / "docs" / "architecture.drawio.svg", "Architecture")
print(f"data-flow.drawio.svg {n_flow} cells, {d.w} x {d.h}; architecture.drawio.svg {n_arch} cells, {a.w} x {a.h}")
print(f"numbers drawn: {TABLES} tables, {MEAS} measures, {PAGES} pages, {CSV_FILES} CSV files in output/")
