"""Тесты расчётов портфеля. Запускать через pytest."""

from copy import deepcopy

import pytest
from portfolio import (
    create_portfolio, buy_asset, sell_asset, portfolio_value,
    calculate_profit, record_month, maximum_purchase,
)


def test_original_scenario():
    portfolio = create_portfolio(["SBER", "GAZP"])
    assert portfolio["cash"] == 100000
    assert portfolio["positions"] == {"SBER": 0, "GAZP": 0}

    assert buy_asset(portfolio, "SBER", 300, 10, 10, "2025-01")[0]
    assert buy_asset(portfolio, "GAZP", 150, 20, 10, "2025-01")[0]
    assert portfolio["cash"] == 94000
    prices = {"SBER": 330, "GAZP": 140}
    assert record_month(portfolio, prices, "2025-02") == 100100
    assert calculate_profit(100100) == {"profit": 100, "return_percent": 0.1}

    assert sell_asset(portfolio, "SBER", 330, 10, 10, "2025-02")[0]
    assert portfolio["cash"] == 97300
    assert portfolio["positions"]["SBER"] == 0
    assert portfolio_value(portfolio, prices) == 100100
    assert len(portfolio["transactions"]) == 3


def test_invalid_transactions_do_not_change_portfolio():
    portfolio = create_portfolio(["SBER"])
    for args in [
        ("SBER", 300, 5, 10),      # Неполный лот
        ("SBER", 300, 10000, 10),  # Денег не хватает
        ("OTHER", 300, 10, 10),    # Неизвестный актив
        ("SBER", float("nan"), 10, 10),  # Некорректная цена
        ("SBER", float("inf"), 10, 10),
        ("SBER", -100, 10, 10),
        ("SBER", 300, 10, 0),
        ("SBER", 300, -10, 10),
    ]:
        before = deepcopy(portfolio)
        assert buy_asset(portfolio, *args, "2025-01")[0] is False
        assert portfolio == before
    assert sell_asset(portfolio, "SBER", 300, 10, 10, "2025-01")[0] is False


def test_maximum_purchase_respects_lots():
    assert maximum_purchase(100000, 300, 10) == {"quantity": 330, "lots": 33, "cost": 99000}
    assert maximum_purchase(200, 300, 10)["quantity"] == 0
    assert maximum_purchase(100000, 7000, 1)["quantity"] == 14
    assert maximum_purchase(0.30, 0.10, 1)["quantity"] == 3


@pytest.mark.parametrize("cash,price,lot", [(-1, 300, 10), (100, 0, 10),
                    (100, float("nan"), 10), (100, 300, 0)])
def test_maximum_purchase_rejects_bad_values(cash, price, lot):
    with pytest.raises(ValueError):
        maximum_purchase(cash, price, lot)


def test_month_snapshot_replaces_same_date():
    portfolio = create_portfolio(["SBER"])
    record_month(portfolio, {"SBER": 300}, "2025-01")
    assert buy_asset(portfolio, "SBER", 300, 10, 10, "2025-01")[0]
    record_month(portfolio, {"SBER": 300}, "2025-01")
    assert portfolio["history"] == [{"date": "2025-01", "value": 100000}]
    assert record_month(portfolio, {"SBER": 320}, "2025-02") == 100200
    assert len(portfolio["history"]) == 2


def test_no_future_price_needed_for_trade():
    portfolio = create_portfolio(["SBER", "GAZP"])
    assert buy_asset(portfolio, "SBER", 300, 10, 10, "2025-01")[0]
    assert portfolio_value(portfolio, {"SBER": 300}) == 100000
    assert portfolio_value(portfolio, {"SBER": 300}) == 100000
    # При наличии позиции цена обязана присутствовать.
    assert buy_asset(portfolio, "GAZP", 150, 10, 10, "2025-01")[0]
    with pytest.raises(ValueError, match="GAZP"):
        portfolio_value(portfolio, {"SBER": 300})
