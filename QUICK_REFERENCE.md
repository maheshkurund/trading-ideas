# Stock AI Trading Tool - Quick Reference Card

## 🖥️ Windows 11

### Installation
```powershell
.\scripts\install_windows.bat
```

### Run
```powershell
.\scripts\run_windows.bat
# OR
.\venv\Scripts\activate
python main.py --once
```

### Auto-Start (Task Scheduler)
```powershell
# Run as Admin
.\scripts\setup_task_scheduler.bat
```

---

## 🐧 Ubuntu 22/24

### Installation
```bash
chmod +x scripts/install_ubuntu.sh
./scripts/install_ubuntu.sh
```

### Run
```bash
source venv/bin/activate
python main.py --once
```

### Auto-Start (systemd)
```bash
sudo systemctl start stock-ai
sudo systemctl enable stock-ai
```

---

## 🐳 Docker

### Basic
```bash
docker-compose build
docker-compose up -d
docker-compose logs -f stock-ai
docker-compose down
```

### With Built-in Ollama
```bash
docker-compose --profile with-ollama up -d
```

### Production
```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

---

## 📊 Profiles

| Command | Description |
|---------|-------------|
| `--profile conservative` | Blue-chip, low risk |
| `--profile day-trader` | Fast intraday |
| `--profile long-term` | Weekly investing |
| `--profile sme-focused` | Small/mid-cap |

---

## 🔧 Common Commands

```bash
# Single analysis
python main.py --once

# Specific stock
python main.py --symbol RELIANCE.NS

# With profile
python main.py --profile conservative

# Force train
python main.py --train

# Debug mode
python main.py --debug
```

---

## 📱 Notifications Setup

### Gmail (App Password Required)
```bash
export SMTP_USERNAME="email@gmail.com"
export SMTP_PASSWORD="app-password"
export EMAIL_RECIPIENT="email@gmail.com"
```

### Telegram
```bash
export TELEGRAM_BOT_TOKEN="bot-token"
export TELEGRAM_CHAT_ID="chat-id"
```

---

## 🩺 Health Checks

```bash
# Check Ollama
curl http://localhost:11434/api/tags

# Test stock data
python -c "import yfinance as yf; print(yf.Ticker('RELIANCE.NS').info)"

# Check service (Ubuntu)
sudo systemctl status stock-ai

# Check Docker
docker-compose ps
docker-compose logs stock-ai
```
