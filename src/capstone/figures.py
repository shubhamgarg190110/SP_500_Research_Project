"""Static figures."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .evaluate import abs_error  # noqa: E402

CAPE, BENCH, ACTUAL = "#257de0", "#f47230", "#191919"
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
plt.rcParams.update({
    "figure.facecolor": "white", "axes.edgecolor": AXIS, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.7, "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
    "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "font.size": 10.5, "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "lines.linewidth": 2, "legend.frameon": False,
})
SOURCE = "Data: Robert Shiller, via sp500.csv. US equities, including predecessors of the modern S&P 500."


def save(fig, folder, name):
    fig.text(0.01, 0.008, SOURCE, fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(folder / f"{name}.png", dpi=160, metadata={"Software": None})
    plt.close(fig)


def scatter(scored, folder):
    s = scored[10]
    fig, ax = plt.subplots(figsize=(8, 5.2))
    for era, color in (("1980-1989", BENCH), ("1990 on", CAPE)):
        g = s[s["era"] == era]
        ax.scatter(g["cape_known"], g["actual"] * 100, s=34, color=color, edgecolor="white", linewidth=0.6,
                   label=f"Started {era} ({len(g)} months)")
    ax.axhline(0, color=AXIS, linewidth=1)
    ax.set(title="Starting CAPE and the next ten years, 1980-2013 starts", xlabel="CAPE known at the start",
           ylabel="Real total return, next 10 years (% per year)")
    ax.legend()
    save(fig, folder, "cape_scatter")


def timeline(scored, cases, folder):
    s = scored[10]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    for col, color, label in (("actual", ACTUAL, "Actual"), ("benchmark", BENCH, "Historical average"),
                              ("cape", CAPE, "CAPE model")):
        ax.plot(s["start"], s[col] * 100, color=color, label=label, linestyle="--" if col == "actual" else "-")
    low, high = ax.get_ylim()
    ax.set_ylim(low - 2.5, high + 2.5)
    for _, c in cases.iterrows():
        ax.axvline(c["start"], color=MUTED, linewidth=1, linestyle=":")
        ax.annotate(f"{c['case'].replace('largest', 'Largest')}\n{c['start']:%b %Y}", (c["start"], high + 2.5),
                    xytext=(5 if c["start"] == cases["start"].max() else -5, -2), textcoords="offset points",
                    ha="left" if c["start"] == cases["start"].max() else "right",
                    va="top", fontsize=9, color=MUTED)
    ax.axhline(0, color=AXIS, linewidth=1)
    ax.set(title="Ten-year forecasts against what happened", xlabel="Forecast start month",
           ylabel="Real total return, next 10 years (% per year)")
    ax.legend(loc="lower left", ncol=3)
    save(fig, folder, "forecast_timeline")


def errors(scored, folder):
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    for k, (h, s) in enumerate(scored.items()):
        for off, model, color, label in ((-0.19, "benchmark", BENCH, "Historical average"),
                                         (0.19, "cape", CAPE, "CAPE model")):
            v = abs_error(s, model).mean()
            ax.bar(k + off, v, 0.36, color=color, label=label if k == 0 else None)
            ax.text(k + off, v + 0.15, f"{v:.1f}", ha="center", color=INK)
    ax.set_xticks(range(3), [f"{h} year{'s' if h > 1 else ''}\n({len(s)} forecasts)" for h, s in scored.items()])
    ax.grid(axis="x", visible=False)
    ax.set(title="Average miss by forecast horizon", ylabel="Mean absolute error (points per year)")
    ax.legend()
    save(fig, folder, "error_by_horizon")


def slope(scored, folder):
    s = scored[10]
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.plot(s["start"], s["cape_slope"] * 100, color=CAPE)
    ax.axhline(0, color=AXIS, linewidth=1)
    ax.set(title="The fitted 10-year CAPE slope over time", xlabel="Forecast month",
           ylabel="Change in return per CAPE point\n(points per year)")
    save(fig, folder, "cape_slope")


def overlap(schedules, folder):
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.2), sharey=True)
    for ax, (h, t) in zip(axes, schedules.items()):
        ax.scatter(range(len(t)), t["mae_difference"], s=30, color=CAPE, edgecolor="white", linewidth=0.5)
        ax.axhline(0, color=INK, linewidth=1)
        low, high = t["periods"].min(), t["periods"].max()
        ax.set_title(f"{h} year{'s' if h > 1 else ''}: {low if low == high else f'{low}-{high}'} periods each",
                     fontsize=11)
        ax.set_xlabel("Months the first start is shifted")
    axes[0].set_ylabel("Error difference (points per year)\nabove zero favors CAPE")
    save(fig, folder, "non_overlapping")


def ranges(scored, folder):
    s = scored[10]
    ok = s[s["enough_history"]]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.fill_between(ok["start"], ok["range_low"] * 100, ok["range_high"] * 100, color="#cce3fd",
                    label="Illustrative 80% range")
    ax.plot(ok["start"], ok["cape"] * 100, color=CAPE, label="CAPE model")
    ax.plot(ok["start"], ok["actual"] * 100, color=ACTUAL, linestyle="--", label="Actual")
    low, high = ax.get_ylim()
    ax.set_ylim(low, high + 3)
    ax.set(title=f"Ten-year outcomes fell inside the range {ok['inside'].mean():.0%} of the time",
           xlabel="Forecast start month (earlier months lack enough history)",
           ylabel="Real total return (% per year)")
    ax.legend(ncol=3, loc="upper left")
    save(fig, folder, "prediction_range")


def draw_all(scored, schedules, cases, folder):
    scatter(scored, folder)
    timeline(scored, cases, folder)
    errors(scored, folder)
    slope(scored, folder)
    overlap(schedules, folder)
    ranges(scored, folder)
