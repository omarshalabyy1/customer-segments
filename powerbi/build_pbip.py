"""Write the Power BI project (customer-segments.pbip) from output/ (analysis/pipeline.py), powerbi/measures.py and the page layout below.

Run from the repo root, after analysis/pipeline.py:  python powerbi/build_pbip.py
Writes: TMDL semantic model, PBIR report, drawn page backgrounds (Pillow, no browser), the model diagram and the build-pack documents
(01-power-query.md, 02-model.md, 03-measures.dax, 04-pages.md). Power BI Desktop is not needed and is never started.
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
from config import load_config  # noqa: E402
from measures import M as MEASURES  # noqa: E402
import pbip_lib as L  # noqa: E402
import pil_render as R  # noqa: E402
from diagram import write_diagram, write_layout  # noqa: E402
from pbip_lib import (chart, column, container, guid, in_filter, matrix, nav_button, slicer, textbox, top_n, write)  # noqa: E402

cfg = load_config()
numbers = json.loads((ROOT / "numbers.json").read_text(encoding="utf-8"))
ROWS = numbers["table_rows"]
colours = cfg["report"]["colours"]
brand = {"accent": colours["data"][0], "dark": colours["data"][1], "soft": "#E3EBFE", "text": colours["text"], "muted": colours["muted"],
         "page": colours["page"], "good": colours["data"][0], "bad": colours["danger"]}
st = L.Style(brand)
NAME = "customer-segments"
REP, SEM = HERE / f"{NAME}.Report", HERE / f"{NAME}.SemanticModel"
BASE_THEME, CUSTOM_THEME = "CY26SU09", "CustomerSegmentsTheme.json"
OUTPUT = str((ROOT / "output").absolute()) + "\\"
CUR = cfg["client"]["currency"]
# one colour per group, from config.client.yaml: 1st champions, 3rd loyal, 6th new, muted lost, danger at risk
SEG = {"Champions": colours["data"][0], "Loyal": colours["data"][2], "New": colours["data"][5], "At risk": colours["danger"], "Lost": colours["muted"]}


# ================================================================== semantic model
def col(name, dtype, source=None, hidden=False, fmt=None, m_type=None, summarize="none", **kw):
    c = {"name": name, "dtype": dtype, "hidden": hidden, "fmt": fmt, "summarize": summarize, **kw}
    if source:
        c["source"], c["m_type"] = source, m_type
    return c


def csv_table(name, file, columns, role=None, grain=None, desc=None, hidden=False):
    return {"name": name, "kind": "m", "role": role, "grain": grain, "desc": desc, "columns": columns, "m": L.m_csv(file, columns), "hidden": hidden}


TEXT, INT, DATE, MONEY = "type text", "Int64.Type", "type date", "Currency.Type"
GBP_FMT = f'"{CUR} "#,0.00'


def key(name, source, desc):
    """A surrogate key: hidden, whole number, never summed."""
    return col(name, "int64", source, True, "0", INT, key=True, desc=desc)


def fk(name, source, target):
    return col(name, "int64", source, True, "0", INT, desc=f"Key of the {target} this row belongs to. Hidden: use the {target} columns instead.")


def score_columns(letter, word, what):
    n = letter.upper()
    return [col(f"{n} Score", "int64", f"{letter}_score", False, "0", INT, desc=f"{word.capitalize()} score from 1 (worst quarter of customers) to 4 (best quarter)."),
            col(f"{n} Range", "string", f"{letter}_range", False, None, TEXT, sort_by=f"{n} Score",
                desc=f"What the {word} score means in this data: the lowest and highest {what} among customers with this score.")]


TABLES = [
    csv_table("Invoice", "fact_invoice.csv", [
        key("Invoice Key", "invoice_key", "Surrogate key of the invoice."),
        col("Invoice Number", "string", "invoice_number", False, None, TEXT,
            desc="Invoice number as the shop issued it; a return starts with C. A degenerate dimension: it has no table of its own because it holds nothing but the number."),
        fk("Customer Key", "customer_key", "Customer"),
        col("Invoice Date", "dateTime", "invoice_date", True, "d mmm yyyy", DATE, desc="Day the invoice was issued. Joins to the Date table (active). Hidden: use Date."),
        fk("Invoice Type Key", "invoice_type_key", "Invoice Type"),
        col("Amount", "decimal", "amount", True, GBP_FMT, MONEY,
            desc="Invoice amount in pounds: positive on a purchase, negative on a return. Hidden: use the Revenue measures.")],
        role="Fact",
        grain="One row per invoice, a purchase or a return, of a scored customer.",
        desc="The invoice fact: one row per purchase or return invoice. Hidden columns only apart from the invoice number; use the measures."),
    csv_table("Cohort Activity", "fact_cohort_activity.csv", [
        fk("Customer Key", "customer_key", "Customer"),
        col("Cohort Month", "dateTime", "cohort_month", True, "mmm yyyy", DATE,
            desc="First day of the month of the customer's first purchase. Joins to Date as an inactive relationship, used by the cohort measures. Hidden: use Date."),
        col("Activity Month", "dateTime", "activity_month", True, "mmm yyyy", DATE,
            desc="First day of a month in which the customer bought. Joins to Date (active). Hidden: use Date."),
        col("Months Since First Purchase", "int64", "months_since_first_purchase", False, "0", INT,
            desc="Whole months from the starting month to the activity month. 0 is the starting month.")],
        role="Fact",
        grain="One row per customer and month since the first purchase in which the customer bought at least once (a periodic activity fact without measures: a row is the fact).",
        desc="Periodic activity fact: which customers bought in which month after their first purchase. Counting its rows counts customers, so it answers who came back."),
    {
        "name": "Date", "kind": "calculated", "category": "Time", "role": "Dimension",
        "grain": "One row per calendar day from report.date_start to report.date_end in config/client.yaml (whole years around every invoice).",
        "desc": "Calendar: one row per day, marked as the date table. Invoices join on the day; Cohort Activity joins on a month start twice: activity month (active) and cohort month (inactive).",
        "columns": [
            col("Date", "dateTime", fmt="d mmm yyyy", key=True, calc=True, desc="Calendar day. The invoice joins on the day, the cohort fact on the first day of a month."),
            col("Year", "int64", fmt="0", calc=True, desc="Calendar year."),
            col("Year Month Number", "int64", fmt="0", hidden=True, calc=True, desc="Year times 100 plus month. Sorts the Year Month column."),
            col("Year Month", "string", calc=True, sort_by="Year Month Number", desc="Month and year, for example Dec 2009. On the cohort matrix it is the starting month.")],
        "dax": f"""ADDCOLUMNS (
    CALENDAR ( DATE ( {cfg['report']['date_start'].year}, {cfg['report']['date_start'].month}, {cfg['report']['date_start'].day} ), DATE ( {cfg['report']['date_end'].year}, {cfg['report']['date_end'].month}, {cfg['report']['date_end'].day} ) ),
    "Year", YEAR ( [Date] ),
    "Year Month Number", YEAR ( [Date] ) * 100 + MONTH ( [Date] ),
    "Year Month", FORMAT ( [Date], "mmm yyyy" )
)"""},
    csv_table("Customer", "dim_customer.csv", [
        key("Customer Key", "customer_key", "Surrogate key of the customer."),
        col("Customer ID", "string", "customer_id", False, None, TEXT, desc="The shop's customer number, kept as text."),
        col("Country", "string", "country", False, None, TEXT, category="Country", desc="Country of the customer's invoices. A flat list: the data has no continent or region."),
        col("Segment Key", "int64", "segment_key", True, "0", INT, desc="Position of the group, 1 to 5 in the order the groups are shown (best first). Sorts the Segment column."),
        col("Segment", "string", "segment", False, None, TEXT, sort_by="Segment Key",
            desc="The group a customer belongs to: Champions, Loyal, New, At risk or Lost. Each customer is in exactly one group."),
        *score_columns("r", "recency", "days since the last order"),
        *score_columns("f", "frequency", "number of orders"),
        *score_columns("m", "spend", "spend"),
        col("First Purchase", "dateTime", "first_purchase", False, "d mmm yyyy", DATE, desc="Day of the customer's first purchase invoice."),
        col("Last Purchase", "dateTime", "last_purchase", False, "d mmm yyyy", DATE, desc="Day of the customer's last purchase invoice."),
        col("Days Since Last Order", "int64", "days_since_last_order", False, "#,0", INT, desc="Days from the last purchase to the day after the last purchase in the data."),
        col("Orders", "int64", "orders", False, "#,0", INT, desc="Number of purchase invoices of the customer."),
        col("Lifetime Spend", "decimal", "lifetime_spend", False, GBP_FMT, MONEY,
            desc="Purchases minus returns over the whole period, in pounds: the basis of the spend score. Summed over all customers it equals Revenue.")],
        role="Dimension", grain="One row per scored customer (a customer with an ID and at least one invoice).",
        desc="The customers who were scored, with their orders, spend and last purchase. Carries its country, its group and one score each for recency, frequency and spend."),
    csv_table("Invoice Type", "dim_invoice_type.csv", [
        key("Invoice Type Key", "invoice_type_key", "Surrogate key of the invoice type."),
        col("Invoice Type", "string", "invoice_type", False, None, TEXT, desc="Purchase, or Return for an invoice that starts with C and carries a negative amount.")],
        role="Dimension", grain="One row per invoice type (two).",
        desc="Purchase or return. The revenue measures use it to count purchases and to leave returns out of the average order value."),
    {"name": "_Measures", "kind": "m", "role": "Measures", "grain": "No rows: holds the measures only.",
     "desc": "All measures of the model, in display folders. No data.",
     "columns": [col("Column1", "string", "Column1", True, desc="Placeholder column that lets the table exist. Hidden.")],
     "m": "let\n    Source = #table ( type table [Column1 = text], {} )\nin\n    Source", "measures": MEASURES},
]
# (many table, column, one table, column[, active])
REL = [("Invoice", "Customer Key", "Customer", "Customer Key"), ("Invoice", "Invoice Date", "Date", "Date"),
       ("Invoice", "Invoice Type Key", "Invoice Type", "Invoice Type Key"),
       ("Cohort Activity", "Customer Key", "Customer", "Customer Key"), ("Cohort Activity", "Activity Month", "Date", "Date"),
       ("Cohort Activity", "Cohort Month", "Date", "Date", False)]
roles = {t["name"]: t["role"] for t in TABLES}
assert all(roles[r_[0]] == "Fact" and roles[r_[2]] == "Dimension" for r_ in REL), "star schema: every relationship goes from a fact to a dimension"

# the 03-measures.dax documentation file comes from the same list
dax = ["// Every measure of the model. Written by build_pbip.py from powerbi/measures.py; edit that file, not this one.",
       "// DAX has not been run in an engine: the values to expect are in 06-checks.md.", ""]
folder = None
for m in MEASURES:
    if m["folder"] != folder:
        folder = m["folder"]
        dax += [f"// ===== Display folder: {folder}", ""]
    dax += [f"// {m['desc']}" + (f" Format: {m['fmt']}" if m.get("fmt") else ""), f"{m['name']} =", m["expr"], ""]
write(HERE / "03-measures.dax", "\n".join(dax))

# ================================================================== page layout (1280 x 720)
X0, CW, G = 216, 1048, 16
KY, KH = 88, 112
Y1, H1, Y2, H2 = 212, 232, 460, 250
NAV = [("Home", "pg00Home", "home"), ("Revenue", "pg01Overview", "chart-column"), ("Groups", "pg02Groups", "users"),
       ("At risk", "pg03AtRisk", "target"), ("Scores", "pg04Scores", "gauge"), ("Return", "pg05Return", "calendar-days")]


def kpi_rects(n):
    w = (CW - (n - 1) * G) // n
    return [(X0 + i * (w + G), KY, w, KH) for i in range(n)]


def row_rects(widths, y, h):
    out, x = [], X0
    for w in widths:
        out.append((x, y, w, h))
        x += w + G
    return out


def at(rect, z):
    """x, y, w, h, z of a visual placed inside its drawn card with a 10 px inset."""
    return rect[0] + 10, rect[1] + 6, rect[2] - 20, rect[3] - 12, z


def frame(pid, title, sub, slicers):
    vis = [textbox(st, "brandName", "Customer segments", 66, 14, 130, 34, 400, "9pt", True, "#FFFFFF"),
           textbox(st, "brandSub", "Who to call first", 66, 40, 130, 34, 401, "8pt", False, "#9FB3C2"),
           textbox(st, "footnote1", f"{CUR}, net of returns.", 14, 654, 172, 28, 402, "8pt", False, "#9FB3C2"),
           textbox(st, "footnote2", "Groups are relative.", 14, 684, 172, 28, 403, "8pt", False, "#9FB3C2")]
    for i, (label, target, _) in enumerate(NAV):
        vis.append(nav_button(st, f"nav{i}{label.split()[0]}"[:50], target, 20, 110 + 46 * i, 160, 38, 450 + i, f"Open {label}", label, active=target == pid))
    placed, x = [], X0 + CW
    for sp in reversed(slicers):
        x -= sp["w"]
        placed.append((sp, x))
        x -= 8
    text_w = min(600, placed[-1][1] - X0 - 12)
    vis += [textbox(st, "headerTitle", title, X0, 8, text_w, 42, 500, "15pt", True, st.navy),
            textbox(st, "headerSubtitle", sub, X0, 48, text_w, 28, 501, "9pt", False, st.muted)]
    for j, (sp, xx) in enumerate(reversed(placed)):
        vis.append(slicer(st, sp["name"], sp["entity"], sp["prop"], sp["header"], xx, 10, sp["w"], 600 + j,
                          single=sp.get("single", False), pick=sp.get("pick"), sync=sp.get("sync")))
    return vis


def simple_card(name, measure_name, title, rect, z, units=None, decimals=0):
    """New card with one value and a question title; the drawn card behind it gives the white face, rounding and icon tile."""
    x, y, w, h = rect
    meta = f"_Measures.{measure_name}"
    value = {"properties": {"labelPrecision": L.lit(f"{decimals}L")}, "selector": {"metadata": meta}}
    if units:
        value["properties"]["labelDisplayUnits"] = L.lit(units)
    off = lambda: [{"properties": {"show": L.lit("false")}, "selector": {"id": "default"}}]
    objects = {"outline": off(), "divider": off(), "fillCustom": [{"properties": {"show": L.lit("false")}}],
               "label": [{"properties": {"matchValueAlignment": L.lit("true"), "show": L.lit("false")}, "selector": {"id": "default"}}],
               "layout": [{"properties": {"paddingUniform": L.lit("6L")}, "selector": {"id": "default"}}],
               "padding": [{"properties": {"paddingUniform": L.lit("0L")}, "selector": {"id": "default"}}], "value": [value]}
    return container(name, x, y, w, h, z, {"visualType": "cardVisual", "query": {"queryState": {"Data": {"projections": [L.proj(L.measure(measure_name))]}}},
                                           "objects": objects, "visualContainerObjects": L.bare(title, title, st.navy, 10), "drillFilterOtherVisuals": True})


def kpis(specs):
    """specs: (measure, title, display units, decimals). Returns the visuals and the card rectangles."""
    rects = kpi_rects(len(specs))
    vis = [simple_card(f"kpi{i}{s[0].split()[0]}"[:50].replace("%", "").replace("-", ""), s[0], s[1], (x + 10, y + 6, w - 20 - 40, h - 12), 1000 + i, s[2], s[3])
           for i, (s, (x, y, w, h)) in enumerate(zip(specs, rects))]
    return vis, rects


def show_as(visual, names):
    """Column and measure headers as the page needs them."""
    for role in visual["visual"]["query"]["queryState"].values():
        for p in role["projections"]:
            if p["nativeQueryRef"] in names:
                p["displayName"] = names[p["nativeQueryRef"]]
    return visual


def heat(visual, measure_name, top, colour_hex):
    """Cell background from white to the colour at `top` (month 0 is always 100%, so the scale stops at a lower value)."""
    fill = {"FillRule": {"Input": L.measure(measure_name), "FillRule": {"linearGradient2": {
        "min": {"color": L.lit("'#FFFFFF'")["expr"], "value": L.lit("0D")["expr"]}, "max": {"color": L.lit(f"'{colour_hex}'")["expr"], "value": L.lit(f"{top}D")["expr"]},
        "nullColoringStrategy": {"strategy": L.lit("'noColor'")["expr"]}}}}}
    visual["visual"]["objects"]["values"].append({"properties": {"backColor": {"solid": {"color": {"expr": fill}}}},
                                                 "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": f"_Measures.{measure_name}"}})
    return visual


def small_images(visual):
    """Keep SVG cells at text height."""
    visual["visual"]["objects"]["grid"] = [{"properties": {"imageHeight": L.lit("13D"), "imageWidth": L.lit("112D"), "rowPadding": L.lit("1D")}}]
    for role in visual["visual"]["query"]["queryState"].values():
        for p in role["projections"]:
            if p["queryRef"].endswith("SVG"):
                visual["visual"]["objects"].setdefault("columnWidth", []).append({"properties": {"value": L.lit("122D")}, "selector": {"metadata": p["queryRef"]}})
    return visual


def ref_line(visual, measure_name, label):
    """Analytics pane line on the value axis whose value is a measure."""
    visual["visual"]["objects"]["y1AxisReferenceLine"] = [{"properties": {
        "show": L.lit("true"), "value": {"expr": L.measure(measure_name)}, "lineColor": L.colour("#0E1630"), "style": L.s("dashed"),
        "transparency": L.lit("30D"), "displayName": L.s(label), "dataLabelShow": L.lit("true"), "dataLabelText": L.s("Name"),
        "dataLabelHorizontalPosition": L.s("Right")}, "selector": {"id": "1"}}]
    return visual


def treemap(visual):
    visual["visual"]["visualType"] = "treemap"
    state = visual["visual"]["query"]["queryState"]
    state["Group"], state["Values"] = state.pop("Category"), state.pop("Y")
    visual["visual"]["objects"] = {"legend": [{"properties": {"show": L.lit("false")}}],
                                   "categoryLabels": [{"properties": {"show": L.lit("true")}}], "labels": [{"properties": {"show": L.lit("true")}}]}
    return visual


SL_COUNTRY = dict(name="slicerCountry", entity="Customer", prop="Country", header="Country", w=200, sync="Country")
PAGES = []  # (id, display name, visuals, card rectangles, kpi icons)
COL = lambda e, p: column(e, p)

# ---- Revenue (overview)
k, kr = kpis([("Customers", "Customers", None, 0), ("Revenue Card", "Net revenue, GBP", "1000000D", 1), ("Average Order Value", "Average order", None, 0),
              ("Repeat Customers %", "Repeat customers", None, 1), ("At-Risk Customers", "Customers at risk", None, 0)])
r = row_rects([338, 338, 340], Y1, H1) + row_rects([CW], Y2, H2)
vis = frame("pg01Overview", "Who brings the revenue?", "Share of customers against share of revenue, by group, and how it moves by month", [SL_COUNTRY]) + k + [
    chart(st, "barShare", "clusteredBarChart", *at(r[0], 2000), "Who brings the revenue?", COL("Customer", "Segment"), ["Customer Share %", "Revenue Share %"],
          sort_by=COL("Customer", "Segment"), descending=False, labels=L.data_labels(True), colours=[colours["data"][5], colours["data"][1]], legend=True),
    ref_line(chart(st, "colRevenueMonth", "stackedAreaChart", *at(r[1], 2001), "Revenue by month, by group", COL("Date", "Year Month"), ["Revenue"],
                   sort_by=COL("Date", "Year Month"), descending=False, legend=True, series=COL("Customer", "Segment"), series_colours=SEG),
             "Median Monthly Revenue", "Median month"),
    ref_line(chart(st, "lnActiveCustomers", "lineChart", *at(r[2], 2002), "How many customers buy each month?", COL("Date", "Year Month"), ["Active Customers"],
                   colours=[colours["data"][0]]), "Median Monthly Active Customers", "Median month"),
    small_images(show_as(matrix(st, "tbGroups", *at(r[3], 2003), "The five groups", [COL("Customer", "Segment")],
                   [("Customers", "Customers"), ("Customer Share %", "Share of customers"), ("Revenue", "Revenue"), ("Revenue Share %", "Share of revenue"), ("Revenue Share Bar SVG", "Share bar"),
                    ("Purchase Invoices", "Purchase invoices"), ("Median Days Since Order", "Days since last order (median)"),
                    ("Median Orders", "Orders (median)"), ("Median Spend", "Spend (median)")],
                   vtype="tableEx", sort_field=COL("Customer", "Segment"), descending=False), {}))]
PAGES.append(("pg01Overview", "Revenue", vis, kr + r, ["users", "banknote", "receipt", "percent", "target"]))

# ---- Groups
k, kr = kpis([("Customers", "Customers", None, 0), ("Customer Share %", "Share of customers", None, 1), ("Revenue Share %", "Share of revenue", None, 1),
              ("Median Days Since Order", "Days since order", None, 0), ("Median Orders", "Median orders", None, 1)])
r = [(X0, Y1, CW, 498)]
SL_SEGMENT = dict(name="slicerSegment", entity="Customer", prop="Segment", header="Group", w=170, single=True, pick=in_filter("Customer", "Segment", ["'Champions'"]))
vis = frame("pg02Groups", "Which customers are in each group?", "Choose a group: its numbers and its customers, biggest spend first", [SL_SEGMENT, SL_COUNTRY]) + k + [
    small_images(show_as(matrix(st, "tbCustomers", *at(r[0], 2000), "Customers of the group, biggest spend at the top",
                   [COL("Customer", "Customer ID"), COL("Customer", "Country"), COL("Customer", "Last Purchase"), COL("Customer", "Days Since Last Order"),
                    COL("Customer", "Orders"), COL("Customer", "Lifetime Spend"), COL("Customer", "R Score"), COL("Customer", "F Score"), COL("Customer", "M Score")],
                   [("Spend Bar SVG", "Spend bar")], vtype="tableEx", sort_field=COL("Customer", "Lifetime Spend")),
            {"Customer ID": "Customer", "Last Purchase": "Last order", "Days Since Last Order": "Days since", "Lifetime Spend": "Spend",
             "R Score": "R", "F Score": "F", "M Score": "M"}))]
PAGES.append(("pg02Groups", "Groups", vis, kr + r, ["users", "percent", "coins", "calendar-days", "receipt"]))

# ---- At risk
k, kr = kpis([("At-Risk Customers", "Customers at risk", None, 0), ("At-Risk Revenue Card", "At stake, GBP", "1000000D", 2),
              ("Median Days Since Order", "Days since order", None, 0), ("Median Orders", "Median orders", None, 1),
              ("Median Spend", "Median spend", None, 0)])
r = row_rects([616, 416], Y1, 498)
vis = frame("pg03AtRisk", "Who to call first?", "Good customers who stopped buying, biggest spend at the top", [SL_COUNTRY]) + k + [
    small_images(show_as(matrix(st, "tbCallList", *at(r[0], 2000), "Call list: at-risk customers, biggest spend at the top",
                   [COL("Customer", "Customer ID"), COL("Customer", "Country"), COL("Customer", "Last Purchase"), COL("Customer", "Days Since Last Order"),
                    COL("Customer", "Orders"), COL("Customer", "Lifetime Spend")], [("Spend Bar SVG", "Spend bar")], vtype="tableEx",
                   sort_field=COL("Customer", "Lifetime Spend")),
            {"Customer ID": "Customer", "Last Purchase": "Last order", "Days Since Last Order": "Days since", "Lifetime Spend": "Spend"})),
    treemap(chart(st, "barAtRiskCountry", "clusteredBarChart", *at(r[1], 2001), "Where are the at-risk customers?", COL("Customer", "Country"), ["Customers"],
                  filters=[top_n("fTop8Countries", "Customer", "Country", 8, "Customers")]))]
PAGES.append(("pg03AtRisk", "At risk", vis, kr + r, ["target", "banknote", "calendar-days", "receipt", "wallet"]))
AT_RISK_FILTER = [{"name": "fSegmentAtRisk", "field": column("Customer", "Segment"), "type": "Categorical", "filter": in_filter("Customer", "Segment", ["'At risk'"])}]

# ---- Scores
k, kr = kpis([("Customers", "Customers scored", None, 0), ("Median Days Since Order", "Median recency (days)", None, 0),
              ("Median Orders", "Median frequency", None, 1), ("Median Spend", "Median spend", None, 0)])
r = row_rects([516, 516], Y1, H1) + row_rects([338, 338, 340], Y2, H2)
score_tbl = lambda name, n, title, z, rect: show_as(matrix(st, name, *at(rect, z), title, [COL("Customer", f"{n} Score"), COL("Customer", f"{n} Range")],
                                                           [("Customers", "Customers")], vtype="tableEx", sort_field=COL("Customer", f"{n} Score"), descending=False), {})
vis = frame("pg04Scores", "How are the groups made?", "Each customer gets a score from 1 to 4 for recency, frequency and spend", [SL_COUNTRY]) + k + [
    matrix(st, "mxRecencyFrequency", *at(r[0], 2000), "How many customers sit at each recency and frequency score?", [COL("Customer", "R Score")],
           [("Customers", "Customers")], columns=[COL("Customer", "F Score")], sort_field=COL("Customer", "R Score"), descending=False),
    chart(st, "barSpendScore", "clusteredBarChart", *at(r[1], 2001), "How many customers at each spend score?", COL("Customer", "M Range"), ["Customers"],
          sort_by=COL("Customer", "M Range"), descending=False, labels=L.data_labels(True), colours=[colours["data"][0]]),
    score_tbl("tbRecency", "R", "Recency score and what it means", 2002, r[2]),
    score_tbl("tbFrequency", "F", "Frequency score and what it means", 2003, r[3]),
    score_tbl("tbSpend", "M", "Spend score and what it means", 2004, r[4])]
PAGES.append(("pg04Scores", "Scores", vis, kr + r, ["users", "calendar-days", "receipt", "wallet"]))

# ---- Return
k, kr = kpis([("New Customers Back Next Month %", "New customers who came back next month", None, 1),
              ("Repeat Customers %", "Customers who came back at least once", None, 1), ("Customers", "Customers", None, 0)])
r = [(X0, Y1, CW, 498)]
vis = frame("pg05Return", "How many new customers come back?", "Dec 2009 also holds older customers; Dec 2011 has no later month yet", [SL_COUNTRY]) + k + [
    heat(matrix(st, "mxReturn", *at(r[0], 2000), "Share of each starting month's customers who bought again, by months after the first purchase",
                [COL("Date", "Year Month")], [("Return Rate %", "Return rate")], columns=[COL("Cohort Activity", "Months Since First Purchase")],
                sort_field=COL("Date", "Year Month"), descending=False), "Return Rate %", 0.5, colours["data"][0])]
PAGES.append(("pg05Return", "Return", vis, kr + r, ["percent", "check-circle", "users"]))


# ================================================================== drawn backgrounds (Pillow, see pil_render.py)
def draw_page(pid, rects, kpi_icons, out):
    c = R.Canvas(st.page, HERE / "icons")
    c.gradient(0, 0, 200, 720, st.dark, "#0A1020")
    c.rect(20, 18, 40, 40, st.accent, 12)
    c.icon("users", 28, 26, 24, "#FFFFFF")
    c.rect(20, 80, 160, 1, "#2A3556")
    idx = [t for _, t, _ in NAV].index(pid)
    c.rect(14, 110 + 46 * idx, 172, 38, st.accent, 10)
    for i, (_, nid, ic) in enumerate(NAV):
        c.icon(ic, 34, 110 + 46 * i + 9, 20, "#FFFFFF" if nid == pid else "#9FB3C2")
    for x, y, w, h in rects:
        c.card(x, y, w, h)
    c.cards_done(st.navy, cards=rects)
    for (x, y, w, h), ic in zip(rects[:len(kpi_icons)], kpi_icons):
        c.rect(x + w - 52, y + 14, 38, 38, st.soft, 11)
        c.icon(ic, x + w - 52 + 9, y + 14 + 9, 20, st.accent)
        c.rect(x + 18, y, 30, 3, st.accent, 1)
    return c.save(out)


# cover: dark page, the pain in words, three real headline cards, five numbered tiles
HOW = ["Groups are relative: scores are quarters of these customers.", "The country slicer filters every page.", f"Revenue is net of returns, in {CUR}."]
TILE_W, TILE_H = 196, 170
TILES = [(616, 150), (826, 150), (1036, 150), (721, 344), (931, 344)]
COVER = [("Revenue", "Who brings the", "revenue?", "chart-column"), ("Groups", "Who is in", "each group?", "users"), ("At risk", "Who to call", "first?", "target"),
         ("Scores", "How the groups", "are made", "gauge"), ("Return", "Do new customers", "come back?", "calendar-days")]
HOME_KPI = [(72, 420, 164, 100), (250, 420, 164, 100), (428, 420, 164, 100)]


def draw_home(out):
    c = R.Canvas(st.dark, HERE / "icons")
    c.gradient(0, 0, 1280, 720, st.dark, "#080D1C")
    c.circle(1180, 60, 230, st.accent, 0.10)
    c.circle(1262, 150, 120, st.accent, 0.12)
    c.circle(40, 710, 180, st.accent, 0.07)
    c.rect(72, 64, 48, 48, st.accent, 14)
    c.icon("users", 83, 75, 26, "#FFFFFF")
    c.text(134, 86, "Customer segments", 14, "#FFFFFF", "bold")
    c.text(134, 106, "Customer value report", 12, "#9FB3C2")
    c.text(72, 204, "Who brings the revenue,", 34, "#FFFFFF", "bold")
    c.text(72, 248, "and who is leaving?", 34, "#FFFFFF", "bold")
    c.rect(72, 268, 72, 4, st.accent, 2)
    for i, line in enumerate(["Most of the revenue comes from about a third of the customers.", "Good customers stop buying and nobody notices.",
                              "This report shows who they are and who to call first."]):
        c.text(72, 312 + i * 26, line, 14, "#C9D6E2")
    for x, y, w, h in HOME_KPI:
        c.rect(x, y, w, h, "#FFFFFF", 14)
        c.rect(x + 16, y, 30, 3, st.accent, 1)
    c.rect(72, 548, 520, 124, "#141D3B", 16, "#26335C")
    c.text(96, 580, "HOW TO READ", 12, "#8DB0FF", "bold", spacing=2)
    for i, line in enumerate(HOW):
        c.icon("check-circle", 96, 594 + i * 26, 18, st.accent)
        c.text(124, 608 + i * 26, line, 12, "#DCE6EC")
    for i, ((x, y), (name, l1, l2, ic)) in enumerate(zip(TILES, COVER), 1):
        c.rect(x, y, TILE_W, TILE_H, "#141D3B", 18, "#26335C")
        c.rect(x + 20, y + 20, 44, 44, st.accent, 13)
        c.icon(ic, x + 31, y + 31, 22, "#FFFFFF")
        c.text(x + TILE_W - 44, y + 46, f"0{i}", 15, "#4A5C8F", "bold")
        c.text(x + 20, y + 106, name, 18, "#FFFFFF", "bold")
        c.text(x + 20, y + 128, l1, 12, "#9FB3C2")
        c.text(x + 20, y + 146, l2, 12, "#9FB3C2")
        c.icon("arrow-right", x + TILE_W - 40, y + TILE_H - 40, 20, st.accent)
    return c.save(out)


# ================================================================== write everything
if (REP / "definition").is_dir():
    shutil.rmtree(REP / "definition")
write(HERE / f"{NAME}.pbip", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
                              "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
L.write_model(SEM, NAME, TABLES, REL, OUTPUT)
write(REP / ".platform", {"$schema": L.PLATFORM, "metadata": {"type": "Report", "displayName": NAME}, "config": {"version": "2.0", "logicalId": guid("report/" + NAME)}})
write(REP / "definition.pbir", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                                "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
DEF, RES = REP / "definition", REP / "StaticResources" / "RegisteredResources"
RES.mkdir(parents=True, exist_ok=True)
write(DEF / "version.json", {"$schema": f"{L.S}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
backgrounds = {"pg00Home": "bg_pg00Home.png"}
draw_home(RES / "bg_pg00Home.png")
for pid, _, _, rects, icons in PAGES:
    draw_page(pid, rects, icons, RES / f"bg_{pid}.png")
    backgrounds[pid] = f"bg_{pid}.png"
base_copy = REP / f"StaticResources/SharedResources/BaseThemes/{BASE_THEME}.json"
base_copy.parent.mkdir(parents=True, exist_ok=True)
if not base_copy.exists():  # first build on a machine: the base theme comes from another Power BI report
    shutil.copy(Path("C:/Users/DELL/GitHub/finance-pnl-budget/powerbi/pnl-budget.Report/StaticResources/SharedResources/BaseThemes") / f"{BASE_THEME}.json", base_copy)
theme = json.loads((HERE / "05-theme.json").read_text(encoding="utf-8"))  # the repo's theme (python theme.py writes it from config/client.yaml)
theme["textClasses"]["callout"]["fontSize"] = 22  # the KPI value must fit a card of about 140 px
write(RES / CUSTOM_THEME, theme)
items = [{"name": CUSTOM_THEME, "path": CUSTOM_THEME, "type": "CustomTheme"}] + [{"name": n, "path": n, "type": "Image"} for n in sorted(backgrounds.values())]
write(DEF / "report.json", {
    "$schema": f"{L.S}/report/1.3.0/schema.json",
    "themeCollection": {"baseTheme": {"name": BASE_THEME, "reportVersionAtImport": "5.68", "type": "SharedResources"},
                        "customTheme": {"name": CUSTOM_THEME, "reportVersionAtImport": "5.68", "type": "RegisteredResources"}},
    "layoutOptimization": "None",
    "resourcePackages": [{"name": "SharedResources", "type": "SharedResources", "items": [{"name": BASE_THEME, "path": f"BaseThemes/{BASE_THEME}.json", "type": "BaseTheme"}]},
                         {"name": "RegisteredResources", "type": "RegisteredResources", "items": items}],
    "settings": {"useStylableVisualContainerHeader": True, "defaultFilterActionIsDataFilter": True, "defaultDrillFilterOtherVisuals": True,
                 "allowChangeFilterTypes": True, "useEnhancedTooltips": True}})

# the cover: three real headline cards on the drawn white cards, one transparent navigation button over each tile
cover = [simple_card("kpiCustomers", "Customers", "Customers", (x + 8, y + 8, w - 16, h - 16), 1000, None, 0) for (x, y, w, h) in HOME_KPI[:1]]
cover += [simple_card("kpiRevenue", "Revenue Card", "Net revenue, GBP", (HOME_KPI[1][0] + 8, HOME_KPI[1][1] + 8, HOME_KPI[1][2] - 16, HOME_KPI[1][3] - 16), 1001, "1000000D", 1),
          simple_card("kpiAtRisk", "At-Risk Customers", "Customers at risk", (HOME_KPI[2][0] + 8, HOME_KPI[2][1] + 8, HOME_KPI[2][2] - 16, HOME_KPI[2][3] - 16), 1002, None, 0)]
cover += [nav_button(st, f"tile{i}{label.split()[0]}"[:50], target, x, y, TILE_W, TILE_H, 100 + i, f"Open {label}")
          for i, ((label, target, _), (x, y)) in enumerate(zip(NAV[1:], TILES))]
ALL = [("pg00Home", "Home", cover)] + [(pid, name, v) for pid, name, v, _, _ in PAGES]
write(DEF / "pages/pages.json", {"$schema": f"{L.S}/pagesMetadata/1.0.0/schema.json", "pageOrder": [p[0] for p in ALL], "activePageName": "pg00Home"})
count = 0
for pid, name, visuals in ALL:
    page = {"$schema": f"{L.S}/page/2.0.0/schema.json", "name": pid, "displayName": name, "displayOption": "FitToPage", "width": 1280, "height": 720,
            "objects": L.page_background(backgrounds[pid], st.dark if pid == "pg00Home" else "#E9EDF1")}
    if pid == "pg03AtRisk":
        page["filterConfig"] = {"filters": AT_RISK_FILTER}
    write(DEF / f"pages/{pid}/page.json", page)
    for v in visuals:
        write(DEF / f"pages/{pid}/visuals/{v['name']}/visual.json", v)
        count += 1
write(HERE / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")

# ================================================================== build-pack documents, from the same specs
pq = ["# 1. Power Query", "", "Written by `build_pbip.py` from the table specs. Power BI reads the clean CSV files in `output/` (`python analysis/pipeline.py`); Power Query only connects, types",
      "and keeps the column names. All logic (keys, scores, cohort months) is done in the pipeline. The parameter `OutputFolder` holds the full path of the `output\\` folder,",
      "with a closing backslash. There is one query per table, so every query is Dimensions or Facts; no staging query and no disabled query.", ""]
for t in TABLES:
    if t["kind"] == "m" and t["name"] != "_Measures":
        pq += [f"## {t['name']}", "", "```m", t["m"], "```", ""]
write(HERE / "01-power-query.md", "\n".join(pq))
visuals_json = [json.dumps(v) for _, _, vs in ALL for v in vs]
usage = {}
for t in TABLES:
    n_measures = sum((f"{t['name']}[" in m["expr"] or f"'{t['name']}'[" in m["expr"] or f"( {t['name']} )" in m["expr"]) for m in MEASURES)
    n_visuals = sum(f'"Entity": "{t["name"]}"' in j for j in visuals_json)
    usage[t["name"]] = (n_measures, n_visuals)
diagram_path = ROOT / "docs" / "star-schema.drawio.svg"
write_diagram(TABLES, REL, ROWS, diagram_path)
write_layout(TABLES, SEM / "diagramLayout.json")
n_active = sum(1 for r_ in REL if len(r_) == 4 or r_[4])
md = ["# 2. Model", "",
      "**Process and grain (M1).** Two business processes. `Invoice`: one row per invoice, a purchase or a return, of a scored customer. "
      "`Cohort Activity`: one row per customer and month since the first purchase in which the customer bought. The two facts share `Customer` and `Date`.", "",
      f"![Data model: Invoice and Cohort Activity in the middle with Customer between them, Date above and Invoice Type beside them; {len(REL)} relationships]"
      "(../docs/star-schema.drawio.svg)", "",
      "The diagram is `docs/star-schema.drawio.svg` (editable in app.diagrams.net). `diagramLayout.json` opens Model view in the same arrangement, facts in the middle, dimensions around them.", "",
      "## Tables and grain", "", "| Table | Kind | Grain | Rows |", "|---|---|---|---|"]
md += [f"| `{t['name']}` | {t['role']} | {t['grain']} | {ROWS[t['name']]:,} |" if ROWS[t["name"]] else f"| `{t['name']}` | {t['role']} | {t['grain']} | |" for t in TABLES]
md += ["", f"{len(TABLES) - 1} data tables and `_Measures` ({len(MEASURES)} measures, display folders: Customers, Revenue, Cohorts). Row counts are the ones the pipeline wrote to `numbers.json`.", "",
       "## Relationships", "",
       f"{len(REL)} relationships, {n_active} active and {len(REL) - n_active} inactive. All many to one, single direction, filtering from the dimension to the fact. No bridge, no bidirectional filter.", "",
       "| From (many) | To (one) | Cardinality | Direction | Active |", "|---|---|---|---|---|"]
md += [f"| `{r_[0]}`[{r_[1]}] | `{r_[2]}`[{r_[3]}] | many to one | single, one to many | {'no' if len(r_) == 5 and not r_[4] else 'yes'} |" for r_ in REL]
md += ["", "Filter paths: every dimension is one hop from a fact. A filter on `Customer` (country, group or a score) reaches `Invoice` and `Cohort Activity`; "
       "a filter on `Date` reaches each fact; `Invoice Type` reaches `Invoice`. No dimension looks up another dimension and no fact reaches another fact.", "",
       "## Date as a role-playing dimension (M5)", "",
       "`Date` is one table with three roles. `Invoice[Invoice Date]` (active) gives revenue by month. `Cohort Activity[Activity Month]` (active) gives customers who bought in a month. "
       "`Cohort Activity[Cohort Month]` (inactive) is the starting month; the measures `Cohort Size`, `Cohort Active Customers` and `Return Rate %` switch to it with `USERELATIONSHIP`, "
       "so the cohort matrix can use `Date[Year Month]` as its rows.", "",
       "## What the data supports, and what I left out", "",
       f"- **Header and line (M3):** not applicable. `invoices.csv` has one row per invoice; the invoice lines were summed in the notebook (Silver layer), so there is no line grain to model.",
       "- **Hierarchies (M4):** none. `Customer[Country]` is a flat list (no continent or region in the data). A customer sits in one group, so `Segment` is one column.",
       "- **Bridge (M6):** none. Each customer has exactly one group (the pipeline stops if one had two), so there is no many-to-many to solve.",
       "- **Unknown member (M8):** not added. No fact or dimension row has a missing key (the pipeline stops if one does), so an Unknown row (key -1) would only put an empty entry in every slicer. "
       "Invoices without a customer ID are outside the analysis, as the README says.",
       "- **Small repeating attributes (M7):** country, group and the three scores with their range texts are columns of `Customer`, not tables of their own, "
       "so every dimension is one hop from a fact (star schema). `Invoice Type` describes the invoice, so it stays a dimension of `Invoice` with a surrogate key.",
       "- **Months since first purchase:** a column of `Cohort Activity`, not a table. It is a count of months, not a descriptive attribute, and nothing else would join to it.",
       "- **Cohort Activity without a numeric column:** a row is the fact (a customer bought in that month), so counting rows counts customers. "
       "Returns have no month offset in the source, so only purchases are in this fact; `Invoice` holds the returns.", "",
       "## Why each table stays (M10)", "", "| Table | Measures that use it | Visuals that use it |", "|---|---|---|"]
md += [f"| `{t['name']}` | {usage[t['name']][0]} | {usage[t['name']][1]} |" if t["name"] != "_Measures" else f"| `{t['name']}` | holds {len(MEASURES)} measures | used by every visual |"
       for t in TABLES]
md += ["", "A table with 0 and 0 would have to go; a table with 0 measures is kept only when a visual or a documented relationship uses it (`Date`, which the matrix and charts use).", "",
       "## Trade-off", "",
       "Country, group, scores and range texts repeat on every `Customer` row. In exchange every attribute is one relationship from a fact. "
       "No speed claim is made: nothing was timed.", "",
       "## Tables", ""]
for t in TABLES:
    md += [f"### {t['name']}", "", t["desc"], "", "| Column | Type | Hidden | Description |", "|---|---|---|---|"]
    md += [f"| {c_['name']} | {c_['dtype']} | {'yes' if c_.get('hidden') else ''} | {c_.get('desc', '')} |" for c_ in t["columns"]]
    md += [""]
write(HERE / "02-model.md", "\n".join(md))
pg = ["# 4. Pages", "", "Written by `build_pbip.py`. Each page is 1280 x 720 with a drawn background (sidebar, cards, KPI icon tiles); visuals sit on the cards.", ""]
for pid, name, visuals in ALL:
    pg += [f"## {name} (`{pid}`)", "", "| Visual | Type | Fields |", "|---|---|---|"]
    for v in visuals:
        vv = v["visual"]
        fields = [p["nativeQueryRef"] for role in vv.get("query", {}).get("queryState", {}).values() for p in role["projections"]]
        pg.append(f"| {v['name']} | {vv['visualType']} | {', '.join(fields)} |")
    pg.append("")
write(HERE / "04-pages.md", "\n".join(pg))
print(f"written {NAME}.pbip: {len(ALL)} pages, {count} visuals, {len(MEASURES)} measures, {len(TABLES)} tables, {len(REL)} relationships, {len(backgrounds)} backgrounds")
for name, (a, b) in usage.items():
    print(f"  {name}: {a} measures, {b} visuals")
