"""Reproduce every forecast, table and figure.

    python scripts/run_analysis.py              # everything
    python scripts/run_analysis.py --no-forest  # reuse the saved random-forest columns
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from capstone import data, evaluate, figures, forecast  # noqa: E402

PRED, TABLES, FIGS = data.OUT / "predictions", data.OUT / "tables", data.OUT / "figures"
DATES = ["start", "end", "train_first_start", "train_last_start", "train_last_end"]


def write(frame, name):
    frame.to_csv(TABLES / f"{name}.csv", index=False, float_format="%.4f")
    print(f"\n== {name}")
    print(frame.to_string(index=False, float_format="{:.3f}".format))


def by_horizon(scored, func):
    """Apply func to each horizon's scored forecasts and stack the results."""
    parts = []
    for h, s in scored.items():
        part = func(h, s)
        part.insert(0, "horizon", h)
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


def save_forecasts(df, forests):
    """Write every forecast, unresolved ones included, before any outcome is attached."""
    for h in forecast.HORIZONS:
        path = PRED / f"forecasts_{h}y.csv"
        saved = forecast.replay(df, h)
        if forests:
            saved = forecast.add_forests(df, saved, h)
        elif path.exists():
            old = pd.read_csv(path)
            for col in forecast.FOREST_INPUTS:
                if col in old:
                    saved[col] = old[col]
        saved.to_csv(path, index=False, float_format="%.8f")


def score_forecasts(df):
    scored = {}
    for h in forecast.HORIZONS:
        saved = pd.read_csv(PRED / f"forecasts_{h}y.csv", parse_dates=DATES)
        s = evaluate.add_range(forecast.attach_outcomes(saved, df), h, forecast.LAG)
        s["inflation_group"] = evaluate.inflation_group(df, s["start"], forecast.LAG)
        s["era"] = s["start"].lt("1990-01-01").map({True: "1980-1989", False: "1990 on"})
        s.to_csv(PRED / f"scored_{h}y.csv", index=False, float_format="%.8f")
        scored[h] = s
    return scored


def sensitivity(df):
    variants = {f"delay {k} months": {"lag": k} for k in (0, 1, 3, 6)}
    variants |= {"price-only return": {"outcome": "price_real"}, "1/CAPE input": {"inverse_cape": True}}
    rows = []
    for label, kw in variants.items():
        for h in forecast.HORIZONS:
            s = forecast.attach_outcomes(forecast.replay(df, h, **kw), df, kw.get("outcome", "tr_real"))
            row = evaluate.score(s)
            row.insert(0, "horizon", h)
            row.insert(0, "variant", label)
            rows.append(row)
    return pd.concat(rows, ignore_index=True)


def decide(ten, schedule):
    """The decision rule fixed in docs/analysis_plan.md."""
    def ahead(frame):
        return bool(evaluate.advantage(frame).mean() > 0)

    checks = {
        "full sample": ahead(ten),
        "both eras": all(ahead(g) for _, g in ten.groupby("era")),
        "both inflation groups": all(ahead(g) for _, g in ten.groupby("inflation_group")),
        "at least 90% of non-overlapping schedules": bool((schedule["mae_difference"] > 0).mean() >= 0.9),
    }
    verdict = ("CAPE did not beat the benchmark" if not checks["full sample"]
               else "consistent advantage" if all(checks.values()) else "positive but not consistent")
    return {"checks": checks, "verdict": verdict}


def main(forests):
    for folder in (PRED, TABLES, FIGS):
        folder.mkdir(parents=True, exist_ok=True)
    df = data.load()
    write(data.audit(), "data_audit")
    write(data.checks(), "data_checks")

    save_forecasts(df, forests)
    scored = score_forecasts(df)

    write(by_horizon(scored, lambda h, s: evaluate.score(s)), "main_results")
    last = scored[10]["start"].max()
    write(by_horizon(scored, lambda h, s: evaluate.score(s[s["start"] <= last])), "common_dates")
    models = [m for m in [*forecast.LINEAR_INPUTS, *forecast.FOREST_INPUTS] if m in scored[10]]
    write(by_horizon(scored, lambda h, s: evaluate.score(s, models)), "all_models")

    schedules = {h: evaluate.non_overlapping(s, h) for h, s in scored.items()}
    by_horizon(schedules, lambda h, t: t.copy()).to_csv(
        TABLES / "non_overlapping_schedules.csv", index=False, float_format="%.4f")
    write(by_horizon(schedules, lambda h, t: pd.DataFrame([{
        "schedules": len(t), "fewest_periods": t["periods"].min(), "most_periods": t["periods"].max(),
        "lowest_difference": t["mae_difference"].min(), "median_difference": t["mae_difference"].median(),
        "highest_difference": t["mae_difference"].max(),
        "share_favoring_cape": (t["mae_difference"] > 0).mean()}])), "non_overlapping")
    write(pd.concat([evaluate.bootstrap_table(s, h) for h, s in scored.items()]), "bootstrap")

    for col in ("era", "inflation_group"):
        write(by_horizon(scored, lambda h, s: pd.concat(
            [evaluate.score(g).assign(group=name) for name, g in s.groupby(col)])), f"by_{col}")

    def coverage(h, s):
        ok = s[s["enough_history"]]
        return pd.DataFrame([{
            "outcomes": len(s), "insufficient_history": len(s) - len(ok), "checked": len(ok),
            "first_checked": ok["start"].min().date(), "nominal_coverage": 0.8,
            "actual_coverage": ok["inside"].mean()}])
    write(by_horizon(scored, coverage), "range_coverage")
    write(sensitivity(df), "sensitivity")

    ten = scored[10].assign(advantage=evaluate.advantage(scored[10]))
    cases = ten.loc[[ten["advantage"].idxmax(), ten["advantage"].idxmin()],
                    ["start", "end", "cape_known", "benchmark", "cape", "actual", "advantage"]].copy()
    cases.insert(0, "case", ["largest CAPE advantage", "largest CAPE disadvantage"])
    write(cases, "case_studies")

    decision = decide(scored[10], schedules[10])
    (TABLES / "decision.json").write_text(json.dumps(decision, indent=2) + "\n")
    print("\n== decision", decision)
    figures.draw_all(scored, schedules, cases, FIGS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-forest", action="store_true")
    main(not parser.parse_args().no_forest)
