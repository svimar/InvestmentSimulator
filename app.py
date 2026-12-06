
import random

import pandas as pd
import streamlit as st

from game_features import (
    INITIAL_CAPITAL,
    buy_and_hold,
    load_save,
    make_save,
    review_portfolio
)

from monthly_analysis import (
    hindsight_optimal,
    monthly_report
)

from portfolio import (
    buy_asset,
    calculate_profit,
    create_portfolio,
    maximum_purchase,
    portfolio_value,
    record_month,
    sell_asset
)

from real_prices import (
    ASSETS,
    FIRST_GAME_INDEX,
    MONTHS,
    prices_on
)


st.set_page_config(
    page_title="Investment Simulator",
    layout="wide"
)

SECTIONS = [
    "Торговля",
    "Итоги месяца",
    "Мой портфель",
    "Результаты и анализ"
]


def rub(number):
    return f"{number:,.2f} ₽".replace(",", " ")


def new_game():
    tickers = random.sample(list(ASSETS), 5)

    st.session_state["tickers"] = tickers
    st.session_state["portfolio"] = create_portfolio(tickers)
    st.session_state["month_index"] = FIRST_GAME_INDEX
    st.session_state["finished"] = False
    st.session_state["section"] = "Торговля"
    st.session_state["message"] = ""

    for key in list(st.session_state):
        if key.startswith("trade_lots_"):
            del st.session_state[key]


def update_history(portfolio, index, prices):
    current = portfolio_value(portfolio, prices)
    month = MONTHS[index]

    if (
        not portfolio["history"]
        or portfolio["history"][-1]["date"] != month
    ):
        record_month(portfolio, prices, month)
    else:
        portfolio["history"][-1]["value"] = current

    return current


def next_month():
    if st.session_state["finished"]:
        return

    if st.session_state["month_index"] == len(MONTHS) - 1:
        st.session_state["finished"] = True
        st.session_state["section"] = "Результаты и анализ"
        st.session_state["message"] = "Игра завершена!"
    else:
        st.session_state["month_index"] += 1
        st.session_state["section"] = "Итоги месяца"
        st.session_state["message"] = ""


def open_trading():
    st.session_state["section"] = "Торговля"


# Начало игры

if (
    "tickers" not in st.session_state
    or "portfolio" not in st.session_state
):
    new_game()

if st.session_state.get("section") not in SECTIONS:
    st.session_state["section"] = "Торговля"


tickers = st.session_state["tickers"]
portfolio = st.session_state["portfolio"]
index = st.session_state["month_index"]
finished = st.session_state["finished"]

prices = prices_on(index)

value = update_history(portfolio, index, prices)
profit = calculate_profit(value)

month = monthly_report(
    portfolio,
    ASSETS,
    tickers,
    MONTHS,
    FIRST_GAME_INDEX,
    index
)

benchmark = buy_and_hold(
    ASSETS,
    tickers,
    MONTHS,
    FIRST_GAME_INDEX,
    index
)

ideal = hindsight_optimal(
    ASSETS,
    tickers,
    MONTHS,
    FIRST_GAME_INDEX,
    index
)

ideal_unlimited = hindsight_optimal(
    ASSETS,
    tickers,
    MONTHS,
    FIRST_GAME_INDEX,
    index,
    limit=1.0
)

summary = review_portfolio(
    portfolio,
    prices,
    benchmark[-1]["value"]
)


# Левая панель

with st.sidebar:

    st.header("Инвестиционная игра")
    st.write(f"**Игровой месяц:** {MONTHS[index]}")

    progress = (
        index - FIRST_GAME_INDEX + 1
    ) / (
        len(MONTHS) - FIRST_GAME_INDEX
    )

    st.progress(progress)

    st.caption("Январь — июнь 2025")

    st.write("**Твои 5 случайно выбранных компаний:**")

    for ticker in tickers:
        st.write(
            f"• {ASSETS[ticker]['name']} ({ticker})"
        )

    st.caption(
        "При начале новой игры состав компаний меняется."
    )

    st.divider()

    with st.expander("Сохранить или продолжить игру"):

        st.write(
            "Скачать прогресс — сохранить на компьютер "
            "файл со своими сделками."
        )

        st.write(
            "Загрузить свой прогресс — выбрать этот файл "
            "позже и продолжить игру."
        )

        st.download_button(
            "Скачать прогресс (JSON)",
            data=make_save(
                tickers, index, finished, portfolio
            ),
            file_name="investment_game_save.json",
            mime="application/json",
            use_container_width=True
        )

        upload = st.file_uploader(
            "Загрузить свой прогресс",
            type="json"
        )

        if upload is not None:

            if st.button(
                "Восстановить",
                use_container_width=True
            ):

                try:
                    restored, restored_tickers, restored_index, restored_finished = load_save(
                        upload.getvalue(),
                        ASSETS,
                        MONTHS,
                        FIRST_GAME_INDEX
                    )

                    st.session_state["portfolio"] = restored
                    st.session_state["tickers"] = restored_tickers
                    st.session_state["month_index"] = restored_index
                    st.session_state["finished"] = restored_finished
                    st.session_state["section"] = (
                        "Итоги месяца"
                        if restored_index > FIRST_GAME_INDEX
                        else "Торговля"
                    )
                    st.session_state["message"] = (
                        "Прогресс восстановлен"
                    )

                    st.rerun()

                except ValueError as error:
                    st.error(str(error))

    if st.button(
        "Начать новую игру",
        use_container_width=True,
        on_click=new_game
    ):
        pass


# Главный экран

st.title("Investment Simulator")

st.caption(
    "100 000 ₽ виртуального капитала · "
    "Исторические котировки · Без реальных денег"
)

st.radio(
    "Раздел игры",
    SECTIONS,
    horizontal=True,
    key="section"
)


# Показатели

cols = st.columns(4)

cols[0].metric(
    "Стоимость портфеля",
    rub(value)
)

cols[1].metric(
    "Свободные деньги",
    rub(portfolio["cash"])
)

cols[2].metric(
    "Доходность с начала",
    f"{profit['return_percent']:+.2f}%"
)

if month:
    cols[3].metric(
        "Изменение за месяц",
        rub(month["change_rub"]),
        delta=f"{month['change_percent']:+.2f}%"
    )
else:
    cols[3].metric(
        "Изменение за месяц",
        "—"
    )

if st.session_state.get("message"):
    st.success(st.session_state["message"])


# РАЗДЕЛ 1 — ТОРГОВЛЯ

if st.session_state["section"] == "Торговля":

    with st.expander(
        "Как играть",
        expanded=index == FIRST_GAME_INDEX
    ):

        st.write(
            "У тебя 100 000 ₽ и 5 компаний из 10. "
            "Изучай историю котировок, покупай и продавай "
            "акции целыми лотами."
        )

        st.write(
            "После перехода к следующему месяцу "
            "ты увидишь доходность и изменение стоимости "
            "своего портфеля."
        )

        st.caption(
            "Комиссии, налоги и дивиденды не учитываются."
        )

    st.subheader(f"Торговля — {MONTHS[index]}")

    ticker = st.selectbox(
        "Выбери акцию",
        tickers,
        format_func=lambda t: (
            f"{ASSETS[t]['name']} ({t})"
        )
    )

    asset = ASSETS[ticker]
    price = prices[ticker]

    previous_price = asset["prices"][index - 1]
    growth_percent = (price / previous_price - 1) * 100

    a, b, c = st.columns(3)

    a.metric("Цена акции", rub(price))

    b.metric(
        "Изменение цены с прошлого месяца",
        f"{growth_percent:+.2f}%",
        delta=f"{price - previous_price:+.2f} ₽"
    )

    c.metric(
        "Размер лота",
        f"{asset['lot']} акций"
    )

    period = st.radio(
        "История котировок",
        [1, 3, 6, 12],
        index=3,
        format_func=lambda n: f"{n} мес.",
        horizontal=True
    )

    start = max(0, index - period)

    chart = pd.DataFrame({
        "Месяц": MONTHS[start:index + 1],
        "Цена акции, ₽": asset["prices"][start:index + 1]
    })

    st.line_chart(
        chart.set_index("Месяц")
    )

    st.caption(
        "Этот график показывает цену акции. "
        "Твой заработок за месяц находится "
        "в разделе «Итоги месяца»."
    )

    st.divider()
    st.subheader("Покупка и продажа")

    lot = asset["lot"]
    held = portfolio["positions"][ticker]

    maximum = maximum_purchase(
        portfolio["cash"],
        price,
        lot
    )

    st.write(
        f"**Есть:** {held} акций. "
        f"**Можно купить:** до {maximum['lots']} лотов."
    )

    lots = st.number_input(
        "Количество лотов",
        min_value=1,
        value=1,
        step=1,
        key=f"trade_lots_{ticker}"
    )

    quantity = lots * lot

    st.write(
        f"Сумма сделки: **{rub(quantity * price)}** "
        f"({quantity} акций)"
    )

    buy_col, sell_col = st.columns(2)

    with buy_col:
        if st.button(
            "Купить",
            disabled=(
                finished
                or quantity > maximum["quantity"]
            ),
            use_container_width=True,
            type="primary"
        ):

            success, message = buy_asset(
                portfolio,
                ticker,
                price,
                quantity,
                lot,
                MONTHS[index]
            )

            if success:
                st.session_state["message"] = message
                st.rerun()
            else:
                st.error(message)

    with sell_col:
        if st.button(
            "Продать",
            disabled=(
                finished
                or quantity > held
            ),
            use_container_width=True
        ):

            success, message = sell_asset(
                portfolio,
                ticker,
                price,
                quantity,
                lot,
                MONTHS[index]
            )

            if success:
                st.session_state["message"] = message
                st.rerun()
            else:
                st.error(message)

    st.divider()

    if not finished:

        if index == len(MONTHS) - 1:
            label = "Завершить игру"
        else:
            label = "Следующий месяц →"

        st.button(
            label,
            on_click=next_month,
            type="primary",
            use_container_width=True
        )

        st.caption(
            "После перехода автоматически откроются итоги месяца."
        )

    else:
        st.success(
            "Игра окончена. Открой «Результаты и анализ»."
        )


# РАЗДЕЛ 2 — ИТОГИ МЕСЯЦА

elif st.session_state["section"] == "Итоги месяца":

    st.subheader("Что изменилось за месяц")

    if month is None:
        st.info(
            "Это первый месяц. Перейди к февралю, "
            "чтобы увидеть результат."
        )

    else:
        st.write(
            f"**Сравниваем {month['previous_month']} "
            f"и {month['month']}.**"
        )

        left, middle, right = st.columns(3)

        left.metric(
            "Было",
            rub(month["previous_value"])
        )

        middle.metric(
            "Стало",
            rub(month["current_value"])
        )

        right.metric(
            "Заработано за месяц",
            rub(month["change_rub"]),
            delta=f"{month['change_percent']:+.2f}%"
        )

        st.write(
            "**Как изменились котировки и сколько "
            "заработали твои акции:**"
        )

        st.dataframe(
            pd.DataFrame(month["rows"]),
            hide_index=True,
            use_container_width=True
        )

        st.caption(
            "Влияние на портфель рассчитано для акций, "
            "которые были куплены до начала этого месяца. "
            "Свободные деньги не меняют стоимость."
        )

        st.divider()

        st.subheader("Как можно было заработать больше")

        last_ideal = ideal[-1]
        allocation = last_ideal["allocation"]

        readable = ", ".join(
            f"{ASSETS[t]['name'] if t in ASSETS else t}: {percent:g}%"
            for t, percent in allocation.items()
        )

        st.write(
            "**Лучшее распределение задним числом:**"
        )

        st.write(readable)

        ideal_previous = ideal[-2]["value"]
        ideal_gain = last_ideal["value"] - ideal_previous

        i1, i2 = st.columns(2)

        i1.metric(
            "Лучший результат за месяц",
            rub(ideal_gain),
            delta=f"{last_ideal['change_percent']:+.2f}%"
        )

        i2.metric(
            "Капитал при таком подходе",
            rub(last_ideal["value"])
        )

        st.caption(
            "Математический ориентир: заранее известны "
            "изменения цен, в одной компании не более 40% "
            "капитала, разрешены дробные акции, "
            "нет комиссий и налогов."
        )

        unlimited = ideal_unlimited[-1]

        all_in = ", ".join(
            f"{ASSETS[t]['name'] if t in ASSETS else t}: {percent:g}%"
            for t, percent in unlimited["allocation"].items()
        )

        st.caption(
            f"Без ограничения 40% абсолютный максимум: "
            f"{all_in}. Доходность за месяц "
            f"{unlimited['change_percent']:+.2f}%."
        )

    if not finished:
        st.button(
            "Перейти к торговле →",
            on_click=open_trading,
            type="primary",
            use_container_width=True
        )


# РАЗДЕЛ 3 — МОЙ ПОРТФЕЛЬ

elif st.session_state["section"] == "Мой портфель":

    st.subheader("Что у тебя в портфеле")

    positions = []

    for ticker in tickers:

        quantity = portfolio["positions"][ticker]

        if quantity > 0:

            worth = quantity * prices[ticker]

            positions.append({
                "Компания": ASSETS[ticker]["name"],
                "Акций": quantity,
                "Цена, ₽": prices[ticker],
                "Стоимость, ₽": round(worth, 2),
                "Доля портфеля, %": round(
                    worth / value * 100, 1
                )
            })

    if positions:
        st.dataframe(
            pd.DataFrame(positions),
            hide_index=True,
            use_container_width=True
        )
    else:
        st.info(
            "Акций пока нет. Все деньги доступны для покупок."
        )

    shares = {
        row["Компания"]: row["Стоимость, ₽"]
        for row in positions
    }

    shares["Свободные деньги"] = portfolio["cash"]

    allocation_table = pd.DataFrame({
        "Актив": list(shares),
        "Стоимость": list(shares.values())
    })

    st.bar_chart(
        allocation_table.set_index("Актив")
    )

    st.subheader("История сделок")

    if portfolio["transactions"]:

        transactions = pd.DataFrame(
            portfolio["transactions"]
        )

        transactions["operation"] = (
            transactions["operation"].replace({
                "buy": "Покупка",
                "sell": "Продажа"
            })
        )

        st.dataframe(
            transactions,
            hide_index=True,
            use_container_width=True
        )

    else:
        st.write("Сделок ещё не было.")


# РАЗДЕЛ 4 — РЕЗУЛЬТАТЫ И АНАЛИЗ

else:

    st.subheader("Сравнение стратегий")

    st.write(
        "**Твой портфель:** результаты твоих сделок."
    )

    st.write(
        "**Купить и держать:** вложить по 20 000 ₽ "
        "в каждую компанию целыми лотами в январе "
        "и больше не торговать."
    )

    st.write(
        "**Идеал:** лучшее распределение задним числом "
        "с ограничением 40% на компанию."
    )

    st.write(
        "**Абсолютный максимум:** теоретически лучшее "
        "вложение без ограничения концентрации."
    )


    # Сравнение на графике

    own = pd.DataFrame(
        portfolio["history"]
    ).rename(
        columns={"value": "Твой портфель"}
    )

    passive = pd.DataFrame(
        benchmark
    ).rename(
        columns={"value": "Купить и держать"}
    )

    perfect = pd.DataFrame(ideal)[
        ["date", "value"]
    ].rename(
        columns={"value": "Идеал (макс. 40% на акцию)"}
    )

    unlimited = pd.DataFrame(ideal_unlimited)[
        ["date", "value"]
    ].rename(
        columns={"value": "Абсолютный максимум"}
    )

    comparison = (
        own.merge(passive, on="date")
        .merge(perfect, on="date")
        .merge(unlimited, on="date")
    )

    st.line_chart(
        comparison.set_index("date")
    )


    # Сравнение доходности

    a, b, c, d = st.columns(4)

    a.metric(
        "Твоя доходность",
        f"{summary['return_percent']:+.2f}%"
    )

    b.metric(
        "Купить и держать",
        f"{summary['benchmark_return_percent']:+.2f}%"
    )

    c.metric(
        "Идеал с распределением",
        f"{(ideal[-1]['value'] / INITIAL_CAPITAL - 1) * 100:+.2f}%"
    )

    d.metric(
        "Абсолютный максимум",
        f"{(ideal_unlimited[-1]['value'] / INITIAL_CAPITAL - 1) * 100:+.2f}%"
    )

    st.metric(
        "Разница до идеала с распределением",
        rub(ideal[-1]["value"] - value)
    )


    # Оптимальные решения за прошедшие месяцы

    if index > FIRST_GAME_INDEX:

        st.write(
            "**Оптимальное распределение "
            "в уже прошедшие месяцы:**"
        )

        allocations = []

        for item in ideal[1:]:

            choices = ", ".join(
                f"{ASSETS[t]['name'] if t in ASSETS else t} {pct:g}%"
                for t, pct in item["allocation"].items()
            )

            allocations.append({
                "Месяц": item["date"],
                "Распределение": choices,
                "Доходность за месяц, %": item["change_percent"],
                "Стоимость идеала, ₽": item["value"]
            })

        st.dataframe(
            pd.DataFrame(allocations),
            hide_index=True,
            use_container_width=True
        )

    else:
        st.info(
            "Оптимальное распределение станет доступно "
            "после первого перехода месяца."
        )

    st.caption(
        "Оба идеала рассчитываются задним числом "
        "за уже открытые месяцы. Они предполагают "
        "знание будущего изменения цен, разрешают "
        "дробные акции и не учитывают комиссии, "
        "дивиденды и налоги. "
        "Это математические ориентиры."
    )


    # Итоговая оценка

    if finished:

        st.divider()
        st.subheader("Разбор твоих решений")

        for observation in summary["observations"]:
            st.write("• " + observation)

        st.success(
            f"Финальная стоимость портфеля: {rub(value)}"
        )

    else:
        st.info(
            "Окончательный разбор откроется "
            "после завершения июня 2025 года."
        )
