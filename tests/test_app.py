from pathlib import Path

import pandas as pd
import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")


@pytest.fixture
def app():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    return at


def button(at, label):
    return next(b for b in at.button if b.label == label)


def test_notice_is_shown(app):
    assert "no personal investment advice" in app.info[0].value


def test_challenge_hides_date_until_reveal(app):
    cards = pd.read_csv(Path(APP).parents[1] / "outputs/predictions/scored_10y.csv", parse_dates=["start"])
    date = f"It was {cards.at[app.session_state.card, 'start']:%B %Y}"
    assert not any("It was" in m.value for m in app.markdown)
    button(app, "Lock in and reveal").click().run()
    assert any("Write a reason" in w.value for w in app.warning)
    app.text_area[0].input("CAPE looks high")
    button(app, "Lock in and reveal").click().run()
    assert not app.exception
    assert any(date in m.value for m in app.markdown)
    first = app.session_state.card
    button(app, "Try a contrasting period").click().run()
    assert not app.exception
    assert app.session_state.card != first
    assert app.text_area[0].value in ("", None)
    assert not any("It was" in m.value for m in app.markdown)


def test_risk_view_reports_no_recovery(app):
    assert any("Still below the prior peak" in w.value for w in app.warning)


def test_reversed_risk_dates_are_handled(app):
    app.number_input(key="risk_b_y").set_value(1990).run()
    assert not app.exception
    assert any("end month after" in e.value for e in app.error)


def test_long_period_is_shortened(app):
    next(n for n in app.number_input if n.label == "Length in years").set_value(50).run()
    assert not app.exception
    assert any("shortened" in w.value for w in app.warning)
