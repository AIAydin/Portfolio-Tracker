"""
Portfolio Management Module - Handles portfolio positions and calculations
"""
import json
import os
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional
from datetime import datetime
import pandas as pd
import numpy as np
from data_fetcher import DataFetcher


@dataclass
class Position:
    """Represents a single position in the portfolio"""
    symbol: str
    shares: float
    avg_cost: float
    type: str = "stock"  # stock or fx
    
    @property
    def cost_basis(self) -> float:
        return self.shares * self.avg_cost


class Portfolio:
    """Manages portfolio positions and calculations"""
    
    def __init__(self, data_file: str = "data/sample_portfolio.json"):
        self.data_file = data_file
        self.positions: List[Position] = []
        self.cash_balance: float = 0.0
        self.currency: str = "USD"
        self.data_fetcher = DataFetcher()
        self._load_portfolio()
    
    def _load_portfolio(self):
        """Load portfolio from JSON file"""
        if os.path.exists(self.data_file):
            with open(self.data_file, 'r') as f:
                data = json.load(f)
                self.positions = [Position(**pos) for pos in data.get("positions", [])]
                self.cash_balance = data.get("cash_balance", 0.0)
                self.currency = data.get("currency", "USD")
    
    def save_portfolio(self):
        """Save portfolio to JSON file"""
        data = {
            "positions": [asdict(pos) for pos in self.positions],
            "cash_balance": self.cash_balance,
            "currency": self.currency
        }
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        with open(self.data_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def add_position(self, symbol: str, shares: float, avg_cost: float, pos_type: str = "stock"):
        """Add or update a position"""
        for pos in self.positions:
            if pos.symbol == symbol:
                # Update existing position (average cost calculation)
                total_shares = pos.shares + shares
                pos.avg_cost = ((pos.shares * pos.avg_cost) + (shares * avg_cost)) / total_shares
                pos.shares = total_shares
                self.save_portfolio()
                return
        self.positions.append(Position(symbol, shares, avg_cost, pos_type))
        self.save_portfolio()
    
    def remove_position(self, symbol: str):
        """Remove a position"""
        self.positions = [p for p in self.positions if p.symbol != symbol]
        self.save_portfolio()
    
    def get_current_prices(self) -> Dict[str, float]:
        """Get current prices for all positions"""
        symbols = [p.symbol for p in self.positions]
        return self.data_fetcher.get_batch_prices(symbols)
    
    def get_portfolio_summary(self) -> dict:
        """Get comprehensive portfolio summary with all key metrics"""
        prices = self.get_current_prices()
        total_value = self.cash_balance
        total_cost = 0.0
        positions_data = []
        
        for pos in self.positions:
            current_price = prices.get(pos.symbol)
            if current_price is None:
                current_price = pos.avg_cost  # Fallback
            
            market_value = pos.shares * current_price
            cost_basis = pos.cost_basis
            gain_loss = market_value - cost_basis
            gain_loss_pct = ((current_price / pos.avg_cost) - 1) * 100 if pos.avg_cost > 0 else 0
            
            total_value += market_value
            total_cost += cost_basis
            
            positions_data.append({
                "symbol": pos.symbol,
                "type": pos.type,
                "shares": pos.shares,
                "avg_cost": pos.avg_cost,
                "current_price": current_price,
                "cost_basis": cost_basis,
                "market_value": market_value,
                "gain_loss": gain_loss,
                "gain_loss_pct": gain_loss_pct,
            })
        
        # Calculate allocation percentages
        for p in positions_data:
            p["allocation"] = (p["market_value"] / total_value * 100) if total_value > 0 else 0
        
        total_gain_loss = total_value - total_cost - self.cash_balance
        total_gain_loss_pct = ((total_value - self.cash_balance) / total_cost - 1) * 100 if total_cost > 0 else 0
        
        return {
            "positions": positions_data,
            "total_value": total_value,
            "total_cost": total_cost,
            "cash_balance": self.cash_balance,
            "total_gain_loss": total_gain_loss,
            "total_gain_loss_pct": total_gain_loss_pct,
            "cash_allocation": (self.cash_balance / total_value * 100) if total_value > 0 else 0,
            "num_positions": len(self.positions),
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

