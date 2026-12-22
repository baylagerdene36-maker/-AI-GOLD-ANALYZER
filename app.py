import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import sqlite3

from datetime import datetime

# =========================
# PAGE CONFIG
# =========================

st.set_page_config(
    page_title="AI GOLD ANALYZER PRO",
    page_icon="🥇",
    layout="wide"
)

DB = "gold_analyzer_v44.db"

# =========================
# DATABASE
# =========================

def db():
    return sqlite3.connect(DB)

def init_db():
    conn = db()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS account (
            id INTEGER PRIMARY KEY,
            balance REAL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            time TEXT,
            side TEXT,
            entry REAL,
            exit REAL,
            units REAL,
            pnl REAL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS position (
            id INTEGER PRIMARY KEY,
            side TEXT,
            entry REAL,
            units REAL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            time TEXT,
            price REAL,
            signal TEXT,
            rsi REAL,
            trend TEXT
        )
    """)

    c.execute(
        "INSERT OR IGNORE INTO account (id, balance) VALUES (1, 10000)"
    )

    conn.commit()
    conn.close()


def load_data():
    conn = db()

    balance = conn.execute(
        "SELECT balance FROM account WHERE id=1"
    ).fetchone()[0]

    trades = pd.read_sql_query(
        "SELECT time AS Time, side AS Side, entry AS Entry, "
        "exit AS Exit, units AS Units, pnl AS P/L "
        "FROM trades ORDER BY id DESC",
        conn
    )

    position = conn.execute(
        "SELECT side, entry, units FROM position WHERE id=1"
    ).fetchone()

    conn.close()

    return balance, trades, position


init_db()

# =========================
# SESSION STATE
# =========================

if "loaded" not in st.session_state:
    balance, trades, position = load_data()

    st.session_state.balance = balance
    st.session_state.trades = trades.to_dict("records")
    st.session_state.position = (
        {
            "side": position[0],
            "entry": position[1],
            "units": position[2]
        } if position else None
    )

    st.session_state.analysis = None
    st.session_state.loaded = True


# =========================
# HEADER
# =========================

st.title("🥇 AI GOLD ANALYZER PRO")
st.caption("Market Intelligence | Educational Demo Only")

st.warning(
    "Demo simulation only. No real-money trading or broker connection. "
    "Signals are estimates, not financial advice."
)

# =========================
# SETTINGS
# =========================

col1, col2 = st.columns(2)

with col1:
    period = st.selectbox(
        "Market Period",
        ["1d", "5d", "1mo", "3mo", "6mo", "1y"],
        index=2
    )

with col2:
    timeframe = st.selectbox(
        "Timeframe",
        ["5m", "15m", "30m", "1h", "1d"],
        index=3
    )

# =========================
# MARKET DATA
# =========================

@st.cache_data(ttl=60)
def get_market_data(period, timeframe):
    data = yf.download(
        "GC=F",
        period=period,
        interval=timeframe,
        progress=False
    )

    if data.empty:
        return pd.DataFrame()

    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    data = data.dropna()

    data["EMA20"] = data["Close"].ewm(span=20).mean()
    data["EMA50"] = data["Close"].ewm(span=50).mean()

    delta = data["Close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1/14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    data["RSI"] = 100 - (100 / (1 + rs))

    ema12 = data["Close"].ewm(span=12).mean()
    ema26 = data["Close"].ewm(span=26).mean()

    data["MACD"] = ema12 - ema26
    data["SignalLine"] = data["MACD"].ewm(span=9).mean()

    return data.dropna()


if st.button("🔄 ANALYZE MARKET", use_container_width=True):
    with st.spinner("Analyzing Gold Market..."):
        data = get_market_data(period, timeframe)

        if data.empty:
            st.error("Market data unavailable. Try another timeframe.")
        else:
            close = float(data["Close"].iloc[-1])
            rsi = float(data["RSI"].iloc[-1])

            ema20 = float(data["EMA20"].iloc[-1])
            ema50 = float(data["EMA50"].iloc[-1])

            macd = float(data["MACD"].iloc[-1])
            signal_line = float(data["SignalLine"].iloc[-1])

            score = 0
            score += 1 if ema20 > ema50 else -1
            score += 1 if rsi > 50 else -1
            score += 1 if macd > signal_line else -1

            if score >= 2:
                signal = "BUY"
            elif score <= -2:
                signal = "SELL"
            else:
                signal = "WAIT"

            if ema20 > ema50:
                trend = "UPTREND"
            elif ema20 < ema50:
                trend = "DOWNTREND"
            else:
                trend = "SIDEWAYS"

            st.session_state.analysis = {
                "data": data,
                "price": close,
                "rsi": rsi,
                "ema20": ema20,
                "ema50": ema50,
                "macd": macd,
                "signal_line": signal_line,
                "signal": signal,
                "trend": trend
            }

            conn = db()
            conn.execute("""
                INSERT INTO signals (time, price, signal, rsi, trend)
                VALUES (?, ?, ?, ?, ?)
            """, (
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                close,
                signal,
                rsi,
                trend
            ))
            conn.commit()
            conn.close()


# =========================
# ANALYSIS DISPLAY
# =========================

a = st.session_state.analysis

if a:

    st.divider()
    st.subheader("📊 MARKET OVERVIEW")

    c1, c2, c3 = st.columns(3)

    c1.metric("Gold Futures", f"${a['price']:,.2f}")
    c2.metric("RSI", f"{a['rsi']:.2f}")
    c3.metric("Signal", a["signal"])

    st.subheader("📈 TREND DETECTOR")

    st.write("Trend:", a["trend"])

    st.subheader("🎯 SUPPORT & RESISTANCE")

    recent = a["data"]["Close"].tail(50)

    support = float(recent.min())
    resistance = float(recent.max())

    c1, c2 = st.columns(2)
    c1.metric("Support", f"${support:,.2f}")
    c2.metric("Resistance", f"${resistance:,.2f}")

    st.subheader("📉 GOLD PRICE CHART")

    chart = a["data"].tail(100)

    fig, ax = plt.subplots(figsize=(12, 5))

    ax.plot(chart.index, chart["Close"], label="Gold Price")
    ax.plot(chart.index, chart["EMA20"], label="EMA 20")
    ax.plot(chart.index, chart["EMA50"], label="EMA 50")

    ax.set_ylabel("Price (USD)")
    ax.set_title("Gold Futures")
    ax.legend()
    ax.grid(alpha=0.2)

    st.pyplot(fig)
    plt.close(fig)

    st.subheader("📊 INDICATORS")

    c1, c2, c3 = st.columns(3)
    c1.metric("EMA 20", f"{a['ema20']:,.2f}")
    c2.metric("EMA 50", f"{a['ema50']:,.2f}")
    c3.metric("MACD", f"{a['macd']:.3f}")


# =========================
# DEMO ACCOUNT
# =========================

st.divider()
st.header("💰 DEMO TRADING")

balance = st.session_state.balance
trades = st.session_state.trades

total_pnl = sum(float(t["P/L"]) for t in trades)

c1, c2, c3 = st.columns(3)

c1.metric("Balance", f"${balance:,.2f}")
c2.metric("Closed P/L", f"${total_pnl:,.2f}")
c3.metric("Closed Trades", len(trades))

# =========================
# DEMO POSITION
# =========================

if a:

    if st.session_state.position is None:

        units = st.number_input(
            "Demo units",
            min_value=0.01,
            max_value=10.0,
            value=0.01,
            step=0.01
        )

        c1, c2 = st.columns(2)

        with c1:
            if st.button("🟢 DEMO BUY", use_container_width=True):
                st.session_state.position = {
                    "side": "BUY",
                    "entry": a["price"],
                    "units": units
                }

                conn = db()
                conn.execute("""
                    INSERT OR REPLACE INTO position
                    (id, side, entry, units)
                    VALUES (1, ?, ?, ?)
                """, ("BUY", a["price"], units))
                conn.commit()
                conn.close()

                st.rerun()

        with c2:
            if st.button("🔴 DEMO SELL", use_container_width=True):
                st.session_state.position = {
                    "side": "SELL",
                    "entry": a["price"],
                    "units": units
                }

                conn = db()
                conn.execute("""
                    INSERT OR REPLACE INTO position
                    (id, side, entry, units)
                    VALUES (1, ?, ?, ?)
                """, ("SELL", a["price"], units))
                conn.commit()
                conn.close()

                st.rerun()

    else:

        position = st.session_state.position

        entry = position["entry"]
        current = a["price"]
        quantity = position["units"]

        if position["side"] == "BUY":
            floating = (current - entry) * quantity
        else:
            floating = (entry - current) * quantity

        st.info(f"Open position: {position['side']}")
        st.write(f"Entry: ${entry:,.2f}")
        st.write(f"Current: ${current:,.2f}")
        st.metric("Floating P/L", f"${floating:,.2f}")

        if st.button("CLOSE DEMO POSITION", use_container_width=True):

            pnl = floating
            st.session_state.balance += pnl

            trade = {
                "Time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Side": position["side"],
                "Entry": round(entry, 2),
                "Exit": round(current, 2),
                "Units": quantity,
                "P/L": round(pnl, 2)
            }

            st.session_state.trades.insert(0, trade)

            conn = db()

            conn.execute(
                "UPDATE account SET balance=? WHERE id=1",
                (st.session_state.balance,)
            )

            conn.execute("""
                INSERT INTO trades
                (time, side, entry, exit, units, pnl)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                trade["Time"],
                trade["Side"],
                trade["Entry"],
                trade["Exit"],
                trade["Units"],
                trade["P/L"]
            ))

            conn.execute("DELETE FROM position")

            conn.commit()
            conn.close()

            st.session_state.position = None
            st.rerun()


# =========================
# PERFORMANCE
# =========================

st.divider()
st.header("🏆 DEMO PERFORMANCE")

trades = st.session_state.trades

if trades:

    df = pd.DataFrame(trades)

    wins = sum(float(x["P/L"]) > 0 for x in trades)
    losses = sum(float(x["P/L"]) < 0 for x in trades)

    decided = wins + losses
    win_rate = (wins / decided * 100) if decided else 0

    total_pnl = sum(float(x["P/L"]) for x in trades)

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Wins", wins)
    c2.metric("Losses", losses)
    c3.metric("Win Rate", f"{win_rate:.1f}%")
    c4.metric("Total P/L", f"${total_pnl:,.2f}")

    st.subheader("📜 TRADE HISTORY")
    st.dataframe(df, use_container_width=True)

    chronological = list(reversed(trades))
    starting_balance = st.session_state.balance - total_pnl

    equity = [starting_balance]

    for trade in chronological:
        equity.append(equity[-1] + float(trade["P/L"]))

    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(range(len(equity)), equity, marker="o")
    ax.set_title("Demo Equity Curve")
    ax.set_xlabel("Closed Trades")
    ax.set_ylabel("Balance (USD)")
    ax.grid(alpha=0.2)

    st.pyplot(fig)
    plt.close(fig)

else:
    st.info("No demo trades yet. Start with a demo position.")

# =========================
# FOOTER
# =========================

st.divider()

st.caption(
    "AI GOLD ANALYZER PRO 4.4 | Educational demo only | "
    "Data: Yahoo Finance GC=F | No real-money trading"
)
