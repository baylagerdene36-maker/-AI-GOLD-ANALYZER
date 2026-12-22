import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="AI Gold Analyzer", page_icon="🥇")

st.title("🥇 AI GOLD ANALYZER")
st.caption("XAUUSD Market Analysis — Demo Mode")

period = st.selectbox("Chart period", ["1d", "5d", "1mo", "3mo"])
interval = st.selectbox("Timeframe", ["5m", "15m", "1h", "1d"])

if st.button("Analyze Gold"):
    with st.spinner("Analyzing market..."):
        data = yf.download(
            "GC=F",
            period=period,
            interval=interval,
            progress=False
        )

        if data.empty:
            st.error("Market data unavailable. Try another timeframe.")
        else:
            close = data["Close"].squeeze()
            ema20 = close.ewm(span=20).mean()
            ema50 = close.ewm(span=50).mean()

            delta = close.diff()
            gain = delta.clip(lower=0).rolling(14).mean()
            loss = -delta.clip(upper=0).rolling(14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))

            price = float(close.iloc[-1])
            current_rsi = float(rsi.iloc[-1])

            st.metric("Latest Gold Futures Price", f"${price:.2f}")
            st.metric("RSI", f"{current_rsi:.2f}")

            if ema20.iloc[-1] > ema50.iloc[-1] and current_rsi < 70:
                signal = "BUY"
            elif ema20.iloc[-1] < ema50.iloc[-1] and current_rsi > 30:
                signal = "SELL"
            else:
                signal = "WAIT"

            st.subheader(f"Demo Signal: {signal}")
            st.line_chart(pd.DataFrame({
                "Price": close,
                "EMA 20": ema20,
                "EMA 50": ema50
            }))

            st.warning("Educational simulation only. Not a trading recommendation.")
