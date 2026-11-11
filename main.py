import os
from t_tech.invest import Client

token = os.getenv("T_INVEST_TOKEN")

if not token:
    print("Ошибка: токен не найден")
else:
    with Client(token) as client:
        response = client.market_data.get_last_prices(
            instrument_id=["BBG004730N88"]
        )

        if response.last_prices:
            price = response.last_prices[0].price
            value = price.units + price.nano / 1_000_000_000
            print(f"Цена акции Сбера: {value:.2f} руб.")
        else:
            print("Котировка не найдена")
