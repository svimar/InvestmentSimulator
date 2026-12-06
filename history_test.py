
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from t_tech.invest import Client, InstrumentStatus

from market_data import get_history_prices


companies = {
    "SBER": "Сбер",
    "GAZP": "Газпром",
    "LKOH": "Лукойл",
    "ROSN": "Роснефть",
    "NVTK": "Новатэк",
    "TATN": "Татнефть",
    "MTSS": "МТС",
    "MOEX": "Мосбиржа",
    "MGNT": "Магнит",
    "CHMF": "Северсталь"
}

start = datetime(2024, 1, 1, tzinfo=timezone.utc)
end = datetime(2025, 7, 1, tzinfo=timezone.utc)

folder = Path(__file__).resolve().parent


def main():
    token = os.getenv("T_INVEST_TOKEN")

    if not token:
        print("Ошибка: токен не найден")
        return

    with Client(token) as client:
        response = client.instruments.shares(
            instrument_status=InstrumentStatus.INSTRUMENT_STATUS_ALL
        )
        shares = response.instruments

    selected = {}

    for ticker, name in companies.items():
        matches = [
            share for share in shares
            if share.ticker == ticker
            and share.class_code == "TQBR"
            and share.currency.lower() == "rub"
            and isinstance(share.lot, int)
            and share.lot > 0
        ]

        if len(matches) != 1:
            print(f"{ticker}: инструмент не найден однозначно")
            continue

        share = matches[0]
        instrument_id = share.uid or share.figi

        if not instrument_id:
            print(f"{ticker}: нет идентификатора")
            continue

        selected[ticker] = {
            "name": name,
            "lot": share.lot,
            "instrument_id": instrument_id
        }

    ready = {}

    for ticker, info in selected.items():
        print(f"Загружаем {ticker}...")

        try:
            prices = get_history_prices(
                info["instrument_id"], start, end
            )

            table = pd.DataFrame(prices)

            if table.empty:
                raise ValueError("Нет котировок")

            if not {"date", "price"}.issubset(table.columns):
                raise ValueError("Неправильный формат данных")

            table["date"] = pd.to_datetime(
                table["date"], errors="coerce", utc=True
            )
            table["price"] = pd.to_numeric(
                table["price"], errors="coerce"
            )

            table = table.dropna(subset=["date", "price"])
            table = table[table["price"] > 0]
            table = table.sort_values("date")
            table["month"] = table["date"].dt.strftime("%Y-%m")

            expected = {
                f"2024-{m:02d}" for m in range(1, 13)
            } | {
                f"2025-{m:02d}" for m in range(1, 7)
            }

            missing = expected - set(table["month"])

            if missing:
                raise ValueError(
                    "Не хватает месяцев: " + ", ".join(sorted(missing))
                )

            table["date"] = table["date"].dt.strftime("%Y-%m-%d")
            table[["date", "price"]].to_csv(
                folder / f"{ticker}_prices.csv",
                index=False
            )

            ready[ticker] = info

            print(
                f"{ticker}: сохранено {len(table)} котировок, "
                f"лот {info['lot']} шт."
            )

        except Exception as error:
            print(f"Ошибка {ticker}: {error}")

    with open(folder / "company_info.json", "w", encoding="utf-8") as file:
        json.dump(ready, file, ensure_ascii=False, indent=2)

    print(f"Готово: {len(ready)} из {len(companies)} компаний")


if __name__ == "__main__":
    main()
