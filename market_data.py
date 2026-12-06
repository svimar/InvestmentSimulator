
import os
from t_tech.invest import Client, CandleInterval


def get_history_prices(instrument_id, date_from, date_to):
    token = os.getenv("T_INVEST_TOKEN")

    if not token:
        raise ValueError("Токен не найден")

    with Client(token) as client:
        response = client.market_data.get_candles(
            instrument_id=instrument_id,
            from_=date_from,
            to=date_to,
            interval=CandleInterval.CANDLE_INTERVAL_DAY
        )

    prices = []

    for candle in response.candles:
        price = candle.close
        value = price.units + price.nano / 1_000_000_000

        prices.append({
            "date": str(candle.time.date()),
            "price": round(value, 2)
        })

    return prices
