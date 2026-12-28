# Data audit

Tables behind this page: [`data_audit.csv`](../outputs/tables/data_audit.csv) and
[`data_checks.csv`](../outputs/tables/data_checks.csv).

## What the file is

`sp500.csv` has one row per month from January 1871 to May 2026. It describes **US equities, including predecessors of
the S&P 500**. The modern 500-company index began in 1957.

The data trace back to Robert Shiller ([shillerdata.com](https://shillerdata.com)). The repository never recorded where
the CSV was downloaded. Its column names, and its missing fields after June 2023, match the
[DataHub copy](https://datahub.io/core/s-and-p-500), so that is the likely source. **Shubham should confirm this.**

**Rights:** DataHub says the original has no exact license statement. It releases its own version under a public domain
dedication and suggests crediting Shiller. Shiller's own terms have not been checked.

## Columns

| Column | Short name | Meaning | Usable months |
|---|---|---|---|
| Date | date | First day of the month | 1871-01 to 2026-05 |
| SP500 | price | Index points, monthly average of daily closes | 1871-01 to 2026-05 |
| Dividend | dividend | Index points, **annual rate** | 1871-01 to 2023-06 |
| Earnings | earnings | Index points, annual rate | 1871-01 to 2023-06 |
| Consumer Price Index | cpi | Price level | 1871-01 to 2023-09 |
| Long Interest Rate | long_rate | Percent per year | 1871-01 to 2023-09 |
| Real Price, Real Dividend, Real Earnings | not used | Inflation-adjusted copies | recomputed instead |
| PE10 | cape | Real price over ten years of average real earnings | 1881-01 to 2023-09 |

## Findings

1. **Zeros mean missing.** Later months have a price but zeros elsewhere. The code turns zeros into missing values.
2. **The analysis stops at June 2023**, the last month with a price, dividend and CPI. No months are missing or repeated.
3. **PE10 checks out.** Recomputing it as real price over the *previous* 120 months of real earnings matches every month
   to within 0.09%. The current month's earnings are not included.
4. **The summer cleaned file is accurate** wherever it overlaps the raw file (1,709 rows). It leaves out January 1881,
   which has a valid PE10. The old README called it `sp500_cleaned.csv`; its name is `sp500_cleaned_data.csv`.
   The capstone reads the raw file instead.
5. **The summer results were price-only.** They leave out dividends, which matter a lot: 2.45% a year for real prices
   against 6.90% for real total returns, 1871 to 2023.

## Building the total-return index

`monthly growth = (price now + annual dividend / 12) / price last month`, then divided by CPI growth.

June 2023, by hand: `(4345.3729 + 68.71/12) / 4146.1732 = 1.049425`. Prices rose by `305.11/304.13 = 1.003222`, so real
growth was `1.046054`, or 4.61%. A test repeats this from typed-in numbers. Another test checks the real-price series
against the file's own Real Price column in every month.

## Limits

- Prices are monthly averages, so sharp falls look smaller than they were.
- Dividends and earnings are smoothed between reports. Early values were reconstructed by historians.
- These are today's revised numbers, not what a forecaster saw at the time.
- The total-return index was not compared with Shiller's own total-return column, which this file lacks.
