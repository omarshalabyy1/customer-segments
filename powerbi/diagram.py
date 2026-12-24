"""Model diagram and Model-view layout, both drawn from the TABLES and REL lists of build_pbip.py.

write_diagram() writes docs/star-schema.drawio.svg: an SVG that GitHub shows as an image, with the draw.io source in its `content`
attribute so app.diagrams.net can edit it. Visible shapes and draw.io cells come from the same cell list.
write_layout() writes diagramLayout.json so Power BI Desktop opens Model view in the same arrangement: facts in the middle,
dimensions around them. Every relationship is drawn as a polyline between two box sides; crow's foot = many end, bar = one end.
"""
import html
import json
from pathlib import Path

from PIL import ImageFont

from pbip_lib import guid

W, FACT_W, HEAD, ROW = 250, 420, 36, 20
PAL = {"Fact": ("#DAE8FC", "#6C8EBF"), "Dimension": ("#D5E8D4", "#82B366"), "Measures": ("#E1D5E7", "#9673A6")}
INK, MUTED, LINE = "#0B1220", "#475569", "#475569"
TYPES = {"int64": "int", "string": "text", "dateTime": "date", "double": "decimal", "decimal": "decimal", "boolean": "bool"}
FONT = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 13)

# top-left corner of every table. Facts sit in the middle row, Customer between them, Date above, Invoice Type to the left,
# the five Customer dimensions in a row below it.
POS = {"Invoice": (380, 398), "Customer": (880, 338), "Cohort Activity": (1210, 418), "Date": (880, 110), "Invoice Type": (40, 438),
       "Country": (300, 700), "Segment": (590, 700), "R Score": (880, 700), "F Score": (1170, 700), "M Score": (1460, 700), "_Measures": (40, 700)}
# relationship -> (side on the many table, share along that side, side on the one table, share along that side)
EDGES = {("Invoice", "Customer Key"): ("right", .5, "left", .5), ("Cohort Activity", "Customer Key"): ("left", .5, "right", .5),
         ("Invoice", "Invoice Type Key"): ("left", .5, "right", .5), ("Invoice", "Invoice Date"): ("top", .5, "bottom", .15),
         ("Cohort Activity", "Activity Month"): ("top", .4, "bottom", .85), ("Cohort Activity", "Cohort Month"): ("top", .75, "right", .5),
         ("Customer", "Country Key"): ("bottom", .1, "top", .5), ("Customer", "Segment Key"): ("bottom", .3, "top", .5),
         ("Customer", "R Score Key"): ("bottom", .5, "top", .5), ("Customer", "F Score Key"): ("bottom", .7, "top", .5),
         ("Customer", "M Score Key"): ("bottom", .9, "top", .5)}


def _height(t):
    return HEAD + ROW * len(t["columns"]) + 8


def _width(t):
    return FACT_W if t["role"] == "Fact" else W


def _anchor(t, side, share):
    x, y = POS[t["name"]]
    w, h = _width(t), _height(t)
    return {"top": (x + w * share, y), "bottom": (x + w * share, y + h), "left": (x, y + h * share), "right": (x + w, y + h * share)}[side]


def _route(a, sa, fa, b, sb, fb):
    """Orthogonal polyline from side sa of table a to side sb of table b."""
    p1, p2 = _anchor(a, sa, fa), _anchor(b, sb, fb)
    vertical = lambda s: s in ("top", "bottom")
    if vertical(sa) and vertical(sb):
        ym = (p1[1] + p2[1]) / 2
        pts = [p1, (p1[0], ym), (p2[0], ym), p2]
    elif not vertical(sa) and not vertical(sb):
        xm = (p1[0] + p2[0]) / 2
        pts = [p1, (xm, p1[1]), (xm, p2[1]), p2]
    elif vertical(sa):
        pts = [p1, (p1[0], p2[1]), p2]
    else:
        pts = [p1, (p2[0], p1[1]), p2]
    out = [pts[0]]
    for p in pts[1:]:
        if p != out[-1]:
            out.append(p)
    return out


def _unit(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = (dx * dx + dy * dy) ** 0.5
    return dx / n, dy / n


def write_diagram(tables, rels, rows, out):
    by = {t["name"]: t for t in tables}
    fk = {(r[0], r[1]) for r in rels}
    cells, svg = [], []
    for i, t in enumerate(tables):
        x, y = POS[t["name"]]
        w, h = _width(t), _height(t)
        fill, stroke = PAL[t["role"]]
        n_rows = rows.get(t["name"])
        head = html.escape(t["name"]) + (f' <font style="font-size:11px;font-weight:normal">{n_rows:,} rows</font>' if n_rows else "")
        tid = f"t{i}"
        cells.append(f'<mxCell id="{tid}" value="{html.escape(head, quote=True)}" style="swimlane;fontStyle=1;startSize={HEAD};fillColor={fill};strokeColor={stroke};'
                     f'fontColor={INK};fontFamily=Segoe UI;fontSize=14;html=1;collapsible=0;" vertex="1" parent="1">'
                     f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.5"/>'
                   f'<path d="M{x} {y + HEAD}V{y + 6}a6 6 0 0 1 6 -6H{x + w - 6}a6 6 0 0 1 6 6V{y + HEAD}Z" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
                   f'<text x="{x + 10}" y="{y + 23}" font-family="Segoe UI" font-size="14" font-weight="bold" fill="{INK}">{html.escape(t["name"])}</text>')
        if n_rows:
            tw = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14).getlength(t["name"])
            svg.append(f'<text x="{x + 10 + tw + 8}" y="{y + 23}" font-family="Segoe UI" font-size="11" fill="{MUTED}">{n_rows:,} rows</text>')
        for j, c in enumerate(t["columns"]):
            if t["name"] == "_Measures":
                label, kind, typ = f"{len(t.get('measures', []))} measures", "", ""
            else:
                kind = "PK" if c.get("key") else "FK" if (t["name"], c["name"]) in fk else ""
                label, typ = c["name"], TYPES[c["dtype"]]
            ry = y + HEAD + ROW * j + 4
            hid = c.get("hidden") and t["name"] != "_Measures"
            colour = MUTED if hid else INK
            assert 36 + FONT.getlength(label) + FONT.getlength(typ) + 16 < w, (t["name"], label)
            style = "italic" if hid else "normal"
            svg.append(f'<text x="{x + 8}" y="{ry + 14}" font-family="Segoe UI" font-size="11" font-weight="bold" fill="{stroke}">{kind}</text>'
                       f'<text x="{x + 36}" y="{ry + 14}" font-family="Segoe UI" font-size="13" font-style="{style}" fill="{colour}">{html.escape(label)}</text>'
                       f'<text x="{x + w - 8}" y="{ry + 14}" font-family="Segoe UI" font-size="12" text-anchor="end" fill="{MUTED}">{typ}</text>')
            cells.append(f'<mxCell id="{tid}r{j}.n" value="{html.escape((kind + "  " if kind else "") + label)}" style="text;align=left;verticalAlign=middle;'
                         f'fontFamily=Segoe UI;fontSize=13;fontColor={colour};fontStyle={2 if hid else 0};html=1;spacingLeft=6;" vertex="1" parent="{tid}">'
                         f'<mxGeometry x="0" y="{HEAD + ROW * j + 4}" width="{w - 60}" height="{ROW}" as="geometry"/></mxCell>')
            cells.append(f'<mxCell id="{tid}r{j}.t" value="{typ}" style="text;align=right;verticalAlign=middle;fontFamily=Segoe UI;fontSize=12;'
                         f'fontColor={MUTED};html=1;spacingRight=6;" vertex="1" parent="{tid}">'
                         f'<mxGeometry x="{w - 60}" y="{HEAD + ROW * j + 4}" width="60" height="{ROW}" as="geometry"/></mxCell>')
    ids = {t["name"]: f"t{i}" for i, t in enumerate(tables)}
    for k, (f_t, f_c, t_t, _, *active) in enumerate(rels):
        inactive = bool(active) and not active[0]
        sa, fa, sb, fb = EDGES[(f_t, f_c)]
        pts = _route(by[f_t], sa, fa, by[t_t], sb, fb)
        dash = ' stroke-dasharray="7 5"' if inactive else ""
        d = "M" + "L".join(f"{px:g} {py:g}" for px, py in pts)
        way = "".join(f'<mxPoint x="{px:g}" y="{py:g}"/>' for px, py in pts[1:-1])
        side = {"top": lambda f: (f, 0), "bottom": lambda f: (f, 1), "left": lambda f: (0, f), "right": lambda f: (1, f)}
        (ex, ey), (nx, ny) = side[sa](fa), side[sb](fb)
        cells.append(f'<mxCell id="e{k}" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;startArrow=ERmany;endArrow=ERmandOne;startFill=0;endFill=0;strokeColor={LINE};'
                     f'strokeWidth=1.5;exitX={ex:g};exitY={ey:g};entryX={nx:g};entryY={ny:g};exitPerimeter=0;entryPerimeter=0;exitDx=0;exitDy=0;entryDx=0;entryDy=0;'
                     f'{"dashed=1;" if inactive else ""}" edge="1" parent="1" source="{ids[f_t]}" target="{ids[t_t]}">'
                     f'<mxGeometry relative="1" as="geometry"><mxPoint x="{pts[0][0]:g}" y="{pts[0][1]:g}" as="sourcePoint"/>'
                     f'<mxPoint x="{pts[-1][0]:g}" y="{pts[-1][1]:g}" as="targetPoint"/><Array as="points">{way}</Array></mxGeometry></mxCell>')
        (ux, uy), (vx, vy) = _unit(pts[0], pts[1]), _unit(pts[-2], pts[-1])
        (x1, y1), (x2, y2) = pts[0], pts[-1]
        q1 = (x1 + ux * 12, y1 + uy * 12)  # crow's foot at the many end
        foot = f"M{q1[0]:g} {q1[1]:g}L{x1 - uy * 7:g} {y1 + ux * 7:g}M{q1[0]:g} {q1[1]:g}L{x1 + uy * 7:g} {y1 - ux * 7:g}M{q1[0]:g} {q1[1]:g}L{x1:g} {y1:g}"
        bars = "".join(f"M{x2 - vx * dd - vy * 7:g} {y2 - vy * dd + vx * 7:g}L{x2 - vx * dd + vy * 7:g} {y2 - vy * dd - vx * 7:g}" for dd in (10, 15))
        svg.append(f'<path d="{d}" stroke="{LINE}" stroke-width="1.5" fill="none"{dash}/>'
                   f'<path d="{foot}" stroke="{LINE}" stroke-width="1.5" fill="none"/><path d="{bars}" stroke="{LINE}" stroke-width="1.5"/>')
        if inactive:
            lx, ly = pts[1] if len(pts) > 2 else pts[0]
            svg.append(f'<text x="{lx + 8:g}" y="{ly - 8:g}" font-family="Segoe UI" font-size="12" font-style="italic" fill="{MUTED}">inactive: cohort month</text>')
    width = max(POS[t["name"]][0] + _width(t) for t in tables) + 60
    height = max(POS[t["name"]][1] + _height(t) for t in tables) + 50
    title = "Data model: customer segments"
    key = ("Blue = fact, green = dimension, purple = measures. Crow's foot = many, bar = one. Dashed = inactive relationship, used in measures with USERELATIONSHIP. "
           "Italic grey = hidden column.")
    cells.append(f'<mxCell id="title" value="{html.escape(title)}" style="text;fontSize=26;fontStyle=1;fontFamily=Segoe UI;fontColor={INK};html=1;align=left;" '
                 f'vertex="1" parent="1"><mxGeometry x="40" y="14" width="900" height="36" as="geometry"/></mxCell>')
    cells.append(f'<mxCell id="key" value="{html.escape(key)}" style="text;fontSize=13;fontFamily=Segoe UI;fontColor={MUTED};html=1;align=left;" '
                 f'vertex="1" parent="1"><mxGeometry x="40" y="52" width="1700" height="24" as="geometry"/></mxCell>')
    mx = (f'<mxfile host="app.diagrams.net"><diagram name="Data model" id="model"><mxGraphModel dx="0" dy="0" grid="0" gridSize="10" guides="1" '
          f'tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="{width}" pageHeight="{height}" math="0" shadow="0">'
          f'<root><mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>')
    out_svg = (f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
               f'content="{html.escape(mx, quote=True)}"><rect x="0" y="0" width="{width}" height="{height}" fill="#FFFFFF"/>'
               f'<text x="40" y="40" font-family="Segoe UI" font-size="26" font-weight="bold" fill="{INK}">{html.escape(title)}</text>'
               f'<text x="40" y="68" font-family="Segoe UI" font-size="13" fill="{MUTED}">{html.escape(key)}</text>{"".join(svg)}</svg>')
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(out_svg, encoding="utf-8")


def write_layout(tables, out):
    """Model view: same arrangement as the diagram (facts in the middle, dimensions around them), stretched to Desktop's box sizes."""
    nodes = []
    for i, t in enumerate(tables):
        x, y = POS[t["name"]]
        nodes.append({"location": {"x": round(x * 0.92, 1), "y": round(y * 1.5, 1)}, "nodeIndex": t["name"], "nodeLineageTag": guid(t["name"]),
                      "size": {"height": 64 + 26 * len(t["columns"]), "width": 234}, "zIndex": i + 1})
    layout = {"version": "1.1.0", "diagrams": [{"ordinal": 0, "scrollPosition": {"x": 0, "y": 0}, "nodes": nodes, "name": "All tables", "zoomValue": 50,
                                                  "pinKeyFieldsToTop": False, "showExtraHeaderInfo": False, "hideKeyFieldsWhenCollapsed": False,
                                                  "tablesLocked": False}],
              "selectedDiagram": "All tables", "defaultDiagram": "All tables"}
    Path(out).write_text(json.dumps(layout, indent=2), encoding="utf-8")
