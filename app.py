"""
Portfolio Tracker Dashboard - Built with Streamlit
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from portfolio import Portfolio
from data_fetcher import DataFetcher

# Page config
st.set_page_config(
    page_title="Portfolio Tracker",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background-color: #1e1e1e;
        padding: 20px;
        border-radius: 10px;
        border: 1px solid #333;
    }
    .positive { color: #00ff00 !important; }
    .negative { color: #ff4444 !important; }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_portfolio():
    return Portfolio()


@st.cache_resource
def get_data_fetcher():
    return DataFetcher()


def format_currency(value: float, symbol: str = "$") -> str:
    """Format number as currency"""
    if value >= 0:
        return f"{symbol}{value:,.2f}"
    return f"-{symbol}{abs(value):,.2f}"


def format_percent(value: float) -> str:
    """Format number as percentage with color indicator"""
    return f"{value:+.2f}%"


def main():
    st.title("📈 Portfolio Tracker Dashboard")
    
    portfolio = get_portfolio()
    data_fetcher = get_data_fetcher()
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Portfolio Management")
        
        if st.button("🔄 Refresh Data", use_container_width=True):
            st.cache_resource.clear()
            st.rerun()
        
        st.divider()
        
        # Add new position
        st.subheader("Add Position")
        with st.form("add_position"):
            new_symbol = st.text_input("Symbol", placeholder="e.g., AAPL").upper()
            new_shares = st.number_input("Shares", min_value=0.0, step=1.0)
            new_cost = st.number_input("Avg Cost ($)", min_value=0.0, step=0.01)
            pos_type = st.selectbox("Type", ["stock", "fx"])
            
            if st.form_submit_button("Add Position"):
                if new_symbol and new_shares > 0 and new_cost > 0:
                    portfolio.add_position(new_symbol, new_shares, new_cost, pos_type)
                    st.success(f"Added {new_symbol}")
                    st.cache_resource.clear()
                    st.rerun()
                else:
                    st.error("Please fill all fields")
        
        st.divider()
        
        # Cash management
        st.subheader("Cash Balance")
        new_cash = st.number_input("Update Cash ($)", value=portfolio.cash_balance, step=100.0)
        if st.button("Update Cash"):
            portfolio.cash_balance = new_cash
            portfolio.save_portfolio()
            st.rerun()
    
    # Main content
    with st.spinner("Fetching real-time market data..."):
        summary = portfolio.get_portfolio_summary()
    
    # Top metrics row
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Total Portfolio Value", format_currency(summary["total_value"]))
    
    with col2:
        delta_color = "normal" if summary["total_gain_loss"] >= 0 else "inverse"
        st.metric("Total Cost Basis", format_currency(summary["total_cost"]))
    
    with col3:
        st.metric(
            "Unrealized P/L",
            format_currency(summary["total_gain_loss"]),
            f"{summary['total_gain_loss_pct']:+.2f}%",
            delta_color="normal" if summary["total_gain_loss"] >= 0 else "inverse"
        )
    
    with col4:
        st.metric("Cash Balance", format_currency(summary["cash_balance"]))
    
    with col5:
        st.metric("# Positions", summary["num_positions"])
    
    st.divider()
    
    # Charts row
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        st.subheader("📊 Portfolio Allocation")
        if summary["positions"]:
            df_alloc = pd.DataFrame(summary["positions"])
            # Add cash to allocation
            df_alloc = pd.concat([df_alloc, pd.DataFrame([{
                "symbol": "CASH",
                "market_value": summary["cash_balance"],
                "allocation": summary["cash_allocation"]
            }])], ignore_index=True)
            
            fig_pie = px.pie(
                df_alloc, 
                values="market_value", 
                names="symbol",
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Set2
            )
            fig_pie.update_traces(textposition='inside', textinfo='percent+label')
            fig_pie.update_layout(height=400, showlegend=True)
            st.plotly_chart(fig_pie, use_container_width=True)
    
    with chart_col2:
        st.subheader("📈 Gain/Loss by Position")
        if summary["positions"]:
            df_gl = pd.DataFrame(summary["positions"])
            colors = ['green' if x >= 0 else 'red' for x in df_gl["gain_loss"]]
            
            fig_bar = go.Figure(data=[
                go.Bar(
                    x=df_gl["symbol"],
                    y=df_gl["gain_loss"],
                    marker_color=colors,
                    text=[f"${x:,.0f}" for x in df_gl["gain_loss"]],
                    textposition='outside'
                )
            ])
            fig_bar.update_layout(
                height=400,
                yaxis_title="Gain/Loss ($)",
                xaxis_title="Symbol"
            )
            st.plotly_chart(fig_bar, use_container_width=True)
    
    st.divider()
    
    # Positions table
    st.subheader("📋 Position Details")
    
    if summary["positions"]:
        df = pd.DataFrame(summary["positions"])
        
        # Format for display
        df_display = df.copy()
        df_display["current_price"] = df_display["current_price"].apply(lambda x: f"${x:,.2f}")
        df_display["avg_cost"] = df_display["avg_cost"].apply(lambda x: f"${x:,.2f}")
        df_display["cost_basis"] = df_display["cost_basis"].apply(lambda x: f"${x:,.2f}")
        df_display["market_value"] = df_display["market_value"].apply(lambda x: f"${x:,.2f}")
        df_display["gain_loss"] = df_display["gain_loss"].apply(lambda x: f"${x:+,.2f}")
        df_display["gain_loss_pct"] = df_display["gain_loss_pct"].apply(lambda x: f"{x:+.2f}%")
        df_display["allocation"] = df_display["allocation"].apply(lambda x: f"{x:.1f}%")
        
        df_display.columns = ["Symbol", "Type", "Shares", "Avg Cost", "Price", 
                              "Cost Basis", "Mkt Value", "P/L ($)", "P/L (%)", "Weight"]
        
        st.dataframe(df_display, use_container_width=True, hide_index=True)
        
        # Remove position
        col_del1, col_del2 = st.columns([3, 1])
        with col_del1:
            symbols = [p["symbol"] for p in summary["positions"]]
            del_symbol = st.selectbox("Select position to remove:", symbols)
        with col_del2:
            st.write("")
            st.write("")
            if st.button("🗑️ Remove", type="secondary"):
                portfolio.remove_position(del_symbol)
                st.cache_resource.clear()
                st.rerun()

    st.divider()

    # Detailed Analysis Section
    st.subheader("🔍 Detailed Position Analysis")

    if summary["positions"]:
        symbols = [p["symbol"] for p in summary["positions"]]
        selected_symbol = st.selectbox("Select a position for detailed analysis:", symbols, key="analysis")

        col_hist1, col_hist2 = st.columns([2, 1])

        with col_hist1:
            # Historical price chart
            period = st.selectbox("Time Period", ["1mo", "3mo", "6mo", "1y", "2y", "5y"], index=3)
            hist_data = data_fetcher.get_historical_data(selected_symbol, period=period)

            if not hist_data.empty:
                fig_hist = make_subplots(rows=2, cols=1, shared_xaxes=True,
                                         vertical_spacing=0.03, row_heights=[0.7, 0.3])

                # Candlestick chart
                fig_hist.add_trace(go.Candlestick(
                    x=hist_data.index,
                    open=hist_data['Open'],
                    high=hist_data['High'],
                    low=hist_data['Low'],
                    close=hist_data['Close'],
                    name="Price"
                ), row=1, col=1)

                # Volume bar chart
                colors = ['green' if hist_data['Close'].iloc[i] >= hist_data['Open'].iloc[i]
                          else 'red' for i in range(len(hist_data))]
                fig_hist.add_trace(go.Bar(
                    x=hist_data.index,
                    y=hist_data['Volume'],
                    marker_color=colors,
                    name="Volume"
                ), row=2, col=1)

                fig_hist.update_layout(
                    height=500,
                    title=f"{selected_symbol} Price History",
                    xaxis_rangeslider_visible=False,
                    showlegend=False
                )
                st.plotly_chart(fig_hist, use_container_width=True)

        with col_hist2:
            # Market stats
            stats = data_fetcher.get_market_stats(selected_symbol)
            st.markdown("##### Market Statistics")

            st.metric("Current Price", f"${stats.get('current_price', 0):,.2f}")

            if stats.get('daily_return'):
                st.metric("Daily Return", f"{stats['daily_return']:+.2f}%")
            if stats.get('weekly_return'):
                st.metric("Weekly Return", f"{stats['weekly_return']:+.2f}%")
            if stats.get('monthly_return'):
                st.metric("Monthly Return", f"{stats['monthly_return']:+.2f}%")
            if stats.get('volatility'):
                st.metric("Volatility (Ann.)", f"{stats['volatility']:.1f}%")

            st.markdown("##### Fundamentals")
            if stats.get('market_cap'):
                st.metric("Market Cap", f"${stats['market_cap']/1e9:.2f}B")
            if stats.get('pe_ratio'):
                st.metric("P/E Ratio", f"{stats['pe_ratio']:.2f}")
            if stats.get('beta'):
                st.metric("Beta", f"{stats['beta']:.2f}")
            if stats.get('52_week_high'):
                st.metric("52W High", f"${stats['52_week_high']:,.2f}")
            if stats.get('52_week_low'):
                st.metric("52W Low", f"${stats['52_week_low']:,.2f}")

    # Footer
    st.divider()
    st.caption(f"Last updated: {summary['last_updated']} | Data from Yahoo Finance")


if __name__ == "__main__":
    main()

