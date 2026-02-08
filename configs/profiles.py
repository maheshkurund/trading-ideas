"""
Configuration Profiles for Stock AI Trading Tool.

This module provides pre-defined configuration profiles for different
use cases and trading styles. Users can select a profile or create
custom configurations.

Usage:
    # Set environment variable
    export STOCK_AI_PROFILE=conservative
    
    # Or in Docker
    docker run -e STOCK_AI_PROFILE=day-trader stock-ai:latest

Available Profiles:
    - default: Balanced settings for general use
    - conservative: Lower risk, fewer signals, focus on quality
    - aggressive: Higher risk tolerance, more frequent signals
    - day-trader: Short-term focus, frequent monitoring
    - long-term: Long-term investing focus, weekly analysis
    - sme-focused: Focus on SME/small-cap stocks with higher volatility
"""

import os
from dataclasses import dataclass, field
from typing import List, Dict, Any


# =============================================================================
# Profile: DEFAULT
# =============================================================================
# Balanced settings suitable for most users
# =============================================================================

DEFAULT_PROFILE = {
    "name": "default",
    "description": "Balanced settings for general use",
    
    # Watchlist - Top Nifty 50 stocks
    "watchlist": [
        "RELIANCE.NS",
        "TCS.NS",
        "HDFCBANK.NS",
        "INFY.NS",
        "ICICIBANK.NS",
        "HINDUNILVR.NS",
        "SBIN.NS",
        "BHARTIARTL.NS",
        "ITC.NS",
        "KOTAKBANK.NS",
        "PFC.NS",
    ],
    
    # Market timing
    "refresh_interval_market": 60,  # 1 minute during market hours
    "refresh_interval_off_market": 3600,  # 1 hour outside market
    
    # Technical indicators
    "rsi_period": 14,
    "rsi_oversold": 30.0,
    "rsi_overbought": 70.0,
    "macd_fast": 12,
    "macd_slow": 26,
    "macd_signal": 9,
    "sma_short": 50,
    "sma_long": 200,
    
    # ML settings
    "lstm_lookback": 60,
    "lstm_epochs": 50,
    "buy_threshold_percent": 2.0,
    "retrain_interval_days": 7,
    
    # Alerts
    "alert_on_buy_signal": True,
    "alert_on_sell_signal": True,
    "significant_move_percent": 3.0,
    "alert_cooldown": 3600,  # 1 hour
}


# =============================================================================
# Profile: CONSERVATIVE
# =============================================================================
# Lower risk, focus on quality signals, suitable for risk-averse investors
# =============================================================================

CONSERVATIVE_PROFILE = {
    "name": "conservative",
    "description": "Lower risk, fewer but higher quality signals",
    
    # Watchlist - Blue-chip, stable stocks
    "watchlist": [
        "RELIANCE.NS",
        "TCS.NS",
        "HDFCBANK.NS",
        "INFY.NS",
        "HINDUNILVR.NS",
        "ITC.NS",
        "ASIANPAINT.NS",
        "NESTLEIND.NS",
        "TITAN.NS",
        "BAJFINANCE.NS",
    ],
    
    # Slower refresh to reduce noise
    "refresh_interval_market": 300,  # 5 minutes
    "refresh_interval_off_market": 3600,
    
    # Stricter indicator thresholds
    "rsi_period": 14,
    "rsi_oversold": 25.0,  # More extreme oversold
    "rsi_overbought": 75.0,  # More extreme overbought
    "macd_fast": 12,
    "macd_slow": 26,
    "macd_signal": 9,
    "sma_short": 50,
    "sma_long": 200,
    
    # ML settings - higher threshold for signals
    "lstm_lookback": 90,  # More history
    "lstm_epochs": 75,
    "buy_threshold_percent": 3.0,  # Higher threshold
    "retrain_interval_days": 14,  # Less frequent retraining
    
    # Alerts - only strong signals
    "alert_on_buy_signal": True,
    "alert_on_sell_signal": True,
    "significant_move_percent": 5.0,  # Only big moves
    "alert_cooldown": 7200,  # 2 hours between alerts
}


# =============================================================================
# Profile: AGGRESSIVE
# =============================================================================
# Higher risk tolerance, more signals, suitable for active traders
# =============================================================================

AGGRESSIVE_PROFILE = {
    "name": "aggressive",
    "description": "Higher risk tolerance, more frequent signals",
    
    # Watchlist - Mix of large and mid-cap with momentum
    "watchlist": [
        "RELIANCE.NS",
        "TCS.NS",
        "INFY.NS",
        "SBIN.NS",
        "TATAMOTORS.NS",
        "ADANIENT.NS",
        "ADANIPORTS.NS",
        "TATAPOWER.NS",
        "PFC.NS",
        "RECLTD.NS",
        "IRFC.NS",
        "ZOMATO.NS",
        "PAYTM.NS",
    ],
    
    # Faster refresh for quick action
    "refresh_interval_market": 30,  # 30 seconds
    "refresh_interval_off_market": 1800,  # 30 minutes
    
    # More sensitive thresholds
    "rsi_period": 14,
    "rsi_oversold": 35.0,  # Earlier buy signals
    "rsi_overbought": 65.0,  # Earlier sell signals
    "macd_fast": 8,  # Faster MACD
    "macd_slow": 21,
    "macd_signal": 5,
    "sma_short": 20,  # Shorter moving averages
    "sma_long": 50,
    
    # ML settings - lower threshold
    "lstm_lookback": 30,  # Less history, more reactive
    "lstm_epochs": 30,
    "buy_threshold_percent": 1.5,  # Lower threshold
    "retrain_interval_days": 3,  # Frequent retraining
    
    # Alerts - more frequent
    "alert_on_buy_signal": True,
    "alert_on_sell_signal": True,
    "significant_move_percent": 2.0,
    "alert_cooldown": 1800,  # 30 minutes
}


# =============================================================================
# Profile: DAY-TRADER
# =============================================================================
# Short-term focus, intraday signals, very frequent monitoring
# =============================================================================

DAY_TRADER_PROFILE = {
    "name": "day-trader",
    "description": "Short-term intraday focus with frequent monitoring",
    
    # Watchlist - High volume, liquid stocks
    "watchlist": [
        "RELIANCE.NS",
        "TCS.NS",
        "HDFCBANK.NS",
        "INFY.NS",
        "ICICIBANK.NS",
        "SBIN.NS",
        "TATAMOTORS.NS",
        "TATASTEEL.NS",
        "AXISBANK.NS",
        "BAJFINANCE.NS",
        "NIFTY50-INDEX",  # Index tracking
    ],
    
    # Very fast refresh
    "refresh_interval_market": 15,  # 15 seconds
    "refresh_interval_off_market": 3600,
    
    # Very sensitive for intraday moves
    "rsi_period": 7,  # Short-term RSI
    "rsi_oversold": 40.0,
    "rsi_overbought": 60.0,
    "macd_fast": 5,
    "macd_slow": 13,
    "macd_signal": 3,
    "sma_short": 9,
    "sma_long": 21,
    
    # ML settings - very short-term
    "lstm_lookback": 14,
    "lstm_epochs": 20,
    "buy_threshold_percent": 0.5,  # Even small moves matter
    "retrain_interval_days": 1,  # Daily retraining
    
    # Alerts - very frequent
    "alert_on_buy_signal": True,
    "alert_on_sell_signal": True,
    "significant_move_percent": 1.0,
    "alert_cooldown": 300,  # 5 minutes
}


# =============================================================================
# Profile: LONG-TERM
# =============================================================================
# Long-term investing focus, weekly analysis, fundamental bias
# =============================================================================

LONG_TERM_PROFILE = {
    "name": "long-term",
    "description": "Long-term investing with weekly analysis",
    
    # Watchlist - Quality stocks for long-term holding
    "watchlist": [
        "RELIANCE.NS",
        "TCS.NS",
        "HDFCBANK.NS",
        "INFY.NS",
        "HINDUNILVR.NS",
        "ITC.NS",
        "ASIANPAINT.NS",
        "NESTLEIND.NS",
        "TITAN.NS",
        "PIDILITIND.NS",
        "BAJFINANCE.NS",
        "DMART.NS",
    ],
    
    # Slow refresh - daily is enough
    "refresh_interval_market": 3600,  # 1 hour
    "refresh_interval_off_market": 86400,  # 1 day
    
    # Long-term indicators
    "rsi_period": 21,
    "rsi_oversold": 25.0,
    "rsi_overbought": 75.0,
    "macd_fast": 12,
    "macd_slow": 26,
    "macd_signal": 9,
    "sma_short": 50,
    "sma_long": 200,
    
    # ML settings - long-term focus
    "lstm_lookback": 120,  # 6 months of data
    "lstm_epochs": 100,
    "buy_threshold_percent": 5.0,  # Only significant moves
    "retrain_interval_days": 30,  # Monthly retraining
    
    # Alerts - only major signals
    "alert_on_buy_signal": True,
    "alert_on_sell_signal": True,
    "significant_move_percent": 10.0,
    "alert_cooldown": 86400,  # 1 day
}


# =============================================================================
# Profile: SME-FOCUSED
# =============================================================================
# Focus on SME/small-cap stocks with higher volatility
# =============================================================================

SME_FOCUSED_PROFILE = {
    "name": "sme-focused",
    "description": "Focus on SME and small-cap stocks with higher volatility tolerance",
    
    # Watchlist - SME and small-cap stocks
    "watchlist": [
        # Add your SME stocks here
        "PFC.NS",
        "RECLTD.NS",
        "IRFC.NS",
        "HUDCO.NS",
        "NHPC.NS",
        "SJVN.NS",
        "POWERGRID.NS",
        "NTPC.NS",
        # Add more SME stocks as needed
    ],
    
    # Moderate refresh
    "refresh_interval_market": 120,  # 2 minutes
    "refresh_interval_off_market": 3600,
    
    # Adjusted for higher volatility
    "rsi_period": 14,
    "rsi_oversold": 35.0,  # SME stocks are more volatile
    "rsi_overbought": 65.0,
    "macd_fast": 12,
    "macd_slow": 26,
    "macd_signal": 9,
    "sma_short": 20,
    "sma_long": 50,  # Shorter for small caps
    
    # ML settings
    "lstm_lookback": 45,
    "lstm_epochs": 50,
    "buy_threshold_percent": 3.0,
    "retrain_interval_days": 5,
    
    # Alerts - balanced
    "alert_on_buy_signal": True,
    "alert_on_sell_signal": True,
    "significant_move_percent": 5.0,  # SME stocks move more
    "alert_cooldown": 1800,
    
    # SME-specific settings
    "prioritize_pe_ratio": True,
    "max_pe_ratio": 25.0,
    "min_market_cap": 100_00_00_000,  # 100 Cr minimum
}


# =============================================================================
# Profile: DIVIDEND
# =============================================================================
# Focus on dividend-paying stocks for income
# =============================================================================

DIVIDEND_PROFILE = {
    "name": "dividend",
    "description": "Focus on high dividend-yield stocks for income",
    
    # Watchlist - High dividend stocks
    "watchlist": [
        "ITC.NS",
        "COALINDIA.NS",
        "POWERGRID.NS",
        "ONGC.NS",
        "IOCL.NS",
        "BPCL.NS",
        "GAIL.NS",
        "NTPC.NS",
        "PFC.NS",
        "RECLTD.NS",
        "VEDL.NS",
        "HINDZINC.NS",
    ],
    
    # Slow refresh - not time-sensitive
    "refresh_interval_market": 1800,  # 30 minutes
    "refresh_interval_off_market": 86400,
    
    # Standard indicators
    "rsi_period": 14,
    "rsi_oversold": 30.0,
    "rsi_overbought": 70.0,
    "macd_fast": 12,
    "macd_slow": 26,
    "macd_signal": 9,
    "sma_short": 50,
    "sma_long": 200,
    
    # ML settings
    "lstm_lookback": 90,
    "lstm_epochs": 50,
    "buy_threshold_percent": 3.0,
    "retrain_interval_days": 14,
    
    # Alerts
    "alert_on_buy_signal": True,
    "alert_on_sell_signal": True,
    "significant_move_percent": 5.0,
    "alert_cooldown": 7200,
    
    # Dividend-specific
    "min_dividend_yield": 2.0,  # Minimum 2% dividend yield
}


# =============================================================================
# All Profiles Registry
# =============================================================================

PROFILES: Dict[str, Dict[str, Any]] = {
    "default": DEFAULT_PROFILE,
    "conservative": CONSERVATIVE_PROFILE,
    "aggressive": AGGRESSIVE_PROFILE,
    "day-trader": DAY_TRADER_PROFILE,
    "long-term": LONG_TERM_PROFILE,
    "sme-focused": SME_FOCUSED_PROFILE,
    "dividend": DIVIDEND_PROFILE,
}


def get_profile(name: str = None) -> Dict[str, Any]:
    """
    Get configuration profile by name.
    
    Args:
        name: Profile name (default from environment variable STOCK_AI_PROFILE)
        
    Returns:
        Profile configuration dictionary
    """
    if name is None:
        name = os.environ.get("STOCK_AI_PROFILE", "default")
    
    name = name.lower().strip()
    
    if name not in PROFILES:
        print(f"Warning: Profile '{name}' not found. Using 'default'.")
        name = "default"
    
    return PROFILES[name]


def list_profiles() -> List[str]:
    """List all available profile names."""
    return list(PROFILES.keys())


def print_profile_info(name: str = None) -> None:
    """Print detailed information about a profile."""
    profile = get_profile(name)
    
    print(f"\n{'='*60}")
    print(f"Profile: {profile['name'].upper()}")
    print(f"{'='*60}")
    print(f"Description: {profile['description']}")
    print(f"\nWatchlist ({len(profile['watchlist'])} stocks):")
    for stock in profile['watchlist']:
        print(f"  - {stock}")
    print(f"\nKey Settings:")
    print(f"  RSI Oversold/Overbought: {profile['rsi_oversold']}/{profile['rsi_overbought']}")
    print(f"  Buy Threshold: {profile['buy_threshold_percent']}%")
    print(f"  Alert Cooldown: {profile['alert_cooldown']}s")
    print(f"  Refresh Interval: {profile['refresh_interval_market']}s (market hours)")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    print("Available Profiles:")
    print("-" * 40)
    for name, profile in PROFILES.items():
        print(f"  {name:15} - {profile['description']}")
    
    print("\n")
    print_profile_info("default")
