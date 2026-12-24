"""Write one clean CSV per model table to output/, from the two files the notebook writes (data/customers.csv, data/invoices.csv).

    python analysis/pipeline.py

Every dimension gets a surrogate integer key. The script stops if a key is missing, a key repeats, or a total differs from the source,
so Power BI never loads a broken table. Row counts and control totals go to numbers.json at the repo root.
The Date table is not written here: it is a DAX calculated table (powerbi/build_pbip.py).
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from config import load_config  # noqa: E402

OUT = ROOT / "output"
cfg = load_config()
currency = cfg["client"]["currency"]

customers = pd.read_csv(ROOT / "data" / "customers.csv", dtype={"customer_id": str}, parse_dates=["first_purchase", "last_purchase", "cohort_month"])
invoices = pd.read_csv(ROOT / "data" / "invoices.csv", dtype={"invoice": str, "customer_id": str}, parse_dates=["invoice_date"])


def need(ok, message):
    if not ok:
        raise SystemExit("pipeline stopped: " + message)


def keyed(values, name, order=None):
    """A dimension table: one row per distinct value, surrogate key 1..n in the given order."""
    values = sorted(set(values)) if order is None else order
    return pd.DataFrame({f"{name}_key": range(1, len(values) + 1), name: values})


# ---------------------------------------------------------------- source checks
need(customers["customer_id"].is_unique, "customer_id repeats in customers.csv")
need(invoices["invoice"].is_unique, "an invoice number repeats in invoices.csv")
need(customers.notna().all().all(), "customers.csv has an empty cell")
need(invoices.drop(columns="month_offset").notna().all().all(), "invoices.csv has an empty cell outside month_offset")
need(invoices["customer_id"].isin(customers["customer_id"]).all(), "an invoice has no customer")
need(customers["customer_id"].isin(invoices["customer_id"]).all(), "a customer has no invoice")
need(customers.groupby("segment")["segment_order"].nunique().max() == 1, "a segment has two orders")

# ---------------------------------------------------------------- dimensions
ids = sorted(customers["customer_id"], key=lambda v: (len(v), v))
customer_key = {cid: i for i, cid in enumerate(ids, 1)}
country = keyed(customers["country"], "country")
segments = customers[["segment", "segment_order"]].drop_duplicates().sort_values("segment_order")
need(list(segments["segment_order"]) == list(range(1, len(segments) + 1)), "segment_order is not 1..n")
segment = pd.DataFrame({"segment_key": segments["segment_order"].values, "segment": segments["segment"].values})
invoice_type = keyed(invoices["invoice_type"], "invoice_type", ["Purchase", "Return"])
need(set(invoices["invoice_type"]) <= set(invoice_type["invoice_type"]), "unknown invoice type")


def score_table(name, column, label):
    """Scores are 1 to score_levels; the range column says what the score means in this data."""
    rows = []
    for score, part in customers.groupby(column):
        lo, hi = part[label[0]].min(), part[label[0]].max()
        rows.append({f"{name}_score_key": int(score), f"{name}_score": int(score), f"{name}_range": label[1](lo, hi)})
    return pd.DataFrame(rows)


days = lambda lo, hi: f"{lo:,} to {hi:,} days since last order"
orders = lambda lo, hi: "1 order" if lo == hi == 1 else f"{lo:,} to {hi:,} orders"
spend = lambda lo, hi: f"{currency} {lo:,.0f} to {hi:,.0f} spent"
r_score = score_table("r", "r_score", ("recency_days", days))
f_score = score_table("f", "f_score", ("orders", orders))
m_score = score_table("m", "m_score", ("spend", spend))
for t, n in ((r_score, "r"), (f_score, "f"), (m_score, "m")):
    need(list(t[f"{n}_score_key"]) == list(range(1, cfg["rules"]["score_levels"] + 1)), f"{n}_score is not 1..{cfg['rules']['score_levels']}")

dim_customer = pd.DataFrame({
    "customer_key": customers["customer_id"].map(customer_key),
    "customer_id": customers["customer_id"],
    "country_key": customers["country"].map(dict(zip(country["country"], country["country_key"]))),
    "segment_key": customers["segment_order"],
    "r_score_key": customers["r_score"], "f_score_key": customers["f_score"], "m_score_key": customers["m_score"],
    "first_purchase": customers["first_purchase"].dt.date, "last_purchase": customers["last_purchase"].dt.date,
    "days_since_last_order": customers["recency_days"], "orders": customers["orders"], "lifetime_spend": customers["spend"].round(2),
}).sort_values("customer_key")

# ---------------------------------------------------------------- facts
fact_invoice = pd.DataFrame({
    "invoice_number": invoices["invoice"],
    "customer_key": invoices["customer_id"].map(customer_key),
    "invoice_date": invoices["invoice_date"].dt.date,
    "invoice_type_key": invoices["invoice_type"].map(dict(zip(invoice_type["invoice_type"], invoice_type["invoice_type_key"]))),
    "amount": invoices["amount"].round(2),
}).sort_values(["invoice_date", "invoice_number"]).reset_index(drop=True)
fact_invoice.insert(0, "invoice_key", range(1, len(fact_invoice) + 1))

purchases = invoices[invoices["invoice_type"] == "Purchase"].merge(customers[["customer_id", "cohort_month"]], on="customer_id")
purchases["activity_month"] = purchases["invoice_date"].dt.to_period("M").dt.to_timestamp()
months_between = (purchases["activity_month"].dt.year - purchases["cohort_month"].dt.year) * 12 + (
    purchases["activity_month"].dt.month - purchases["cohort_month"].dt.month)
need((months_between == purchases["month_offset"]).all(), "month_offset does not match the invoice month minus the starting month")
activity = purchases.drop_duplicates(["customer_id", "month_offset"]).copy()
fact_cohort = pd.DataFrame({
    "customer_key": activity["customer_id"].map(customer_key),
    "cohort_month": activity["cohort_month"].dt.date,
    "activity_month": activity["activity_month"].dt.date,
    "months_since_first_purchase": activity["month_offset"].astype(int),
}).sort_values(["customer_key", "months_since_first_purchase"]).reset_index(drop=True)
need(int((fact_cohort["months_since_first_purchase"] == 0).sum()) == len(customers),
     "a customer has no purchase in the starting month, so month 0 would not equal the cohort size")

# ---------------------------------------------------------------- keys and totals
tables = {"fact_invoice": fact_invoice, "fact_cohort_activity": fact_cohort, "dim_customer": dim_customer, "dim_country": country,
          "dim_segment": segment, "dim_r_score": r_score, "dim_f_score": f_score, "dim_m_score": m_score, "dim_invoice_type": invoice_type}
need(fact_invoice["invoice_key"].is_unique and dim_customer["customer_key"].is_unique, "a surrogate key repeats")
for fact, col, dim, dcol in [(fact_invoice, "customer_key", dim_customer, "customer_key"), (fact_invoice, "invoice_type_key", invoice_type, "invoice_type_key"),
                             (fact_cohort, "customer_key", dim_customer, "customer_key"), (dim_customer, "country_key", country, "country_key"),
                             (dim_customer, "segment_key", segment, "segment_key"), (dim_customer, "r_score_key", r_score, "r_score_key"),
                             (dim_customer, "f_score_key", f_score, "f_score_key"), (dim_customer, "m_score_key", m_score, "m_score_key")]:
    need(fact[col].notna().all() and fact[col].isin(dim[dcol]).all(), f"{col} has a missing or unknown key")
need(not fact_cohort.duplicated(["customer_key", "months_since_first_purchase"]).any(), "Cohort Activity has two rows for one customer and month")
need(round(fact_invoice["amount"].sum() - invoices["amount"].sum(), 2) == 0, "invoice amount total differs from invoices.csv")
need(round(dim_customer["lifetime_spend"].sum() - fact_invoice["amount"].sum(), 2) == 0, "customer spend total differs from invoice amount total")
need(fact_cohort["activity_month"].min() >= pd.Timestamp(cfg["report"]["date_start"]).date()
     and invoices["invoice_date"].max().date() <= pd.Timestamp(cfg["report"]["date_end"]).date(), "a date falls outside report.date_start to report.date_end")

OUT.mkdir(exist_ok=True)
for name, frame in tables.items():
    frame.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8", lineterminator="\n")

d0, d1 = pd.Timestamp(cfg["report"]["date_start"]), pd.Timestamp(cfg["report"]["date_end"])
numbers = {
    "table_rows": {"Invoice": len(fact_invoice), "Cohort Activity": len(fact_cohort), "Customer": len(dim_customer), "Country": len(country),
                   "Segment": len(segment), "R Score": len(r_score), "F Score": len(f_score), "M Score": len(m_score),
                   "Invoice Type": len(invoice_type), "Date": (d1 - d0).days + 1, "_Measures": 0},
    "control_totals": {"revenue_net": round(float(fact_invoice["amount"].sum()), 2), "customers": len(dim_customer),
                       "invoices": len(fact_invoice), "customer_spend_total": round(float(dim_customer["lifetime_spend"].sum()), 2)},
    "date_range": {"date_table_start": str(d0.date()), "date_table_end": str(d1.date()),
                   "first_invoice": str(invoices["invoice_date"].min().date()), "last_invoice": str(invoices["invoice_date"].max().date())},
    "keys": {"missing_foreign_keys": 0, "unknown_member_rows": 0,
             "note": "No row has a missing key, so no Unknown member (key -1) was added: it would only put an empty entry in every slicer."},
}
(ROOT / "numbers.json").write_text(json.dumps(numbers, indent=2) + "\n", encoding="utf-8")
print(f"wrote {len(tables)} tables to output/; numbers.json: {numbers['table_rows']}")
