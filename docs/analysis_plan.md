# Analysis plan (written before the capstone forecasts were run)

This file is committed before any capstone forecast is computed. The Git history shows the order.
Later changes go in the "Amendments" table at the bottom, never silently into the text.

**What had already been seen.** This is not a blind pre-registration. The summer 2026 notebook
(`sp500_project.ipynb`) had already plotted PE10 against later 10-year returns and, on *price-only*
returns with one 80/20 split, found that a training-mean baseline beat every fitted model at 5 and
10 years. The capstone changes the outcome (dividends included), the test design (monthly expanding
window) and the inputs (CAPE alone), but its author knew that earlier result.

## Question and main hypothesis

Can a forecast based on starting CAPE beat the historical average when predicting annualized real
total returns on US equities over 1, 5 and 10 years?

- **Main hypothesis:** at 10 years, the CAPE model has a lower mean absolute error (MAE) than the benchmark.
- **Primary statistic:** `MAE(benchmark) - MAE(CAPE)` in percentage points. Positive favors CAPE.
- One and five years, and everything under "Secondary", are secondary or exploratory.

## Data

- `sp500.csv`, January 1871 to June 2023, the last month with both dividends and CPI.
  Zeros after that are placeholders and are treated as missing.
- Real total-return index: each month's return is `(P[t] + D[t]/12) / P[t-1]`, deflated by CPI.
  `D` is an annual rate, so one twelfth is paid and reinvested each month.
- Outcome: `(index[t+12h] / index[t]) ** (1/h) - 1`.

## Forecast rule

- Forecast dates: every month from January 1980 to the last start whose outcome is complete.
- **Publication delay L = 1 month.** A forecast for start month `t` uses CAPE from month `t-1` and only
  training outcomes that ended by `t-1`. Training pairs use the same one-month-old CAPE.
- **Benchmark:** mean of all eligible past annualized returns for the same horizon.
- **CAPE model:** ordinary least squares, return on CAPE, refit every month. Slope and R² are saved.
- **Optional:** random forest on the same single input (100 trees, minimum leaf 60, fixed seed). Then
  inflation and the long interest rate are each added separately, to both model types.
- All models at a horizon share identical training starts and test dates.
- Forecasts are written to disk before they are scored.

## Scoring

- MAE (primary), RMSE, and out-of-sample R² relative to the benchmark.
- Also repeated on the start dates that all three horizons share.

## Overlap and uncertainty

- Non-overlapping check: starts spaced `12h` months apart, for every possible first month.
- Moving-block bootstrap of the paired difference in absolute errors, 10,000 draws. Main block length `12h`;
  alternatives are half and one and a half times that.
- If the sample holds **fewer than 10 blocks**, the range is labeled descriptive, not a confidence interval.

## Secondary checks

- **Drift:** plot the slope over time; compare starts before and from January 1990.
- **Inflation:** "high" if the latest available 12-month inflation is above the median of its own past.
- **Range:** point forecast plus the 10th to 90th percentile of the model's own past resolved errors
  (nominal 80%). Months with fewer than 120 resolved errors are flagged and left out of coverage.
- **Sensitivity:** delays of 0, 3 and 6 months; price-only returns; `1/CAPE` instead of CAPE.
- **Case studies:** at 10 years, the start month where CAPE's advantage over the benchmark (difference in
  absolute error) is largest, and the month where it is most negative.

## How the result will be described

CAPE's advantage is called **consistent** only if the primary statistic is positive in the full sample, in both
eras, in both inflation groups, and in at least 90% of the non-overlapping schedules. If it is positive overall but
fails any of those, it is "positive but not consistent". If it is zero or negative, CAPE did not beat the benchmark.

## Amendments

| Date | Change | Reason |
|---|---|---|
| | | |
