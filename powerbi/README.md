# Power BI project

`customer-segments.pbip` is a Power BI project: a semantic model written as TMDL and a report written as PBIR. Open the `.pbip` in Power BI Desktop. It was written by scripts and **has not been opened in Desktop yet**, so load, refresh, DAX values and rendering are unverified.

## What the report answers

Most of the revenue comes from about a third of the customers, and good customers stop buying without anyone noticing. Who brings the revenue, who is slipping away, and who should be called first?

| Page | Question it answers |
|---|---|
| Home | States the problem, three headline numbers, and a tile for each page |
| Revenue | Who brings the revenue? Share of customers against share of revenue, revenue and active customers by month, the five groups |
| Groups | Which customers are in each group? Choose a group, see its numbers and its customers, biggest spend first |
| At risk | Who to call first? The at-risk call list and the countries they sit in |
| Scores | How are the groups made? Customers by recency and frequency score, by spend score, and what each score means |
| Return | Do new customers come back? Share of each starting month's customers who bought again, by months since the first purchase |

## Build order

```
python analysis/pipeline.py        # one clean CSV per table in output/, row counts in numbers.json
python analysis/baseline.py --write  # headline numbers from the source files: powerbi/baseline.json, powerbi/06-checks.md
python analysis/baseline.py        # the model tables in output/ give the same numbers
python powerbi/build_pbip.py       # TMDL model, PBIR report, backgrounds, diagram and the documents below
```

Then open `powerbi/customer-segments.pbip`, set the `OutputFolder` parameter if the repo is not at the path it was built for (Transform data), and Refresh.

## Where to change what

| To change | Edit |
|---|---|
| A table, column, relationship or description | `build_pbip.py` (`TABLES`, `REL`), then run it |
| A measure | `measures.py`, then run `build_pbip.py` |
| A page or visual | `build_pbip.py` (the page blocks), then run it |
| Colours and report title | `config/client.yaml`, then `python theme.py` and `build_pbip.py` |
| What the pipeline writes | `analysis/pipeline.py` |

`build_pbip.py` rewrites the model and report folders, `01-power-query.md`, `02-model.md`, `03-measures.dax` and `04-pages.md`. Do not edit those by hand; edits made in Desktop are lost on the next build.

| File | Contents |
|---|---|
| [`01-power-query.md`](01-power-query.md) | The queries, one per table: connect, type, keep names |
| [`02-model.md`](02-model.md) | Grain per table, relationships, the diagram, what was left out and why |
| [`03-measures.dax`](03-measures.dax) | The 18 measures with format strings and display folders |
| [`04-pages.md`](04-pages.md) | Every visual of every page and the fields it uses |
| [`05-theme.json`](05-theme.json) | The theme (`python theme.py` writes it from the config) |
| [`06-checks.md`](06-checks.md) | The numbers each page must show, from `analysis/baseline.py` |
| `baseline.json` | Headline numbers computed from `data/customers.csv` and `data/invoices.csv` |
