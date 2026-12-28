# Can market valuations predict returns?

A capstone project by Shubham Garg. It tests whether a forecast based on the market's valuation (CAPE, also called PE10)
could have beaten the plain historical average, and turns the test into a classroom forecasting game.

**Finding: it did not.** Across 402 ten-year forecasts from 1980 to 2013, the CAPE model missed the actual real return by
5.60 percentage points a year on average. The historical average missed by 4.47. Those forecasts contain only three or four
separate ten-year periods, so this shows no advantage for CAPE rather than proof that it is worse.

![Ten-year forecasts against what happened](outputs/figures/forecast_timeline.png)

## Start here

| To see | Open |
|---|---|
| The results, with charts and limits | [docs/results.md](docs/results.md) |
| A one-page abstract | [docs/abstract.md](docs/abstract.md) |
| The rules set before the test | [docs/analysis_plan.md](docs/analysis_plan.md) |
| What was checked in the data | [docs/data_audit.md](docs/data_audit.md) |
| The lessons and printables | [teaching/teacher_guide.md](teaching/teacher_guide.md) |
| Credits | [docs/contributions.md](docs/contributions.md) |

## Run it

You need Python 3.11 or newer.

```bash
git clone https://github.com/shubhamgarg190110/SP_500_Research_Project.git
cd SP_500_Research_Project
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

| Command | What it does |
|---|---|
| `streamlit run app/streamlit_app.py` | Opens the classroom app |
| `python -m pytest` | Runs the tests |
| `python scripts/run_analysis.py` | Rebuilds every forecast, table and figure (a few minutes) |
| `python scripts/run_analysis.py --no-forest` | The same in under a minute, reusing the saved random-forest forecasts |
| `python scripts/build_printables.py` | Rebuilds the printable pages as HTML |

To check the main result, compare `outputs/tables/main_results.csv` with the table in [docs/results.md](docs/results.md).

To put the app online for free, sign in to [Streamlit Community Cloud](https://share.streamlit.io) with GitHub, choose this
repository, and set the main file to `app/streamlit_app.py`.

## What is where

```
sp500.csv, sp500_cleaned_data.csv, sp500_project.ipynb   summer 2026 project, unchanged
src/capstone/     data, forecasts, scoring, figures, classroom calculations
scripts/          run_analysis.py and build_printables.py
tests/            checks on dates, returns, missing values and the app
outputs/          saved forecasts, tables and figures
app/              Streamlit app
teaching/         teacher guide, printables, pilot record
docs/             plan, audit, results, abstract, reading list, review log
```

## Still to do

These need Shubham or other people, and nothing has been filled in for them:

- [ ] Research paper
- [ ] Confirm where `sp500.csv` came from, and credit summer collaborators
- [ ] Read the papers in the [reading list](docs/reading_list.md)
- [ ] Send the [instructor note](docs/instructor_note.md); record feedback in the [review log](docs/review_log.md)
- [ ] Have someone else reproduce the main table
- [ ] Publish the app and test it on a school device
- [ ] Teach the pilot and complete the [pilot record](teaching/pilot_record.md)

## Summer 2026 project

The Coding School project cleaned the dataset, explored it, and compared several models on price-only returns with one
train/test split. Its files are unchanged, and the Git tag `summer-2026` marks that version. It produced
`sp500_cleaned_data.csv` by standardizing column names, converting types, and removing rows without a valid PE10 or with
missing recent data.

## Data and notice

Data: Robert Shiller, US stock market data ([shillerdata.com](https://shillerdata.com)), covering US equities including
predecessors of the S&P 500. See the [data audit](docs/data_audit.md) for source and rights questions.

These examples use historical data for education. Future outcomes can differ, and nothing here is personal investment advice.
