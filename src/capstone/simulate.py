"""Calculations behind the classroom app."""
import numpy as np
import pandas as pd


def simulate(df, start, end, monthly):
    """Invest `monthly` in every month from `start` up to, not including, `end`.

    Each deposit buys at that month's average price. Dividends are reinvested monthly.
    """
    window = df.loc[start:end]
    if len(window) < 2:
        raise ValueError("The end month must come after the start month")
    index, cpi = window["tr_nominal"], window["cpi"]
    deposit = pd.Series(float(monthly), index=window.index)
    deposit.iloc[-1] = 0.0
    out = pd.DataFrame({"deposits": deposit.cumsum(), "wealth": (deposit / index).cumsum() * index})
    out["wealth_real"] = out["wealth"] * cpi.iloc[0] / cpi
    out["deposits_real"] = (deposit * cpi.iloc[0] / cpi).cumsum()
    return out


def drawdown(index):
    """Largest peak-to-trough fall, with the recovery month or None if still below the peak."""
    fall = index / index.cummax() - 1
    trough = fall.idxmin()
    if fall[trough] == 0:
        return {"decline": 0.0, "peak": None, "trough": None, "recovery": None, "months_to_recover": None}
    peak = index[:trough].idxmax()
    later = index[trough:]
    back = later[later >= index[peak]]
    recovery = back.index[0] if len(back) else None
    months = None if recovery is None else (recovery.year - peak.year) * 12 + recovery.month - peak.month
    return {"decline": float(fall[trough]), "peak": peak, "trough": trough,
            "recovery": recovery, "months_to_recover": months}


def every_start(df, years, monthly):
    """Ending purchasing power for the same plan begun in every possible month."""
    n = 12 * years
    units, cpi = (1 / df["tr_nominal"]).to_numpy(), df["cpi"].to_numpy()
    bought = np.convolve(units, np.ones(n), "valid")[: len(df) - n]
    wealth = monthly * bought * df["tr_nominal"].to_numpy()[n:]
    return pd.Series(wealth * cpi[: len(df) - n] / cpi[n:], index=df.index[: len(df) - n])


def contrasting(cards, current, rng):
    """Pick a start month from the opposite half of CAPE, at least ten years from the current one."""
    median = cards["cape_known"].median()
    high = cards.at[current, "cape_known"] > median
    pool = cards[(cards["cape_known"] <= median) if high else (cards["cape_known"] > median)]
    far = pool[(pool["start"] - cards.at[current, "start"]).abs().dt.days >= 3650]
    return int(rng.choice((far if len(far) else pool).index))
