import datetime as dt

import pandas as pd

from regime_radar.fetch import validate


def d(n):
    return dt.date(2024, 1, n)


def test_validate_drops_dupes_flags_jump_keeps_it():
    df = pd.DataFrame(
        {
            "date": [d(1), d(2), d(3), d(4), d(5), d(5), d(6)],
            "ticker": ["nifty"] * 7,
            "close": [100.0, -5.0, 0.0, 100.0, 100.0, 130.0, None],
        }
    )
    clean, flagged = validate(df)
    assert (clean["close"] > 0).all()  # negative, zero and missing dropped
    assert clean["date"].is_unique  # duplicate day removed, last kept
    assert clean[clean["date"] == d(5)]["close"].iloc[0] == 130.0
    assert list(flagged["date"]) == [d(5)]  # 30% jump flagged...
    assert d(5) in set(clean["date"])  # ...but kept


def test_vix_jump_not_flagged():
    df = pd.DataFrame({"date": [d(1), d(2)], "ticker": ["vix_in"] * 2, "close": [10.0, 20.0]})
    assert validate(df)[1].empty


def test_download_retries_when_a_required_ticker_is_missing(monkeypatch):
    from regime_radar import fetch
    from regime_radar.config import REQUIRED, TICKERS

    idx = pd.to_datetime(["2024-01-01", "2024-01-02"])
    full = pd.DataFrame({t: [1.0, 2.0] for t in TICKERS.values()}, index=idx)
    partial = full.drop(columns=TICKERS["usdinr"])  # what a locked yfinance cache leaves behind
    calls = iter([partial, full])
    monkeypatch.setattr(fetch.yf, "download", lambda *a, **k: {"Close": next(calls)})
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)
    assert set(REQUIRED) <= set(fetch.download()["ticker"])
