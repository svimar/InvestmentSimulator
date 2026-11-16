import streamlit as st

st.title("Investment Simulator")
st.write("Добро пожаловать в инвестиционную игру!")
st.write("Стартовый капитал: 100 000 ₽")

st.subheader("Выбор акции")

stocks = {
    "Сбер": 300,
    "Газпром": 150,
    "Лукойл": 7000
}

stock = st.selectbox("Выбери акцию", list(stocks.keys()))

st.metric(
    label=f"Цена акции — {stock}",
    value=f"{stocks[stock]} ₽"
)