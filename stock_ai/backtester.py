"""
Simple Backtesting Module
=========================
Validates trading signals against historical data.
Shows what would have happened if you followed the signals.
"""

import pandas as pd
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime, timedelta
from enum import Enum


class TradeType(Enum):
    BUY = "BUY"
    SELL = "SELL"


@dataclass
class Trade:
    """Single trade record."""
    date: datetime
    symbol: str
    trade_type: TradeType
    price: float
    quantity: int = 1
    reason: str = ""
    
    # Filled after closing
    exit_date: Optional[datetime] = None
    exit_price: Optional[float] = None
    profit_loss: Optional[float] = None
    profit_percent: Optional[float] = None


@dataclass
class BacktestResult:
    """Results of a backtest run."""
    symbol: str
    start_date: datetime
    end_date: datetime
    initial_capital: float
    final_capital: float
    
    # Performance
    total_return_percent: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    
    # Risk metrics
    max_drawdown_percent: float
    avg_profit_percent: float
    avg_loss_percent: float
    
    # Comparison
    buy_hold_return_percent: float
    
    trades: List[Trade] = field(default_factory=list)
    
    def summary(self) -> str:
        """Human-readable summary."""
        return f"""
╔══════════════════════════════════════════════════════════╗
║  BACKTEST RESULTS: {self.symbol:<38} ║
╠══════════════════════════════════════════════════════════╣
║  Period: {self.start_date.strftime('%Y-%m-%d')} to {self.end_date.strftime('%Y-%m-%d'):<26} ║
╠══════════════════════════════════════════════════════════╣
║  Initial Capital:  ₹{self.initial_capital:>12,.2f}                   ║
║  Final Capital:    ₹{self.final_capital:>12,.2f}                   ║
║  Total Return:     {self.total_return_percent:>+10.2f}%                       ║
╠══════════════════════════════════════════════════════════╣
║  Total Trades:     {self.total_trades:>10}                         ║
║  Winning:          {self.winning_trades:>10}                         ║
║  Losing:           {self.losing_trades:>10}                         ║
║  Win Rate:         {self.win_rate:>10.1f}%                        ║
╠══════════════════════════════════════════════════════════╣
║  Avg Profit:       {self.avg_profit_percent:>+10.2f}%                       ║
║  Avg Loss:         {self.avg_loss_percent:>+10.2f}%                       ║
║  Max Drawdown:     {self.max_drawdown_percent:>10.2f}%                       ║
╠══════════════════════════════════════════════════════════╣
║  Buy & Hold:       {self.buy_hold_return_percent:>+10.2f}%                       ║
║  Strategy vs B&H:  {(self.total_return_percent - self.buy_hold_return_percent):>+10.2f}%                       ║
╚══════════════════════════════════════════════════════════╝
"""


class SimpleBacktester:
    """
    Simple backtester for validating trading signals.
    
    Usage:
        backtester = SimpleBacktester(initial_capital=100000)
        result = backtester.run(df, "RELIANCE.NS")
        print(result.summary())
    """
    
    def __init__(
        self,
        initial_capital: float = 100000,
        position_size_percent: float = 100,  # Use 100% of capital per trade
        stop_loss_percent: float = 5.0,      # Exit if loss exceeds 5%
        take_profit_percent: float = 10.0,   # Exit if profit exceeds 10%
    ):
        self.initial_capital = initial_capital
        self.position_size_percent = position_size_percent
        self.stop_loss_percent = stop_loss_percent
        self.take_profit_percent = take_profit_percent
    
    def run(
        self,
        df: pd.DataFrame,
        symbol: str,
        signal_column: str = "signal",
    ) -> BacktestResult:
        """
        Run backtest on historical data with signals.
        
        Args:
            df: DataFrame with 'close' prices and signal column (case-insensitive)
            symbol: Stock symbol
            signal_column: Column name containing BUY/SELL/HOLD signals
        
        Returns:
            BacktestResult with performance metrics
        """
        if df.empty or signal_column not in df.columns:
            raise ValueError(f"DataFrame must have 'close' and '{signal_column}' columns")
        
        df = df.copy().reset_index()
        # Normalize column names to lowercase
        df.columns = [col.lower() for col in df.columns]
        
        capital = self.initial_capital
        position = 0  # Number of shares held
        entry_price = 0.0
        trades: List[Trade] = []
        capital_history = [capital]
        
        for i, row in df.iterrows():
            date = row.get('date', row.get('index', datetime.now()))
            price = row['close']
            signal = str(row[signal_column]).upper()
            
            # Check stop-loss and take-profit for open positions
            if position > 0:
                current_return = (price - entry_price) / entry_price * 100
                
                # Stop-loss hit
                if current_return <= -self.stop_loss_percent:
                    profit = (price - entry_price) * position
                    capital += position * price
                    
                    # Update last trade
                    if trades:
                        trades[-1].exit_date = date
                        trades[-1].exit_price = price
                        trades[-1].profit_loss = profit
                        trades[-1].profit_percent = current_return
                    
                    position = 0
                    entry_price = 0
                
                # Take-profit hit
                elif current_return >= self.take_profit_percent:
                    profit = (price - entry_price) * position
                    capital += position * price
                    
                    if trades:
                        trades[-1].exit_date = date
                        trades[-1].exit_price = price
                        trades[-1].profit_loss = profit
                        trades[-1].profit_percent = current_return
                    
                    position = 0
                    entry_price = 0
            
            # Process signals
            if signal == "BUY" and position == 0:
                # Calculate position size
                invest_amount = capital * (self.position_size_percent / 100)
                position = int(invest_amount / price)
                
                if position > 0:
                    cost = position * price
                    capital -= cost
                    entry_price = price
                    
                    trades.append(Trade(
                        date=date,
                        symbol=symbol,
                        trade_type=TradeType.BUY,
                        price=price,
                        quantity=position,
                        reason=row.get('signal_reason', 'BUY signal')
                    ))
            
            elif signal == "SELL" and position > 0:
                # Close position
                profit = (price - entry_price) * position
                current_return = (price - entry_price) / entry_price * 100
                capital += position * price
                
                if trades:
                    trades[-1].exit_date = date
                    trades[-1].exit_price = price
                    trades[-1].profit_loss = profit
                    trades[-1].profit_percent = current_return
                
                position = 0
                entry_price = 0
            
            # Track capital (including unrealized)
            total_value = capital + (position * price)
            capital_history.append(total_value)
        
        # Close any open position at end
        if position > 0:
            final_price = df.iloc[-1]['close']
            profit = (final_price - entry_price) * position
            current_return = (final_price - entry_price) / entry_price * 100
            capital += position * final_price
            
            if trades:
                trades[-1].exit_date = df.iloc[-1].get('date', datetime.now())
                trades[-1].exit_price = final_price
                trades[-1].profit_loss = profit
                trades[-1].profit_percent = current_return
        
        # Calculate metrics
        final_capital = capital
        total_return = (final_capital - self.initial_capital) / self.initial_capital * 100
        
        # Buy and hold comparison
        start_price = df.iloc[0]['close']
        end_price = df.iloc[-1]['close']
        buy_hold_return = (end_price - start_price) / start_price * 100
        
        # Trade statistics
        closed_trades = [t for t in trades if t.profit_percent is not None]
        winning = [t for t in closed_trades if t.profit_percent > 0]
        losing = [t for t in closed_trades if t.profit_percent <= 0]
        
        win_rate = len(winning) / len(closed_trades) * 100 if closed_trades else 0
        avg_profit = sum(t.profit_percent for t in winning) / len(winning) if winning else 0
        avg_loss = sum(t.profit_percent for t in losing) / len(losing) if losing else 0
        
        # Max drawdown
        peak = capital_history[0]
        max_drawdown = 0
        for value in capital_history:
            if value > peak:
                peak = value
            drawdown = (peak - value) / peak * 100
            max_drawdown = max(max_drawdown, drawdown)
        
        return BacktestResult(
            symbol=symbol,
            start_date=df.iloc[0].get('Date', datetime.now()),
            end_date=df.iloc[-1].get('Date', datetime.now()),
            initial_capital=self.initial_capital,
            final_capital=final_capital,
            total_return_percent=total_return,
            total_trades=len(trades),
            winning_trades=len(winning),
            losing_trades=len(losing),
            win_rate=win_rate,
            max_drawdown_percent=max_drawdown,
            avg_profit_percent=avg_profit,
            avg_loss_percent=avg_loss,
            buy_hold_return_percent=buy_hold_return,
            trades=trades
        )


def backtest_with_indicators(
    df: pd.DataFrame,
    symbol: str,
    rsi_oversold: float = 30,
    rsi_overbought: float = 70,
    initial_capital: float = 100000,
) -> BacktestResult:
    """
    Quick backtest using RSI signals.
    
    Args:
        df: DataFrame with RSI column (lowercase 'rsi' or uppercase 'RSI')
        symbol: Stock symbol
        rsi_oversold: RSI level for buy signal
        rsi_overbought: RSI level for sell signal
    
    Returns:
        BacktestResult
    """
    df = df.copy()
    
    # Generate signals from RSI (check both uppercase and lowercase)
    df['signal'] = 'HOLD'
    
    rsi_col = 'rsi' if 'rsi' in df.columns else 'RSI' if 'RSI' in df.columns else None
    
    if rsi_col:
        df.loc[df[rsi_col] < rsi_oversold, 'signal'] = 'BUY'
        df.loc[df[rsi_col] > rsi_overbought, 'signal'] = 'SELL'
    
    backtester = SimpleBacktester(initial_capital=initial_capital)
    return backtester.run(df, symbol)


# Quick test function
def quick_backtest(symbol: str = "RELIANCE.NS", period: str = "1y") -> BacktestResult:
    """
    Run a quick backtest on a symbol.
    
    Usage:
        result = quick_backtest("RELIANCE.NS", "1y")
        print(result.summary())
    """
    import yfinance as yf
    from stock_ai.indicators import TechnicalIndicators
    
    # Fetch data
    ticker = yf.Ticker(symbol)
    df = ticker.history(period=period)
    
    if df.empty:
        raise ValueError(f"No data for {symbol}")
    
    # Calculate indicators (this adds rsi, macd, etc. to ti.df)
    ti = TechnicalIndicators(df, symbol)
    ti.calculate_rsi()
    ti.calculate_macd()
    df_with_indicators = ti.df
    
    # Generate signals
    df_with_indicators['signal'] = 'HOLD'
    
    # Use lowercase column names (that's how TechnicalIndicators stores them)
    if 'rsi' not in df_with_indicators.columns:
        raise ValueError("RSI calculation failed - no 'rsi' column")
    
    rsi = df_with_indicators['rsi']
    macd = df_with_indicators['macd'] if 'macd' in df_with_indicators.columns else None
    macd_signal = df_with_indicators['macd_signal'] if 'macd_signal' in df_with_indicators.columns else None
    
    # Buy: RSI oversold OR MACD bullish crossover
    if macd is not None and macd_signal is not None:
        buy_condition = (rsi < 30) | ((macd > macd_signal) & (macd.shift(1) <= macd_signal.shift(1)))
        sell_condition = (rsi > 70) | ((macd < macd_signal) & (macd.shift(1) >= macd_signal.shift(1)))
    else:
        buy_condition = rsi < 30
        sell_condition = rsi > 70
    
    df_with_indicators.loc[buy_condition, 'signal'] = 'BUY'
    df_with_indicators.loc[sell_condition, 'signal'] = 'SELL'
    
    # Run backtest
    backtester = SimpleBacktester()
    return backtester.run(df_with_indicators, symbol)
