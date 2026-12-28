"""Build the printable student packet and teacher answer sheet from the data.

    python scripts/build_printables.py
Writes HTML to teaching/printables. Open a file in a browser and print it, or save it as a PDF.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from capstone import data, simulate  # noqa: E402

# Chosen for contrast, not as a fair sample: each forecaster is closer on two cards.
CARDS = {"A": "1999-03-01", "B": "2009-03-01", "C": "1990-01-01", "D": "1997-04-01"}
RISK_MONTHS = ["2007-10", "2008-04", "2008-10", "2009-03", "2009-10", "2010-04", "2010-10", "2011-04",
               "2011-10", "2012-04", "2012-08"]
NOTICE = ("These examples use historical data for education. Future outcomes can differ, and this material "
          "provides no personal investment advice.")
STYLE = """
@page { size: letter; margin: 0.7in }
body { font: 12pt/1.45 Helvetica, Arial, sans-serif; color: #191919; max-width: 7in; margin: 0 auto }
section { break-after: page } section:last-child { break-after: auto }
h1 { font-size: 20pt; margin: 0 0 4pt } h2 { font-size: 13pt; margin: 14pt 0 4pt }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 } tr { break-inside: avoid }
th, td { border: 1px solid #999; padding: 3pt 7pt; text-align: left } th { background: #f0f0f0 }
.line { border-bottom: 1px solid #999; height: 22pt } .note { font-size: 9pt; color: #555 }
.cards { display: grid; grid-template-columns: 1fr 1fr; gap: 10pt } .card { border: 1.5px solid #191919; padding: 8pt }
"""


def table(header, rows):
    head = "".join(f"<th>{h}</th>" for h in header)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{head}</tr>{body}</table>"


def page(title, *parts):
    return f"<section><h1>{title}</h1>{''.join(parts)}<p class='note'>{NOTICE}</p></section>"


def document(title, pages):
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{title}</title>"
            f"<style>{STYLE}</style></head><body>{''.join(pages)}</body></html>\n")


def blank(n=2):
    return "<div class='line'></div>" * n


def usd(v):
    return f"${v:,.0f}"


def main():
    df = data.load()
    last = df.index[-1]
    saver = {age: simulate.simulate(df, last - pd.DateOffset(years=55 - age), last, 50).iloc[-1] for age in (15, 25)}
    index = df["tr_nominal"] / df.at[pd.Timestamp("2007-10-01"), "tr_nominal"] * 100
    risk = [(pd.Timestamp(m).strftime("%b %Y"), f"{index[pd.Timestamp(m)]:.0f}") for m in RISK_MONTHS]
    fall = simulate.drawdown(df.loc["2007-01":"2015-12", "tr_nominal"])
    saved = pd.read_csv(data.OUT / "predictions" / "scored_10y.csv", parse_dates=["start", "end"]).set_index("start")
    typical = df["cape"].shift(1).expanding().median()
    account = simulate.simulate(df, pd.Timestamp("2005-10-01"), pd.Timestamp("2008-08-01"), 200)["wealth"]
    oct07, jun08 = pd.Timestamp("2007-10-01"), pd.Timestamp("2008-06-01")

    cards, answers = [], []
    for name, start in CARDS.items():
        row = saved.loc[pd.Timestamp(start)]
        cards.append(f"<div class='card'><b>Card {name}</b><br>Starting CAPE: <b>{row['cape_known']:.1f}</b><br>"
                     f"Typical CAPE before then: {typical[pd.Timestamp(start)]:.1f}<br>"
                     f"Average past 10-year return: {row['benchmark'] * 100:.1f}% a year"
                     f"<p>My prediction: ______ % a year</p>Because:{blank(2)}</div>")
        miss = [abs(row[m] - row["actual"]) * 100 for m in ("cape", "benchmark")]
        answers.append((name, f"{pd.Timestamp(start):%b %Y}", f"{row['actual'] * 100:.1f}%",
                        f"{row['cape'] * 100:.1f}% (missed by {miss[0]:.1f})",
                        f"{row['benchmark'] * 100:.1f}% (missed by {miss[1]:.1f})"))

    student = [
        page("1. Starting at 15 or 25",
             "<p>Two savers each invested $50 a month in US stocks until age 55, in June 2023. One started at 15, "
             "in June 1983. The other started at 25, in June 1993. Dividends were reinvested. Taxes and fees are "
             "ignored.</p>",
             table(["", "Started at 15", "Started at 25", "Difference"], [
                 ("Total deposits", usd(saver[15]["deposits"]), usd(saver[25]["deposits"]), ""),
                 ("Ending wealth", usd(saver[15]["wealth"]), usd(saver[25]["wealth"]), ""),
                 ("Investment growth<br>(wealth minus deposits)", "", "", "")]),
             "<h2>1. How much of the difference in wealth came from extra deposits?</h2>", blank(),
             "<h2>2. How much came from extra growth? Why is it so much larger?</h2>", blank(3),
             "<h2>3. Would this work out the same way for every pair of savers in history? Explain.</h2>", blank(3)),
        page("2. A market fall and recovery",
             "<p>This index follows US stocks with dividends reinvested. October 2007 is set to 100.</p>",
             table(["Month", "Index"], risk),
             "<h2>1. Prior peak, lowest point, and first month listed back above the peak</h2>", blank(1),
             "<h2>2. Percentage fall from the peak to the lowest point</h2>", blank(1),
             "<h2>3. After a 50% fall, what percentage gain gets back to the start?</h2>", blank(1),
             f"<h2>4. A saver adding $200 a month had {usd(account[oct07])} in October 2007 and "
             f"{usd(account[jun08])} in June 2008. Did the market rise? What happened?</h2>", blank(2)),
        page("3. Can you beat the model?",
             "<p>Each card is a real month between 1980 and 2013. Predict the average return per year over the next "
             "ten years, after inflation. A high CAPE means prices were high compared with ten years of average "
             "earnings.</p>", f"<div class='cards'>{''.join(cards)}</div>"),
        page("3. Score sheet",
             "<p>Miss = the gap between a forecast and the actual return, ignoring plus or minus.</p>",
             table(["Card", "Month", "Actual", "My miss", "CAPE model's miss", "Historical average's miss"],
                   [(c + "<br>&nbsp;", "", "", "", "", "") for c in CARDS]),
             "<h2>Who was closest most often? Did the closest forecast still miss by a lot?</h2>", blank(3),
             "<h2>Why is four cards not enough to say which forecaster is better?</h2>", blank(3)),
        page("4. Mini-project planner",
             "<h2>Our starting month, and why we chose it</h2>", blank(2),
             table(["", "Forecast", "Actual", "Miss"], [("CAPE model", "", "", ""), ("Historical average", "", "", "")]),
             "<h2>Our chart shows</h2>", blank(2), "<h2>Our one conclusion</h2>", blank(3),
             "<h2>Our one limitation</h2>", blank(3)),
    ]
    questions = [
        ("You invest $50 a month for 10 years. How much of the final amount is deposits?",
         ["$500", "$6,000", "All of it", "It depends on the market"]),
        ("Your account grew from $1,000 to $1,150 while you added $300. What did your investments do?",
         ["Gained", "Lost value", "Stayed the same", "Cannot tell"]),
        ("The market falls 50%. What gain returns it to its old level?", ["25%", "50%", "100%", "150%"]),
        ("Prices double over 20 years, and so does your account, with no deposits. What can you now buy?",
         ["Twice as much", "About the same", "Half as much", "Cannot tell"]),
        ("Model A was closer than Model B on 3 forecasts of the same decade. What can you conclude?",
         ["A is always better", "B is broken", "A did better there, but the evidence is thin", "Nothing was measured"]),
    ]
    quiz = [page("Five questions", "<p>Do not write your name. Circle one: &nbsp; Before the lessons &nbsp; / "
                 "&nbsp; After the lessons</p>",
                 *[f"<h2>{i}. {q}</h2><p>" + " &nbsp;&nbsp; ".join(f"{'ABCD'[k]}. {a}" for k, a in enumerate(opts))
                   + "</p>" for i, (q, opts) in enumerate(questions, 1)])]

    d15, d25 = saver[15], saver[25]
    growth = [s["wealth"] - s["deposits"] for s in (d15, d25)]
    teacher = [
        page("Answer sheet for teachers", "<p>Keep this away from students until each activity is finished.</p>",
             "<h2>1. Starting at 15 or 25</h2>",
             f"<p>Extra deposits: {usd(d15['deposits'] - d25['deposits'])}. Growth: {usd(growth[0])} and "
             f"{usd(growth[1])}, so extra growth is {usd(growth[0] - growth[1])}. The first ten years of deposits then "
             "had 30 more years to compound. Another ending date would give different numbers.</p>",
             "<h2>2. A market fall and recovery</h2>",
             f"<p>Peak {fall['peak']:%B %Y}, lowest {fall['trough']:%B %Y}, back above the peak {fall['recovery']:%B %Y} "
             f"({fall['months_to_recover']} months after the peak). The fall was {-fall['decline'] * 100:.0f}%. "
             "April 2012 rounds to 100 but was still slightly below. A 50% fall needs a 100% gain. In question 4 the "
             f"index fell {(1 - index[jun08] / 100) * 100:.0f}%; {usd(1600)} of new deposits hid the loss.</p>",
             "<h2>3. Forecast cards</h2>",
             table(["Card", "Month", "Actual", "CAPE model", "Historical average"], answers),
             "<p>The cards were picked for contrast. Over all 402 test months, the historical average had the "
             "smaller average miss.</p>"),
        page("Answers to the five questions",
             "<p>1 B. 2 B: deposits explain $300, so the investments lost $150. 3 C. 4 B. 5 C.</p>",
             "<p>Count answer sheets and average the scores for each group separately. Do not match sheets to "
             "students.</p>"),
    ]
    out = ROOT / "teaching" / "printables"
    out.mkdir(parents=True, exist_ok=True)
    for name, title, pages in (("student_packet", "Student packet", student), ("five_questions", "Five questions", quiz),
                               ("teacher_answers", "Teacher answers", teacher)):
        (out / f"{name}.html").write_text(document(title, pages))
        print("wrote", out / f"{name}.html")


if __name__ == "__main__":
    main()
