
import json
from pathlib import Path

import pandas as pd


folder = Path(__file__).resolve().parent

MONTHS = [
    f"2024-{m:02d}" for m in range(1, 13)
] + [
    f"2025-{m:02d}" for m in range(1, 7)
]

FIRST_GAME_INDEX = 12

TICKERS = [
    "SBER", "GAZP", "LKOH", "ROSN", "NVTK",
    "TATN", "MTSS", "MOEX", "MGNT", "CHMF"
]


def load_monthly_prices(ticker):
    path = folder / f"{ticker}_prices.csv"

    if not path.exists():
        raise FileNotFoundError(f"Нет файла {path.name}")

    table = pd.read_csv(path)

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

    monthly = table.groupby("month")["price"].last().to_dict()

    for month in MONTHS:
        if month not in monthly:
            raise ValueError(f"{ticker}: нет цены за {month}")

    return [float(monthly[month]) for month in MONTHS]


def load_assets():
    path = folder / "company_info.json"

    if not path.exists():
        raise FileNotFoundError(
            "Сначала запусти history_test.py"
        )

    with open(path, encoding="utf-8") as file:
        info = json.load(file)

    assets = {}

    for ticker in TICKERS:
        if ticker not in info:
            raise ValueError(f"Не загружена компания {ticker}")

        company = info[ticker]

        assets[ticker] = {
            "name": company["name"],
            "lot": company["lot"],
            "prices": load_monthly_prices(ticker)
        }

    return assets


ASSETS = load_assets()


def prices_on(index):
    if index < 0 or index >= len(MONTHS):
        raise ValueError("Неправильный месяц")

    return {
        ticker: asset["prices"][index]
        for ticker, asset in ASSETS.items()
    }
