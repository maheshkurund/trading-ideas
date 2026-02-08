"""
Stock AI Trading Tool - Personal AI-powered stock analysis for Indian markets.

This package provides:
- Real-time and historical data fetching from NSE/BSE
- Technical indicator analysis (RSI, MACD, SMA, Bollinger Bands)
- LSTM-based price predictions
- Local LLM (Ollama) powered analysis and suggestions
- Email and Telegram notifications
- Backtesting framework
- Volume analysis
- News sentiment analysis
- Portfolio tracking
- Risk management

Author: Personal Project
License: MIT
"""

__version__ = "1.1.0"
__author__ = "Stock AI Tool"

from .config import CONFIG, load_config

# New modules
from .backtester import SimpleBacktester, quick_backtest, BacktestResult
from .volume import analyze_volume, add_volume_indicators, check_volume_confirmation
from .news import get_market_news, get_sentiment_signal, NewsSummary
from .portfolio import Portfolio, quick_buy, quick_sell, show_portfolio
from .risk import RiskManager, calculate_position, PositionSize

__all__ = [
    # Config
    "CONFIG", 
    "load_config",
    
    # Backtesting
    "SimpleBacktester",
    "quick_backtest",
    "BacktestResult",
    
    # Volume
    "analyze_volume",
    "add_volume_indicators", 
    "check_volume_confirmation",
    
    # News
    "get_market_news",
    "get_sentiment_signal",
    "NewsSummary",
    
    # Portfolio
    "Portfolio",
    "quick_buy",
    "quick_sell",
    "show_portfolio",
    
    # Risk
    "RiskManager",
    "calculate_position",
    "PositionSize",
]
