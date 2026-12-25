# 6. Checks: the numbers each page must show

**Not run in Power BI Desktop.** These numbers come from `analysis/baseline.py`, which computes them from `data/customers.csv` and
`data/invoices.csv` with the standard library, and again from the model tables in `output/`. The two agree. The DAX measures have not been
run in an engine: the first Refresh in Desktop must show the same values. If a visual differs, the measure or the relationship is wrong.

`python analysis/baseline.py --write` rewrites this file and `baseline.json`; `python analysis/baseline.py` compares `output/` with `baseline.json`.

## Row counts (`numbers.json`)

Every table loaded must have exactly these rows: see `numbers.json` (`table_rows`) and the table in `02-model.md`.

## Home and Overview

| Check | Visual (measure) | Must show |
|---|---|---|
| C1 | Customers (`Customers`) | 5,832 |
| C2 | Revenue, net of returns (`Revenue`) | GBP 16,361,570 |
| C3 | Purchase invoices (`Purchase Invoices`) | 36,573 (7,234 more invoices are returns) |
| C4 | Average order value (`Average Order Value`: purchases only, returns left out) | GBP 466.52 on GBP 17,062,036 of purchases |
| C5 | Customers who came back (`Repeat Customers %`) | 72.6% (4,233 customers with two or more purchase invoices) |
| C6 | Good customers at risk (`At-Risk Customers`) | 631 |
| C7 | Revenue from at-risk customers (`At-Risk Revenue`) | GBP 1,978,042 |
| C8 | Revenue by month, last three months of the area chart | 2011-10 GBP 961,966, 2011-11 GBP 1,112,796, 2011-12 GBP 338,152 (the data stops on 9 December 2011) |

**C9** The five groups (bar chart and table, one row per group; `Customers`, `Customer Share %`, `Revenue`, `Revenue Share %`, medians):

| Group | Customers | Share of customers | Revenue | Share of revenue | Days since last order (median) | Orders (median) | Spend (median) |
|---|---|---|---|---|---|---|---|
| Champions | 1,772 | 30.4% | GBP 12,619,473 | 77.1% | 22 | 9 | GBP 3,102 |
| Loyal | 779 | 13.4% | GBP 551,754 | 3.4% | 30 | 3 | GBP 653 |
| New | 364 | 6.2% | GBP 136,347 | 0.8% | 45.5 | 1 | GBP 266 |
| At risk | 631 | 10.8% | GBP 1,978,042 | 12.1% | 226 | 6 | GBP 1,972 |
| Lost | 2,286 | 39.2% | GBP 1,075,954 | 6.6% | 396 | 1 | GBP 341 |

## Groups and At risk pages

**C10** The cards of the Groups page, with one group chosen, are that group's row of the C9 table.

**C11** The first row of the customer table (biggest spend first), one group at a time. On the At risk page the first row is the At risk row:

| Group | Customer | Country | Last order | Days since | Orders | Spend |
|---|---|---|---|---|---|---|
| Champions | 18102 | United Kingdom | 2011-12-09 | 1 | 145 | GBP 578,408.64 |
| Loyal | 13365 | United Kingdom | 2011-11-06 | 34 | 2 | GBP 2,164.32 |
| New | 12752 | Norway | 2011-09-19 | 82 | 1 | GBP 4,366.78 |
| At risk | 16754 | United Kingdom | 2010-12-02 | 373 | 29 | GBP 54,692.82 |
| Lost | 13687 | United Kingdom | 2010-09-27 | 439 | 1 | GBP 11,880.84 |

## Return by starting month page

| Check | Visual (measure) | Must show |
|---|---|---|
| C12 | New customers who bought again the next month (`New Customers Back Next Month %`) | 20.8% (1,009 of 4,856 customers who started between January 2010 and November 2011) |
| C13 | Customers who came back at least once (`Repeat Customers %`) | 72.6% |
| C14 | Matrix, month 0 column (`Return Rate %`) | 100.0% on every row |
| C15 | Matrix, month 1 column | Dec 2009 35.1%, Jan 2010 21.5%, Oct 2011 32.0%, Nov 2011 14.2%; Dec 2011 has no month 1 |
| C16 | Line chart, customers who bought in a month (`Active Customers`) | Dec 2009 949, Nov 2011 1,658, Dec 2011 613 |

## The country slicer

**C17** With the slicer set to United Kingdom, Customers shows 5,319, and every share is a share of UK customers. The slicer lists 41 countries.

## Model checks

| Check | What | Must hold |
|---|---|---|
| C18 | `Cohort Activity` rows | 25,482; month 0 has 5,832 rows, one per customer, so the cohort size equals `Customers` |
| C19 | Customer spend column (`Customer[Lifetime Spend]`) summed | equals `Revenue` (GBP 16,361,570) |
| C20 | Median spend of all customers (`Median Spend`) | GBP 844; median days since last order 96; median orders 3 |

## If a number is wrong

| Symptom | Likely cause |
|---|---|
| Every share shows 100% | The share measure does not clear both segment columns (`REMOVEFILTERS ( Customer[Segment], Customer[Segment Key] )`) |
| Every cell of the cohort matrix shows 100% or the cohort size changes by column | `Cohort Size` does not set `Months Since First Purchase` to 0, or a relationship is both directions |
| The cohort matrix rows are empty | `Cohort Activity[Cohort Month]` to `Date[Date]` is missing, or `USERELATIONSHIP` is missing in the Cohort measures |
| Revenue or dates wrong by 100 times or not loading | The `"en-US"` culture is missing from the Changed Type step |
