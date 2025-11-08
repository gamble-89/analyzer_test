import yfinance as yf
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np

# Page config
st.set_page_config(page_title="Advanced Stock Analyzer", layout="wide")


@st.cache_data
def get_stock_data(ticker):
    stock = yf.Ticker(ticker)
    info = stock.info
    financials = stock.financials
    quarterly_financials = stock.quarterly_financials
    balance_sheet = stock.balance_sheet
    cashflow = stock.cashflow
    history = stock.history(period="5y")
    return info, financials, quarterly_financials, balance_sheet, cashflow, history


# --- Technical Indicators ---
def add_technical_indicators(df):
    close = df['Close']

    # Simple Moving Averages
    df['SMA_50'] = close.rolling(50).mean()
    df['SMA_200'] = close.rolling(200).mean()

    # Exponential Moving Average
    df['EMA_20'] = close.ewm(span=20, adjust=False).mean()

    # Bollinger Bands
    df['BB_Middle'] = close.rolling(20).mean()
    bb_std = close.rolling(20).std()
    df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
    df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)

    # RSI
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))

    # MACD
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    df['MACD'] = ema12 - ema26
    df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']

    return df


# --- Charts ---
def plot_price_with_indicators(df):
    fig = go.Figure()

    # Candlestick
    fig.add_trace(go.Candlestick(
        x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'],
        name="Price", increasing_line_color='green', decreasing_line_color='red'
    ))

    # Moving Averages
    fig.add_trace(go.Scatter(x=df.index, y=df['SMA_50'], name="SMA 50", line=dict(color='orange')))
    fig.add_trace(go.Scatter(x=df.index, y=df['SMA_200'], name="SMA 200", line=dict(color='blue')))
    fig.add_trace(go.Scatter(x=df.index, y=df['EMA_20'], name="EMA 20", line=dict(color='purple', dash='dot')))

    # Bollinger Bands
    fig.add_trace(go.Scatter(x=df.index, y=df['BB_Upper'], name="BB Upper", line=dict(color='gray', dash='dot')))
    fig.add_trace(go.Scatter(x=df.index, y=df['BB_Lower'], name="BB Lower", line=dict(color='gray', dash='dot')))
    fig.add_trace(go.Scatter(x=df.index, y=df['BB_Middle'], name="BB Middle", line=dict(color='black', dash='dash')))

    fig.update_layout(
        title="Interactive Price Chart with Indicators",
        xaxis_title="Date", yaxis_title="Price ($)",
        xaxis_rangeslider_visible=True,
        height=600,
        legend=dict(x=0, y=1.1, orientation="h")
    )
    return fig


def plot_rsi(df):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], name="RSI", line=dict(color='purple')))
    fig.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="Overbought")
    fig.add_hline(y=30, line_dash="dash", line_color="green", annotation_text="Oversold")
    fig.update_layout(title="RSI (14)", height=300, yaxis=dict(range=[0, 100]))
    return fig


def plot_macd(df):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df.index, y=df['MACD'], name="MACD", line=dict(color='blue')))
    fig.add_trace(go.Scatter(x=df.index, y=df['MACD_Signal'], name="Signal", line=dict(color='orange')))
    fig.add_trace(go.Bar(x=df.index, y=df['MACD_Hist'], name="Histogram", marker_color='gray'))
    fig.update_layout(title="MACD", height=300)
    return fig


# --- Existing Display Functions (condensed for brevity) ---
def display_valuation(info):
    st.subheader("Valuation")
    cols = st.columns(3)
    with cols[0]: st.metric("Market Cap", f"${info.get('marketCap', 0):,}")
    with cols[1]: st.metric("P/E (TTM)", info.get('trailingPE', 'N/A'))
    with cols[2]: st.metric("Forward P/E", info.get('forwardPE', 'N/A'))


def display_balance_sheet_metrics(balance_sheet, info):
    st.subheader("Balance Sheet & Efficiency")
    if not balance_sheet.empty:
        latest = balance_sheet.columns[0]
        assets = balance_sheet.loc['Total Assets', latest] if 'Total Assets' in balance_sheet.index else 0
        equity = balance_sheet.loc[
            'Total Stockholder Equity', latest] if 'Total Stockholder Equity' in balance_sheet.index else 1
        debt = balance_sheet.loc['Long Term Debt', latest] if 'Long Term Debt' in balance_sheet.index else 0
        st.metric("Debt/Equity", f"{debt / equity:.2f}" if equity else 'N/A')
        st.metric("ROE", f"{info.get('returnOnEquity', 0) * 100:.1f}%" if info.get('returnOnEquity') else 'N/A')


# (Keep other display functions from previous version if desired, or use metrics for speed)

# --- Main App ---
def main():
    st.title("Advanced Stock Analyzer with Technical Indicators")
    st.markdown("Enter a ticker to analyze fundamentals, performance, and technicals.")

    ticker = st.text_input("Stock Ticker", placeholder="e.g., AAPL").upper()

    if ticker:
        with st.spinner("Loading data..."):
            try:
                info, financials, quarterly_financials, balance_sheet, cashflow, history = get_stock_data(ticker)
                history = add_technical_indicators(history.copy())

                st.success(f"**{info.get('longName', ticker)}** ({ticker})")

                # Tabs
                tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Technicals", "Financials", "Price History"])

                with tab1:
                    col1, col2 = st.columns([1, 1])
                    with col1:
                        display_valuation(info)
                        display_balance_sheet_metrics(balance_sheet, info)
                    with col2:
                        st.metric("Dividend Yield", f"{info.get('dividendYield', 0) * 100:.2f}%")
                        st.metric("Beta", info.get('beta', 'N/A'))

                with tab2:
                    st.plotly_chart(plot_price_with_indicators(history), use_container_width=True)
                    col1, col2 = st.columns(2)
                    with col1:
                        st.plotly_chart(plot_rsi(history), use_container_width=True)
                    with col2:
                        st.plotly_chart(plot_macd(history), use_container_width=True)

                with tab3:
                    st.subheader("Revenue & Net Income (Annual)")
                    if not financials.empty:
                        rev = financials.loc['Total Revenue'] / 1e9
                        ni = financials.loc['Net Income'] / 1e9
                        fig = go.Figure()
                        fig.add_trace(go.Bar(x=rev.index.strftime('%Y'), y=rev, name="Revenue (B)"))
                        fig.add_trace(go.Bar(x=ni.index.strftime('%Y'), y=ni, name="Net Income (B)"))
                        fig.update_layout(barmode='group', title="Annual Financials ($B)")
                        st.plotly_chart(fig, use_container_width=True)

                with tab4:
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(x=history.index, y=history['Close'], name="Close Price"))
                    fig.update_layout(title="5-Year Price History", height=500)
                    st.plotly_chart(fig, use_container_width=True)

            except Exception as e:
                st.error(f"Error: {e}. Check ticker or try again.")


if __name__ == "__main__":
    main()