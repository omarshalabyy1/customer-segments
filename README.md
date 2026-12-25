<p align="center">
  <img width="100%" src="docs/header.svg" alt="customer-segments: who brings the revenue, and who is slipping away. 30% of customers bring 77% of revenue, and 631 good customers have stopped buying. Two bars compare each group's share of customers with its share of revenue.">
</p>

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1200&color=2DD4BF&center=true&vCenter=true&width=760&lines=Who+brings+the+revenue%3F;Who+is+slipping+away%3F;30%25+of+customers+bring+77%25+of+revenue;Who+to+call+first" alt="Who brings the revenue?">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10">
  <img src="https://img.shields.io/badge/pandas-2.3-150458?style=for-the-badge&logo=pandas&logoColor=white" alt="pandas 2.3">
  <img src="https://img.shields.io/badge/SQL-DuckDB-FFF000?style=for-the-badge&logo=duckdb&logoColor=black" alt="SQL in DuckDB">
  <img src="https://img.shields.io/badge/Power_BI-DAX-F2C811?style=for-the-badge&logo=powerbi&logoColor=black" alt="Power BI and DAX">
  <img src="https://img.shields.io/badge/Jupyter-Notebook-F37626?style=for-the-badge&logo=jupyter&logoColor=white" alt="Jupyter notebook">
</p>

> 📖 **New to data?** [The project explained, from zero](docs/explained.md): every word, every number and the interview questions, in plain words.

<h3 align="center">Most of the revenue comes from a third of the customers, and good customers leave quietly.<br>This finds both, and lists who to call first.</h3>

<p align="center">Everything that changes per client is in <code>config/client.yaml</code> and the file in <code>data/input/</code>.</p>

## The problem

A shop treats every customer the same: the same emails, the same discounts, the same follow-up. Money goes on people who would buy anyway, and good customers stop ordering without anyone noticing until their revenue is already gone.

## 🛠️ The answer

Every customer is scored on three things, and two plain questions sort them into five groups. Each group gets its own action, and the at-risk group becomes a call list, biggest spender first.

<p align="center">
  <img width="100%" src="docs/how-it-works.svg" alt="How it works, in six layers: 01 Bronze layer, the invoice file as received; 02 Silver layer, duplicates, unknown customers and fees out, one row per invoice; 03 Gold layer, recency, frequency and spend each scored 1 to 4, five groups and the at-risk list; 04 Semantic layer, invoices.csv and customers.csv, which analysis/pipeline.py turns into the 9 model tables Power BI loads; 05 Analytical layer, cohorts and 18 DAX measures; 06 Reporting layer, six Power BI pages ending with who to call first.">
</p>

<p align="center">
  <img width="100%" src="docs/mental-model.svg" alt="The mental model: each customer gets a recency, frequency and spend score from 1 to 4. Still buying means a recency score of 3 or 4. A good customer has frequency plus spend of 6 or more. Champions: 1,772 customers, 77% of revenue. Loyal: 779 customers. New: 364 customers. At risk: 631 customers, 12% of revenue, call these first. Lost: 2,286 customers, 7% of revenue.">
</p>

- **Recency:** days since the last order. **Frequency:** number of orders. **Spend:** purchases minus returns.
- Each becomes a score from 1 to 4 by quarters of customers: the best quarter gets 4, ties share a score.
- **Still buying?** Recency score 3 or 4, which here means a last order within 95 days.
- **A good customer?** Frequency score plus spend score is 6 or more.

| | Good customer | Not (yet) |
|---|---|---|
| **Still buying** | **Champions:** keep them close, ask for referrals | **Loyal** (2+ orders): grow the basket · **New** (1 order): earn the second order |
| **Stopped** | **At risk:** call them first | **Lost:** one win-back email, no calls |

## 📈 What it found

<p align="center">
  <img src="https://user-images.githubusercontent.com/74038190/221352987-68da234d-4d62-4e9d-9d7f-098dc657c2dc.gif" width="100" alt="Moving chart">
</p>

| Question | Answer |
|---|---|
| How much was analysed? | 36,573 purchase invoices from 5,832 customers over two years, December 2009 to December 2011 |
| Who brings the revenue? | **Champions: 1,772 customers (30.4%) bring 77.1% of the revenue** |
| Who is slipping away? | **631 good customers (10.8%) have stopped buying.** They brought 12.1% of the revenue; the median one last ordered 226 days ago |
| Who comes back? | 72.6% of customers ordered more than once, but only 20.8% of new customers buy again the month after their first order |

![Share of customers against share of revenue, by group](docs/segments.png)

The at-risk list is the action: good customers, sorted by what they spent, with how long it has been since their last order.

![Who to call first: the 10 biggest at-risk customers](docs/at-risk.png)

Each row is the customers who first bought in that month; each column is a later month. The first column is the month right after the first order.

![How many of each month's new customers come back](docs/cohorts.png)

## 🧪 Data health check

Before any scoring, the invoice lines were checked and cleaned, one rule at a time:

![Invoice lines left after each cleaning rule](docs/data-health.png)

- **Duplicates:** 34,335 exact copies, most of them because the two yearly sheets overlap on 1 to 9 December 2010.
- **No customer ID:** these lines carry 13.6% of the revenue, but a customer who cannot be identified cannot be scored or called.
- **Not a product:** postage, bank charges, marketplace fees and manual adjustments.
- **Missing quantity or zero price:** free lines, or a number that could not be read.
- **Returns are kept and taken off the spend.** Some very large orders were cancelled minutes later (one of 80,995 units); counting the order without the return would make that customer look like one of the 10 biggest spenders.

## 📊 The Power BI report

The [`powerbi/`](powerbi/) folder is a Power BI project (`customer-segments.pbip`, model as TMDL and report as PBIR) with a landing page and five pages: revenue, the five groups with their customers listed biggest spend first, the at-risk call list, the scores, and the return-by-starting-month table. The model has two fact tables (invoices, and customer activity by month since the first purchase) around a customer dimension, a date dimension and the group, country, score and invoice-type dimensions. It was written by scripts and has not been opened in Power BI Desktop yet. [`powerbi/06-checks.md`](powerbi/06-checks.md) lists the numbers each page must show.

## 🔍 How each number was measured

| Number | How |
|---|---|
| 36,573 purchase invoices | Distinct invoice numbers not starting with C, after cleaning, for the 5,832 scored customers |
| 30.4% of customers bring 77.1% of revenue | Champions' customer count over all scored customers; their spend (purchases minus returns) over total spend |
| 631 good customers at risk | Customers with a recency score of 1 or 2 and a frequency plus spend score of 6 or more |
| 72.6% came back | Customers with two or more purchase invoices over all scored customers |
| 20.8% buy again the next month | Customers who first bought between January 2010 and November 2011 and bought again in the following calendar month, over all of those customers |

Each number is computed in [`analysis/analysis.ipynb`](analysis/analysis.ipynb) and recomputed in SQL in the same notebook; the notebook stops if the two disagree.

## ⚠️ Limits

- The groups are relative: scores are quarters of these customers, so a customer's group depends on everyone else's.
- Spend is revenue, not profit; there are no costs in the data.
- The December 2009 starting month also holds older customers, because the data starts there.
- 13.6% of the revenue has no customer ID and is outside the analysis.

## ▶️ Run it

<p align="center">
  <img src="https://user-images.githubusercontent.com/74038190/212284087-bbe7e430-757e-4901-90bf-4cd2ce3e1852.gif" width="100" alt="Code">
</p>

```bash
git clone https://github.com/omarshalabyy1/customer-segments
cd customer-segments
pip install -r requirements.txt
python data/demo/download.py
cd analysis
python -m jupyter nbconvert --to notebook --execute --inplace analysis.ipynb
```

`data/demo/download.py` puts the demo file (about 45 MB) in `data/input/`; reading it takes a few minutes. Every client value (the file, its headers, the rules, the currency, the colours) is in `config/client.yaml`. The notebook rewrites the charts in `docs/` and the two tables in `data/`. `python analysis/pipeline.py` then writes one clean file per Power BI model table to `output/`, `python analysis/baseline.py --write` recomputes the headline numbers from the source files, `python theme.py` writes the Power BI theme from the config, and `python powerbi/build_pbip.py` writes the Power BI project.

```
config/client.yaml        every client value
config.py                 load_config() and the input file check
analysis/analysis.ipynb   every number, chart and SQL check
data/input/               the client's transactions file (README: its columns)
data/customers.csv        Semantic layer: one row per customer, with the Gold scores and group
data/invoices.csv         Semantic layer: one row per invoice, purchases and returns
docs/                     the diagrams and charts in this README
analysis/pipeline.py      one clean CSV per Power BI model table, in output/
analysis/baseline.py      headline numbers from the source files, compared with the model tables
powerbi/                  the Power BI project (TMDL model, PBIR report) and the scripts that write it
theme.py                  writes powerbi/05-theme.json from the config
```

## 🏗️ For engineers

The steps are named after the six layers. There is no database: each layer is a file, a notebook section or a part of the Power BI report.

| Layer | In this repo |
|---|---|
| Bronze layer | The client's file in `data/input/`, kept as received; notebook section 1 reads every line |
| Silver layer | Notebook sections 2 and 3: the data health check, then one row per invoice |
| Gold layer | Notebook sections 4 and 5: recency, frequency and spend scores, the five groups and the at-risk list |
| Semantic layer | `data/invoices.csv` and `data/customers.csv`, written in section 8; `analysis/pipeline.py` turns them into the model tables in `output/` and Power BI adds the Date table |
| Analytical layer | The cohort table (notebook section 6) and the 18 DAX measures in `powerbi/03-measures.dax` |
| Reporting layer | The six Power BI pages (`powerbi/04-pages.md`) and the charts in this README |

How the pieces fit: the client's Excel file, the Python notebook, the two CSV files, the pipeline script that writes the model files, and the Power BI project, then the report and the charts:

![Architecture: the Excel file, 1,067,371 lines, goes to Python: the notebook (pandas, with 5 SQL asserts in DuckDB) writes two CSV files and four PNG charts, and pipeline.py turns the CSV files into 9 model files; Power BI loads them into a 6-page report.](docs/architecture.drawio.svg)

The six steps in the order they run, with the counts after one run:

![Data flow in six steps: Source, online_retail_II.xlsx with 1,067,371 lines; Notebook, clean and score + group; Checks, 5 SQL asserts; CSV files, invoices.csv and customers.csv; Pipeline, pipeline.py writes 4 CSV files; Power BI, 6 tables, 24 measures and 6 pages.](docs/data-flow.drawio.svg)

The model in the Power BI project, built from the two tables by `analysis/pipeline.py`:

![Data model of the Power BI report: the fact tables Invoice (43,807 rows) and Cohort Activity (25,482 rows) in the middle with Customer (5,832 rows) between them, Date above and Invoice Type beside them. A star schema: six one-to-many relationships, one inactive (cohort month); country, segment and the three scores are columns of Customer.](docs/star-schema.drawio.svg)

## 🗂️ Data

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) from the UCI Machine Learning Repository (CC BY 4.0): about a million invoice lines from a UK online shop selling giftware, many of its customers wholesalers, from December 2009 to December 2011. Amounts are in pounds sterling. This is not work for that shop.

<p align="center">
  <img width="100%" src="docs/footer.svg" alt="Keep the customers who keep the business.">
</p>
