"""Headline numbers of the Power BI model, computed two independent ways and compared.

    python analysis/baseline.py --write   # compute from data/customers.csv and data/invoices.csv, save powerbi/baseline.json and powerbi/06-checks.md
    python analysis/baseline.py           # compute from the model tables in output/ (analysis/pipeline.py) and compare with powerbi/baseline.json

Standard library only, so it shares no code with the pipeline. The numbers are what the Power BI measures must show; the DAX itself
has not been run (see powerbi/06-checks.md).
"""
import csv
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
BASELINE = ROOT / "powerbi" / "baseline.json"
CHECKS = ROOT / "powerbi" / "06-checks.md"
SEGMENTS = ["Champions", "Loyal", "New", "At risk", "Lost"]
CURRENCY = "GBP"


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def from_source():
    """customers: id, country, segment, orders, spend, recency, first/last purchase. invoices: customer, date, type, amount. activity: (customer, cohort month, offset)."""
    cust = [{"id": r["customer_id"], "country": r["country"], "segment": r["segment"], "orders": int(r["orders"]), "spend": float(r["spend"]),
             "days": int(r["recency_days"]), "last": r["last_purchase"], "cohort": r["cohort_month"][:7]} for r in read(ROOT / "data" / "customers.csv")]
    cohort = {c["id"]: c["cohort"] for c in cust}
    inv = [{"customer": r["customer_id"], "date": r["invoice_date"], "type": r["invoice_type"], "amount": float(r["amount"]), "offset": r["month_offset"]}
           for r in read(ROOT / "data" / "invoices.csv")]
    act = {(i["customer"], cohort[i["customer"]], int(i["offset"]), i["date"][:7]) for i in inv if i["type"] == "Purchase"}
    return cust, inv, act


def from_model():
    """The same three lists, rebuilt by joining the model tables on their surrogate keys."""
    country = {r["country_key"]: r["country"] for r in read(OUT / "dim_country.csv")}
    segment = {r["segment_key"]: r["segment"] for r in read(OUT / "dim_segment.csv")}
    itype = {r["invoice_type_key"]: r["invoice_type"] for r in read(OUT / "dim_invoice_type.csv")}
    cust, by_key = [], {}
    for r in read(OUT / "dim_customer.csv"):
        c = {"id": r["customer_id"], "country": country[r["country_key"]], "segment": segment[r["segment_key"]], "orders": int(r["orders"]),
             "spend": float(r["lifetime_spend"]), "days": int(r["days_since_last_order"]), "last": r["last_purchase"], "cohort": None}
        cust.append(c)
        by_key[r["customer_key"]] = c
    inv = [{"customer": by_key[r["customer_key"]]["id"], "date": r["invoice_date"], "type": itype[r["invoice_type_key"]], "amount": float(r["amount"])}
           for r in read(OUT / "fact_invoice.csv")]
    act = set()
    for r in read(OUT / "fact_cohort_activity.csv"):
        c = by_key[r["customer_key"]]
        c["cohort"] = r["cohort_month"][:7]
        act.add((c["id"], r["cohort_month"][:7], int(r["months_since_first_purchase"]), r["activity_month"][:7]))
    return cust, inv, act


def pct(a, b, digits=1):
    return round(100.0 * a / b, digits)


def headline(cust, inv, act):
    n = len(cust)
    purchases = [i for i in inv if i["type"] == "Purchase"]
    revenue = sum(i["amount"] for i in inv)
    purchase_revenue = sum(i["amount"] for i in purchases)
    by_seg = {s: [c for c in cust if c["segment"] == s] for s in SEGMENTS}
    seg_rev = defaultdict(float)
    seg_of = {c["id"]: c["segment"] for c in cust}
    for i in inv:
        seg_rev[seg_of[i["customer"]]] += i["amount"]
    segments = {s: {"customers": len(by_seg[s]), "customer_share_pct": pct(len(by_seg[s]), n), "revenue": round(seg_rev[s]),
                    "revenue_share_pct": pct(seg_rev[s], revenue),
                    "median_days_since_last_order": statistics.median(c["days"] for c in by_seg[s]),
                    "median_orders": statistics.median(c["orders"] for c in by_seg[s]),
                    "median_spend": round(statistics.median(c["spend"] for c in by_seg[s]))} for s in SEGMENTS}
    month_rev = defaultdict(float)
    for i in inv:
        month_rev[i["date"][:7]] += i["amount"]
    last3 = {m: round(month_rev[m]) for m in sorted(month_rev)[-3:]}
    ids_by_cohort = defaultdict(set)
    for c in cust:
        ids_by_cohort[c["cohort"]].add(c["id"])
    back1 = defaultdict(set)
    for cid, coh, off, _ in act:
        if off == 1:
            back1[coh].add(cid)
    months = sorted(ids_by_cohort)
    scope = months[1:-1]  # first month also holds older customers, last month has no next month yet
    scope_n = sum(len(ids_by_cohort[m]) for m in scope)
    scope_back = sum(len(back1[m]) for m in scope)
    active_by_month = defaultdict(set)
    for cid, _, _, month in act:
        active_by_month[month].add(cid)
    first_months = {m: pct(len(back1[m]), len(ids_by_cohort[m])) for m in ("2009-12", "2010-01", "2011-10", "2011-11")}
    top = {}
    for s in SEGMENTS:
        c = max(by_seg[s], key=lambda x: x["spend"])
        top[s] = {"customer_id": c["id"], "country": c["country"], "last_order": c["last"], "days_since": c["days"], "orders": c["orders"], "spend": round(c["spend"], 2)}
    return {
        "customers": n,
        "invoices": len(inv), "purchase_invoices": len(purchases), "return_invoices": len(inv) - len(purchases),
        "revenue_net": round(revenue, 2), "purchase_revenue": round(purchase_revenue, 2), "returns_amount": round(revenue - purchase_revenue, 2),
        "average_order_value": round(purchase_revenue / len(purchases), 2),
        "repeat_customers": sum(c["orders"] >= 2 for c in cust), "repeat_customers_pct": pct(sum(c["orders"] >= 2 for c in cust), n),
        "at_risk_customers": segments["At risk"]["customers"], "at_risk_revenue": segments["At risk"]["revenue"],
        "median_days_since_last_order": statistics.median(c["days"] for c in cust), "median_orders": statistics.median(c["orders"] for c in cust),
        "median_spend": round(statistics.median(c["spend"] for c in cust)),
        "uk_customers": sum(c["country"] == "United Kingdom" for c in cust), "countries": len({c["country"] for c in cust}),
        "segments": segments,
        "revenue_last_three_months": last3,
        "biggest_customer_per_segment": top,
        "cohort_activity_rows": len(act), "cohort_month_0_rows": sum(1 for a in act if a[2] == 0),
        "new_customers_back_next_month": {"customers": scope_n, "back": scope_back, "pct": pct(scope_back, scope_n)},
        "back_next_month_pct_by_cohort": first_months,
        "customers_who_bought_in_month": {m: len(active_by_month[m]) for m in ("2009-12", "2011-11", "2011-12")},
    }


def fmt(v):
    return f"{CURRENCY} {v:,.0f}"


def write_checks(b):
    s = b["segments"]
    rows = "\n".join(f"| {name} | {s[name]['customers']:,} | {s[name]['customer_share_pct']}% | {fmt(s[name]['revenue'])} | {s[name]['revenue_share_pct']}% | "
                     f"{s[name]['median_days_since_last_order']:g} | {s[name]['median_orders']:g} | {fmt(s[name]['median_spend'])} |" for name in SEGMENTS)
    top = "\n".join(f"| {name} | {t['customer_id']} | {t['country']} | {t['last_order']} | {t['days_since']} | {t['orders']} | {CURRENCY} {t['spend']:,.2f} |"
                    for name, t in b["biggest_customer_per_segment"].items())
    m3 = ", ".join(f"{m} {fmt(v)}" for m, v in b["revenue_last_three_months"].items())
    c1 = b["back_next_month_pct_by_cohort"]
    text = f"""# 6. Checks: the numbers each page must show

**Not run in Power BI Desktop.** These numbers come from `analysis/baseline.py`, which computes them from `data/customers.csv` and
`data/invoices.csv` with the standard library, and again from the model tables in `output/`. The two agree. The DAX measures have not been
run in an engine: the first Refresh in Desktop must show the same values. If a visual differs, the measure or the relationship is wrong.

`python analysis/baseline.py --write` rewrites this file and `baseline.json`; `python analysis/baseline.py` compares `output/` with `baseline.json`.

## Row counts (`numbers.json`)

Every table loaded must have exactly these rows: see `numbers.json` (`table_rows`) and the table in `02-model.md`.

## Home and Overview

| Check | Visual (measure) | Must show |
|---|---|---|
| C1 | Customers (`Customers`) | {b['customers']:,} |
| C2 | Revenue, net of returns (`Revenue`) | {fmt(b['revenue_net'])} |
| C3 | Purchase invoices (`Purchase Invoices`) | {b['purchase_invoices']:,} ({b['return_invoices']:,} more invoices are returns) |
| C4 | Average order value (`Average Order Value`: purchases only, returns left out) | {CURRENCY} {b['average_order_value']:,.2f} on {fmt(b['purchase_revenue'])} of purchases |
| C5 | Customers who came back (`Repeat Customers %`) | {b['repeat_customers_pct']}% ({b['repeat_customers']:,} customers with two or more purchase invoices) |
| C6 | Good customers at risk (`At-Risk Customers`) | {b['at_risk_customers']:,} |
| C7 | Revenue from at-risk customers (`At-Risk Revenue`) | {fmt(b['at_risk_revenue'])} |
| C8 | Revenue by month, last three columns of the column chart | {m3} (the data stops on 9 December 2011) |

**C9** The five groups (bar chart and table, one row per group; `Customers`, `Customer Share %`, `Revenue`, `Revenue Share %`, medians):

| Group | Customers | Share of customers | Revenue | Share of revenue | Days since last order (median) | Orders (median) | Spend (median) |
|---|---|---|---|---|---|---|---|
{rows}

## Groups and At risk pages

**C10** The cards of the Groups page, with one group chosen, are that group's row of the C9 table.

**C11** The first row of the customer table (biggest spend first), one group at a time. On the At risk page the first row is the At risk row:

| Group | Customer | Country | Last order | Days since | Orders | Spend |
|---|---|---|---|---|---|---|
{top}

## Return by starting month page

| Check | Visual (measure) | Must show |
|---|---|---|
| C12 | New customers who bought again the next month (`New Customers Back Next Month %`) | {b['new_customers_back_next_month']['pct']}% ({b['new_customers_back_next_month']['back']:,} of {b['new_customers_back_next_month']['customers']:,} customers who started between January 2010 and November 2011) |
| C13 | Customers who came back at least once (`Repeat Customers %`) | {b['repeat_customers_pct']}% |
| C14 | Matrix, month 0 column (`Return Rate %`) | 100.0% on every row |
| C15 | Matrix, month 1 column | Dec 2009 {c1['2009-12']}%, Jan 2010 {c1['2010-01']}%, Oct 2011 {c1['2011-10']}%, Nov 2011 {c1['2011-11']}%; Dec 2011 has no month 1 |
| C16 | Line chart, customers who bought in a month (`Active Customers`) | Dec 2009 {b['customers_who_bought_in_month']['2009-12']:,}, Nov 2011 {b['customers_who_bought_in_month']['2011-11']:,}, Dec 2011 {b['customers_who_bought_in_month']['2011-12']:,} |

## The country slicer

**C17** With the slicer set to United Kingdom, Customers shows {b['uk_customers']:,}, and every share is a share of UK customers. The slicer lists {b['countries']} countries.

## Model checks

| Check | What | Must hold |
|---|---|---|
| C18 | `Cohort Activity` rows | {b['cohort_activity_rows']:,}; month 0 has {b['cohort_month_0_rows']:,} rows, one per customer, so the cohort size equals `Customers` |
| C19 | Customer spend column (`Customer[Lifetime Spend]`) summed | equals `Revenue` ({fmt(b['revenue_net'])}) |
| C20 | Median spend of all customers (`Median Spend`) | {fmt(b['median_spend'])}; median days since last order {b['median_days_since_last_order']:g}; median orders {b['median_orders']:g} |

## If a number is wrong

| Symptom | Likely cause |
|---|---|
| Every share shows 100% | The share measure does not clear the filter on the `Segment` table (`REMOVEFILTERS ( Segment )`) |
| Every cell of the cohort matrix shows 100% or the cohort size changes by column | `Cohort Size` does not set `Months Since First Purchase` to 0, or a relationship is both directions |
| The cohort matrix rows are empty | `Cohort Activity[Cohort Month]` to `Date[Date]` is missing, or `USERELATIONSHIP` is missing in the Cohort measures |
| Revenue or dates wrong by 100 times or not loading | The `"en-US"` culture is missing from the Changed Type step |
"""
    CHECKS.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    if "--write" in sys.argv:
        b = headline(*from_source())
        BASELINE.write_text(json.dumps(b, indent=2) + "\n", encoding="utf-8")
        write_checks(b)
        print(f"wrote {BASELINE.name} and {CHECKS.name}: {b['customers']:,} customers, revenue {b['revenue_net']:,.2f}, "
              f"{b['new_customers_back_next_month']['pct']}% of new customers back next month")
        sys.exit(0)
    now = headline(*from_model())
    before = json.loads(BASELINE.read_text(encoding="utf-8"))
    bad = [k for k in before if before[k] != now.get(k)]
    for k in bad:
        print("DIFFERENT:", k, "\n  source", before[k], "\n  model ", now.get(k))
    print(f"baseline check: {len(before) - len(bad)} of {len(before)} headline groups identical")
    sys.exit(1 if bad else 0)
