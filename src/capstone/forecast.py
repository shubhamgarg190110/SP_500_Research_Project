"""Replay history: at each month, forecast using only what was available then."""
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HORIZONS = (1, 5, 10)
TEST_START = pd.Timestamp("1980-01-01")
LAG = 1  # publication delay in months
FOREST_INPUTS = {
    "forest_cape": ["cape"],
    "forest_cape_inflation": ["cape", "inflation"],
    "forest_cape_rate": ["cape", "long_rate"],
}
LINEAR_INPUTS = {
    "cape": ["cape"],
    "cape_inflation": ["cape", "inflation"],
    "cape_rate": ["cape", "long_rate"],
}


def forward_return(index, years):
    """Annualized growth over the next `years` years. 100 -> 121 in two years gives 0.10."""
    return (index.shift(-12 * years) / index) ** (1 / years) - 1


def build_sample(df, years, lag=LAG, outcome="tr_real", inverse_cape=False):
    """One row per start month: inputs known `lag` months earlier, and the later outcome."""
    inputs = df[["cape", "inflation", "long_rate"]].copy()
    if inverse_cape:
        inputs["cape"] = 1 / inputs["cape"]
    sample = inputs.shift(lag)
    sample["actual"] = forward_return(df[outcome], years)
    return sample


def last_training_row(row, years, lag):
    """Latest start row whose outcome had ended AND been published by the forecast month."""
    return row - lag - 12 * years


def training_set(sample, row, years, lag):
    """Rows eligible for training at `row`. Rows missing any input are left out for every model."""
    end = last_training_row(row, years, lag)
    train = sample.iloc[: max(end + 1, 0)]
    return train.dropna()


def fit_ols(x, y):
    """Least squares with an intercept. Returns coefficients (intercept first) and fitted R²."""
    design = np.column_stack([np.ones(len(x)), x])
    beta, *_ = np.linalg.lstsq(design, y, rcond=None)
    resid = y - design @ beta
    return beta, 1 - resid @ resid / np.sum((y - y.mean()) ** 2)


def replay(df, years, lag=LAG, outcome="tr_real", inverse_cape=False, start=TEST_START):
    """Benchmark and linear forecasts for every month from `start`, unresolved months included."""
    sample = build_sample(df, years, lag, outcome, inverse_cape)
    rows = []
    for row in range(sample.index.get_loc(start), len(sample)):
        train = training_set(sample, row, years, lag)
        now = sample.iloc[row]
        out = {
            "start": sample.index[row],
            "end": sample.index[row] + pd.DateOffset(years=years),
            "horizon": years,
            "train_n": len(train),
            "train_first_start": train.index[0],
            "train_last_start": train.index[-1],
            "train_last_end": train.index[-1] + pd.DateOffset(years=years),
            "cape_known": now["cape"], "inflation_known": now["inflation"], "rate_known": now["long_rate"],
            "benchmark": train["actual"].mean(),
        }
        for name, cols in LINEAR_INPUTS.items():
            beta, r2 = fit_ols(train[cols].to_numpy(), train["actual"].to_numpy())
            out[name] = beta[0] + beta[1:] @ now[cols].to_numpy(dtype=float)
            if name == "cape":
                out["cape_intercept"], out["cape_slope"], out["cape_fit_r2"] = beta[0], beta[1], r2
        rows.append(out)
    return pd.DataFrame(rows)


def _forest_one(task):
    from sklearn.ensemble import RandomForestRegressor

    x, y, now = task
    model = RandomForestRegressor(n_estimators=100, min_samples_leaf=60, random_state=0, n_jobs=1)
    return float(model.fit(x, y).predict(now)[0])


def add_forests(df, saved, years, lag=LAG, workers=None):
    """Add random-forest forecasts for the resolved months, using the same training rows."""
    workers = workers or max(1, min(6, (os.cpu_count() or 2) - 2))
    sample = build_sample(df, years, lag)
    saved = saved.copy()
    resolved = saved.index[saved["end"] <= df.index[-1]]
    with ProcessPoolExecutor(workers) as pool:
        for name, cols in FOREST_INPUTS.items():
            tasks = []
            for i in resolved:
                row = sample.index.get_loc(saved.at[i, "start"])
                train = training_set(sample, row, years, lag)
                tasks.append((train[cols].to_numpy(), train["actual"].to_numpy(),
                              sample.iloc[[row]][cols].to_numpy()))
            saved.loc[resolved, name] = list(pool.map(_forest_one, tasks, chunksize=8))
    return saved


def attach_outcomes(saved, df, outcome="tr_real"):
    """Join realized returns to saved forecasts; unresolved months are dropped, not scored."""
    years = int(saved["horizon"].iloc[0])
    actual = forward_return(df[outcome], years)
    scored = saved.assign(actual=saved["start"].map(actual))
    return scored.dropna(subset=["actual"]).reset_index(drop=True)
