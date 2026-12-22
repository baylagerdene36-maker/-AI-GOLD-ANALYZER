
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

# =========================
# PAGE SETTINGS
# =========================

st.set_page_config(
    page_title="AI GOLD PRO 4.3",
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

st.title("🥇 AI GOLD ANALYZER PRO 4.3")
st.caption("Market Intelligence | Educational Demo Only")

# =========================
# SESSION STATE
# =========================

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

# =========================
# MARKET SETTINGS
# =========================

st.subheader("⚙️ MARKET SETTINGS")

c1, c2 = st.columns(2)

with c1:
    period = st.selectbox(
        "Period",
        ["1d", "5d", "1mo", "3mo"],
        index=2
    )

with c2:
    interval = st.selectbox(
        "Timeframe",
        ["5m", "15m", "1h", "1d"],
        index=2
    )

# =========================
# DOWNLOAD MARKET DATA
# =========================

if st.button("🔄 ANALYZE GOLD", use_container_width=True):

    with st.spinner("Downloading Gold data..."):

        try:
            df = yf.download(
                "GC=F",
                period=period,
                interval=interval,
                progress=False,
                auto_adjust=False
            )

            if df.empty:
                st.error("Market data unavailable.")

            else:
                if isinstance(df.columns, pd.MultiIndex):
                    close = df["Close"]

                    if isinstance(close, pd.DataFrame):
                        close = close.iloc[:, 0]
                else:
                    close = df["Close"]

                close = pd.to_numeric(
                    close,
                    errors="coerce"
                ).dropna()

                if len(close) < 30:
                    st.error("Not enough market data.")

                else:

                    # INDICATORS

                    ema20 = close.ewm(
                        span=20,
                        adjust=False
                    ).mean()

                    ema50 = close.ewm(
                        span=50,
                        adjust=False
                    ).mean()

                    delta = close.diff()

                    gain = delta.clip(
                        lower=0
                    ).rolling(14).mean()

                    loss = -delta.clip(
                        upper=0
                    ).rolling(14).mean()

                    rs = gain / loss.replace(0, np.nan)

                    rsi = 100 - (100 / (1 + rs))

                    rsi_value = float(rsi.iloc[-1])

                    if np.isnan(rsi_value):
                        rsi_value = 50.0

                    elif loss.iloc[-1] == 0 and gain.iloc[-1] > 0:
                        rsi_value = 100.0

                    macd = (
                        close.ewm(span=12, adjust=False).mean()
                        - close.ewm(span=26, adjust=False).mean()
                    )

                    signal_line = macd.ewm(
                        span=9,
                        adjust=False
                    ).mean()

                    price = float(close.iloc[-1])
                    macd_value = float(macd.iloc[-1])

                    ema20_value = float(ema20.iloc[-1])
                    ema50_value = float(ema50.iloc[-1])

                    # TREND

                    if ema20_value > ema50_value:
                        trend = "UPTREND"

                    elif ema20_value < ema50_value:
                        trend = "DOWNTREND"

                    else:
                        trend = "SIDEWAYS"

                    # SIGNAL

                    score = 0

                    score += (
                        1 if ema20_value > ema50_value else -1
                    )

                    score += (
                        1 if macd.iloc[-1] > signal_line.iloc[-1] else -1
                    )

                    score += (
                        1 if rsi_value > 50 else -1
                    )

                    if score >= 2:
                        signal = "BUY"

                    elif score <= -2:
                        signal = "SELL"

                    else:
                        signal = "WAIT"

                    # SUPPORT / RESISTANCE

                    support = float(close.tail(50).min())
                    resistance = float(close.tail(50).max())

                    if trend == "UPTREND":
                        summary = (
                            "EMA trend is upward. "
                            "Monitor momentum and support."
                        )

                    elif trend == "DOWNTREND":
                        summary = (
                            "EMA trend is downward. "
                            "Monitor momentum and resistance."
                        )

                    else:
                        summary = (
                            "Trend is unclear or sideways. "
                            "Wait for confirmation."
                        )

                    # SAVE ANALYSIS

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
                        "summary": summary
                    }

                    st.session_state.history.insert(0, {
                        "Time": datetime.now().strftime(
                            "%Y-%m-%d %H:%M"
                        ),
                        "Price": round(price, 2),
                        "Trend": trend,
                        "Signal": signal
                    })

        except Exception as e:
            st.error(f"Market data error: {e}")

# =========================
# DASHBOARD
# =========================

if st.session_state.analysis is not None:

    a = st.session_state.analysis

    st.divider()
    st.subheader("📊 MARKET OVERVIEW")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Gold Futures",
        f"${a['price']:.2f}"
    )

    c2.metric(
        "RSI",
        f"{a['rsi']:.2f}"
    )

    c3.metric(
        "Signal",
        a["signal"]
    )

    # =====================
    # TREND DETECTOR
    # =====================

    st.subheader("📈 TREND DETECTOR")

    if a["trend"] == "UPTREND":
        st.success("🟢 UPTREND")

    elif a["trend"] == "DOWNTREND":
        st.error("🔴 DOWNTREND")

    else:
        st.warning("🟡 SIDEWAYS")

    st.write(a["summary"])

    # =====================
    # SUPPORT / RESISTANCE
    # =====================

    st.subheader("🎯 SUPPORT & RESISTANCE")

    c1, c2 = st.columns(2)

    c1.metric(
        "Support",
        f"${a['support']:.2f}"
    )

    c2.metric(
        "Resistance",
        f"${a['resistance']:.2f}"
    )

    st.caption(
        "Historical reference levels, not guaranteed price targets."
    )

    # =====================
    # GOLD PRICE CHART
    # =====================

    st.divider()
    st.subheader("📈 GOLD PRICE CHART")

    chart = pd.DataFrame({
        "Price": a["close"],
        "EMA 20": a["ema20"],
        "EMA 50": a["ema50"]
    }).dropna().tail(100)

    fig, ax = plt.subplots(figsize=(12, 5))

    ax.plot(
        chart.index,
        chart["Price"],
        label="Price"
    )

    ax.plot(
        chart.index,
        chart["EMA 20"],
        label="EMA 20"
    )

    ax.plot(
        chart.index,
        chart["EMA 50"],
        label="EMA 50"
    )

    ax.set_title("Gold Futures Price")
    ax.set_ylabel("Price (USD)")
    ax.set_xlabel("Time")
    ax.legend()
    ax.grid(True, alpha=0.3)

    fig.autofmt_xdate()
    fig.tight_layout()

    st.pyplot(fig)
    plt.close(fig)

    st.caption(
        f"Showing {len(chart)} latest points | GC=F Gold Futures"
    )

    # =====================
    # PRICE MOVEMENT
    # =====================

    st.subheader("💹 PRICE MOVEMENT")

    fig, ax = plt.subplots(figsize=(12, 4))

    ax.plot(
        chart.index,
        chart["Price"],
        label="Gold Price"
    )

    ax.set_title("Gold Price Movement")
    ax.set_ylabel("Price (USD)")
    ax.set_xlabel("Time")
    ax.legend()
    ax.grid(True, alpha=0.3)

    fig.autofmt_xdate()
    fig.tight_layout()

    st.pyplot(fig)
    plt.close(fig)

    # =====================
    # INDICATORS
    # =====================

    st.subheader("📉 INDICATORS")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "MACD",
        f"{a['macd']:.4f}"
    )

    c2.metric(
        "EMA 20",
        f"${float(a['ema20'].iloc[-1]):.2f}"
    )

    c3.metric(
        "EMA 50",
        f"${float(a['ema50'].iloc[-1]):.2f}"
    )

    # =====================
    # DEMO TRADING
    # =====================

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

            if st.button(
                "🟢 DEMO BUY",
                use_container_width=True
            ):

                st.session_state.position = {
                    "side": "BUY",
                    "entry": a["price"],
                    "units": units
                }

                st.rerun()

        with c2:

            if st.button(
                "🔴 DEMO SELL",
                use_container_width=True
            ):

                st.session_state.position = {
                    "side": "SELL",
                    "entry": a["price"],
                    "units": units
                }

                st.rerun()

    else:

        entry = position["entry"]
        quantity = position["units"]

        if position["side"] == "BUY":
            pnl = (a["price"] - entry) * quantity

        else:
            pnl = (entry - a["price"]) * quantity

        st.write("Position:", position["side"])
        st.write("Entry Price:", f"${entry:.2f}")
        st.write(
            "Latest Analyzed Price:",
            f"${a['price']:.2f}"
        )

        st.metric(
            "Open Demo P/L",
            f"${pnl:.2f}"
        )

        if st.button("⚪ CLOSE DEMO POSITION"):

            st.session_state.balance += pnl

            st.session_state.trades.insert(0, {
                "Time": datetime.now().strftime(
                    "%Y-%m-%d %H:%M"
                ),
                "Side": position["side"],
                "Entry": round(entry, 2),
                "Exit": round(a["price"], 2),
                "Units": quantity,
                "P/L": round(pnl, 2)
            })

            st.session_state.position = None

            st.rerun()

    # =====================
    # DEMO PERFORMANCE
    # =====================

    st.divider()
    st.subheader("🏆 DEMO PERFORMANCE")

    trades = st.session_state.trades

    if trades:

        total = len(trades)

        wins = sum(
            1 for t in trades if t["P/L"] > 0
        )

        losses = sum(
            1 for t in trades if t["P/L"] < 0
        )

        breakeven = sum(
            1 for t in trades if t["P/L"] == 0
        )

        decided = wins + losses

        win_rate = (
            wins / decided * 100
            if decided > 0 else 0
        )

        total_pnl = sum(
            t["P/L"] for t in trades
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Closed Trades", total)
        c2.metric("Wins", wins)
        c3.metric("Losses", losses)
        c4.metric("Win Rate", f"{win_rate:.1f}%")

        st.caption(
            f"Break-even trades: {breakeven}"
        )

        st.metric(
            "Total Demo P/L",
            f"${total_pnl:.2f}"
        )

        # =====================
        # EQUITY CURVE
        # =====================

        st.subheader("📈 EQUITY CURVE")

        starting_balance = (
            st.session_state.balance - total_pnl
        )

        chronological = list(reversed(trades))

        equity = [starting_balance]

        for trade in chronological:

            equity.append(
                equity[-1] + trade["P/L"]
            )

        fig, ax = plt.subplots(figsize=(12, 4))

        ax.plot(
            range(len(equity)),
            equity,
            marker="o"
        )

        ax.set_title("Demo Account Equity")
        ax.set_xlabel("Closed Trades")
        ax.set_ylabel("Balance (USD)")
        ax.grid(True, alpha=0.3)

        fig.tight_layout()

        st.pyplot(fig)
        plt.close(fig)

        st.metric(
            "Current Demo Equity",
            f"${st.session_state.balance:.2f}"
        )

        # TRADE HISTORY

        st.subheader("📜 TRADE HISTORY")

        st.dataframe(
            pd.DataFrame(trades),
            use_container_width=True
        )

    else:

        st.info(
            "Close a demo position to see performance statistics."
        )

    # =====================
    # SIGNAL HISTORY
    # =====================

    st.subheader("🕒 SIGNAL HISTORY")

    if st.session_state.history:

        st.dataframe(
            pd.DataFrame(
                st.session_state.history
            ),
            use_container_width=True
        )

else:

    st.info(
        "Press ANALYZE GOLD to download market data and display charts."
    )

# =========================
# DISCLAIMER
# =========================

st.warning(
    "Educational demo only. No real-money orders. "
    "GC=F is Gold Futures, not exact XAUUSD spot. "
    "Demo P/L excludes fees and slippage. "
    "Indicator signals are not guaranteed predictions."
)
