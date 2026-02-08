"""
Portfolio Tracker Module
========================
Track your holdings, calculate P&L, and monitor performance.
"""

import sqlite3
import json
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict
from datetime import datetime, date
from pathlib import Path


@dataclass
class Holding:
    """Single stock holding."""
    symbol: str
    quantity: int
    avg_buy_price: float
    total_cost: float
    
    # Current values (updated on fetch)
    current_price: float = 0.0
    current_value: float = 0.0
    profit_loss: float = 0.0
    profit_loss_percent: float = 0.0
    
    # Metadata
    first_buy_date: Optional[str] = None
    notes: str = ""
    
    def update_current(self, price: float):
        """Update with current market price."""
        self.current_price = price
        self.current_value = self.quantity * price
        self.profit_loss = self.current_value - self.total_cost
        self.profit_loss_percent = (self.profit_loss / self.total_cost * 100) if self.total_cost > 0 else 0


@dataclass
class Transaction:
    """Buy/Sell transaction."""
    id: Optional[int] = None
    symbol: str = ""
    transaction_type: str = ""  # BUY or SELL
    quantity: int = 0
    price: float = 0.0
    total_amount: float = 0.0
    date: str = ""
    notes: str = ""


@dataclass  
class PortfolioSummary:
    """Overall portfolio summary."""
    total_invested: float = 0.0
    current_value: float = 0.0
    total_profit_loss: float = 0.0
    total_profit_loss_percent: float = 0.0
    
    holdings_count: int = 0
    profitable_count: int = 0
    losing_count: int = 0
    
    best_performer: str = ""
    best_return_percent: float = 0.0
    worst_performer: str = ""
    worst_return_percent: float = 0.0
    
    holdings: List[Holding] = field(default_factory=list)
    
    def summary_text(self) -> str:
        """Human readable summary."""
        return f"""
╔══════════════════════════════════════════════════════════╗
║               📊 PORTFOLIO SUMMARY                       ║
╠══════════════════════════════════════════════════════════╣
║  Total Invested:    ₹{self.total_invested:>14,.2f}              ║
║  Current Value:     ₹{self.current_value:>14,.2f}              ║
║  Profit/Loss:       ₹{self.total_profit_loss:>+14,.2f} ({self.total_profit_loss_percent:+.2f}%)     ║
╠══════════════════════════════════════════════════════════╣
║  Holdings: {self.holdings_count:<3} | Profit: {self.profitable_count:<3} | Loss: {self.losing_count:<3}              ║
║  Best:  {self.best_performer:<12} {self.best_return_percent:>+8.2f}%                   ║
║  Worst: {self.worst_performer:<12} {self.worst_return_percent:>+8.2f}%                   ║
╚══════════════════════════════════════════════════════════╝
"""


class Portfolio:
    """
    Simple portfolio tracker with SQLite persistence.
    
    Usage:
        portfolio = Portfolio()
        
        # Add a buy
        portfolio.buy("RELIANCE.NS", 10, 2500.00)
        
        # Get summary
        summary = portfolio.get_summary()
        print(summary.summary_text())
        
        # Sell
        portfolio.sell("RELIANCE.NS", 5, 2600.00)
    """
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = Path(__file__).parent / "data" / "portfolio.db"
        
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self._init_db()
    
    def _init_db(self):
        """Initialize database tables."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS holdings (
                    symbol TEXT PRIMARY KEY,
                    quantity INTEGER NOT NULL,
                    avg_buy_price REAL NOT NULL,
                    total_cost REAL NOT NULL,
                    first_buy_date TEXT,
                    notes TEXT
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    transaction_type TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    total_amount REAL NOT NULL,
                    date TEXT NOT NULL,
                    notes TEXT
                )
            """)
            conn.commit()
    
    def buy(
        self,
        symbol: str,
        quantity: int,
        price: float,
        date: str = None,
        notes: str = ""
    ) -> Transaction:
        """
        Record a buy transaction.
        
        Args:
            symbol: Stock symbol (e.g., "RELIANCE.NS")
            quantity: Number of shares
            price: Price per share
            date: Transaction date (default: today)
            notes: Optional notes
        
        Returns:
            Transaction record
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        total_amount = quantity * price
        
        with sqlite3.connect(self.db_path) as conn:
            # Check existing holding
            cursor = conn.execute(
                "SELECT quantity, avg_buy_price, total_cost FROM holdings WHERE symbol = ?",
                (symbol,)
            )
            row = cursor.fetchone()
            
            if row:
                # Update existing holding
                old_qty, old_avg, old_cost = row
                new_qty = old_qty + quantity
                new_cost = old_cost + total_amount
                new_avg = new_cost / new_qty
                
                conn.execute("""
                    UPDATE holdings 
                    SET quantity = ?, avg_buy_price = ?, total_cost = ?
                    WHERE symbol = ?
                """, (new_qty, new_avg, new_cost, symbol))
            else:
                # New holding
                conn.execute("""
                    INSERT INTO holdings (symbol, quantity, avg_buy_price, total_cost, first_buy_date, notes)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (symbol, quantity, price, total_amount, date, notes))
            
            # Record transaction
            conn.execute("""
                INSERT INTO transactions (symbol, transaction_type, quantity, price, total_amount, date, notes)
                VALUES (?, 'BUY', ?, ?, ?, ?, ?)
            """, (symbol, quantity, price, total_amount, date, notes))
            
            conn.commit()
        
        return Transaction(
            symbol=symbol,
            transaction_type="BUY",
            quantity=quantity,
            price=price,
            total_amount=total_amount,
            date=date,
            notes=notes
        )
    
    def sell(
        self,
        symbol: str,
        quantity: int,
        price: float,
        date: str = None,
        notes: str = ""
    ) -> Optional[Transaction]:
        """
        Record a sell transaction.
        
        Returns:
            Transaction record, or None if insufficient holdings
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        total_amount = quantity * price
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT quantity, avg_buy_price, total_cost FROM holdings WHERE symbol = ?",
                (symbol,)
            )
            row = cursor.fetchone()
            
            if not row:
                print(f"No holdings for {symbol}")
                return None
            
            old_qty, old_avg, old_cost = row
            
            if quantity > old_qty:
                print(f"Insufficient holdings: have {old_qty}, trying to sell {quantity}")
                return None
            
            new_qty = old_qty - quantity
            
            if new_qty == 0:
                # Remove holding
                conn.execute("DELETE FROM holdings WHERE symbol = ?", (symbol,))
            else:
                # Update holding (cost reduces proportionally)
                cost_reduction = (quantity / old_qty) * old_cost
                new_cost = old_cost - cost_reduction
                new_avg = new_cost / new_qty
                
                conn.execute("""
                    UPDATE holdings
                    SET quantity = ?, avg_buy_price = ?, total_cost = ?
                    WHERE symbol = ?
                """, (new_qty, new_avg, new_cost, symbol))
            
            # Record transaction
            conn.execute("""
                INSERT INTO transactions (symbol, transaction_type, quantity, price, total_amount, date, notes)
                VALUES (?, 'SELL', ?, ?, ?, ?, ?)
            """, (symbol, quantity, price, total_amount, date, notes))
            
            conn.commit()
        
        return Transaction(
            symbol=symbol,
            transaction_type="SELL",
            quantity=quantity,
            price=price,
            total_amount=total_amount,
            date=date,
            notes=notes
        )
    
    def get_holdings(self) -> List[Holding]:
        """Get all current holdings."""
        holdings = []
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT symbol, quantity, avg_buy_price, total_cost, first_buy_date, notes
                FROM holdings
                ORDER BY total_cost DESC
            """)
            
            for row in cursor.fetchall():
                holdings.append(Holding(
                    symbol=row[0],
                    quantity=row[1],
                    avg_buy_price=row[2],
                    total_cost=row[3],
                    first_buy_date=row[4],
                    notes=row[5] or ""
                ))
        
        return holdings
    
    def get_transactions(
        self,
        symbol: str = None,
        limit: int = 50
    ) -> List[Transaction]:
        """Get transaction history."""
        transactions = []
        
        with sqlite3.connect(self.db_path) as conn:
            if symbol:
                cursor = conn.execute("""
                    SELECT id, symbol, transaction_type, quantity, price, total_amount, date, notes
                    FROM transactions
                    WHERE symbol = ?
                    ORDER BY date DESC, id DESC
                    LIMIT ?
                """, (symbol, limit))
            else:
                cursor = conn.execute("""
                    SELECT id, symbol, transaction_type, quantity, price, total_amount, date, notes
                    FROM transactions
                    ORDER BY date DESC, id DESC
                    LIMIT ?
                """, (limit,))
            
            for row in cursor.fetchall():
                transactions.append(Transaction(
                    id=row[0],
                    symbol=row[1],
                    transaction_type=row[2],
                    quantity=row[3],
                    price=row[4],
                    total_amount=row[5],
                    date=row[6],
                    notes=row[7] or ""
                ))
        
        return transactions
    
    def get_summary(self, fetch_prices: bool = True) -> PortfolioSummary:
        """
        Get portfolio summary with current values.
        
        Args:
            fetch_prices: If True, fetch current prices (requires yfinance)
        """
        holdings = self.get_holdings()
        
        if not holdings:
            return PortfolioSummary()
        
        # Fetch current prices
        if fetch_prices:
            try:
                import yfinance as yf
                symbols = [h.symbol for h in holdings]
                tickers = yf.Tickers(" ".join(symbols))
                
                for holding in holdings:
                    try:
                        info = tickers.tickers[holding.symbol].info
                        price = info.get('currentPrice') or info.get('regularMarketPrice', 0)
                        holding.update_current(price)
                    except:
                        holding.update_current(holding.avg_buy_price)
            except ImportError:
                for holding in holdings:
                    holding.update_current(holding.avg_buy_price)
        
        # Calculate summary
        total_invested = sum(h.total_cost for h in holdings)
        current_value = sum(h.current_value for h in holdings)
        total_pl = current_value - total_invested
        total_pl_pct = (total_pl / total_invested * 100) if total_invested > 0 else 0
        
        profitable = [h for h in holdings if h.profit_loss > 0]
        losing = [h for h in holdings if h.profit_loss <= 0]
        
        best = max(holdings, key=lambda h: h.profit_loss_percent) if holdings else None
        worst = min(holdings, key=lambda h: h.profit_loss_percent) if holdings else None
        
        return PortfolioSummary(
            total_invested=total_invested,
            current_value=current_value,
            total_profit_loss=total_pl,
            total_profit_loss_percent=total_pl_pct,
            holdings_count=len(holdings),
            profitable_count=len(profitable),
            losing_count=len(losing),
            best_performer=best.symbol if best else "",
            best_return_percent=best.profit_loss_percent if best else 0,
            worst_performer=worst.symbol if worst else "",
            worst_return_percent=worst.profit_loss_percent if worst else 0,
            holdings=holdings
        )
    
    def holdings_table(self) -> str:
        """Get holdings as formatted table."""
        summary = self.get_summary()
        
        if not summary.holdings:
            return "No holdings in portfolio"
        
        lines = [
            "┌────────────────┬────────┬────────────┬────────────┬────────────┬──────────┐",
            "│ Symbol         │ Qty    │ Avg Price  │ Current    │ P/L        │ Return   │",
            "├────────────────┼────────┼────────────┼────────────┼────────────┼──────────┤"
        ]
        
        for h in summary.holdings:
            pl_sign = "+" if h.profit_loss >= 0 else ""
            lines.append(
                f"│ {h.symbol:<14} │ {h.quantity:>6} │ ₹{h.avg_buy_price:>9,.2f}│ ₹{h.current_price:>9,.2f}│ {pl_sign}₹{h.profit_loss:>8,.0f}│ {h.profit_loss_percent:>+7.2f}%│"
            )
        
        lines.append("└────────────────┴────────┴────────────┴────────────┴────────────┴──────────┘")
        
        return "\n".join(lines)


# Quick functions
def quick_buy(symbol: str, quantity: int, price: float):
    """Quick buy helper."""
    portfolio = Portfolio()
    tx = portfolio.buy(symbol, quantity, price)
    print(f"✅ Bought {quantity} {symbol} @ ₹{price:.2f} = ₹{tx.total_amount:,.2f}")
    return tx


def quick_sell(symbol: str, quantity: int, price: float):
    """Quick sell helper."""
    portfolio = Portfolio()
    tx = portfolio.sell(symbol, quantity, price)
    if tx:
        print(f"✅ Sold {quantity} {symbol} @ ₹{price:.2f} = ₹{tx.total_amount:,.2f}")
    return tx


def show_portfolio():
    """Show current portfolio."""
    portfolio = Portfolio()
    summary = portfolio.get_summary()
    print(summary.summary_text())
    print(portfolio.holdings_table())


if __name__ == "__main__":
    show_portfolio()
