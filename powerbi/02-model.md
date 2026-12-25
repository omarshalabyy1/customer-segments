# 2. Model

**Process and grain (M1).** Two business processes. `Invoice`: one row per invoice, a purchase or a return, of a scored customer. `Cohort Activity`: one row per customer and month since the first purchase in which the customer bought. The two facts share `Customer` and `Date`.

![Data model: Invoice and Cohort Activity in the middle with Customer between them, Date above and Invoice Type beside them; 6 relationships](../docs/star-schema.drawio.svg)

The diagram is `docs/star-schema.drawio.svg` (editable in app.diagrams.net). `diagramLayout.json` opens Model view in the same arrangement, facts in the middle, dimensions around them.

## Tables and grain

| Table | Kind | Grain | Rows |
|---|---|---|---|
| `Invoice` | Fact | One row per invoice, a purchase or a return, of a scored customer. | 43,807 |
| `Cohort Activity` | Fact | One row per customer and month since the first purchase in which the customer bought at least once (a periodic activity fact without measures: a row is the fact). | 25,482 |
| `Date` | Dimension | One row per calendar day from report.date_start to report.date_end in config/client.yaml (whole years around every invoice). | 1,095 |
| `Customer` | Dimension | One row per scored customer (a customer with an ID and at least one invoice). | 5,832 |
| `Invoice Type` | Dimension | One row per invoice type (two). | 2 |
| `_Measures` | Measures | No rows: holds the measures only. | |

5 data tables and `_Measures` (24 measures, display folders: Customers, Revenue, Cohorts). Row counts are the ones the pipeline wrote to `numbers.json`.

## Relationships

6 relationships, 5 active and 1 inactive. All many to one, single direction, filtering from the dimension to the fact. No bridge, no bidirectional filter.

| From (many) | To (one) | Cardinality | Direction | Active |
|---|---|---|---|---|
| `Invoice`[Customer Key] | `Customer`[Customer Key] | many to one | single, one to many | yes |
| `Invoice`[Invoice Date] | `Date`[Date] | many to one | single, one to many | yes |
| `Invoice`[Invoice Type Key] | `Invoice Type`[Invoice Type Key] | many to one | single, one to many | yes |
| `Cohort Activity`[Customer Key] | `Customer`[Customer Key] | many to one | single, one to many | yes |
| `Cohort Activity`[Activity Month] | `Date`[Date] | many to one | single, one to many | yes |
| `Cohort Activity`[Cohort Month] | `Date`[Date] | many to one | single, one to many | no |

Filter paths: every dimension is one hop from a fact. A filter on `Customer` (country, group or a score) reaches `Invoice` and `Cohort Activity`; a filter on `Date` reaches each fact; `Invoice Type` reaches `Invoice`. No dimension looks up another dimension and no fact reaches another fact.

## Date as a role-playing dimension (M5)

`Date` is one table with three roles. `Invoice[Invoice Date]` (active) gives revenue by month. `Cohort Activity[Activity Month]` (active) gives customers who bought in a month. `Cohort Activity[Cohort Month]` (inactive) is the starting month; the measures `Cohort Size`, `Cohort Active Customers` and `Return Rate %` switch to it with `USERELATIONSHIP`, so the cohort matrix can use `Date[Year Month]` as its rows.

## What the data supports, and what I left out

- **Header and line (M3):** not applicable. `invoices.csv` has one row per invoice; the invoice lines were summed in the notebook (Silver layer), so there is no line grain to model.
- **Hierarchies (M4):** none. `Customer[Country]` is a flat list (no continent or region in the data). A customer sits in one group, so `Segment` is one column.
- **Bridge (M6):** none. Each customer has exactly one group (the pipeline stops if one had two), so there is no many-to-many to solve.
- **Unknown member (M8):** not added. No fact or dimension row has a missing key (the pipeline stops if one does), so an Unknown row (key -1) would only put an empty entry in every slicer. Invoices without a customer ID are outside the analysis, as the README says.
- **Small repeating attributes (M7):** country, group and the three scores with their range texts are columns of `Customer`, not tables of their own, so every dimension is one hop from a fact (star schema). `Invoice Type` describes the invoice, so it stays a dimension of `Invoice` with a surrogate key.
- **Months since first purchase:** a column of `Cohort Activity`, not a table. It is a count of months, not a descriptive attribute, and nothing else would join to it.
- **Cohort Activity without a numeric column:** a row is the fact (a customer bought in that month), so counting rows counts customers. Returns have no month offset in the source, so only purchases are in this fact; `Invoice` holds the returns.

## Why each table stays (M10)

| Table | Measures that use it | Visuals that use it |
|---|---|---|
| `Invoice` | 2 | 0 |
| `Cohort Activity` | 3 | 1 |
| `Date` | 4 | 3 |
| `Customer` | 10 | 17 |
| `Invoice Type` | 2 | 0 |
| `_Measures` | holds 24 measures | used by every visual |

A table with 0 and 0 would have to go; a table with 0 measures is kept only when a visual or a documented relationship uses it (`Date`, which the matrix and charts use).

## Trade-off

Country, group, scores and range texts repeat on every `Customer` row. In exchange every attribute is one relationship from a fact. No speed claim is made: nothing was timed.

## Tables

### Invoice

The invoice fact: one row per purchase or return invoice. Hidden columns only apart from the invoice number; use the measures.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Invoice Key | int64 | yes | Surrogate key of the invoice. |
| Invoice Number | string |  | Invoice number as the shop issued it; a return starts with C. A degenerate dimension: it has no table of its own because it holds nothing but the number. |
| Customer Key | int64 | yes | Key of the Customer this row belongs to. Hidden: use the Customer columns instead. |
| Invoice Date | dateTime | yes | Day the invoice was issued. Joins to the Date table (active). Hidden: use Date. |
| Invoice Type Key | int64 | yes | Key of the Invoice Type this row belongs to. Hidden: use the Invoice Type columns instead. |
| Amount | decimal | yes | Invoice amount in pounds: positive on a purchase, negative on a return. Hidden: use the Revenue measures. |

### Cohort Activity

Periodic activity fact: which customers bought in which month after their first purchase. Counting its rows counts customers, so it answers who came back.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Customer Key | int64 | yes | Key of the Customer this row belongs to. Hidden: use the Customer columns instead. |
| Cohort Month | dateTime | yes | First day of the month of the customer's first purchase. Joins to Date as an inactive relationship, used by the cohort measures. Hidden: use Date. |
| Activity Month | dateTime | yes | First day of a month in which the customer bought. Joins to Date (active). Hidden: use Date. |
| Months Since First Purchase | int64 |  | Whole months from the starting month to the activity month. 0 is the starting month. |

### Date

Calendar: one row per day, marked as the date table. Invoices join on the day; Cohort Activity joins on a month start twice: activity month (active) and cohort month (inactive).

| Column | Type | Hidden | Description |
|---|---|---|---|
| Date | dateTime |  | Calendar day. The invoice joins on the day, the cohort fact on the first day of a month. |
| Year | int64 |  | Calendar year. |
| Year Month Number | int64 | yes | Year times 100 plus month. Sorts the Year Month column. |
| Year Month | string |  | Month and year, for example Dec 2009. On the cohort matrix it is the starting month. |

### Customer

The customers who were scored, with their orders, spend and last purchase. Carries its country, its group and one score each for recency, frequency and spend.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Customer Key | int64 | yes | Surrogate key of the customer. |
| Customer ID | string |  | The shop's customer number, kept as text. |
| Country | string |  | Country of the customer's invoices. A flat list: the data has no continent or region. |
| Segment Key | int64 | yes | Position of the group, 1 to 5 in the order the groups are shown (best first). Sorts the Segment column. |
| Segment | string |  | The group a customer belongs to: Champions, Loyal, New, At risk or Lost. Each customer is in exactly one group. |
| R Score | int64 |  | Recency score from 1 (worst quarter of customers) to 4 (best quarter). |
| R Range | string |  | What the recency score means in this data: the lowest and highest days since the last order among customers with this score. |
| F Score | int64 |  | Frequency score from 1 (worst quarter of customers) to 4 (best quarter). |
| F Range | string |  | What the frequency score means in this data: the lowest and highest number of orders among customers with this score. |
| M Score | int64 |  | Spend score from 1 (worst quarter of customers) to 4 (best quarter). |
| M Range | string |  | What the spend score means in this data: the lowest and highest spend among customers with this score. |
| First Purchase | dateTime |  | Day of the customer's first purchase invoice. |
| Last Purchase | dateTime |  | Day of the customer's last purchase invoice. |
| Days Since Last Order | int64 |  | Days from the last purchase to the day after the last purchase in the data. |
| Orders | int64 |  | Number of purchase invoices of the customer. |
| Lifetime Spend | decimal |  | Purchases minus returns over the whole period, in pounds: the basis of the spend score. Summed over all customers it equals Revenue. |

### Invoice Type

Purchase or return. The revenue measures use it to count purchases and to leave returns out of the average order value.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Invoice Type Key | int64 | yes | Surrogate key of the invoice type. |
| Invoice Type | string |  | Purchase, or Return for an invoice that starts with C and carries a negative amount. |

### _Measures

All measures of the model, in display folders. No data.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Column1 | string | yes | Placeholder column that lets the table exist. Hidden. |
