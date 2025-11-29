"""
Data Fetcher Module - Fetches real-time stock and FX prices using yfinance
"""
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import numpy as np


class DataFetcher:
    """Fetches real-time and historical market data using Yahoo Finance API"""
    
    def __init__(self):
        self._cache: Dict[str, dict] = {}
        self._cache_time: Dict[str, datetime] = {}
        self._cache_duration = timedelta(minutes=1)  # Cache for 1 minute
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current price for a symbol"""
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period="1d")
            if not data.empty:
                return float(data['Close'].iloc[-1])
            return None
        except Exception as e:
            print(f"Error fetching price for {symbol}: {e}")
            return None
    
    def get_batch_prices(self, symbols: List[str]) -> Dict[str, float]:
        """Get current prices for multiple symbols at once"""
        prices = {}
        try:
            tickers = yf.Tickers(" ".join(symbols))
            for symbol in symbols:
                try:
                    ticker = tickers.tickers[symbol]
                    hist = ticker.history(period="1d")
                    if not hist.empty:
                        prices[symbol] = float(hist['Close'].iloc[-1])
                except Exception:
                    prices[symbol] = None
        except Exception as e:
            print(f"Error fetching batch prices: {e}")
        return prices
    
    def get_historical_data(self, symbol: str, period: str = "1y") -> pd.DataFrame:
        """Get historical price data for a symbol"""
        try:
            ticker = yf.Ticker(symbol)
            return ticker.history(period=period)
        except Exception as e:
            print(f"Error fetching historical data for {symbol}: {e}")
            return pd.DataFrame()
    
    def get_ticker_info(self, symbol: str) -> dict:
        """Get detailed info about a ticker"""
        cache_key = f"info_{symbol}"
        if cache_key in self._cache:
            if datetime.now() - self._cache_time[cache_key] < self._cache_duration:
                return self._cache[cache_key]
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            self._cache[cache_key] = info
            self._cache_time[cache_key] = datetime.now()
            return info
        except Exception as e:
            print(f"Error fetching info for {symbol}: {e}")
            return {}
    
    def get_market_stats(self, symbol: str) -> dict:
        """Get key market statistics for a symbol"""
        info = self.get_ticker_info(symbol)
        hist = self.get_historical_data(symbol, period="1y")
        
        stats = {
            "symbol": symbol,
            "name": info.get("longName", info.get("shortName", symbol)),
            "current_price": info.get("regularMarketPrice", info.get("previousClose")),
            "previous_close": info.get("previousClose"),
            "open": info.get("regularMarketOpen"),
            "day_high": info.get("dayHigh"),
            "day_low": info.get("dayLow"),
            "52_week_high": info.get("fiftyTwoWeekHigh"),
            "52_week_low": info.get("fiftyTwoWeekLow"),
            "volume": info.get("volume"),
            "avg_volume": info.get("averageVolume"),
            "market_cap": info.get("marketCap"),
            "pe_ratio": info.get("trailingPE"),
            "eps": info.get("trailingEps"),
            "dividend_yield": info.get("dividendYield"),
            "beta": info.get("beta"),
        }
        
        # Calculate returns from historical data
        if not hist.empty and len(hist) > 1:
            stats["daily_return"] = ((hist['Close'].iloc[-1] / hist['Close'].iloc[-2]) - 1) * 100
            if len(hist) >= 5:
                stats["weekly_return"] = ((hist['Close'].iloc[-1] / hist['Close'].iloc[-5]) - 1) * 100
            if len(hist) >= 22:
                stats["monthly_return"] = ((hist['Close'].iloc[-1] / hist['Close'].iloc[-22]) - 1) * 100
            if len(hist) >= 252:
                stats["yearly_return"] = ((hist['Close'].iloc[-1] / hist['Close'].iloc[0]) - 1) * 100
            # Volatility (annualized)
            daily_returns = hist['Close'].pct_change().dropna()
            stats["volatility"] = daily_returns.std() * np.sqrt(252) * 100
        
        return stats

