"""Can you beat the model? A classroom tool. Run with: streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from capstone import data, simulate  # noqa: E402

# Gray stays readable on both the light and the dark theme.
BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#808080"
NOTICE = ("These examples use historical data for education. Future outcomes can differ, and this tool "
          "provides no personal investment advice.")

st.set_page_config(page_title="Can you beat the model?", layout="wide")


@st.cache_data
def load_market():
    return data.load()


@st.cache_data
def load_forecasts():
    frames = [pd.read_csv(data.OUT / "predictions" / f"scored_{h}y.csv", parse_dates=["start", "end"])
              for h in (1, 5, 10)]
    return pd.concat(frames, ignore_index=True)


def month_input(label, key, default, first, last):
    """Year and month boxes, clamped to the data."""
    left, right = st.columns(2)
    year = left.number_input(f"{label} year", first.year, last.year, default.year, key=f"{key}_y")
    month = right.selectbox(f"{label} month", range(1, 13), default.month - 1, key=f"{key}_m",
                            format_func=lambda m: pd.Timestamp(2000, m, 1).strftime("%B"))
    return min(max(pd.Timestamp(int(year), month, 1), first), last)


def lines(frame, colors, y_title, y_format="$,.0f", y_domain=None):
    """Line chart with a shared hover readout. `frame` is indexed by date, one column per series."""
    names = list(frame.columns)
    wide = frame.rename_axis("date").reset_index()
    long = wide.melt("date", var_name="series", value_name="value")
    hover = alt.selection_point(fields=["date"], nearest=True, on="pointermove", empty=False)
    scale = alt.Scale(domain=names, range=colors[: len(names)])
    base = alt.Chart(long).encode(x=alt.X("date:T", title=None))
    line = base.mark_line(strokeWidth=2).encode(
        y=alt.Y("value:Q", title=y_title, scale=alt.Scale(domain=y_domain) if y_domain else alt.Scale(), axis=alt.Axis(format=y_format)),
        color=alt.Color("series:N", scale=scale, title=None,
                        legend=alt.Legend(orient="top", labelLimit=400) if len(names) > 1 else None))
    rule = alt.Chart(wide).mark_rule(color=GRAY).encode(
        x="date:T", opacity=alt.condition(hover, alt.value(0.6), alt.value(0)),
        tooltip=[alt.Tooltip("date:T", format="%B %Y", title="Month")]
        + [alt.Tooltip(f"{n}:Q", format=y_format) for n in names]).add_params(hover)
    return line + rule


def dollars(v):
    return f"${v:,.0f}"


def pct(v):
    return f"{v * 100:.1f}%"


df = load_market()
FIRST, LAST = df.index[0], df.index[-1]

st.title("Can you beat the model?")
st.info(NOTICE)
sim_tab, age_tab, risk_tab, game_tab, result_tab = st.tabs(
    ["Simulator", "Start at 15 or 25", "Risk view", "Forecast challenge", "What the research found"])

with sim_tab:
    st.subheader("What would monthly investing have done?")
    controls = st.columns([2, 2, 1, 1])
    with controls[0]:
        first = month_input("Start", "sim", pd.Timestamp("1999-03-01"), FIRST, LAST - pd.DateOffset(years=1))
    with controls[1]:
        other = month_input("Comparison start", "cmp", pd.Timestamp("2009-03-01"), FIRST,
                            LAST - pd.DateOffset(years=1))
    years = controls[2].number_input("Length in years", 1, 50, 10)
    amount = controls[3].number_input("Monthly deposit ($)", 1, 5000, 50)
    longest = (LAST.year - max(first, other).year) - (max(first, other).month > LAST.month)
    if years > longest:
        st.warning(f"The data end in {LAST:%B %Y}, so both periods are shortened to {longest} years.")
        years = longest
    for col, start in zip(st.columns(2), (first, other)):
        run = simulate.simulate(df, start, start + pd.DateOffset(years=years), amount)
        end = run.iloc[-1]
        with col:
            st.markdown(f"**{start:%B %Y} to {run.index[-1]:%B %Y}**")
            a, b, c = st.columns(3)
            a.metric("Deposits", dollars(end["deposits"]))
            b.metric("Ending wealth", dollars(end["wealth"]))
            c.metric(f"In {start.year} dollars", dollars(end["wealth_real"]))
            shown = run[["deposits", "wealth", "wealth_real"]]
            shown.columns = ["Deposits", "Wealth", f"Wealth in {start.year} dollars"]
            st.altair_chart(lines(shown, [GRAY, BLUE, ORANGE], None), width="stretch")
            prices = df["cpi"].loc[run.index[-1]] / df["cpi"].loc[start] - 1
            st.caption(f"Consumer prices changed by {pct(prices)} over this period.")
    st.markdown(f"**The same {years}-year plan started in every possible month**")
    each = simulate.every_start(df, years, amount)
    st.altair_chart(lines(each.to_frame("Ending wealth"), [BLUE], "Ending wealth in starting-month dollars"),
                    width="stretch")
    with st.expander("How this works"):
        st.markdown(
            "- One deposit goes in every month, at that month's average price. The ending month has no deposit.\n"
            "- Dividends are reinvested each month. Taxes, fees and trading costs are ignored, so a real "
            "investor would have ended with less.\n"
            "- Purchasing power divides by the change in consumer prices since the start.\n"
            "- The index is US stocks, including predecessors of the S&P 500, which took its modern form in 1957.")

with age_tab:
    st.subheader("Same monthly amount, ten years apart")
    c1, c2 = st.columns(2)
    deposit = c1.number_input("Monthly deposit ($)", 1, 5000, 50, key="age_amount")
    stop_age = c2.slider("Compare both savers at age", 35, 65, 55)
    runs = {age: simulate.simulate(df, LAST - pd.DateOffset(years=stop_age - age), LAST, deposit)
            for age in (15, 25)}
    base_cpi = df["cpi"].iloc[-1]
    table = pd.DataFrame({
        f"Started at {age}": {
            "First deposit": f"{r.index[0]:%B %Y}", "Deposits": dollars(r["deposits"].iloc[-1]),
            "Investment growth": dollars(r["wealth"].iloc[-1] - r["deposits"].iloc[-1]),
            "Ending wealth": dollars(r["wealth"].iloc[-1]),
        } for age, r in runs.items()})
    st.dataframe(table, width="stretch")
    extra_deposits = runs[15]["deposits"].iloc[-1] - runs[25]["deposits"].iloc[-1]
    extra_wealth = runs[15]["wealth"].iloc[-1] - runs[25]["wealth"].iloc[-1]
    st.markdown(f"Starting earlier added **{dollars(extra_deposits)}** of deposits and "
                f"**{dollars(extra_wealth - extra_deposits)}** of extra investment growth "
                f"by {LAST:%B %Y}.")
    joined = pd.concat({f"Started at {a}": r["wealth"] for a, r in runs.items()}, axis=1)
    st.altair_chart(lines(joined, [BLUE, ORANGE], "Wealth"), width="stretch")
    st.caption("One historical path in dollars of each date, not adjusted for inflation. Other ending dates "
               "give different answers.")

with risk_tab:
    st.subheader("How far did the market fall, and how long until it recovered?")
    c1, c2, c3 = st.columns([2, 2, 1])
    with c1:
        r_start = month_input("From", "risk_a", pd.Timestamp("2006-01-01"), FIRST, LAST)
    with c2:
        r_end = month_input("To", "risk_b", pd.Timestamp("2010-12-01"), FIRST, LAST)
    real = c3.radio("Measure", ["Dollars", "Inflation-adjusted"]) == "Inflation-adjusted"
    if r_end <= r_start:
        st.error("Choose an end month after the start month.")
    else:
        index = df.loc[r_start:r_end, "tr_real" if real else "tr_nominal"]
        fall = simulate.drawdown(index)
        a, b, c, d = st.columns(4)
        a.metric("Largest fall", pct(fall["decline"]))
        if fall["peak"] is None:
            st.success("The index never fell below an earlier peak in this period.")
        else:
            b.metric("Prior peak", f"{fall['peak']:%b %Y}")
            c.metric("Lowest point", f"{fall['trough']:%b %Y}")
            d.metric("Recovered", f"{fall['recovery']:%b %Y}" if fall["recovery"] is not None
                     else "Not yet")
            if fall["recovery"] is None:
                st.warning(f"Still below the prior peak at the end of the selected period ({r_end:%B %Y}).")
            else:
                st.markdown(f"It took **{fall['months_to_recover']} months** to get from the peak back to "
                            "that level.")
        chart = lines((100 * index / index.iloc[0]).to_frame("Index"), [BLUE],
                      "Total-return index (start = 100)", ",.0f",
                      [0, float(112 * index.max() / index.iloc[0])])
        marks = [(k, fall[k]) for k in ("peak", "trough", "recovery") if fall[k] is not None]
        if marks:
            points = pd.DataFrame({"date": [m for _, m in marks],
                                   "value": [100 * index[m] / index.iloc[0] for _, m in marks],
                                   "label": [{"peak": "Peak", "trough": "Lowest point",
                                              "recovery": "Recovered"}[k] for k, _ in marks]})
            dots = alt.Chart(points).mark_point(size=90, filled=True, color=GRAY, opacity=1).encode(
                x="date:T", y="value:Q")
            chart = chart + dots
            for low in (True, False):
                part = points[(points["label"] == "Lowest point") == low]
                chart = chart + alt.Chart(part).mark_text(dy=18 if low else -14, color=GRAY, fontSize=13).encode(
                    x="date:T", y="value:Q", text="label:N")
        st.altair_chart(chart, width="stretch")
        st.caption("This follows the index with dividends reinvested, not an account balance, because new "
                   "deposits can hide a loss. Monthly averages also hide the worst single days.")

with game_tab:
    st.subheader("Predict the next ten years")
    cards = load_forecasts().query("horizon == 10").reset_index(drop=True)
    state = st.session_state
    if "card" not in state:
        state.rng = np.random.default_rng()
        state.card, state.revealed, state.rounds, state.number = int(state.rng.integers(len(cards))), None, [], 0
    card = cards.loc[state.card]
    past_cape = df["cape"].shift(1).loc[: card["start"]].median()
    a, b, c = st.columns(3)
    a.metric("Starting CAPE", f"{card['cape_known']:.1f}")
    b.metric("Typical CAPE before then", f"{past_cape:.1f}")
    c.metric("Average past 10-year return", f"{pct(card['benchmark'])} a year")
    st.caption("CAPE compares stock prices with ten years of average earnings, after inflation. Returns are per "
               "year, after inflation, with dividends reinvested. The year is hidden until you answer.")
    if state.revealed is None:
        with st.form(f"guess_{state.number}"):
            guess = st.number_input("Your prediction (% per year, after inflation)", -20.0, 30.0, 5.0, 0.5)
            reason = st.text_area("Why? (not saved)", max_chars=300)
            if st.form_submit_button("Lock in and reveal", type="primary"):
                if reason.strip():
                    state.revealed = guess / 100
                    state.rounds.append({
                        "Start": f"{card['start']:%b %Y}", "CAPE": round(card["cape_known"], 1),
                        "Your miss": abs(state.revealed - card["actual"]) * 100,
                        "CAPE model's miss": abs(card["cape"] - card["actual"]) * 100,
                        "Historical average's miss": abs(card["benchmark"] - card["actual"]) * 100})
                    st.rerun()
                st.warning("Write a reason first. One sentence is enough.")
    else:
        st.markdown(f"### It was {card['start']:%B %Y}. Actual return to {card['end']:%B %Y}: "
                    f"{pct(card['actual'])} a year")
        entries = {"You": state.revealed, "CAPE model": card["cape"], "Historical average": card["benchmark"]}
        table = pd.DataFrame([{"Forecaster": k, "Forecast (% per year)": v * 100,
                               "Miss (points)": abs(v - card["actual"]) * 100} for k, v in entries.items()])
        st.dataframe(table.sort_values("Miss (points)").style.format(precision=1), hide_index=True,
                     width="stretch")
        best = table.loc[table["Miss (points)"].idxmin()]
        st.markdown(f"Closest: **{best['Forecaster']}**, off by {best['Miss (points)']:.1f} points a year."
                    + (" Even the closest forecast missed by a wide margin."
                       if best["Miss (points)"] >= 3 else ""))
        if st.button("Try a contrasting period", type="primary"):
            state.card = simulate.contrasting(cards, state.card, state.rng)
            state.revealed, state.number = None, state.number + 1
            st.rerun()
    if state.rounds:
        rounds = pd.DataFrame(state.rounds)
        st.markdown("**Your rounds** (misses in points per year; cleared when you close the page)")
        st.dataframe(rounds.style.format(precision=1), hide_index=True, width="stretch")

with result_tab:
    main = pd.read_csv(data.OUT / "tables" / "main_results.csv").set_index("horizon")
    ten = main.loc[10]
    winner = "did not beat" if ten["mae_difference"] <= 0 else "beat"
    st.subheader(f"Over ten years, the CAPE model {winner} the historical average")
    st.markdown(f"Across {ten['forecasts']:,.0f} overlapping ten-year forecasts, the CAPE model missed by "
                f"**{ten['mae_model']:.1f} points a year** on average and the historical average by "
                f"**{ten['mae_benchmark']:.1f}**. Those forecasts cover only three to four separate "
                "ten-year periods, so this is limited evidence.")
    horizon = st.radio("Forecast length", [10, 5, 1], horizontal=True,
                       format_func=lambda h: f"{h} year{'s' if h > 1 else ''}")
    s = load_forecasts().query("horizon == @horizon").set_index("start")
    view = s[["actual", "cape", "benchmark"]] * 100
    view.columns = ["Actual", "CAPE model", "Historical average"]
    st.altair_chart(lines(view, [GRAY, BLUE, ORANGE], "Real total return (% per year)", ".1f"), width="stretch")
    miss = pd.DataFrame({"CAPE model": (s["cape"] - s["actual"]).abs() * 100,
                         "Historical average": (s["benchmark"] - s["actual"]).abs() * 100})
    st.markdown("**Size of each miss** (points per year)")
    st.altair_chart(lines(miss, [BLUE, ORANGE], "Miss", ".1f"), width="stretch")
    st.caption("A link in past data does not show that a high CAPE causes low returns.")

st.divider()
st.caption(f"{NOTICE} Data: Robert Shiller, January 1871 to {LAST:%B %Y}. No names or answers are stored.")
