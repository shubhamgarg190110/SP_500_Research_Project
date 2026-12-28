import numpy as np
import pandas as pd
import pytest

from capstone import data, evaluate, forecast, simulate


@pytest.fixture(scope="module")
def df():
    return data.load()


def monthly(values, start="2000-01-01"):
    return pd.Series(values, index=pd.date_range(start, periods=len(values), freq="MS"), dtype=float)


# --- data -------------------------------------------------------------------
def test_zero_placeholders_become_missing():
    raw = data.load_raw()
    assert (raw.fillna(1) > 0).all().all()
    assert np.isnan(raw.at[pd.Timestamp("2024-01-01"), "cpi"])


def test_usable_period(df):
    assert df.index[0] == pd.Timestamp("1871-01-01")
    assert df.index[-1] == pd.Timestamp("2023-06-01")
    assert df["cape"].first_valid_index() == pd.Timestamp("1881-01-01")


def test_gap_in_months_is_rejected(df):
    with pytest.raises(ValueError):
        data.check_months(df.drop(df.index[50]))


def test_supplied_cape_matches_recomputed(df):
    assert (data.recompute_cape(df) / df["cape"] - 1).abs().max() < 0.001


def test_total_return_by_hand(df):
    # Typed from sp500.csv: May and June 2023.
    nominal = (4345.372857142857 + 68.71 / 12) / 4146.173181818183
    real = nominal * 304.13 / 305.11
    assert df["tr_nominal"].iloc[-1] / df["tr_nominal"].iloc[-2] == pytest.approx(nominal)
    assert df["tr_real"].iloc[-1] / df["tr_real"].iloc[-2] == pytest.approx(real)


def test_real_price_matches_source_column(df):
    source = pd.read_csv(data.RAW, parse_dates=["Date"]).set_index("Date")["Real Price"]
    ratio = (df["price_real"] / source.reindex(df.index)).to_numpy()
    assert ratio.max() / ratio.min() - 1 < 0.002


# --- outcomes and training dates ----------------------------------------------
def test_annualized_example():
    index = monthly([100.0] * 24 + [121.0])
    assert forecast.forward_return(index, 2).iloc[0] == pytest.approx(0.10)
    assert np.isnan(forecast.forward_return(index, 2).iloc[1])


def test_plan_example_ten_years_from_1980(df):
    row = df.index.get_loc(pd.Timestamp("1980-01-01"))
    assert df.index[forecast.last_training_row(row, 10, lag=0)] == pd.Timestamp("1970-01-01")
    assert df.index[forecast.last_training_row(row, 10, lag=1)] == pd.Timestamp("1969-12-01")


@pytest.mark.parametrize("years", forecast.HORIZONS)
@pytest.mark.parametrize("lag", [0, 1, 3])
def test_no_training_outcome_ends_after_forecast(df, years, lag):
    saved = forecast.replay(df, years, lag=lag)
    assert (saved["train_last_end"] <= saved["start"] - pd.DateOffset(months=lag)).all()
    assert (saved["train_n"].diff().dropna() == 1).all()


@pytest.mark.parametrize("years", forecast.HORIZONS)
def test_changing_the_future_does_not_change_the_forecast(df, years):
    date = pd.Timestamp("1995-06-01")
    altered = df.copy()
    altered.loc[date:] = altered.loc[date:] * 7.0
    before = forecast.replay(df, years).set_index("start").loc[date]
    after = forecast.replay(altered, years).set_index("start").loc[date]
    for col in ["benchmark", *forecast.LINEAR_INPUTS]:
        assert before[col] == pytest.approx(after[col], rel=1e-12)


def test_ols_matches_numpy(df):
    sample = forecast.build_sample(df, 10).dropna()
    beta, r2 = forecast.fit_ols(sample[["cape"]].to_numpy(), sample["actual"].to_numpy())
    slope, intercept = np.polyfit(sample["cape"], sample["actual"], 1)
    assert beta == pytest.approx([intercept, slope])
    assert r2 == pytest.approx(np.corrcoef(sample["cape"], sample["actual"])[0, 1] ** 2)


def test_unresolved_months_are_not_scored(df):
    saved = forecast.replay(df, 10)
    scored = forecast.attach_outcomes(saved, df)
    assert saved["start"].max() == pd.Timestamp("2023-06-01")
    assert scored["start"].max() == pd.Timestamp("2013-06-01")
    assert scored["actual"].notna().all()


# --- scoring --------------------------------------------------------------------
def test_score_sign_and_units():
    s = pd.DataFrame({"start": pd.date_range("2000", periods=2, freq="MS"),
                      "actual": [0.05, 0.05], "benchmark": [0.07, 0.07], "cape": [0.06, 0.04]})
    row = evaluate.score(s).iloc[0]
    assert (row["mae_benchmark"], row["mae_model"]) == pytest.approx((2.0, 1.0))
    assert row["mae_difference"] == pytest.approx(1.0)


def test_bootstrap_of_constant_is_constant():
    assert np.allclose(evaluate.block_bootstrap(np.full(50, 1.5), 12, draws=20), 1.5)


def test_range_uses_only_resolved_errors(df):
    scored = forecast.attach_outcomes(forecast.replay(df, 1), df)
    ranged = evaluate.add_range(scored, 1, lag=1)
    i = 200
    known = scored[scored["end"] <= scored["start"].iloc[i] - pd.DateOffset(months=1)]
    assert ranged["resolved_errors"].iloc[i] == len(known)
    low = scored["cape"].iloc[i] + (known["actual"] - known["cape"]).quantile(0.1)
    assert ranged["range_low"].iloc[i] == pytest.approx(low)


# --- classroom calculations -------------------------------------------------------
def test_simulator_by_hand():
    frame = pd.DataFrame({"tr_nominal": monthly([100, 110, 121]), "cpi": monthly([100, 100, 110])})
    out = simulate.simulate(frame, frame.index[0], frame.index[-1], 50)
    assert out["deposits"].iloc[-1] == 100
    assert out["wealth"].iloc[-1] == pytest.approx(50 * 1.21 + 50 * 1.10)
    assert out["wealth_real"].iloc[-1] == pytest.approx((50 * 1.21 + 50 * 1.10) / 1.1)


def test_drawdown_recovery_and_no_recovery():
    r = simulate.drawdown(monthly([100, 120, 60, 90, 125]))
    assert r["decline"] == pytest.approx(-0.5)
    assert (r["peak"].month, r["trough"].month, r["recovery"].month, r["months_to_recover"]) == (2, 3, 5, 3)
    assert simulate.drawdown(monthly([100, 120, 60, 90]))["recovery"] is None
    assert simulate.drawdown(monthly([1, 2, 3]))["decline"] == 0


def test_every_start_agrees_with_simulator(df):
    start = pd.Timestamp("1990-01-01")
    one = simulate.simulate(df, start, pd.Timestamp("2000-01-01"), 50)["wealth_real"].iloc[-1]
    assert simulate.every_start(df, 10, 50)[start] == pytest.approx(one)
