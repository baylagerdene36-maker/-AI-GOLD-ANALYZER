import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime

st.set_page_config(
    page_title="AI Gold Analyzer PRO",
    page_icon="🥇",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #080d18;
    color: white;
}
[data-testid="stMetric"] {
    background: #111b2e;
    padding: 16px;
    border-radius: 12px;
    border: 1px solid #263854;
}
h1, h2, h3 {
    color: #e8b84b;
}
</style>
""", unsafe_allow_html=True)

st.title("🥇 AI GOLD ANALYZER PRO")
st.caption("Gold Market Analysis | Demo Only")

if "balance" not in st.session_state:
    st.session_state.balance = 10000.0

if "history" not in st.session_state:
    st.session_state.history = []

period = st.selectbox("Period", ["1d", "5d", "1mo", "3mo"])
interval = st.selectbox("Timeframe", ["5m", "15m", "1h", "1d"])

if st.button("🔄 Analyze Gold"):

    with st.spinner("Analyzing market..."):

        df = yf.download(
            "GC=F",
            period=period,
            interval=interval,
            progress=False
        )

        if df.empty:
            st.error("Market data unavailable.")

        else:
            close = df["Close"]

            if isinstance(close, pd.DataFrame):
                close = close.iloc[:, 0]

            ema20 = close.ewm(span=20).mean()
            ema50 = close.ewm(span=50).mean()

            delta = close.diff()
            gain = delta.clip(lower=0).rolling(14).mean()
            loss = -delta.clip(upper=0).rolling(14).mean()

            rs = gain / loss.replace(0, float("nan"))
            rsi = 100 - (100 / (1 + rs))

            macd = (
                close.ewm(span=12).mean()
                - close.ewm(span=26).mean()
            )

            signal_line = macd.ewm(span=9).mean()

            price = float(close.iloc[-1])
            rsi_value = float(rsi.iloc[-1])
            macd_value = float(macd.iloc[-1])

            score = 0

            score += 1 if ema20.iloc[-1] > ema50.iloc[-1] else -1
            score += 1 if macd.iloc[-1] > signal_line.iloc[-1] else -1
            score += 1 if rsi_value > 50 else -1

            signal = (
                "BUY" if score >= 2
                else "SELL" if score <= -2
                else "WAIT"
            )

            confidence = round(abs(score) / 3 * 100, 1)

            st.session_state.analysis = {
                "price": price,
                "rsi": rsi_value,
                "macd": macd_value,
                "signal": signal,
                "confidence": confidence,
                "close": close,
                "ema20": ema20,
                "ema50": ema50
            }

            st.session_state.history.insert(0, {
                "Time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Price": round(price, 2),
                "Signal": signal,
                "Confidence": confidence
            })

if "analysis" in st.session_state:

    a = st.session_state.analysis

    st.subheader("📊 Market Overview")

    c1, c2, c3 = st.columns(3)

    c1.metric("Gold Futures", f"${a['price']:.2f}")
    c2.metric("RSI", f"{a['rsi']:.2f}")
    c3.metric("Signal", a["signal"])

    st.metric(
        "Indicator Agreement Score",
        f"{a['confidence']}%"
    )

    st.caption(
        "This is an indicator agreement score, not a probability "
        "of a profitable trade."
    )

    st.subheader("📈 Gold Chart")
    support = float(a["close"].tail(50).min())
resistance = float(a["close"].tail(50).max())

st.subheader("🎯 Support & Resistance")

col1, col2 = st.columns(2)

col1.metric("Support", f"${support:.2f}")
col2.metric("Resistance", f"${resistance:.2f}")
    chart = pd.DataFrame({
        "Price": a["close"],
        "EMA 20": a["ema20"],
        "EMA 50": a["ema50"]
    })

    st.line_chart(chart)

    st.subheader("📉 Indicators")

    st.write("MACD:", round(a["macd"], 4))
    st.write("EMA 20:", round(float(a["ema20"].iloc[-1]), 2))
    st.write("EMA 50:", round(float(a["ema50"].iloc[-1]), 2))

    st.subheader("💰 Demo Account")

    st.metric(
        "Demo Balance",
        f"${st.session_state.balance:.2f}"
    )

    st.subheader("🕒 Signal History")

    if st.session_state.history:
        history_df = pd.DataFrame(st.session_state.history)
        st.dataframe(history_df, use_container_width=True)

        st.line_chart(
            history_df.set_index("Time")["Price"]
        )

st.warning(
    "Educational simulation only. No real-money orders. "
    "Gold futures data is not identical to XAUUSD spot."
)
