# Can market valuations predict returns?

*One-page abstract, draft. Shubham Garg*

**Question.** The cyclically adjusted price-to-earnings ratio (CAPE) compares stock prices with ten years of average
inflation-adjusted earnings. High CAPE has often come before weak returns. Could a forecaster have used that in real time
to beat a simple historical average?

**Method.** Using monthly US equity data from 1871 to June 2023, I built a real total-return index with dividends
reinvested. From January 1980, I replayed history one month at a time. Each month, one forecast averaged all completed past
returns, and another fitted a straight line from CAPE to later returns. Both used only outcomes that had already ended,
with a one-month publication delay. I compared mean absolute errors at 1, 5 and 10 years, with ten years as the main test.
The rules were written down before the forecasts were run.

**Result.** CAPE did not beat the average. Across 402 ten-year forecasts, it missed by 5.60 percentage points a year,
against 4.47 for the average. It also had larger errors at one and five years. CAPE was better for forecasts starting in the
1980s and worse from 1990 on. High CAPE did come before lower returns, but the model's forecasts were 5.6 points too low
on average.

**Uncertainty.** The 402 forecasts overlap and contain only three or four separate ten-year periods. When starts were
spaced ten years apart, CAPE won in 23% of 120 possible schedules. The evidence does not support an advantage for CAPE, but
it is too thin to prove that CAPE is worse. A side check using 1/CAPE did slightly better than the average and needs testing
on new data.

**Conclusion.** A pattern that is easy to see on a finished chart was not enough to make better forecasts along the way.
