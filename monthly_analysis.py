
from portfolio import starter_balance


def monthly_report(portfolio, assets, tickers, months, first_index, month_index):
    if month_index <= first_index:
        return None

    previous_month = months[month_index - 1]
    current_month = months[month_index]

    values = {
        row["date"]: row["value"]
        for row in portfolio["history"]
    }

    if previous_month not in values or current_month not in values:
        raise ValueError("Не хватает истории портфеля")

    previous_value = values[previous_month]
    current_value = values[current_month]

    held = {ticker: 0 for ticker in tickers}

    for transaction in portfolio["transactions"]:
        if months.index(transaction["date"]) < month_index:
            sign = 1 if transaction["operation"] == "buy" else -1
            held[transaction["asset"]] += sign * transaction["quantity"]

    rows = []

    for ticker in tickers:
        old_price = assets[ticker]["prices"][month_index - 1]
        new_price = assets[ticker]["prices"][month_index]
        quantity = held[ticker]

        rows.append({
            "Компания": assets[ticker]["name"],
            "Тикер": ticker,
            "Было, ₽": round(old_price, 2),
            "Стало, ₽": round(new_price, 2),
            "Изменение цены, %": round(
                (new_price / old_price - 1) * 100, 2
            ),
            "Твои акции на начало периода": quantity,
            "Влияние на портфель, ₽": round(
                quantity * (new_price - old_price), 2
            )
        })

    change = current_value - previous_value

    return {
        "previous_month": previous_month,
        "month": current_month,
        "previous_value": previous_value,
        "current_value": current_value,
        "change_rub": round(change, 2),
        "change_percent": round(
            change / previous_value * 100, 2
        ) if previous_value else 0,
        "rows": rows
    }


def hindsight_optimal(
    assets, tickers, months, first_index, end_index, limit=0.4
):
    # Идеальный вариант задним числом.
    # Не используем цены после end_index.
    # Допускаем дробные акции и не учитываем комиссии.

    if not 0 <= first_index <= end_index < len(months):
        raise ValueError("Неправильный период")

    if not 0 < limit <= 1:
        raise ValueError("Неправильный лимит доли")

    capital = float(starter_balance)

    history = [{
        "date": months[first_index],
        "value": round(capital, 2),
        "change_percent": 0.0,
        "allocation": {"Деньги": 100.0}
    }]

    for index in range(first_index + 1, end_index + 1):

        growth = {}

        for ticker in tickers:
            old_price = assets[ticker]["prices"][index - 1]
            new_price = assets[ticker]["prices"][index]
            growth[ticker] = new_price / old_price - 1

        available_share = 1.0
        allocation = {}
        monthly_growth = 0.0

        sorted_tickers = sorted(
            tickers,
            key=lambda ticker: growth[ticker],
            reverse=True
        )

        for ticker in sorted_tickers:

            if available_share <= 1e-10 or growth[ticker] <= 0:
                break

            weight = min(limit, available_share)

            allocation[ticker] = round(weight * 100, 2)
            monthly_growth += weight * growth[ticker]
            available_share -= weight

        if available_share > 1e-10:
            allocation["Деньги"] = round(
                available_share * 100, 2
            )

        capital *= (1 + monthly_growth)

        history.append({
            "date": months[index],
            "value": round(capital, 2),
            "change_percent": round(monthly_growth * 100, 2),
            "allocation": allocation
        })

    return history
