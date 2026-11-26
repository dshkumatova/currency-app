from datetime import date

import pandas as pd

import rates
from app import app


def test_summary():
    df = pd.DataFrame({"Дата": [date(2026, 1, 1), date(2026, 1, 2)], "USD": [80.0, 84.0]})
    s = rates.summary(df, ["USD"]).iloc[0]
    assert s["Изменение, %"] == 5.0
    assert s["Минимум"] == 80.0
    assert s["Максимум"] == 84.0


def test_days_limits(monkeypatch):
    called = {}

    def fake_history(codes, days):
        called["days"] = days
        return pd.DataFrame({"Дата": [date(2026, 1, 1)], "USD": [80.0]})

    monkeypatch.setattr(rates, "history", fake_history)
    client = app.test_client()
    assert client.get("/api/rates?code=USD&days=1000").status_code == 200
    assert called["days"] == 365
    client.get("/api/rates?code=USD&days=1")
    assert called["days"] == 7


def test_pages():
    client = app.test_client()
    assert client.get("/?code=USD&days=7").status_code == 200
    response = client.get("/chart.png?code=USD&days=7")
    assert response.mimetype == "image/png"
    assert client.get("/data.csv?code=USD&days=7").status_code == 200
