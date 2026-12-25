# 4. Pages

Written by `build_pbip.py`. Each page is 1280 x 720 with a drawn background (sidebar, cards, KPI icon tiles); visuals sit on the cards.

## Home (`pg00Home`)

| Visual | Type | Fields |
|---|---|---|
| kpiCustomers | cardVisual | Customers |
| kpiRevenue | cardVisual | Revenue Card |
| kpiAtRisk | cardVisual | At-Risk Customers |
| tile0Revenue | actionButton |  |
| tile1Groups | actionButton |  |
| tile2At | actionButton |  |
| tile3Scores | actionButton |  |
| tile4Return | actionButton |  |

## Revenue (`pg01Overview`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote1 | textbox |  |
| footnote2 | textbox |  |
| nav0Home | actionButton |  |
| nav1Revenue | actionButton |  |
| nav2Groups | actionButton |  |
| nav3At | actionButton |  |
| nav4Scores | actionButton |  |
| nav5Return | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerCountry | slicer | Country |
| kpi0Customers | cardVisual | Customers |
| kpi1Revenue | cardVisual | Revenue Card |
| kpi2Average | cardVisual | Average Order Value |
| kpi3Repeat | cardVisual | Repeat Customers % |
| kpi4AtRisk | cardVisual | At-Risk Customers |
| barShare | clusteredBarChart | Segment, Customer Share %, Revenue Share % |
| colRevenueMonth | stackedAreaChart | Year Month, Revenue, Segment |
| lnActiveCustomers | lineChart | Year Month, Active Customers |
| tbGroups | tableEx | Segment, Customers, Customer Share %, Revenue, Revenue Share %, Revenue Share Bar SVG, Purchase Invoices, Median Days Since Order, Median Orders, Median Spend |

## Groups (`pg02Groups`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote1 | textbox |  |
| footnote2 | textbox |  |
| nav0Home | actionButton |  |
| nav1Revenue | actionButton |  |
| nav2Groups | actionButton |  |
| nav3At | actionButton |  |
| nav4Scores | actionButton |  |
| nav5Return | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerSegment | slicer | Segment |
| slicerCountry | slicer | Country |
| kpi0Customers | cardVisual | Customers |
| kpi1Customer | cardVisual | Customer Share % |
| kpi2Revenue | cardVisual | Revenue Share % |
| kpi3Median | cardVisual | Median Days Since Order |
| kpi4Median | cardVisual | Median Orders |
| tbCustomers | tableEx | Customer ID, Country, Last Purchase, Days Since Last Order, Orders, Lifetime Spend, R Score, F Score, M Score, Spend Bar SVG |

## At risk (`pg03AtRisk`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote1 | textbox |  |
| footnote2 | textbox |  |
| nav0Home | actionButton |  |
| nav1Revenue | actionButton |  |
| nav2Groups | actionButton |  |
| nav3At | actionButton |  |
| nav4Scores | actionButton |  |
| nav5Return | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerCountry | slicer | Country |
| kpi0AtRisk | cardVisual | At-Risk Customers |
| kpi1AtRisk | cardVisual | At-Risk Revenue Card |
| kpi2Median | cardVisual | Median Days Since Order |
| kpi3Median | cardVisual | Median Orders |
| kpi4Median | cardVisual | Median Spend |
| tbCallList | tableEx | Customer ID, Country, Last Purchase, Days Since Last Order, Orders, Lifetime Spend, Spend Bar SVG |
| barAtRiskCountry | treemap | Country, Customers |

## Scores (`pg04Scores`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote1 | textbox |  |
| footnote2 | textbox |  |
| nav0Home | actionButton |  |
| nav1Revenue | actionButton |  |
| nav2Groups | actionButton |  |
| nav3At | actionButton |  |
| nav4Scores | actionButton |  |
| nav5Return | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerCountry | slicer | Country |
| kpi0Customers | cardVisual | Customers |
| kpi1Median | cardVisual | Median Days Since Order |
| kpi2Median | cardVisual | Median Orders |
| kpi3Median | cardVisual | Median Spend |
| mxRecencyFrequency | pivotTable | R Score, Customers, F Score |
| barSpendScore | clusteredBarChart | M Range, Customers |
| tbRecency | tableEx | R Score, R Range, Customers |
| tbFrequency | tableEx | F Score, F Range, Customers |
| tbSpend | tableEx | M Score, M Range, Customers |

## Return (`pg05Return`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote1 | textbox |  |
| footnote2 | textbox |  |
| nav0Home | actionButton |  |
| nav1Revenue | actionButton |  |
| nav2Groups | actionButton |  |
| nav3At | actionButton |  |
| nav4Scores | actionButton |  |
| nav5Return | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerCountry | slicer | Country |
| kpi0New | cardVisual | New Customers Back Next Month % |
| kpi1Repeat | cardVisual | Repeat Customers % |
| kpi2Customers | cardVisual | Customers |
| mxReturn | pivotTable | Year Month, Return Rate %, Months Since First Purchase |
