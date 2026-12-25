"""Every measure of the model, as data. build_pbip.py writes them to TMDL and to powerbi/03-measures.dax."""
GBP = '"GBP "'
M = []


def add(folder, name, expr, fmt, desc, category=None):
    M.append({"folder": folder, "name": name, "expr": expr, "fmt": fmt, "desc": desc, "category": category})


# ------------------------------------------------------------------ Customers
F = "Customers"
add(F, "Customers", "COUNTROWS ( Customer )", "#,0",
    "Number of scored customers in the current filter (group, country).")
add(F, "Customer Share %", """VAR _here = [Customers]
VAR _all = CALCULATE ( [Customers], REMOVEFILTERS ( Customer[Segment], Customer[Segment Key] ) )
RETURN
    DIVIDE ( _here, _all )""", "0.0%",
    "This group's customers as a share of all customers. The country filter still applies; the group filter is lifted.")
add(F, "Median Days Since Order", "MEDIAN ( Customer[Days Since Last Order] )", "#,0",
    "Median days from the customer's last purchase to the day after the last purchase in the data.")
add(F, "Median Orders", "MEDIAN ( Customer[Orders] )", "#,0.0", "Median number of purchase invoices per customer.")
add(F, "Median Spend", "MEDIAN ( Customer[Lifetime Spend] )", GBP + "#,0", "Median spend per customer: purchases minus returns.")
add(F, "Repeat Customers %", """VAR _repeat = CALCULATE ( [Customers], Customer[Orders] >= 2 )
RETURN
    DIVIDE ( _repeat, [Customers] )""", "0.0%", "Share of customers with two or more purchase invoices.")
add(F, "At-Risk Customers", 'CALCULATE ( [Customers], REMOVEFILTERS ( Customer[Segment], Customer[Segment Key] ), Customer[Segment] = "At risk" )', "#,0",
    "Good customers who stopped buying. Always the At risk group, whatever group is chosen; the country filter still applies.")

# ------------------------------------------------------------------ Revenue
F = "Revenue"
add(F, "Revenue", "SUM ( Invoice[Amount] )", GBP + "#,0", "Purchases minus returns, in pounds.")
add(F, "Revenue Card", "[Revenue]", "#,0.0", "Revenue in millions of pounds, short enough for a KPI card.")
add(F, "Revenue Share %", """VAR _here = [Revenue]
VAR _all = CALCULATE ( [Revenue], REMOVEFILTERS ( Customer[Segment], Customer[Segment Key] ) )
RETURN
    DIVIDE ( _here, _all )""", "0.0%",
    "This group's revenue as a share of all revenue. The country filter still applies; the group filter is lifted.")
add(F, "Purchase Revenue", 'CALCULATE ( [Revenue], \'Invoice Type\'[Invoice Type] = "Purchase" )', GBP + "#,0",
    "Revenue of purchase invoices only, before returns are taken off.")
add(F, "Purchase Invoices", 'CALCULATE ( COUNTROWS ( Invoice ), \'Invoice Type\'[Invoice Type] = "Purchase" )', "#,0",
    "Number of purchase invoices. Returns are not counted.")
add(F, "Average Order Value", "DIVIDE ( [Purchase Revenue], [Purchase Invoices] )", GBP + "#,0.00",
    "Purchase revenue divided by purchase invoices: what an average order is worth before returns.")
add(F, "At-Risk Revenue Card", "[At-Risk Revenue]", "#,0.00", "Revenue at stake, shown in millions on a KPI card.")
add(F, "At-Risk Revenue", 'CALCULATE ( [Revenue], REMOVEFILTERS ( Customer[Segment], Customer[Segment Key] ), Customer[Segment] = "At risk" )', GBP + "#,0",
    "What the at-risk customers have spent so far: the revenue at stake. The country filter still applies.")

# ------------------------------------------------------------------ Cohorts
F = "Cohorts"
BY_COHORT = "USERELATIONSHIP ( 'Cohort Activity'[Cohort Month], 'Date'[Date] )"
add(F, "Active Customers", "COUNTROWS ( 'Cohort Activity' )", "#,0",
    "Customers who bought: one Cohort Activity row is one customer in one month. Use it by Date (activity month) or by months since the first purchase.")
add(F, "Cohort Size", f"""CALCULATE (
    COUNTROWS ( 'Cohort Activity' ),
    'Cohort Activity'[Months Since First Purchase] = 0,
    {BY_COHORT}
)""", "#,0",
    "Customers who started in the cohort-matrix row's month: month 0 holds each customer once, and the column filter is replaced. Uses the inactive Cohort Month relationship.")
add(F, "Cohort Active Customers", f"""CALCULATE (
    COUNTROWS ( 'Cohort Activity' ),
    {BY_COHORT}
)""", "#,0",
    "Customers of the row's starting month who bought in the column's month since first purchase. Uses the inactive Cohort Month relationship.")
add(F, "Return Rate %", "DIVIDE ( [Cohort Active Customers], [Cohort Size] )", "0.0%",
    "Share of a starting month's customers who bought in a later month. Rows are Date[Year Month] read as the starting month; columns are months since first purchase.")
add(F, "New Customers Back Next Month %", """VAR _firstMonth =
    CALCULATE ( MIN ( 'Cohort Activity'[Cohort Month] ), REMOVEFILTERS () )
VAR _lastMonth =
    CALCULATE ( MAX ( 'Cohort Activity'[Activity Month] ), REMOVEFILTERS () )
VAR _back =
    CALCULATE (
        COUNTROWS ( 'Cohort Activity' ),
        'Cohort Activity'[Months Since First Purchase] = 1,
        'Cohort Activity'[Cohort Month] > _firstMonth,
        'Cohort Activity'[Cohort Month] < _lastMonth
    )
VAR _started =
    CALCULATE (
        COUNTROWS ( 'Cohort Activity' ),
        'Cohort Activity'[Months Since First Purchase] = 0,
        'Cohort Activity'[Cohort Month] > _firstMonth,
        'Cohort Activity'[Cohort Month] < _lastMonth
    )
RETURN
    DIVIDE ( _back, _started )""", "0.0%",
    "Share of customers who started after the first and before the last month in the data and bought again the next month. Both end months are left out; a slicer does not move the bounds.")

# ------------------------------------------------------------------ Analytics (values of the Analytics pane lines)
F = "Analytics"
add(F, "Median Monthly Revenue", "MEDIANX ( FILTER ( VALUES ( 'Date'[Year Month] ), NOT ISBLANK ( [Revenue] ) ), [Revenue] )", GBP + "#,0",
    "Median of the monthly revenue in the current filter: the dashed line on the revenue-by-month chart.")
add(F, "Median Monthly Active Customers", "MEDIANX ( FILTER ( VALUES ( 'Date'[Year Month] ), NOT ISBLANK ( [Active Customers] ) ), [Active Customers] )", "#,0",
    "Median of the monthly active customers in the current filter: the dashed line on the customers-by-month chart.")

# ------------------------------------------------------------------ SVG (drawn by DAX, shown as images in tables)
F = "SVG"


def bar_svg(value):
    """DAX for a 0 to 1 share drawn as a horizontal bar."""
    return f"""VAR _share = {value}
VAR _bar = ROUND ( MIN ( MAX ( _share, 0 ), 1 ) * 110, 0 )
RETURN
    IF (
        NOT ISBLANK ( _share ),
        "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='120' height='14'><rect x='0' y='3' width='110' height='8' rx='4' fill='%23E5E7EB'/><rect x='0' y='3' width='"
            & _bar & "' height='8' rx='4' fill='%232563EB'/></svg>"
    )"""


add(F, "Revenue Share Bar SVG", bar_svg("[Revenue Share %]"), None, "Share of revenue as a bar.", category="ImageUrl")
add(F, "Spend Bar SVG", bar_svg("""DIVIDE (
    SELECTEDVALUE ( Customer[Lifetime Spend] ),
    CALCULATE ( MAX ( Customer[Lifetime Spend] ), ALLSELECTED ( Customer ) )
)"""), None, "The customer's lifetime spend as a bar against the biggest spend in the list.", category="ImageUrl")
