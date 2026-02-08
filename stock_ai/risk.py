"""
Risk Management Module
======================
Position sizing, stop-loss, and take-profit calculations.
Helps protect capital and manage risk.
"""

from dataclasses import dataclass
from typing import Optional
from enum import Enum


class RiskLevel(Enum):
    """Risk tolerance levels."""
    CONSERVATIVE = "Conservative"
    MODERATE = "Moderate"
    AGGRESSIVE = "Aggressive"


@dataclass
class PositionSize:
    """Calculated position size."""
    symbol: str
    price: float
    
    # Position sizing
    shares_to_buy: int
    total_investment: float
    percent_of_portfolio: float
    
    # Risk levels
    stop_loss_price: float
    stop_loss_percent: float
    take_profit_price: float
    take_profit_percent: float
    
    # Risk amount
    max_loss_amount: float
    max_profit_amount: float
    risk_reward_ratio: float
    
    def summary(self) -> str:
        """Human readable summary."""
        return f"""
🎯 POSITION SIZE: {self.symbol}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Price: ₹{self.price:,.2f}

📊 Recommended Position:
   Shares: {self.shares_to_buy}
   Investment: ₹{self.total_investment:,.2f}
   Portfolio %: {self.percent_of_portfolio:.1f}%

🛡️ Risk Management:
   Stop-Loss: ₹{self.stop_loss_price:,.2f} ({self.stop_loss_percent:.1f}%)
   Take-Profit: ₹{self.take_profit_price:,.2f} (+{self.take_profit_percent:.1f}%)
   
   Max Loss: ₹{self.max_loss_amount:,.2f}
   Max Profit: ₹{self.max_profit_amount:,.2f}
   Risk:Reward = 1:{self.risk_reward_ratio:.1f}
"""


class RiskManager:
    """
    Calculate position sizes and risk parameters.
    
    Usage:
        rm = RiskManager(portfolio_value=500000)
        position = rm.calculate_position("RELIANCE.NS", price=2500)
        print(position.summary())
    """
    
    # Default risk parameters by level
    RISK_PARAMS = {
        RiskLevel.CONSERVATIVE: {
            'max_position_pct': 5.0,      # Max 5% of portfolio per trade
            'risk_per_trade_pct': 1.0,    # Risk 1% of portfolio per trade
            'stop_loss_pct': 5.0,         # 5% stop-loss
            'take_profit_pct': 10.0,      # 10% take-profit
        },
        RiskLevel.MODERATE: {
            'max_position_pct': 10.0,
            'risk_per_trade_pct': 2.0,
            'stop_loss_pct': 7.0,
            'take_profit_pct': 15.0,
        },
        RiskLevel.AGGRESSIVE: {
            'max_position_pct': 20.0,
            'risk_per_trade_pct': 3.0,
            'stop_loss_pct': 10.0,
            'take_profit_pct': 25.0,
        },
    }
    
    def __init__(
        self,
        portfolio_value: float = 100000,
        risk_level: RiskLevel = RiskLevel.MODERATE,
        max_position_pct: float = None,
        risk_per_trade_pct: float = None,
        stop_loss_pct: float = None,
        take_profit_pct: float = None,
    ):
        """
        Initialize risk manager.
        
        Args:
            portfolio_value: Total portfolio value
            risk_level: Risk tolerance level
            max_position_pct: Override max position size %
            risk_per_trade_pct: Override risk per trade %
            stop_loss_pct: Override stop-loss %
            take_profit_pct: Override take-profit %
        """
        self.portfolio_value = portfolio_value
        self.risk_level = risk_level
        
        # Get defaults for risk level
        defaults = self.RISK_PARAMS[risk_level]
        
        # Use overrides or defaults
        self.max_position_pct = max_position_pct or defaults['max_position_pct']
        self.risk_per_trade_pct = risk_per_trade_pct or defaults['risk_per_trade_pct']
        self.stop_loss_pct = stop_loss_pct or defaults['stop_loss_pct']
        self.take_profit_pct = take_profit_pct or defaults['take_profit_pct']
    
    def calculate_position(
        self,
        symbol: str,
        price: float,
        stop_loss_pct: float = None,
        take_profit_pct: float = None,
    ) -> PositionSize:
        """
        Calculate recommended position size.
        
        Uses position sizing based on:
        1. Max position size (% of portfolio)
        2. Risk per trade (% of portfolio willing to lose)
        
        Args:
            symbol: Stock symbol
            price: Current stock price
            stop_loss_pct: Custom stop-loss % (optional)
            take_profit_pct: Custom take-profit % (optional)
        
        Returns:
            PositionSize with recommendations
        """
        stop_loss = stop_loss_pct or self.stop_loss_pct
        take_profit = take_profit_pct or self.take_profit_pct
        
        # Method 1: Max position size
        max_investment = self.portfolio_value * (self.max_position_pct / 100)
        shares_by_max = int(max_investment / price)
        
        # Method 2: Risk-based sizing
        # If we're willing to lose X% of portfolio, and stop-loss is Y%,
        # then position size = (X / Y) * portfolio
        max_loss_amount = self.portfolio_value * (self.risk_per_trade_pct / 100)
        risk_based_investment = max_loss_amount / (stop_loss / 100)
        shares_by_risk = int(risk_based_investment / price)
        
        # Use the smaller of the two
        shares = min(shares_by_max, shares_by_risk)
        
        if shares < 1:
            shares = 1  # Minimum 1 share
        
        total_investment = shares * price
        position_pct = (total_investment / self.portfolio_value) * 100
        
        # Calculate price levels
        stop_loss_price = price * (1 - stop_loss / 100)
        take_profit_price = price * (1 + take_profit / 100)
        
        # Calculate amounts
        max_loss = shares * (price - stop_loss_price)
        max_profit = shares * (take_profit_price - price)
        
        # Risk:Reward ratio
        risk_reward = max_profit / max_loss if max_loss > 0 else 0
        
        return PositionSize(
            symbol=symbol,
            price=price,
            shares_to_buy=shares,
            total_investment=total_investment,
            percent_of_portfolio=position_pct,
            stop_loss_price=stop_loss_price,
            stop_loss_percent=stop_loss,
            take_profit_price=take_profit_price,
            take_profit_percent=take_profit,
            max_loss_amount=max_loss,
            max_profit_amount=max_profit,
            risk_reward_ratio=risk_reward
        )
    
    def should_exit(
        self,
        entry_price: float,
        current_price: float,
        stop_loss_pct: float = None,
        take_profit_pct: float = None,
    ) -> tuple[bool, str, str]:
        """
        Check if position should be exited.
        
        Returns:
            (should_exit, action, reason)
        """
        stop_loss = stop_loss_pct or self.stop_loss_pct
        take_profit = take_profit_pct or self.take_profit_pct
        
        change_pct = (current_price - entry_price) / entry_price * 100
        
        if change_pct <= -stop_loss:
            return True, "SELL", f"🛑 STOP-LOSS triggered: {change_pct:.2f}% loss"
        
        if change_pct >= take_profit:
            return True, "SELL", f"🎯 TAKE-PROFIT reached: +{change_pct:.2f}% gain"
        
        return False, "HOLD", f"Position at {change_pct:+.2f}%"
    
    def trailing_stop(
        self,
        entry_price: float,
        high_since_entry: float,
        current_price: float,
        trail_pct: float = 5.0,
    ) -> tuple[bool, str]:
        """
        Check trailing stop-loss.
        
        A trailing stop follows the price up but doesn't go down.
        
        Args:
            entry_price: Original entry price
            high_since_entry: Highest price since entry
            current_price: Current price
            trail_pct: Trailing stop percentage
        
        Returns:
            (should_exit, reason)
        """
        # Trailing stop price (X% below high)
        trail_stop_price = high_since_entry * (1 - trail_pct / 100)
        
        # Also check we're at least at entry price (don't trail into loss)
        effective_stop = max(trail_stop_price, entry_price)
        
        if current_price <= effective_stop:
            profit_pct = (current_price - entry_price) / entry_price * 100
            return True, f"🔔 Trailing stop hit at ₹{current_price:.2f} ({profit_pct:+.2f}%)"
        
        return False, f"Trail stop at ₹{effective_stop:.2f}"


# Quick helpers
def calculate_position(
    symbol: str,
    price: float,
    portfolio_value: float = 100000,
    risk_level: str = "moderate"
) -> PositionSize:
    """
    Quick position calculator.
    
    Usage:
        pos = calculate_position("RELIANCE.NS", 2500, portfolio_value=500000)
        print(pos.summary())
    """
    level_map = {
        'conservative': RiskLevel.CONSERVATIVE,
        'moderate': RiskLevel.MODERATE,
        'aggressive': RiskLevel.AGGRESSIVE,
    }
    
    level = level_map.get(risk_level.lower(), RiskLevel.MODERATE)
    rm = RiskManager(portfolio_value=portfolio_value, risk_level=level)
    
    return rm.calculate_position(symbol, price)


def calculate_stop_loss(
    entry_price: float,
    stop_loss_pct: float = 5.0
) -> float:
    """Quick stop-loss calculator."""
    return entry_price * (1 - stop_loss_pct / 100)


def calculate_take_profit(
    entry_price: float,
    take_profit_pct: float = 10.0
) -> float:
    """Quick take-profit calculator."""
    return entry_price * (1 + take_profit_pct / 100)


def get_risk_reward(
    entry_price: float,
    stop_loss_price: float,
    take_profit_price: float
) -> float:
    """Calculate risk:reward ratio."""
    risk = entry_price - stop_loss_price
    reward = take_profit_price - entry_price
    
    return reward / risk if risk > 0 else 0


# Example usage
if __name__ == "__main__":
    # Calculate position for RELIANCE
    rm = RiskManager(portfolio_value=500000, risk_level=RiskLevel.MODERATE)
    pos = rm.calculate_position("RELIANCE.NS", 2500)
    print(pos.summary())
    
    # Check exit conditions
    should_exit, action, reason = rm.should_exit(
        entry_price=2500,
        current_price=2350
    )
    print(f"\n{action}: {reason}")
