"""Дополнительная логика игры: сравнение стратегий, риск, сохранения."""

import json

from portfolio import (
    buy_asset,
    create_portfolio,
    record_month,
    sell_asset,
)


INITIAL_CAPITAL = 100_000


def buy_and_hold(assets, tickers, months, start_index, end_index):
    """В равных долях покупаем 5 акций один раз и удерживаем их.

    Цены нужны только до end_index. Учтены целые лоты и остаток денег.
    """
    if not tickers or not start_index <= end_index < len(months):
        raise ValueError("Некорректный период сравнения")

    cash = float(INITIAL_CAPITAL)
    positions = {}
    budget_per_company = INITIAL_CAPITAL / len(tickers)

    for ticker in tickers:
        price = assets[ticker]["prices"][start_index]
        lot = assets[ticker]["lot"]
        lot_cost = price * lot
        lots = min(int(budget_per_company // lot_cost), int(cash // lot_cost))
        quantity = max(0, lots) * lot
        cash = round(cash - quantity * price, 2)
        positions[ticker] = quantity

    history = []
    for index in range(start_index, end_index + 1):
        value = cash + sum(
            positions[ticker] * assets[ticker]["prices"][index]
            for ticker in tickers
        )
        history.append({"date": months[index], "value": round(value, 2)})

    return history


def max_drawdown(history):
    """Максимальное снижение от предыдущего пика по месячным точкам, %."""
    peak = 0
    worst = 0
    for record in history:
        value = record["value"]
        if value > peak:
            peak = value
        if peak > 0:
            worst = max(worst, (peak - value) / peak * 100)
    return round(worst, 2)


def review_portfolio(portfolio, current_prices, benchmark_value):
    """Итоговые показатели и осторожные учебные замечания."""
    total = round(
        portfolio["cash"] + sum(
            quantity * current_prices[ticker]
            for ticker, quantity in portfolio["positions"].items()
        ), 2
    )
    weights = {
        ticker: quantity * current_prices[ticker] / total
        for ticker, quantity in portfolio["positions"].items()
        if quantity > 0 and total > 0
    }
    cash_share = portfolio["cash"] / total if total else 0
    drawdown = max_drawdown(portfolio["history"])
    deal_count = len(portfolio["transactions"])

    observations = []
    if deal_count == 0:
        observations.append(
            "Сделок не было. Это тоже стратегия — сохранение капитала в деньгах."
        )
    if weights and max(weights.values()) > 0.5:
        observations.append(
            "Более 50% капитала приходится на одну компанию: высокий риск концентрации."
        )
    if len(weights) == 1:
        observations.append(
            "В портфеле акции только одной компании: нет диверсификации по эмитентам."
        )
    if cash_share > 0.5:
        observations.append(
            "Более 50% капитала осталось в деньгах. Это снижало риск акций, "
            "но ограничивало участие в их росте."
        )
    if drawdown >= 10:
        observations.append(
            f"Стоимость портфеля снижалась от предыдущего месячного пика "
            f"как минимум на {drawdown:.1f}%. Оцени, был ли такой риск приемлем."
        )
    if deal_count >= 15:
        observations.append(
            "Было много сделок. В реальной торговле комиссии могут сделать "
            "такую стратегию менее выгодной."
        )
    if deal_count and not observations:
        observations.append(
            "По выбранным учебным индикаторам выраженных сигналов риска нет. "
            "Это не гарантирует качество стратегии."
        )

    return {
        "value": total,
        "return_percent": round((total / INITIAL_CAPITAL - 1) * 100, 2),
        "benchmark_return_percent": round(
            (benchmark_value / INITIAL_CAPITAL - 1) * 100, 2
        ),
        "max_drawdown_percent": drawdown,
        "cash_percent": round(cash_share * 100, 1),
        "companies_held": len(weights),
        "transactions": deal_count,
        "observations": observations,
    }


def make_save(tickers, month_index, finished, portfolio):
    """В сохранение включаем только действия игрока, не токены или цены."""
    transactions = [
        {
            "date": item["date"],
            "operation": item["operation"],
            "asset": item["asset"],
            "quantity": item["quantity"],
        }
        for item in portfolio["transactions"]
    ]
    data = {
        "version": 1,
        "tickers": list(tickers),
        "month_index": month_index,
        "finished": finished,
        "transactions": transactions,
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def load_save(file_bytes, assets, months, first_index):
    """Безопасно восстанавливаем портфель, повторяя сделки по исходным ценам.

    Поля `cash`, `positions` и `price` из файла не принимаются на веру.
    """
    try:
        if len(file_bytes) > 250_000:
            raise ValueError("Файл сохранения слишком большой")

        data = json.loads(file_bytes.decode("utf-8"))
        if not isinstance(data, dict) or data.get("version") != 1:
            raise ValueError("Неизвестный формат сохранения")

        tickers = data.get("tickers")
        index = data.get("month_index")
        finished = data.get("finished")
        transactions = data.get("transactions")

        if (
            not isinstance(tickers, list)
            or len(tickers) != 5
            or any(not isinstance(t, str) or t not in assets for t in tickers)
            or len(set(tickers)) != 5
        ):
            raise ValueError("Некорректный список компаний")

        if type(index) is not int or not first_index <= index < len(months):
            raise ValueError("Некорректный месяц")

        if type(finished) is not bool or (finished and index != len(months) - 1):
            raise ValueError("Некорректный статус игры")

        if not isinstance(transactions, list) or len(transactions) > 1000:
            raise ValueError("Некорректная история сделок")

        portfolio = create_portfolio(tickers)
        previous_month_index = first_index
        operations_by_month = {month: [] for month in months[first_index:index + 1]}

        for item in transactions:
            if not isinstance(item, dict):
                raise ValueError("Некорректная сделка")
            date = item.get("date")
            ticker = item.get("asset")
            quantity = item.get("quantity")
            operation = item.get("operation")

            if (
                date not in operations_by_month
                or ticker not in tickers
                or type(quantity) is not int
                or quantity <= 0
                or operation not in ("buy", "sell")
            ):
                raise ValueError("Недопустимая сделка в сохранении")

            date_index = months.index(date)
            if date_index < previous_month_index:
                raise ValueError("Сделки расположены не по порядку")
            previous_month_index = date_index
            operations_by_month[date].append(item)

        for month_index in range(first_index, index + 1):
            date = months[month_index]
            prices = {
                ticker: assets[ticker]["prices"][month_index]
                for ticker in tickers
            }
            for item in operations_by_month[date]:
                ticker = item["asset"]
                fn = buy_asset if item["operation"] == "buy" else sell_asset
                allowed, message = fn(
                    portfolio,
                    ticker,
                    prices[ticker],
                    item["quantity"],
                    assets[ticker]["lot"],
                    date,
                )
                if not allowed:
                    raise ValueError(f"Ошибка в сохранённой сделке: {message}")
            record_month(portfolio, prices, date)

        return portfolio, tickers, index, finished

    except (UnicodeError, ValueError, TypeError, KeyError) as error:
        raise ValueError(f"Не удалось загрузить сохранение: {error}") from error
