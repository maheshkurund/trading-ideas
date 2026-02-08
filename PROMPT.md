# Prompt to Generate This Trading Tool

Use this prompt to recreate or explain this project:

---

```
Create a personal AI stock trading analysis tool for Indian markets (NSE/BSE) using Python with the following requirements:

### Core Requirements:
1. **Free APIs only** - Use yfinance for stock data, no paid services
2. **Technical Analysis** - RSI, MACD, SMA (50/200), EMA, Bollinger Bands, volume analysis
3. **LSTM Predictions** - Use TensorFlow/Keras for price predictions with 60-day lookback
4. **Local LLM Integration** - Use Ollama with Llama3 for RAG-based analysis (not training, just analysis)
5. **Notifications** - Desktop alerts when signals are generated
6. **SQLite Database** - Store price history, alerts, and portfolio data locally

### Project Structure:
- `stock_ai/` package with modules:
  - `config.py` - Configuration dataclasses
  - `data_fetcher.py` - NSE API + yfinance fallback
  - `indicators.py` - Technical indicators class
  - `ml_model.py` - LSTM model for predictions
  - `llm_analyzer.py` - Ollama integration for analysis
  - `notifications.py` - Desktop notifications
  - `database.py` - SQLite operations
  - `backtester.py` - Validate strategies against historical data
  - `volume.py` - Volume analysis (OBV, volume spikes)
  - `news.py` - RSS news sentiment analysis
  - `portfolio.py` - Holdings tracking with P&L
  - `risk.py` - Position sizing, stop-loss, take-profit
- `main.py` - Main orchestrator with market hours logic (9:15 AM - 3:30 PM IST)
- `easy.py` - Simple one-command interface for quick analysis

### Features for easy.py (simplified interface):
- One command to analyze any stock: `python easy.py RELIANCE.NS`
- Show current price with change percentage
- Technical indicators with visual signals (🟢/🔴/⚪)
- Volume analysis with spike detection
- News sentiment from RSS feeds
- Overall BUY/SELL/HOLD signal with scoring
- Position sizing for ₹1,00,000 portfolio
- Stop-loss and take-profit levels
- **Estimated profit projections for 3, 6, 12, 24, 36 months** based on historical annualized returns
- Backtest mode: `python easy.py --backtest RELIANCE.NS`

### Docker Support:
- Multi-stage Dockerfile with Python 3.11
- docker-compose.yml with volume mounts for data persistence
- Non-root user for security
- Environment variables for Ollama host

### Configuration Profiles:
Create different trading profiles in `configs/profiles.py`:
- Conservative (low risk)
- Day Trader (short-term, tight stops)
- Long-term Investor (wide stops, fewer trades)
- SME/Small Cap focused

### Platform Scripts:
- Windows batch files for setup and run
- Ubuntu shell scripts for setup and run
- README with installation instructions

### Technical Details:
- Use lowercase column names throughout (close, volume, rsi, macd, etc.)
- Normalize yfinance data columns to lowercase for consistency
- Handle timezone-aware datetime from yfinance
- Default watchlist: RELIANCE.NS, TCS.NS, INFY.NS, HDFCBANK.NS, ICICIBANK.NS

### Output Format:
The tool should provide clear, emoji-enhanced console output with:
- Price information with change percentages
- Technical signals with interpretation
- Risk management recommendations
- Profit projections with disclaimer

Make the code production-ready with proper error handling, logging, and documentation.
```

---

## Key Technologies Used

| Component | Technology |
|-----------|------------|
| Language | Python 3.8+ |
| Stock Data | yfinance |
| ML/Predictions | TensorFlow/Keras (LSTM) |
| Local LLM | Ollama (Llama3) |
| Database | SQLite |
| Container | Docker |
| Technical Analysis | pandas, numpy |

## Quick Start

```bash
# Simple analysis
python easy.py RELIANCE.NS

# With backtest
python easy.py --backtest RELIANCE.NS

# Full monitoring mode
python main.py
```

## Default Investment Periods

| Context | Period |
|---------|--------|
| Quick Analysis | 6 months |
| Historical Data | 2 years |
| Backtesting | 1 year |
| LSTM Training | 60-day lookback |

## Profit Projections

The tool calculates estimated returns for:
- 3 months
- 6 months
- 12 months (1 year)
- 24 months (2 years)
- 36 months (3 years)

Based on historical annualized returns using compound growth formula.
