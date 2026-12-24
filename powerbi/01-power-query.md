# 1. Power Query

Written by `build_pbip.py` from the table specs. Power BI reads the clean CSV files in `output/` (`python analysis/pipeline.py`); Power Query only connects, types
and keeps the column names. All logic (keys, scores, cohort months) is done in the pipeline. The parameter `OutputFolder` holds the full path of the `output\` folder,
with a closing backslash. There is one query per table, so every query is Dimensions or Facts; no staging query and no disabled query.

## Invoice

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "fact_invoice.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"invoice_key", Int64.Type}, {"invoice_number", type text}, {"customer_key", Int64.Type}, {"invoice_date", type date}, {"invoice_type_key", Int64.Type}, {"amount", Currency.Type}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"invoice_key", "Invoice Key"}, {"invoice_number", "Invoice Number"}, {"customer_key", "Customer Key"}, {"invoice_date", "Invoice Date"}, {"invoice_type_key", "Invoice Type Key"}, {"amount", "Amount"}})
in
    Renamed
```

## Cohort Activity

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "fact_cohort_activity.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"customer_key", Int64.Type}, {"cohort_month", type date}, {"activity_month", type date}, {"months_since_first_purchase", Int64.Type}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"customer_key", "Customer Key"}, {"cohort_month", "Cohort Month"}, {"activity_month", "Activity Month"}, {"months_since_first_purchase", "Months Since First Purchase"}})
in
    Renamed
```

## Customer

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_customer.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"customer_key", Int64.Type}, {"customer_id", type text}, {"country_key", Int64.Type}, {"segment_key", Int64.Type}, {"r_score_key", Int64.Type}, {"f_score_key", Int64.Type}, {"m_score_key", Int64.Type}, {"first_purchase", type date}, {"last_purchase", type date}, {"days_since_last_order", Int64.Type}, {"orders", Int64.Type}, {"lifetime_spend", Currency.Type}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"customer_key", "Customer Key"}, {"customer_id", "Customer ID"}, {"country_key", "Country Key"}, {"segment_key", "Segment Key"}, {"r_score_key", "R Score Key"}, {"f_score_key", "F Score Key"}, {"m_score_key", "M Score Key"}, {"first_purchase", "First Purchase"}, {"last_purchase", "Last Purchase"}, {"days_since_last_order", "Days Since Last Order"}, {"orders", "Orders"}, {"lifetime_spend", "Lifetime Spend"}})
in
    Renamed
```

## Country

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_country.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"country_key", Int64.Type}, {"country", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"country_key", "Country Key"}, {"country", "Country"}})
in
    Renamed
```

## Segment

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_segment.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"segment_key", Int64.Type}, {"segment", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"segment_key", "Segment Key"}, {"segment", "Segment"}})
in
    Renamed
```

## R Score

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_r_score.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"r_score_key", Int64.Type}, {"r_score", Int64.Type}, {"r_range", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"r_score_key", "R Score Key"}, {"r_score", "R Score"}, {"r_range", "R Range"}})
in
    Renamed
```

## F Score

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_f_score.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"f_score_key", Int64.Type}, {"f_score", Int64.Type}, {"f_range", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"f_score_key", "F Score Key"}, {"f_score", "F Score"}, {"f_range", "F Range"}})
in
    Renamed
```

## M Score

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_m_score.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"m_score_key", Int64.Type}, {"m_score", Int64.Type}, {"m_range", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"m_score_key", "M Score Key"}, {"m_score", "M Score"}, {"m_range", "M Range"}})
in
    Renamed
```

## Invoice Type

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_invoice_type.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"invoice_type_key", Int64.Type}, {"invoice_type", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"invoice_type_key", "Invoice Type Key"}, {"invoice_type", "Invoice Type"}})
in
    Renamed
```
