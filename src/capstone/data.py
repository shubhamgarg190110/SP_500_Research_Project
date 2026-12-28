"""Load the raw data, audit it and build the total-return indices."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "sp500.csv"
SUMMER = ROOT / "sp500_cleaned_data.csv"
OUT = ROOT / "outputs"

COLUMNS = {
    "Date": "date", "SP500": "price", "Dividend": "dividend", "Earnings": "earnings",
    "Consumer Price Index": "cpi", "Long Interest Rate": "long_rate", "PE10": "cape",
}


def load_raw(path=RAW):
    """Raw file with short names; zero placeholders become missing values."""
    df = pd.read_csv(path, parse_dates=["Date"])[list(COLUMNS)].rename(columns=COLUMNS)
    df = df.set_index("date").sort_index()
    return df.mask(df <= 0)


def check_months(df):
    """Stop if a month is missing or repeated: horizons are counted in rows."""
    expected = pd.date_range(df.index[0], df.index[-1], freq="MS")
    if not df.index.equals(expected):
        raise ValueError("Dates must be consecutive months with no gaps or duplicates")


def add_indices(df):
    """Add nominal and real total-return indices (dividends reinvested) and a real price index."""
    df = df.copy()
    growth = (df["price"] + df["dividend"] / 12) / df["price"].shift(1)
    growth.iloc[0] = 1.0
    df["tr_nominal"] = 100 * growth.cumprod()
    df["tr_real"] = df["tr_nominal"] * df["cpi"].iloc[0] / df["cpi"]
    df["price_real"] = 100 * (df["price"] / df["cpi"]) / (df["price"] / df["cpi"]).iloc[0]
    df["inflation"] = df["cpi"].pct_change(12, fill_method=None)
    return df


def load():
    """Analysis dataset: months where price, dividend and CPI are all present."""
    df = load_raw()
    df = df.loc[: df[["price", "dividend", "cpi"]].dropna().index[-1]]
    check_months(df)
    if df[["price", "dividend", "cpi"]].isna().any().any():
        raise ValueError("Missing price, dividend or CPI inside the usable period")
    return add_indices(df)


def recompute_cape(df):
    """Real price over the mean of the previous 120 months of real earnings."""
    real_earnings = df["earnings"] / df["cpi"]
    return (df["price"] / df["cpi"]) / real_earnings.rolling(120).mean().shift(1)


def audit():
    """One row per column: units, coverage and missing months."""
    raw = load_raw()
    units = {
        "price": "index points, monthly average of daily closes",
        "dividend": "index points, annual rate", "earnings": "index points, annual rate",
        "cpi": "index level", "long_rate": "percent per year", "cape": "ratio",
    }
    rows = []
    for col in raw:
        ok = raw[col].dropna()
        rows.append({
            "column": col, "units": units[col], "first": ok.index[0].date(), "last": ok.index[-1].date(),
            "valid_months": len(ok), "missing_months": int(raw[col].isna().sum()),
            "min": ok.min(), "max": ok.max(),
        })
    return pd.DataFrame(rows)


def checks():
    """Consistency checks reported in the data audit."""
    df = load()
    gap = (recompute_cape(df) / df["cape"] - 1).abs().dropna()
    summer = pd.read_csv(SUMMER, parse_dates=["date"]).set_index("date")
    joined = df.join(summer[["sp500", "pe10"]], how="inner")
    years = (len(df) - 1) / 12
    return pd.DataFrame([
        ("Usable months", len(df)),
        ("First month with CAPE", str(df["cape"].first_valid_index().date())),
        ("Last usable month", str(df.index[-1].date())),
        ("Largest gap, recomputed vs supplied CAPE (%)", round(gap.max() * 100, 3)),
        ("Summer cleaned rows matched", len(joined)),
        ("Largest summer vs raw price difference", float(np.abs(joined["sp500"] - joined["price"]).max())),
        ("Real total return, whole period (% per year)",
         round(((df["tr_real"].iloc[-1] / df["tr_real"].iloc[0]) ** (1 / years) - 1) * 100, 2)),
        ("Real price-only return, whole period (% per year)",
         round(((df["price_real"].iloc[-1] / df["price_real"].iloc[0]) ** (1 / years) - 1) * 100, 2)),
    ], columns=["check", "value"])
