import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime
from streamlit_autorefresh import st_autorefresh
st.set_page_config(page_title="AI Gold Analyzer", page_icon="🥇", layout="wide")
st.markdown("""
<style>
.stApp {
    background-color: #080d18;
    color: white;
}
[data-testid="stMetric"] {
    background: #111b2e;
    padding: 18px;
    border-radius: 14px;
}
h1, h2, h3 {
    color: #e8b84b;
}
</style>
""", unsafe_allow_html=True)
st.title("🥇 AI GOLD ANALYZER PRO")
st_autorefresh(interval=60000, key="gold_refresh")
st.caption("XAUUSD / Gold Futures | Demo Simulator")

if "history" not in st.session_state:
    st.session_state.history = []

if "balance" not in st.session_state:
    st.session_state.balance = 10000.0

if "demo_position" not in st.session_state:
    st.session_state.demo_position = None

period = st.selectbox("Period", ["1d", "5d", "1mo", "3mo"])
interval = st.selectbox("Timeframe", ["5m", "15m", "1h", "1d"])

if st.button("🔄 Refresh & Analyze"):
    with st.spinner("Analyzing Gold..."):
        df = yf.download(
            "GC=F",
            period=period,
            interval=interval,
            progress=False
        )

        if not df.empty:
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
            signal_value = float(signal_line.iloc[-1])

            score = 0
            score += 1 if ema20.iloc[-1] > ema50.iloc[-1] else -1
            score += 1 if macd_value > signal_value else -1
            score += 1 if rsi_value > 50 else -1

            signal = "BUY" if score >= 2 else "SELL" if score <= -2 else "WAIT"
            confidence = round(abs(score) / 3 * 100, 1)

            st.metric("Signal Confidence", f"{confidence}%")
            st.session_state.history.insert(0, {
                "Time": datetime.now().strftime("%H:%M:%S"),
                "Price": round(price, 2),
                "RSI": round(rsi_value, 2),
                "Signal": signal
            })

            st.session_state.analysis = {
                "price": price,
                "rsi": rsi_value,
                "macd": macd_value,
                "ema20": float(ema20.iloc[-1]),
                "ema50": float(ema50.iloc[-1]),
                "signal": signal,
                "close": close,
                "ema20_series": ema20,
                "ema50_series": ema50
            }
        else:
            st.error("Market data unavailable.")

if "analysis" in st.session_state:
    a = st.session_state.analysis

    c1, c2, c3 = st.columns(3)
    c1.metric("Gold Futures", f"${a['price']:.2f}")
    c2.metric("RSI", f"{a['rsi']:.2f}")
    c3.metric("Demo Signal", a["signal"])

    st.subheader("📊 Market Chart")
    st.line_chart(pd.DataFrame({
        "Price": a["close"],
        "EMA 20": a["ema20_series"],
        "EMA 50": a["ema50_series"]
    }))

    st.subheader("📈 Indicators")
    st.write("MACD:", round(a["macd"], 4))
    st.write("EMA 20:", round(a["ema20"], 2))
    st.write("EMA 50:", round(a["ema50"], 2))

    st.subheader("🧪 Demo Simulator")
    st.metric("Demo Balance", f"${st.session_state.balance:.2f}")

    if st.session_state.demo_position is None:
        if st.button("Open Demo Position"):
            st.session_state.demo_position = a["price"]
            st.rerun()
    else:
        entry = st.session_state.demo_position
        pnl = a["price"] - entry
        st.write(f"Demo entry: ${entry:.2f}")
        st.write(f"Unrealized P/L: ${pnl:.2f}")

        if st.button("Close Demo Position"):
            st.session_state.balance += pnl
            st.session_state.demo_position = None
            st.rerun()

st.subheader("🕒 Signal History")
if st.session_state.history:
    st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)
else:
    st.info("No signals yet. Press Refresh & Analyze.")

st.warning(
    "Educational demo only. Signals are rule-based, not guaranteed. "
    "Gold futures data is not necessarily the exact XAUUSD spot price."
)
