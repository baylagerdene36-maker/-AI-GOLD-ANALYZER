
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime

st.set_page_config(
    page_title="AI GOLD PRO 4.0",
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
    padding: 14px;
    border-radius: 12px;
    border: 1px solid #263854;
}
h1, h2, h3 {
    color: #e8b84b;
}
</style>
""", unsafe_allow_html=True)

st.title("🥇 AI GOLD ANALYZER PRO 4.0")
st.caption("Market Intelligence | Demo Only")

# Session state
defaults = {
    "balance": 10000.0,
    "position": None,
    "trades": [],
    "history": [],
    "analysis": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

period = st.selectbox(
    "Period",
    ["1d", "5d", "1mo", "3mo"]
)

interval = st.selectbox(
    "Timeframe",
    ["5m", "15m", "1h", "1d"]
)

# Market analysis
if st.button("🔄 ANALYZE GOLD", use_container_width=True):

    with st.spinner("Analyzing market..."):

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

                close = close.dropna()

                ema20 = close.ewm(span=20).mean()
                ema50 = close.ewm(span=50).mean()

                delta = close.diff()
                gain = delta.clip(lower=0).rolling(14).mean()
                loss = -delta.clip(upper=0).rolling(14).mean()

                rs = gain / loss.replace(0, np.nan)
                rsi = 100 - (100 / (1 + rs))

                macd = (
                    close.ewm(span=12).mean()
                    - close.ewm(span=26).mean()
                )

                signal_line = macd.ewm(span=9).mean()

                price = float(close.iloc[-1])
                rsi_value = float(rsi.iloc[-1])

                if np.isnan(rsi_value):
                    rsi_value = 50.0

                macd_value = float(macd.iloc[-1])
                ema20_value = float(ema20.iloc[-1])
                ema50_value = float(ema50.iloc[-1])

                score = 0
                score += 1 if ema20_value > ema50_value else -1
                score += 1 if macd.iloc[-1] > signal_line.iloc[-1] else -1
                score += 1 if rsi_value > 50 else -1

                if ema20_value > ema50_value:
                    trend = "UPTREND"
                elif ema20_value < ema50_value:
                    trend = "DOWNTREND"
                else:
                    trend = "SIDEWAYS"

                if score >= 2:
                    signal = "BUY"
                elif score <= -2:
                    signal = "SELL"
                else:
                    signal = "WAIT"

                support = float(close.tail(50).min())
                resistance = float(close.tail(50).max())

                zone_low = min(ema20_value, ema50_value)
                zone_high = max(ema20_value, ema50_value)

                if trend == "UPTREND":
                    summary = (
                        "EMA20 is above EMA50. "
                        "The current trend is upward. "
                        "Watch price behavior near the moving averages."
                    )
                elif trend == "DOWNTREND":
                    summary = (
                        "EMA20 is below EMA50. "
                        "The current trend is downward. "
                        "Watch resistance and momentum."
                    )
                else:
                    summary = (
                        "Moving averages are close or unclear. "
                        "The market may be moving sideways."
                    )

                st.session_state.analysis = {
                    "price": price,
                    "rsi": rsi_value,
                    "macd": macd_value,
                    "ema20": ema20,
                    "ema50": ema50,
                    "close": close,
                    "signal": signal,
                    "trend": trend,
                    "support": support,
                    "resistance": resistance,
                    "zone_low": zone_low,
                    "zone_high": zone_high,
                    "summary": summary
                }

                st.session_state.history.insert(0, {
                    "Time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "Price": round(price, 2),
                    "Trend": trend,
                    "Signal": signal
                })

        except Exception as e:
            st.error(f"Data error: {e}")

# Dashboard
if st.session_state.analysis is not None:

    a = st.session_state.analysis
    price = a["price"]

    st.divider()
    st.subheader("📊 MARKET OVERVIEW")

    c1, c2, c3 = st.columns(3)
    c1.metric("Gold Futures", f"${price:.2f}")
    c2.metric("RSI", f"{a['rsi']:.2f}")
    c3.metric("Signal", a["signal"])

    st.subheader("📈 TREND DETECTOR")

    if a["trend"] == "UPTREND":
        st.success("🟢 UPTREND")
    elif a["trend"] == "DOWNTREND":
        st.error("🔴 DOWNTREND")
    else:
        st.warning("🟡 SIDEWAYS")

    st.write(a["summary"])

    st.subheader("🎯 REFERENCE ZONES")

    c1, c2 = st.columns(2)

    c1.metric(
        "EMA Reference Zone",
        f"${a['zone_low']:.2f} – ${a['zone_high']:.2f}"
    )

    c2.metric(
        "Support / Resistance",
        f"${a['support']:.2f} / ${a['resistance']:.2f}"
    )

    st.caption(
        "These are historical indicator reference levels, "
        "not guaranteed entry or exit prices."
    )

    st.subheader("📉 INDICATORS")

    c1, c2 = st.columns(2)
    c1.metric("MACD", f"{a['macd']:.4f}")
    c2.metric("EMA 20", f"${float(a['ema20'].iloc[-1]):.2f}")

    st.subheader("📊 GOLD CHART")

    chart = pd.DataFrame({
        "Price": a["close"],
        "EMA 20": a["ema20"],
        "EMA 50": a["ema50"]
    })

    
# Improved Gold Chart
st.subheader("📈 GOLD PRICE CHART")

chart = pd.DataFrame({
    "Price": a["close"].astype(float),
    "EMA 20": a["ema20"].astype(float),
    "EMA 50": a["ema50"].astype(float)
})

chart = chart.replace([np.inf, -np.inf], np.nan)
chart = chart.dropna()

# Show latest 100 candles
chart = chart.tail(100)

st.line_chart(
    chart,
    height=450,
    use_container_width=True
)

st.caption("Gold Futures | Latest 100 data points")


    # Demo trading
    st.divider()
    st.subheader("💰 DEMO TRADING")

    st.metric(
        "Virtual Balance",
        f"${st.session_state.balance:.2f}"
    )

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
        st.write("Entry:", f"${entry:.2f}")
        st.write("Latest analyzed price:", f"${price:.2f}")
        st.metric("Open Demo P/L", f"${pnl:.2f}")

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

    # Performance statistics
    st.divider()
    st.subheader("🏆 DEMO PERFORMANCE")

    trades = st.session_state.trades

    if trades:

        total = len(trades)
        wins = sum(1 for t in trades if t["P/L"] > 0)
        losses = sum(1 for t in trades if t["P/L"] < 0)

        win_rate = wins / total * 100
        total_pnl = sum(t["P/L"] for t in trades)

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Closed Trades", total)
        c2.metric("Winning Trades", wins)
        c3.metric("Losing Trades", losses)
        c4.metric("Win Rate", f"{win_rate:.1f}%")

        st.metric("Total Demo P/L", f"${total_pnl:.2f}")

        # Equity curve
        chronological = list(reversed(trades))
        equity = [10000.0]

        for trade in chronological:
            equity.append(equity[-1] + trade["P/L"])

        equity_df = pd.DataFrame({
            "Demo Equity": equity
        })

        st.subheader("📈 EQUITY CURVE")
        st.line_chart(equity_df)

        st.subheader("📜 TRADE HISTORY")
        st.dataframe(
            pd.DataFrame(trades),
            use_container_width=True
        )

    else:
        st.info("Close a demo position to see performance statistics.")

    st.subheader("🕒 SIGNAL HISTORY")

    if st.session_state.history:
        st.dataframe(
            pd.DataFrame(st.session_state.history),
            use_container_width=True
        )

else:
    st.info("Press ANALYZE GOLD to load market data.")

st.warning(
    "Educational demo only. No real-money orders. "
    "GC=F is Gold Futures, not exact XAUUSD spot. "
    "P/L is simplified and excludes fees and slippage. "
    "Indicator signals are not guaranteed predictions."
)
