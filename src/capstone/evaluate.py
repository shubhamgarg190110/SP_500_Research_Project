"""Score saved forecasts. Errors are in percentage points of annualized return."""
import numpy as np
import pandas as pd

MIN_BLOCKS = 10
MIN_ERRORS = 120


def abs_error(scored, model):
    return (scored[model] - scored["actual"]).abs() * 100


def advantage(scored, model="cape"):
    """Benchmark absolute error minus model absolute error, month by month."""
    return abs_error(scored, "benchmark") - abs_error(scored, model)


def score(scored, models=("cape",)):
    base = scored["benchmark"] - scored["actual"]
    rows = []
    for m in models:
        err = scored[m] - scored["actual"]
        mae_b, mae_m = base.abs().mean() * 100, err.abs().mean() * 100
        rows.append({
            "model": m, "forecasts": len(scored),
            "first_start": scored["start"].min().date(), "last_start": scored["start"].max().date(),
            "mae_benchmark": mae_b, "mae_model": mae_m, "mae_difference": mae_b - mae_m,
            "rmse_benchmark": np.sqrt((base ** 2).mean()) * 100, "rmse_model": np.sqrt((err ** 2).mean()) * 100,
            "oos_r2": 1 - (err ** 2).sum() / (base ** 2).sum(),
            "bias_model": err.mean() * 100,
        })
    return pd.DataFrame(rows)


def non_overlapping(scored, years, model="cape"):
    """One row per possible first month, using starts a full horizon apart."""
    diff, step = advantage(scored, model).to_numpy(), 12 * years
    return pd.DataFrame([{
        "first_start": scored["start"].iloc[k].date(), "periods": len(diff[k::step]),
        "mae_difference": diff[k::step].mean(), "periods_cape_closer": int((diff[k::step] > 0).sum()),
    } for k in range(step)])


def block_bootstrap(diff, block, draws=10_000, seed=0):
    """Means of moving-block resamples of the paired error difference."""
    diff = np.asarray(diff)
    n = len(diff)
    rng = np.random.default_rng(seed)
    count = int(np.ceil(n / block))
    means = np.empty(draws)
    for i in range(draws):
        first = rng.integers(0, n - block + 1, count)
        means[i] = diff[(first[:, None] + np.arange(block)).ravel()[:n]].mean()
    return means


def bootstrap_table(scored, years, model="cape"):
    diff = advantage(scored, model)
    rows = []
    for factor in (0.5, 1.0, 1.5):
        block = int(12 * years * factor)
        means = block_bootstrap(diff, block)
        blocks = len(diff) / block
        rows.append({
            "horizon": years, "block_months": block, "blocks_in_sample": round(blocks, 1),
            "mae_difference": diff.mean(), "low_2.5": np.quantile(means, 0.025),
            "high_97.5": np.quantile(means, 0.975),
            "reading": "interval" if blocks >= MIN_BLOCKS else "descriptive only: too few blocks",
        })
    return pd.DataFrame(rows)


def inflation_group(df, starts, lag):
    """'high' if the latest available inflation is above the median of its own past."""
    known = df["inflation"].shift(lag)
    return starts.map((known > known.expanding().median()).map({True: "high", False: "low"}))


def add_range(scored, years, lag, model="cape", low=0.1, high=0.9):
    """Forecast plus quantiles of the model's own errors that had resolved by each start month."""
    out = scored.copy()
    err = (out["actual"] - out[model]).to_numpy()
    known = np.maximum(np.arange(len(out)) - lag - 12 * years + 1, 0)
    out["resolved_errors"] = known
    out["enough_history"] = known >= MIN_ERRORS
    point = out[model].to_numpy()
    out["range_low"] = [p + np.quantile(err[:k], low) if k else np.nan for p, k in zip(point, known)]
    out["range_high"] = [p + np.quantile(err[:k], high) if k else np.nan for p, k in zip(point, known)]
    out["inside"] = out["actual"].between(out["range_low"], out["range_high"])
    return out
