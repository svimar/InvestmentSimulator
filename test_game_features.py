import json

import pytest

from game_features import buy_and_hold, load_save, make_save, max_drawdown, review_portfolio
from portfolio import buy_asset, create_portfolio, sell_asset, record_month

ASSETS = {
    f"T{i}": {"lot": 10, "name": f"Test {i}", "prices": [100, 120, 110]}
    for i in range(5)
}
MONTHS = ["2025-01", "2025-02", "2025-03"]
TICKERS = list(ASSETS)


def test_benchmark_respects_lots_and_cash():
    result = buy_and_hold(ASSETS, TICKERS, MONTHS, 0, 2)
    assert len(result) == 3
    assert result[0]["value"] == 100000
    assert result[1]["value"] == 120000
    assert result[2]["value"] == 110000


def test_drawdown():
    assert max_drawdown([{"value": 100}, {"value": 120}, {"value": 90}]) == 25.0
    assert max_drawdown([{"value": 100}, {"value": 110}]) == 0


def test_save_load_transactions_by_historical_prices():
    original = create_portfolio(TICKERS)
    assert buy_asset(original, "T0", 100, 20, 10, MONTHS[0])[0]
    record_month(original, {t: 100 for t in TICKERS}, MONTHS[0])
    assert sell_asset(original, "T0", 120, 10, 10, MONTHS[1])[0]
    record_month(original, {t: 120 for t in TICKERS}, MONTHS[1])

    blob = make_save(TICKERS, 1, False, original).encode("utf-8")
    restored, tickers, index, finished = load_save(blob, ASSETS, MONTHS, 0)

    assert restored["cash"] == original["cash"]
    assert restored["positions"] == original["positions"]
    assert restored["transactions"] == original["transactions"]
    assert restored["history"] == original["history"]
    assert tickers == TICKERS
    assert index == 1 and finished is False


def test_save_rejects_future_trades_and_invalid_quantity():
    p = create_portfolio(TICKERS)
    d = json.loads(make_save(TICKERS, 0, False, p))
    d["transactions"] = [{"date": "2025-03", "asset": "T0", "operation": "buy", "quantity": 10}]
    with pytest.raises(ValueError):
        load_save(json.dumps(d).encode(), ASSETS, MONTHS, 0)

    d["transactions"][0]["date"] = "2025-01"
    d["transactions"][0]["quantity"] = 7
    with pytest.raises(ValueError):
        load_save(json.dumps(d).encode(), ASSETS, MONTHS, 0)


def test_review_concentration():
    p = create_portfolio(TICKERS)
    assert buy_asset(p, "T0", 100, 600, 10, "2025-01")[0]
    record_month(p, {t: 100 for t in TICKERS}, "2025-01")
    data = review_portfolio(p, {t: 100 for t in TICKERS}, 100000)
    assert data["companies_held"] == 1
    assert data["cash_percent"] == 40
    assert any("50%" in item for item in data["observations"])
