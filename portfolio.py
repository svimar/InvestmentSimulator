"""Расчёты виртуального портфеля InvestmentSimulator.

Модуль не зависит от Streamlit и от API Т-Инвестиций.
Все цены приходят извне. Сделки виртуальные.
"""

import math

starter_balance = 100_000


def create_portfolio(assets):
    """Создать портфель со стартовыми деньгами и нулём акций."""
    return {
        "cash": float(starter_balance),
        "positions": {asset: 0 for asset in assets},
        "transactions": [],
        "history": [],
    }


def valid_price(price):
    """Положительная конечная числовая цена (без True/False)."""
    return type(price) in (int, float) and math.isfinite(price) and price > 0


def allow_transaction(portfolio, asset, price, quantity, lot, operation):
    if operation not in ("buy", "sell"):
        return False, "Неизвестный тип операции"
    if asset not in portfolio["positions"]:
        return False, "Акция не найдена в списке доступных активов"
    if not valid_price(price):
        return False, "Некорректная цена акции"
    if type(quantity) is not int or quantity <= 0:
        return False, "Количество акций должно быть положительным целым числом"
    if type(lot) is not int or lot <= 0:
        return False, "Некорректный размер лота"
    if quantity % lot != 0:
        return False, f"Количество акций должно быть кратно {lot}"

    amount = round(price * quantity, 2)
    if operation == "buy" and amount > portfolio["cash"]:
        return False, "Недостаточно денег"
    if operation == "sell" and quantity > portfolio["positions"][asset]:
        return False, "Недостаточно акций для продажи"
    return True, "Сделка допустима"


def record_operation(portfolio, date, operation, asset, quantity, price):
    portfolio["transactions"].append({
        "date": date,
        "operation": operation,
        "asset": asset,
        "quantity": quantity,
        "price": price,
        "amount": round(price * quantity, 2),
    })


def buy_asset(portfolio, asset, price, quantity, lot, date):
    success, message = allow_transaction(portfolio, asset, price, quantity, lot, "buy")
    if not success:
        return False, message

    amount = round(price * quantity, 2)
    portfolio["cash"] = round(portfolio["cash"] - amount, 2)
    portfolio["positions"][asset] += quantity
    record_operation(portfolio, date, "buy", asset, quantity, price)
    return True, "Покупка выполнена"


def sell_asset(portfolio, asset, price, quantity, lot, date):
    success, message = allow_transaction(portfolio, asset, price, quantity, lot, "sell")
    if not success:
        return False, message

    amount = round(price * quantity, 2)
    portfolio["cash"] = round(portfolio["cash"] + amount, 2)
    portfolio["positions"][asset] -= quantity
    record_operation(portfolio, date, "sell", asset, quantity, price)
    return True, "Продажа выполнена"


def maximum_purchase(cash, price, lot):
    """Максимум полных лотов, доступных на остаток денег."""
    if not valid_price(price):
        raise ValueError("Некорректная цена")
    if type(lot) is not int or lot <= 0:
        raise ValueError("Некорректный размер лота")
    if type(cash) not in (int, float) or not math.isfinite(cash) or cash < 0:
        raise ValueError("Некорректный баланс")

    lot_cost = round(price * lot, 2)
    if lot_cost == 0:
        raise ValueError("Цена лота слишком мала для расчёта в рублях")
    # Работаем с целыми копейками, чтобы 0.30 // 0.10 не давало 2.
    cash_kopeks = round(cash * 100)
    lot_kopeks = round(lot_cost * 100)
    lots = cash_kopeks // lot_kopeks
    quantity = lots * lot
    return {"quantity": quantity, "lots": lots, "cost": round(quantity * price, 2)}


def portfolio_value(portfolio, prices):
    """Свободные деньги плюс стоимость всех имеющихся акций."""
    total = portfolio["cash"]
    for asset, quantity in portfolio["positions"].items():
        if quantity == 0:
            continue
        if asset not in prices:
            raise ValueError(f"Нет цены для {asset}")
        price = prices[asset]
        if not valid_price(price):
            raise ValueError(f"Некорректная цена {asset}")
        total += quantity * price
    return round(total, 2)


def calculate_profit(total_value, starting_cash=starter_balance):
    """Результат при условии, что во время игры нет пополнений и выводов."""
    if not valid_price(starting_cash):
        raise ValueError("Некорректный стартовый капитал")
    if type(total_value) not in (int, float) or not math.isfinite(total_value):
        raise ValueError("Некорректная стоимость портфеля")
    profit = total_value - starting_cash
    return {
        "profit": round(profit, 2),
        "return_percent": round(profit / starting_cash * 100, 2),
    }


def record_month(portfolio, prices, date):
    """Сохранить стоимость месяца; повторный вызов обновляет тот же месяц."""
    total = portfolio_value(portfolio, prices)
    item = {"date": date, "value": total}
    if portfolio["history"] and portfolio["history"][-1]["date"] == date:
        portfolio["history"][-1] = item
    else:
        portfolio["history"].append(item)
    return total
