
import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime

st.set_page_config(
    page_title="AI GOLD PRO 3.0",
    page_icon="🥇",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #080d18;
    color: white;
}
[data-testid="stMetric"] {
    background: #111b2e;
    padding: 15px;
    border-radius: 12px;
    border: 1px solid #263854;
}
h1, h2, h3 {
    color: #e8b84b;
}
</style>
""", unsafe_allow_html=True)

st.title("🥇 AI GOLD ANALYZER PRO 3.0")
st.caption("Gold Market Analysis | Demo Only")

# Session data
if "balance" not in st.session_state:
    st.session_state.balance = 10000.0

if "position" not in st.session_state:
    st.session_state.position = None

if "trades" not in st.session_state:
    st.session_state.trades = []

if "history" not in st.session_state:
    st.session_state.history = []

period = st.selectbox("Period", ["1d", "5d", "1mo", "3mo"])
interval = st.selectbox("Timeframe", ["5m", "15m", "1h", "1d"])

if st.button("🔄 Analyze Gold"):
    with st.spinner("Analyzing Gold..."):
        try:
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

                score = 0
                score += 1 if ema20.iloc[-1] > ema50.iloc[-1] else -1
                score += 1 if macd.iloc[-1] > signal_line.iloc[-1] else -1
                score += 1 if rsi_value > 50 else -1

                signal = (
                    "BUY" if score >= 2
                    else "SELL" if score <= -2
                    else "WAIT"
                )

                st.session_state.analysis = {
                    "price": price,
                    "rsi": rsi_value,
                    "macd": float(macd.iloc[-1]),
                    "ema20": ema20,
                    "ema50": ema50,
                    "close": close,
                    "signal": signal,
                    "support": float(close.tail(50).min()),
                    "resistance": float(close.tail(50).max())
                }

                st.session_state.history.insert(0, {
                    "Time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "Price": round(price, 2),
                    "Signal": signal
                })

        except Exception as e:
            st.error(f"Data error: {e}")

# Analysis display
if "analysis" in st.session_state:
    a = st.session_state.analysis
    price = a["price"]

    st.subheader("📊 Market Overview")

    c1, c2, c3 = st.columns(3)
    c1.metric("Gold Futures", f"${price:.2f}")
    c2.metric("RSI", f"{a['rsi']:.2f}")
    c3.metric("Signal", a["signal"])

    c1, c2 = st.columns(2)
    c1.metric("Support", f"${a['support']:.2f}")
    c2.metric("Resistance", f"${a['resistance']:.2f}")

    st.subheader("📈 Gold Chart")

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

    # Demo trading
    st.divider()
    st.subheader("💰 DEMO TRADING")

    st.metric("Demo Balance", f"${st.session_state.balance:.2f}")

    units = st.number_input(
        "Demo Units",
        min_value=0.01,
        max_value=10.0,
        value=0.10,
        step=0.01
    )

    position = st.session_state.position

    if position is None:
        c1, c2 = st.columns(2)

        with c1:
            if st.button("🟢 DEMO BUY", use_container_width=True):
                st.session_state.position = {
                    "side": "BUY",
                    "entry": price,
                    "units": units,
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M")
                }
                st.rerun()

        with c2:
            if st.button("🔴 DEMO SELL", use_container_width=True):
                st.session_state.position = {
                    "side": "SELL",
                    "entry": price,
                    "units": units,
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M")
                }
                st.rerun()

    else:
        entry = position["entry"]
        quantity = position["units"]

        if position["side"] == "BUY":
            pnl = (price - entry) * quantity
        else:
            pnl = (entry - price) * quantity

        st.write("Position:", position["side"])
        st.write("Entry Price:", f"${entry:.2f}")
        st.write("Latest Analyzed Price:", f"${price:.2f}")
        st.write("Units:", quantity)

        st.metric("Unrealized Demo P/L", f"${pnl:.2f}")

        if st.button("⚪ CLOSE DEMO POSITION"):
            st.session_state.balance += pnl

            st.session_state.trades.insert(0, {
                "Time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Side": position["side"],
                "Entry": round(entry, 2),
                "Exit": round(price, 2),
                "Units": quantity,
                "P/L": round(pnl, 2)
            })

            st.session_state.position = None
            st.rerun()

    st.subheader("📜 Closed Demo Trades")
    if st.session_state.trades:
        st.dataframe(
            pd.DataFrame(st.session_state.trades),
            use_container_width=True
        )
    else:
        st.info("No closed demo trades yet.")

    st.subheader("🕒 Signal History")
    if st.session_state.history:
        st.dataframe(
            pd.DataFrame(st.session_state.history),
            use_container_width=True
        )

st.warning(
    "Educational demo only. No real-money orders. "
    "GC=F is Gold Futures, not exact XAUUSD spot. "
    "P/L is simplified and excludes fees and slippage."
)
