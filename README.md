# Stock AI Trading Tool 📈🤖

A personal AI-powered stock analysis tool for Indian markets (NSE/BSE). This tool runs locally on your computer, uses free APIs for market data, performs technical analysis, generates ML predictions using LSTM, and provides buy/sell suggestions using a local LLM (Ollama).

## ✨ Features

### Core Analysis
- **Real-time Data**: Fetches live stock quotes using yfinance (free, no API key required)
- **Technical Indicators**: RSI, MACD, SMA, EMA, Bollinger Bands, Golden Cross/Death Cross
- **ML Predictions**: LSTM neural network for 1-day and 30-day price forecasts
- **Local LLM Analysis**: Uses Ollama (Llama3) for RAG-based suggestions

### New in v1.1
- **📊 Backtesting**: Validate signals against historical data before trading
- **📈 Volume Analysis**: Confirm signals with volume (no signal is valid without volume!)
- **📰 News Sentiment**: RSS-based market news with sentiment scoring
- **💼 Portfolio Tracker**: Track holdings, calculate P&L, monitor performance
- **🎯 Risk Management**: Position sizing, stop-loss, take-profit calculations
- **🚀 Easy Mode**: Simple one-command interface (`python easy.py`)
- **⏱️ Investment Horizon**: Automatic short/medium/long-term recommendation based on volatility, trend, and momentum

### Deployment
- **Multi-channel Alerts**: Email (SMTP) and Telegram notifications
- **Continuous Deployment**: systemd (Linux), Task Scheduler (Windows), Docker
- **Multiple Profiles**: Conservative, Day-Trader, Long-Term, SME-Focused

## 🚀 Quick Start (Easy Mode)

```bash
# Install dependencies
pip install -r requirements.txt

# Analyze default stocks
python easy.py

# Analyze specific stock
python easy.py RELIANCE.NS

# Run backtest
python easy.py --backtest RELIANCE.NS

# Show portfolio
python easy.py --portfolio

# Check news sentiment
python easy.py --news RELIANCE.NS
```

## Table of Contents

- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
  - [Windows 11](#windows-11-installation)
  - [Ubuntu 22.04/24.04](#ubuntu-installation)
  - [Docker](#docker-installation)
- [Easy Mode](#easy-mode)
- [Backtesting](#backtesting)
- [Portfolio Tracking](#portfolio-tracking)
- [Risk Management](#risk-management)
- [Configuration Profiles](#configuration-profiles)
- [API Reference](#api-reference)
- [Troubleshooting](#troubleshooting)

## Architecture

```
stock_ai/
├── config.py         # Configuration settings
├── data_fetcher.py   # yfinance data fetching for real-time and historical data
├── indicators.py     # Technical indicator calculations (RSI, MACD, etc.)
├── ml_model.py       # LSTM model for price predictions
├── llm_analyzer.py   # Ollama integration for RAG analysis
├── notifications.py  # Email and Telegram alerts
├── database.py       # SQLite persistence
│
│   # NEW MODULES
├── backtester.py     # Historical signal validation
├── volume.py         # Volume analysis and confirmation
├── news.py           # RSS news fetching and sentiment
├── portfolio.py      # Holdings tracking and P&L
├── risk.py           # Position sizing and risk management
└── __init__.py       # Package exports

easy.py               # Simple one-command interface (NEW)
main.py               # Full application with continuous mode

configs/              # Configuration profiles
├── profiles.py       # Profile definitions (Python)
├── conservative.yaml # Low-risk blue-chip focus
├── day-trader.yaml   # High-frequency intraday
├── long-term.yaml    # Weekly investment focus
└── sme-focused.yaml  # Small/mid-cap stocks

scripts/              # Platform-specific scripts
├── install_windows.bat     # Windows installation
├── setup_task_scheduler.bat # Windows automation
├── run_windows.bat         # Windows quick start
└── install_ubuntu.sh       # Ubuntu installation

main.py               # Main application entry point
Dockerfile            # Docker image definition
docker-compose.yml    # Docker Compose configuration
requirements.txt      # Python dependencies
systemd/              # systemd service files
```

## Prerequisites

| Requirement | Minimum | Recommended |
|-------------|---------|-------------|
| **Python** | 3.8+ | 3.11 |
| **RAM** | 4 GB | 8 GB |
| **Storage** | 2 GB | 5 GB |
| **Ollama** | Required | [Install](https://ollama.com/) |
| **OS** | Windows 10/11, Ubuntu 22.04+ | Ubuntu 22.04 LTS |

## Installation

---

### Windows 11 Installation

#### Option 1: Automated Installation (Recommended)

```powershell
# Open PowerShell as Administrator
cd C:\path\to\trading

# Run the installation script
.\scripts\install_windows.bat
```

The script will:
- Create a Python virtual environment
- Install all dependencies
- Create data directories
- Set up environment file template

#### Option 2: Manual Installation

1. **Install Python 3.11+** from [python.org](https://python.org) (check "Add to PATH")

2. **Open PowerShell** and navigate to project:
   ```powershell
   cd C:\path\to\trading
   ```

3. **Create virtual environment**:
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. **Install Ollama**:
   - Download from [ollama.com](https://ollama.com/download/windows)
   - Run installer
   - Open new terminal and run:
     ```powershell
     ollama pull llama3
     ```

5. **Configure environment**:
   ```powershell
   copy .env.example .env
   notepad .env  # Edit with your credentials
   ```

#### Running on Windows

```powershell
# Quick run (uses run_windows.bat)
.\scripts\run_windows.bat

# Or manually
.\venv\Scripts\activate
python main.py --once
```

#### Windows Task Scheduler (Automatic)

Run during market hours automatically:

```powershell
# Run as Administrator
.\scripts\setup_task_scheduler.bat
```

This creates a scheduled task that:
- Starts at 9:10 AM IST
- Runs every 5 minutes during market hours
- Stops after market close (3:30 PM)

To manage the task:
```powershell
# View task
schtasks /query /tn "StockAI Trading Tool"

# Disable task
schtasks /change /tn "StockAI Trading Tool" /disable

# Delete task
schtasks /delete /tn "StockAI Trading Tool" /f
```

---

### Ubuntu Installation

Supports **Ubuntu 22.04 LTS** and **Ubuntu 24.04 LTS**.

#### Option 1: Automated Installation (Recommended)

```bash
cd /path/to/trading

# Make script executable
chmod +x scripts/install_ubuntu.sh

# Run installation
./scripts/install_ubuntu.sh

# With Docker support
./scripts/install_ubuntu.sh --with-docker

# With GPU support (NVIDIA)
./scripts/install_ubuntu.sh --with-gpu
```

The script will:
- Install system dependencies
- Create Python virtual environment
- Install Python packages
- Install and configure Ollama
- Pull Llama3 model
- Set up systemd service

#### Option 2: Manual Installation

```bash
# Install dependencies
sudo apt update
sudo apt install -y python3 python3-pip python3-venv python3-dev build-essential

# Create virtual environment
cd /path/to/trading
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3

# Create directories
mkdir -p stock_ai/data stock_ai/models logs
sudo mkdir -p /var/log/stock-ai
sudo chown $USER:$USER /var/log/stock-ai

# Configure
cp .env.example .env
nano .env  # Edit credentials
```

#### Running on Ubuntu

```bash
# Activate environment
source venv/bin/activate

# Run once
python main.py --once

# Run specific stock
python main.py --symbol RELIANCE.NS

# Run with profile
python main.py --profile day-trader

# Run continuously
python main.py
```

#### Systemd Service (Automatic)

```bash
# Install service
cd systemd
chmod +x install_service.sh
./install_service.sh

# Start service
sudo systemctl start stock-ai

# Check status
sudo systemctl status stock-ai

# View logs
journalctl -u stock-ai -f

# Stop service
sudo systemctl stop stock-ai
```

---

### Docker Installation

Docker provides the easiest cross-platform deployment with all dependencies managed.

#### Prerequisites

- Docker Engine 20.10+
- Docker Compose v2.0+
- Ollama installed on host OR use embedded Ollama container

#### Quick Start

```bash
cd /path/to/trading

# Build the image
docker-compose build

# Run with host Ollama (default)
docker-compose up -d

# Run with embedded Ollama container
docker-compose --profile with-ollama up -d
```

#### Docker Commands

```bash
# View logs
docker-compose logs -f stock-ai

# Stop
docker-compose down

# Rebuild after changes
docker-compose build --no-cache
docker-compose up -d

# Run single analysis
docker-compose run --rm stock-ai python main.py --once

# Run specific stock
docker-compose run --rm stock-ai python main.py --symbol TCS.NS

# Shell into container
docker-compose exec stock-ai bash
```

#### Production Deployment

```bash
# Use production configuration
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# View resource usage
docker stats stock-ai
```

#### Docker Environment Variables

Create `.env` file:

```env
# Notifications
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
EMAIL_RECIPIENT=your-email@gmail.com
TELEGRAM_BOT_TOKEN=your-bot-token
TELEGRAM_CHAT_ID=your-chat-id

# Ollama (if using host)
OLLAMA_HOST=http://host.docker.internal:11434

# Profile
STOCK_AI_PROFILE=default
```

#### Docker Volumes

Data persists in these volumes:

| Volume | Purpose |
|--------|---------|
| `./data` | SQLite database, CSV backups |
| `./models` | Trained LSTM models |
| `./logs` | Application logs |

---

## Configuration Profiles

Choose a profile based on your trading style:

### Available Profiles

| Profile | Use Case | Check Interval | Risk Level |
|---------|----------|----------------|------------|
| `default` | Balanced analysis | 60 sec | Medium |
| `conservative` | Blue-chip, low risk | 5 min | Low |
| `day-trader` | Intraday scalping | 15 sec | High |
| `long-term` | Weekly investing | 1 hour | Low |
| `sme-focused` | Small/mid-cap stocks | 2 min | High |
| `dividend` | Dividend stocks | 30 min | Low |

### Using Profiles

#### Command Line

```bash
# Use Python profile
python main.py --profile conservative

# Use YAML config file
python main.py --config configs/day-trader.yaml
```

#### Docker

```bash
# Environment variable
STOCK_AI_PROFILE=day-trader docker-compose up -d

# Or in .env file
echo "STOCK_AI_PROFILE=long-term" >> .env
docker-compose up -d
```

#### Systemd Service

Edit `/etc/systemd/system/stock-ai.service.d/override.conf`:

```ini
[Service]
Environment="STOCK_AI_PROFILE=conservative"
```

### Profile Details

#### Conservative Profile
Best for: Risk-averse investors focusing on blue-chip stocks

```yaml
watchlist:
  - RELIANCE.NS, TCS.NS, HDFCBANK.NS, INFY.NS, HINDUNILVR.NS
indicators:
  rsi_oversold: 25       # More conservative buy point
  rsi_overbought: 75     # More conservative sell point
ml:
  buy_threshold: 3.0     # Need 3% predicted gain
refresh_interval: 300    # 5 minute intervals
```

#### Day Trader Profile
Best for: Active traders looking for intraday opportunities

```yaml
watchlist:
  - TATAMOTORS.NS, SBIN.NS, ICICIBANK.NS, AXISBANK.NS
indicators:
  rsi_period: 7          # Faster RSI
  rsi_oversold: 35       # More sensitive
  rsi_overbought: 65
ml:
  buy_threshold: 0.5     # Small moves matter
refresh_interval: 15     # 15 seconds
```

#### Long-Term Profile
Best for: Value investors with weekly analysis

```yaml
watchlist:
  - INFY.NS, TCS.NS, WIPRO.NS, HCLTECH.NS
indicators:
  rsi_period: 21         # Longer period
  sma_short: 100         # Longer moving averages
  sma_long: 300
ml:
  buy_threshold: 5.0     # Significant moves only
refresh_interval: 3600   # Hourly checks
```

#### SME-Focused Profile
Best for: Small/mid-cap and PSU stock traders

```yaml
watchlist:
  - PFC.NS, RECLTD.NS, IRFC.NS, IRCTC.NS, NHPC.NS
indicators:
  rsi_oversold: 35       # Adjusted for volatility
  rsi_overbought: 65
ml:
  buy_threshold: 3.0
refresh_interval: 120    # 2 minutes
```

### Custom Profile

Create your own YAML config:

```yaml
# configs/my-profile.yaml
name: my-custom-profile

watchlist:
  stocks:
    - SYMBOL1.NS
    - SYMBOL2.NS

indicators:
  rsi_period: 14
  rsi_oversold: 30
  rsi_overbought: 70
  macd_fast: 12
  macd_slow: 26
  macd_signal: 9

ml:
  lstm_lookback: 60
  lstm_epochs: 50
  buy_threshold_percent: 2.0

notifications:
  email_enabled: true
  telegram_enabled: true

refresh_interval: 60
```

Use with:
```bash
python main.py --config configs/my-profile.yaml
```

---

## Usage

### Command Line Options

```bash
python main.py [OPTIONS]

Options:
  --once              Run single analysis cycle and exit
  --symbol SYMBOL     Analyze specific stock (e.g., RELIANCE.NS)
  --profile PROFILE   Use predefined profile (conservative, day-trader, etc.)
  --config FILE       Use YAML configuration file
  --train             Force LSTM model retraining
  --debug             Enable debug logging
  --help              Show help message
```

### Examples

```bash
# Quick test - single stock
python main.py --symbol RELIANCE.NS

# Full analysis with conservative profile
python main.py --profile conservative --once

# Day trading mode (continuous)
python main.py --profile day-trader

# Force model retraining
python main.py --train

# Debug mode
python main.py --debug --once
```

## Configuration

### Watchlist Stocks

Edit `stock_ai/config.py` to modify the stock watchlist:

```python
@dataclass
class WatchlistConfig:
    stocks: List[str] = field(default_factory=lambda: [
        "RELIANCE.NS",   # Reliance Industries
        "TCS.NS",        # TCS
        "HDFCBANK.NS",   # HDFC Bank
        # Add more with .NS suffix for NSE
    ])
```

### Notifications

#### Email (Gmail)

1. Enable 2FA on your Gmail account
2. Generate an App Password: Google Account → Security → App Passwords
3. Set environment variables:

```bash
export SMTP_USERNAME="your-email@gmail.com"
export SMTP_PASSWORD="your-app-password"
export EMAIL_RECIPIENT="your-email@gmail.com"
```

Or edit `.env` file after running install script.

#### Telegram

1. Create a bot via [@BotFather](https://t.me/BotFather)
2. Get your chat ID via [@userinfobot](https://t.me/userinfobot)
3. Set environment variables:

```bash
export TELEGRAM_BOT_TOKEN="your-bot-token"
export TELEGRAM_CHAT_ID="your-chat-id"
```

### Technical Indicator Settings

```python
@dataclass
class IndicatorConfig:
    rsi_period: int = 14
    rsi_oversold: float = 30.0   # RSI below this = Buy signal
    rsi_overbought: float = 70.0  # RSI above this = Sell signal
    
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    
    sma_short: int = 50   # For Golden/Death Cross
    sma_long: int = 200
```

### ML Model Settings

```python
@dataclass
class MLConfig:
    lstm_lookback: int = 60      # Days of history for prediction
    lstm_epochs: int = 50        # Training epochs
    buy_threshold_percent: float = 2.0  # >2% predicted gain = Buy
    retrain_interval_days: int = 7      # Retrain weekly
```

## Continuous Deployment (systemd)

### Automatic Installation

```bash
cd systemd
chmod +x install_service.sh
./install_service.sh
```

### Manual Installation

```bash
# Copy service file
sudo cp systemd/stock-ai@.service /etc/systemd/system/

# Create log directory
sudo mkdir -p /var/log/stock-ai
sudo chown $USER:$USER /var/log/stock-ai

# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable stock-ai@$USER
sudo systemctl start stock-ai@$USER
```

### Service Commands

```bash
# Start service
sudo systemctl start stock-ai

# Stop service
sudo systemctl stop stock-ai

# Check status
sudo systemctl status stock-ai

# View logs
tail -f /var/log/stock-ai/stdout.log
journalctl -u stock-ai -f

# Restart service
sudo systemctl restart stock-ai
```

## Usage Examples

### Single Stock Analysis

```bash
python main.py --symbol RELIANCE.NS
```

Output:
```
============================================================
Analysis for RELIANCE.NS
============================================================

Current Price: ₹2500.00 (+0.80%)

Technical Signals:
  Short-term: BUY
  Long-term: BUY

ML Predictions:
  1-day: ₹2550.00 (+2.00%)
  30-day: ₹2650.00 (+6.00%)

LLM Recommendation:
  Short-term: BUY (HIGH)
  Long-term: BUY (MEDIUM)

  Reasons:
    • RSI at 35.5 indicates near oversold condition
    • MACD bullish crossover detected
    • Price above 200 SMA showing uptrend
============================================================
```

### Batch Analysis

```bash
python main.py --once
```

### Continuous Monitoring

```bash
# Run in terminal
python main.py

# Or as background service
sudo systemctl start stock-ai
```

## Data Storage

All data is stored locally in SQLite:

```
stock_ai/data/
├── stock_ai.db          # Main database
└── csv_backup/          # CSV exports

stock_ai/models/
├── RELIANCE_NS_model.keras   # Trained LSTM models
├── RELIANCE_NS_scaler.pkl    # Data scalers
└── RELIANCE_NS_meta.pkl      # Model metadata
```

### Database Tables

| Table | Purpose |
|-------|---------|
| `price_data` | Historical OHLCV data |
| `alerts` | Alert history |
| `analysis_results` | Cached analysis results |
| `model_metadata` | ML model training info |
| `realtime_quotes` | Quote cache |

## API Reference

### Technical Indicators

```python
from stock_ai.indicators import TechnicalIndicators, analyze_stock

# Calculate all indicators
ti = TechnicalIndicators(df, "RELIANCE.NS")
result = ti.get_signals()

print(result.overall_short_term)  # Signal.BUY
print(result.overall_long_term)   # Signal.HOLD
```

### ML Predictions

```python
from stock_ai.ml_model import StockPredictor

predictor = StockPredictor("RELIANCE.NS")

# Train model
predictor.train(historical_df)

# Get predictions
prediction = predictor.predict(recent_df)
print(f"1-day prediction: ₹{prediction.short_term_predicted_price}")
```

### LLM Analysis

```python
from stock_ai.llm_analyzer import LLMAnalyzer

analyzer = LLMAnalyzer()
suggestion = analyzer.analyze(
    symbol="RELIANCE.NS",
    analysis=technical_result,
    prediction=ml_result
)

print(suggestion.short_term_action)  # "BUY"
print(suggestion.get_alert_message())
```

### Notifications

```python
from stock_ai.notifications import NotificationManager

notifier = NotificationManager()
notifier.send_buy_alert("RELIANCE.NS", "Strong buy signal detected")
```

## Signal Logic

### Buy Signals

1. **RSI Oversold**: RSI < 30
2. **MACD Bullish Crossover**: MACD crosses above signal line
3. **Golden Cross**: 50 SMA crosses above 200 SMA
4. **Price at Lower Bollinger Band**: Potential bounce
5. **ML Prediction**: >2% gain predicted

### Sell Signals

1. **RSI Overbought**: RSI > 70
2. **MACD Bearish Crossover**: MACD crosses below signal line
3. **Death Cross**: 50 SMA crosses below 200 SMA
4. **Price at Upper Bollinger Band**: Potential pullback
5. **ML Prediction**: >2% loss predicted

### Alert Priority

| Priority | Condition |
|----------|-----------|
| URGENT | Strong buy/sell with ML confirmation |
| HIGH | Strong signal or >5% price move |
| NORMAL | Regular buy/sell signal |
| LOW | Info alerts, daily summary |

## Market Hours

The tool operates based on Indian market hours:

- **Market Open**: 9:15 AM IST
- **Market Close**: 3:30 PM IST
- **Trading Days**: Monday - Friday

During market hours:
- Data refreshed every 60 seconds
- Real-time analysis and alerts

Outside market hours:
- Hourly maintenance checks
- Daily summary at 4:00 PM IST

## Troubleshooting

### General Issues

#### Ollama Not Available

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama
ollama serve

# Check model is pulled
ollama list
```

#### No Data for Stock

```bash
# Test yfinance directly
python -c "import yfinance as yf; print(yf.Ticker('RELIANCE.NS').history(period='5d'))"
```

#### Permission Denied (Ubuntu)

```bash
# Fix log directory permissions
sudo chown -R $USER:$USER /var/log/stock-ai

# Fix data directory permissions
chmod -R 755 stock_ai/data
chmod -R 755 stock_ai/models
```

### Windows-Specific Issues

#### Python Not Found

```powershell
# Check Python is in PATH
where python

# If not found, add to PATH manually or reinstall Python
# Check "Add Python to PATH" during installation
```

#### PowerShell Script Execution Blocked

```powershell
# Run as Administrator
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Or bypass for single script
powershell -ExecutionPolicy Bypass -File .\scripts\install_windows.bat
```

#### Ollama Connection Refused

```powershell
# Check Ollama is running
tasklist | findstr ollama

# Start Ollama (opens in background)
Start-Process ollama -ArgumentList "serve" -WindowStyle Hidden
```

#### Task Scheduler Not Running

```powershell
# Check task exists
schtasks /query /tn "StockAI Trading Tool"

# Run task manually
schtasks /run /tn "StockAI Trading Tool"

# Check Task Scheduler service
Get-Service Schedule | Start-Service
```

### Ubuntu-Specific Issues

#### Systemd Service Failed

```bash
# Check service status
sudo systemctl status stock-ai

# View detailed logs
journalctl -u stock-ai -e --no-pager

# Reset service
sudo systemctl reset-failed stock-ai
sudo systemctl start stock-ai
```

#### Python Version Issues (Ubuntu 24.04)

```bash
# Ubuntu 24.04 may have Python 3.12
python3 --version

# If TensorFlow has issues, use virtual environment with 3.11
sudo apt install python3.11 python3.11-venv
python3.11 -m venv venv
```

### Docker-Specific Issues

#### Container Not Starting

```bash
# Check logs
docker-compose logs stock-ai

# Check container status
docker ps -a

# Rebuild from scratch
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d
```

#### Ollama Connection from Container

```bash
# If using host Ollama, ensure correct URL
# Linux
OLLAMA_HOST=http://host.docker.internal:11434

# Or use Ollama container
docker-compose --profile with-ollama up -d
```

#### Volume Permission Denied

```bash
# Fix ownership
sudo chown -R 1000:1000 ./data ./models ./logs

# Or recreate volumes
docker-compose down -v
docker-compose up -d
```

#### Out of Memory

```bash
# Check container memory
docker stats stock-ai

# Increase in docker-compose.yml
# deploy:
#   resources:
#     limits:
#       memory: 4G
```

### High Memory Usage

```bash
# Check TensorFlow memory
export TF_FORCE_GPU_ALLOW_GROWTH=true

# Use CPU-only TensorFlow
pip uninstall tensorflow
pip install tensorflow-cpu
```

## Limitations

- **Not Financial Advice**: This tool is for educational and personal use only
- **No Guaranteed Returns**: Past performance doesn't guarantee future results
- **Data Delays**: yfinance data may have slight delays (not suitable for high-frequency trading)
- **LLM Accuracy**: Local LLM suggestions should be validated with research
- **Market Risks**: Stock markets are inherently risky

---

## 🚀 Easy Mode

The simplest way to use the tool. One command, complete analysis.

```bash
python easy.py                    # Analyze default watchlist
python easy.py RELIANCE.NS        # Analyze single stock
python easy.py TCS.NS INFY.NS     # Analyze multiple stocks
python easy.py --backtest         # Run backtest
python easy.py --portfolio        # Show portfolio
python easy.py --news             # Show market news
```

Easy mode provides:
- Current price and change
- Technical indicators (RSI, MACD, Moving Averages)
- Volume analysis with confirmation
- News sentiment
- Overall BUY/HOLD/SELL signal
- Position sizing recommendations

---

## 📊 Backtesting

Validate your signals against historical data before risking real money.

### Quick Backtest

```python
from stock_ai.backtester import quick_backtest

# Run backtest on 1 year of data
result = quick_backtest("RELIANCE.NS", "1y")
print(result.summary())
```

### Output Example

```
╔══════════════════════════════════════════════════════════╗
║  BACKTEST RESULTS: RELIANCE.NS                           ║
╠══════════════════════════════════════════════════════════╣
║  Period: 2025-02-06 to 2026-02-06                        ║
╠══════════════════════════════════════════════════════════╣
║  Initial Capital:  ₹  100,000.00                         ║
║  Final Capital:    ₹  112,350.00                         ║
║  Total Return:         +12.35%                           ║
╠══════════════════════════════════════════════════════════╣
║  Total Trades:             12                            ║
║  Winning:                   8                            ║
║  Losing:                    4                            ║
║  Win Rate:              66.7%                            ║
╠══════════════════════════════════════════════════════════╣
║  Buy & Hold:           +15.20%                           ║
║  Strategy vs B&H:       -2.85%                           ║
╚══════════════════════════════════════════════════════════╝
```

### Custom Backtest

```python
from stock_ai.backtester import SimpleBacktester

backtester = SimpleBacktester(
    initial_capital=500000,
    stop_loss_percent=5.0,
    take_profit_percent=10.0
)

# Your DataFrame with 'Close' and 'signal' columns
result = backtester.run(df, "RELIANCE.NS")
```

---

## 📈 Volume Analysis

**No signal is valid without volume confirmation.**

```python
from stock_ai.volume import analyze_volume, check_volume_confirmation

# Get volume analysis
analysis = analyze_volume(df, "RELIANCE.NS")
print(analysis.message)
# 🚀 Volume spike (2.3x avg) with price UP +1.5% - BULLISH

# Check if volume confirms a signal
confirmed, reason = check_volume_confirmation(df, "BUY")
print(reason)
# ✅ BUY confirmed: Above average volume (1.8x) - Signal confirmed
```

### Volume Signals

| Signal | Meaning |
|--------|---------|
| `SPIKE_UP` | High volume + price up = Strong buying |
| `SPIKE_DOWN` | High volume + price down = Strong selling |
| `DRY_UP` | Very low volume = Low conviction, avoid |
| `ABOVE_AVERAGE` | Good volume = Signal is valid |
| `BELOW_AVERAGE` | Weak volume = Caution advised |

---

## 📰 News Sentiment

Track market news and sentiment for your stocks.

```python
from stock_ai.news import get_market_news, get_sentiment_signal

# Get market news
news = get_market_news(limit_per_source=5)
print(news.summary_text())

# Get news for specific stock
reliance_news = get_market_news("RELIANCE.NS")
print(reliance_news.summary_text())

# Quick sentiment check
signal, reason = get_sentiment_signal("RELIANCE.NS")
print(f"{signal}: {reason}")
# BULLISH: Positive news sentiment (3 bullish articles)
```

### News Sources

- Moneycontrol
- Economic Times
- Livemint
- Business Standard

---

## 💼 Portfolio Tracking

Track your holdings and calculate P&L.

### Add Holdings

```python
from stock_ai.portfolio import Portfolio, quick_buy, quick_sell

# Quick functions
quick_buy("RELIANCE.NS", 10, 2500.00)
# ✅ Bought 10 RELIANCE.NS @ ₹2500.00 = ₹25,000.00

quick_sell("RELIANCE.NS", 5, 2650.00)
# ✅ Sold 5 RELIANCE.NS @ ₹2650.00 = ₹13,250.00
```

### View Portfolio

```python
from stock_ai.portfolio import show_portfolio

show_portfolio()
```

Output:
```
╔══════════════════════════════════════════════════════════╗
║               📊 PORTFOLIO SUMMARY                       ║
╠══════════════════════════════════════════════════════════╣
║  Total Invested:    ₹      125,000.00                    ║
║  Current Value:     ₹      138,500.00                    ║
║  Profit/Loss:       ₹      +13,500.00 (+10.80%)          ║
╠══════════════════════════════════════════════════════════╣
║  Holdings: 5   | Profit: 4   | Loss: 1                   ║
║  Best:  RELIANCE.NS    +15.20%                           ║
║  Worst: TCS.NS         -2.30%                            ║
╚══════════════════════════════════════════════════════════╝
```

---

## 🎯 Risk Management

Protect your capital with proper position sizing.

### Calculate Position Size

```python
from stock_ai.risk import calculate_position, RiskManager, RiskLevel

# Quick calculation (₹1,00,000 portfolio)
pos = calculate_position("RELIANCE.NS", 2500, portfolio_value=100000)
print(pos.summary())
```

Output:
```
🎯 POSITION SIZE: RELIANCE.NS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Price: ₹2,500.00

📊 Recommended Position:
   Shares: 4
   Investment: ₹10,000.00
   Portfolio %: 10.0%

🛡️ Risk Management:
   Stop-Loss: ₹2,325.00 (7.0%)
   Take-Profit: ₹2,875.00 (+15.0%)
   
   Max Loss: ₹700.00
   Max Profit: ₹1,500.00
   Risk:Reward = 1:2.1
```

### Risk Levels

| Level | Max Position | Stop-Loss | Take-Profit |
|-------|-------------|-----------|-------------|
| Conservative | 5% | 5% | 10% |
| Moderate | 10% | 7% | 15% |
| Aggressive | 20% | 10% | 25% |

### Check Exit Conditions

```python
from stock_ai.risk import RiskManager

rm = RiskManager(portfolio_value=500000)

# Check if position should be exited
should_exit, action, reason = rm.should_exit(
    entry_price=2500,
    current_price=2350
)
print(f"{action}: {reason}")
# SELL: 🛑 STOP-LOSS triggered: -6.00% loss
```

---

## Future Enhancements

- [x] ~~Backtesting framework~~ ✅
- [x] ~~Portfolio tracking~~ ✅
- [x] ~~Volume analysis~~ ✅
- [x] ~~News sentiment~~ ✅
- [x] ~~Risk management~~ ✅
- [ ] Options analysis
- [ ] Web dashboard
- [ ] Mobile app notifications

## License

MIT License - Use at your own risk.

## Disclaimer

This software is for educational and personal use only. It does not constitute financial advice. Always do your own research and consult with a qualified financial advisor before making investment decisions. The authors are not responsible for any financial losses incurred from using this tool.

---

**Made with ❤️ for Indian stock market enthusiasts**
