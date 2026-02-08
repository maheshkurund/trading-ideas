"""
Configuration settings for the Stock AI Trading Tool.

This module contains all configurable parameters for the application including:
- Watchlist stocks
- API endpoints
- Technical indicator parameters
- Notification settings
- Database configuration
"""

import os
from dataclasses import dataclass, field
from typing import List
from datetime import time


@dataclass
class MarketConfig:
    """Indian Stock Market timing configuration."""
    
    # Market hours (IST)
    market_open: time = time(9, 15)
    market_close: time = time(15, 30)
    
    # Data refresh interval in seconds during market hours
    refresh_interval_market: int = 60  # 1 minute
    
    # Data refresh interval outside market hours (for updates/maintenance)
    refresh_interval_off_market: int = 3600  # 1 hour
    
    # Timezone
    timezone: str = "Asia/Kolkata"


@dataclass
class WatchlistConfig:
    """Stock watchlist configuration."""
    
    # Top 10 Nifty stocks + user's specific interests
    # Using .NS suffix for NSE stocks
    stocks: List[str] = field(default_factory=lambda: [
        "RELIANCE.NS",   # Reliance Industries
        "TCS.NS",        # Tata Consultancy Services
        "HDFCBANK.NS",   # HDFC Bank
        "INFY.NS",       # Infosys
        "ICICIBANK.NS",  # ICICI Bank
        "HINDUNILVR.NS", # Hindustan Unilever
        "SBIN.NS",       # State Bank of India
        "BHARTIARTL.NS", # Bharti Airtel
        "ITC.NS",        # ITC Limited
        "KOTAKBANK.NS",  # Kotak Mahindra Bank
        "PFC.NS",        # Power Finance Corporation (user interest)
    ])
    
    # Historical data period for initial fetch
    historical_period: str = "2y"  # 2 years
    
    # Historical data interval
    historical_interval: str = "1d"  # Daily data


@dataclass
class IndicatorConfig:
    """Technical indicator parameters."""
    
    # RSI settings
    rsi_period: int = 14
    rsi_oversold: float = 30.0  # Buy signal threshold
    rsi_overbought: float = 70.0  # Sell signal threshold
    
    # MACD settings
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    
    # Moving Average settings
    sma_short: int = 50
    sma_long: int = 200
    ema_period: int = 20
    
    # Bollinger Bands settings
    bb_period: int = 20
    bb_std: float = 2.0
    
    # Volume analysis
    volume_sma_period: int = 20


@dataclass
class MLConfig:
    """Machine Learning model configuration."""
    
    # LSTM settings
    lstm_lookback: int = 60  # Number of days to look back
    lstm_units: int = 50
    lstm_epochs: int = 50
    lstm_batch_size: int = 32
    
    # Prediction thresholds
    short_term_days: int = 1
    long_term_days: int = 30
    buy_threshold_percent: float = 2.0  # >2% gain prediction triggers buy signal
    
    # Model retraining frequency
    retrain_interval_days: int = 7  # Weekly retraining
    
    # Model save path
    models_dir: str = os.path.join(os.path.dirname(__file__), "models")


@dataclass
class LLMConfig:
    """Local LLM (Ollama) configuration."""
    
    # Ollama settings
    ollama_model: str = "llama3"
    ollama_host: str = "http://localhost:11434"
    
    # Analysis prompt template
    analysis_prompt_template: str = """You are a stock market analyst assistant for Indian markets (NSE/BSE).
    
Analyze the following technical indicators and ML predictions for {stock_symbol}:

TECHNICAL INDICATORS:
{indicators}

ML PREDICTIONS:
{predictions}

RECENT PRICE ACTION:
{price_action}

Based on this data, provide:
1. SHORT-TERM outlook (1-7 days): Buy/Hold/Sell recommendation with confidence level
2. LONG-TERM outlook (1-3 months): Buy/Hold/Sell recommendation with confidence level
3. Key reasons for your recommendations (max 3 bullet points each)
4. Risk factors to consider
5. Suggested entry/exit price levels if applicable

Focus on factual analysis based on the provided data. Do not make predictions beyond what the data supports.
Consider that this is for personal investment decisions, not trading advice."""

    # RAG context window
    context_history_days: int = 30


@dataclass
class NotificationConfig:
    """Notification settings for alerts."""
    
    # Email settings (using SMTP)
    email_enabled: bool = False
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = os.getenv("SMTP_USERNAME", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")  # Use app password for Gmail
    email_recipient: str = os.getenv("EMAIL_RECIPIENT", "")
    
    # Telegram settings
    telegram_enabled: bool = False
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")
    
    # Alert thresholds
    alert_on_buy_signal: bool = True
    alert_on_sell_signal: bool = True
    alert_on_significant_move: bool = True
    significant_move_percent: float = 3.0  # Alert if price moves >3% in a day
    
    # Alert cooldown to avoid spam (seconds)
    alert_cooldown: int = 3600  # 1 hour between similar alerts


@dataclass
class DatabaseConfig:
    """Database configuration for data persistence."""
    
    # SQLite database path
    db_path: str = os.path.join(os.path.dirname(__file__), "data", "stock_ai.db")
    
    # Data retention
    price_data_retention_days: int = 730  # 2 years
    alert_retention_days: int = 365  # 1 year
    
    # CSV backup settings
    csv_backup_enabled: bool = True
    csv_backup_dir: str = os.path.join(os.path.dirname(__file__), "data", "csv_backup")


@dataclass
class APIConfig:
    """API endpoints configuration."""
    
    # NSE API (free, no key required)
    nse_api_base: str = "https://nse-api-khaki.vercel.app"
    nse_quote_endpoint: str = "/nse/{symbol}"
    
    # Rate limiting
    requests_per_minute: int = 30
    request_timeout: int = 10  # seconds
    
    # Retry settings
    max_retries: int = 3
    retry_delay: int = 5  # seconds


@dataclass
class LoggingConfig:
    """Logging configuration."""
    
    # Log file path - use /app/logs in Docker, otherwise home directory
    log_file: str = field(default_factory=lambda: 
        "/app/logs/stock_alerts.log" if os.path.exists("/app") 
        else os.path.expanduser("~/stock_alerts.log")
    )
    
    # Log level: DEBUG, INFO, WARNING, ERROR, CRITICAL
    log_level: str = "INFO"
    
    # Log rotation
    max_log_size_mb: int = 10
    backup_count: int = 5


@dataclass
class AppConfig:
    """Main application configuration combining all settings."""
    
    market: MarketConfig = field(default_factory=MarketConfig)
    watchlist: WatchlistConfig = field(default_factory=WatchlistConfig)
    indicators: IndicatorConfig = field(default_factory=IndicatorConfig)
    ml: MLConfig = field(default_factory=MLConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    notifications: NotificationConfig = field(default_factory=NotificationConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    api: APIConfig = field(default_factory=APIConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)


def load_config() -> AppConfig:
    """
    Load application configuration.
    
    Returns:
        AppConfig: Complete application configuration
    """
    config = AppConfig()
    
    # Create necessary directories
    os.makedirs(config.ml.models_dir, exist_ok=True)
    os.makedirs(os.path.dirname(config.database.db_path), exist_ok=True)
    if config.database.csv_backup_enabled:
        os.makedirs(config.database.csv_backup_dir, exist_ok=True)
    
    return config


# Global configuration instance
CONFIG = load_config()
