# Results

The rules were committed in [analysis_plan.md](analysis_plan.md) before these forecasts were run.
Errors are in percentage points of annualized real total return.

## Main finding

**CAPE did not beat the historical average.** At ten years it missed by 5.60 points a year on average, against 4.47 for
the average. The main hypothesis is not supported.

| Horizon | Forecasts | Start months | Average's MAE | CAPE's MAE | Difference | Average's RMSE | CAPE's RMSE |
|---|---|---|---|---|---|---|---|
| 1 year | 510 | 1980-01 to 2022-06 | 12.73 | 14.51 | -1.77 | 16.43 | 18.01 |
| 5 years | 462 | 1980-01 to 2018-06 | 6.62 | 7.17 | -0.55 | 7.85 | 8.90 |
| **10 years** | **402** | **1980-01 to 2013-06** | **4.47** | **5.60** | **-1.13** | **5.31** | **6.25** |

A positive difference would favor CAPE. On start months shared by all horizons (to June 2013), the five-year
difference turns slightly positive, +0.17.

![Average miss by horizon](../outputs/figures/error_by_horizon.png)

## Why it lost

High CAPE did come before weaker ten-year returns in this period. The model got the direction right and the level wrong.

![Scatter of CAPE and later returns](../outputs/figures/cape_scatter.png)

Its forecasts were 5.6 points a year too low on average, and too low in 98% of months. It learned from decades when CAPE
was usually near 15. When CAPE stayed higher from the 1990s on, it kept expecting much worse returns than arrived.

![Forecast timeline](../outputs/figures/forecast_timeline.png)

## How much evidence is this?

Very little at ten years. The 402 forecasts overlap heavily and hold only three or four separate ten-year periods.

| Horizon | Periods per schedule | Schedules | Lowest difference | Median | Highest | Schedules favoring CAPE |
|---|---|---|---|---|---|---|
| 1 year | 42-43 | 12 | -2.82 | -1.73 | -0.88 | 0% |
| 5 years | 7-8 | 60 | -2.30 | -0.57 | +0.68 | 25% |
| 10 years | 3-4 | 120 | -4.39 | -1.25 | +2.55 | 23% |

![Non-overlapping schedules](../outputs/figures/non_overlapping.png)

**Bootstrap.** Ten years holds only 3.4 blocks of 120 months, under the preset minimum of 10. The range from -2.96 to
+0.23 is therefore descriptive, not a confidence interval. With 180-month blocks the range excludes zero, but it rests on
about two blocks. The one-year test has enough blocks, and its main interval, -4.10 to +0.15, includes zero.
See [`bootstrap.csv`](../outputs/tables/bootstrap.csv).

So the fair statement is that CAPE showed no advantage here. It is not proof that CAPE is worse.

## Secondary checks (exploratory)

**Era.** At ten years CAPE did better for 1980s starts (+2.37, 120 months) and worse from 1990 (-2.62, 282 months).
The 1980s are about one independent decade. The fitted slope moved from about -0.67 to -0.47 points of return per CAPE point.

![CAPE slope](../outputs/figures/cape_slope.png)

**Inflation.** CAPE lost at ten years after both high inflation (-1.04, 291 months) and low inflation (-1.36, 111 months).

**Prediction range.** The nominal 80% range held 78% of one-year, 71% of five-year and 94% of ten-year outcomes. The
ten-year check covers only 162 overlapping months from 2000; the other 240 lacked enough history.

![Prediction range](../outputs/figures/prediction_range.png)

**Other models.** With CAPE as its only input, a random forest came closer but still lost at ten years (-0.29) and tied at
five (+0.01). Adding inflation helped the straight line slightly at ten years (-0.84). Adding interest rates made it much
worse (-5.56). None beat the average at ten years.

**Sensitivity.** Delays of 0, 1, 3 or 6 months give ten-year differences from -1.13 to -1.04. Price-only returns give -1.95.
Using `1/CAPE` gives **+0.25**, a small advantage. That version was one of several side checks, so it is a lead for new data,
not a replacement for the main result.

## One success and one miss

Both were picked by the same rule: the largest gap between the two forecasters' errors, in each direction.

| Start | CAPE | Average said | CAPE model said | Actual | Closer |
|---|---|---|---|---|---|
| March 1999 | 40.4 | 6.6% | -11.1% | -5.9% | CAPE, by 7.4 points |
| April 1997 | 28.8 | 6.5% | -3.3% | 5.7% | Average, by 8.1 points |

They are under two years apart. The decade from March 1999 ended at the March 2009 low; the one from April 1997 ended
before the crash. The ending month mattered as much as the starting valuation.

## Limits

- These are associations. They do not show that a high CAPE causes low returns.
- The data are revised, cover one country, and end in June 2023.
- The summer project had already seen this dataset, so this is not a blind test.
