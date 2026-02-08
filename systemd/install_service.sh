#!/bin/bash
# =============================================================================
# Stock AI Trading Tool - Installation Script
# =============================================================================
# This script installs the Stock AI Trading Tool as a systemd service.
#
# Usage:
#   chmod +x install_service.sh
#   ./install_service.sh
#
# Prerequisites:
#   - Python 3.8+
#   - pip
#   - sudo access (for systemd service installation)
# =============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
USER=$(whoami)

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Stock AI Trading Tool - Installation${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Check Python version
echo -e "${YELLOW}Checking Python version...${NC}"
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 8 ]); then
    echo -e "${RED}Error: Python 3.8+ is required. Found: $PYTHON_VERSION${NC}"
    exit 1
fi
echo -e "${GREEN}Python $PYTHON_VERSION found${NC}"

# Create virtual environment if it doesn't exist
VENV_DIR="$PROJECT_DIR/venv"
if [ ! -d "$VENV_DIR" ]; then
    echo -e "${YELLOW}Creating virtual environment...${NC}"
    python3 -m venv "$VENV_DIR"
    echo -e "${GREEN}Virtual environment created${NC}"
else
    echo -e "${GREEN}Virtual environment already exists${NC}"
fi

# Activate virtual environment and install dependencies
echo -e "${YELLOW}Installing dependencies...${NC}"
source "$VENV_DIR/bin/activate"
pip install --upgrade pip
pip install -r "$PROJECT_DIR/requirements.txt"
echo -e "${GREEN}Dependencies installed${NC}"

# Create log directory
echo -e "${YELLOW}Creating log directory...${NC}"
sudo mkdir -p /var/log/stock-ai
sudo chown $USER:$USER /var/log/stock-ai
echo -e "${GREEN}Log directory created${NC}"

# Create data directories
echo -e "${YELLOW}Creating data directories...${NC}"
mkdir -p "$PROJECT_DIR/stock_ai/data"
mkdir -p "$PROJECT_DIR/stock_ai/models"
mkdir -p "$PROJECT_DIR/stock_ai/data/csv_backup"
echo -e "${GREEN}Data directories created${NC}"

# Copy and configure systemd service
echo -e "${YELLOW}Installing systemd service...${NC}"

# Create a customized service file
SERVICE_FILE="/etc/systemd/system/stock-ai.service"
sudo tee "$SERVICE_FILE" > /dev/null << EOF
[Unit]
Description=Stock AI Trading Tool - Personal AI-powered stock analysis
Documentation=file://$PROJECT_DIR/README.md
After=network.target
Wants=network-online.target

[Service]
Type=simple
User=$USER
Group=$USER

# Working directory
WorkingDirectory=$PROJECT_DIR

# Use virtual environment Python
ExecStart=$VENV_DIR/bin/python $PROJECT_DIR/main.py

# Restart on failure
Restart=always
RestartSec=60

# Environment file for secrets (create this file with your credentials)
EnvironmentFile=-$PROJECT_DIR/.env

# Logging
StandardOutput=append:/var/log/stock-ai/stdout.log
StandardError=append:/var/log/stock-ai/stderr.log

# Resource limits
MemoryMax=2G
CPUQuota=50%

[Install]
WantedBy=multi-user.target
EOF

echo -e "${GREEN}Service file created${NC}"

# Create environment file template
ENV_FILE="$PROJECT_DIR/.env"
if [ ! -f "$ENV_FILE" ]; then
    echo -e "${YELLOW}Creating environment file template...${NC}"
    cat > "$ENV_FILE" << EOF
# Stock AI Trading Tool - Environment Configuration
# Uncomment and fill in your credentials

# Email Notifications (Gmail example)
# SMTP_USERNAME=your-email@gmail.com
# SMTP_PASSWORD=your-app-password
# EMAIL_RECIPIENT=your-email@gmail.com

# Telegram Notifications
# TELEGRAM_BOT_TOKEN=your-bot-token
# TELEGRAM_CHAT_ID=your-chat-id
EOF
    chmod 600 "$ENV_FILE"
    echo -e "${GREEN}Environment file created at $ENV_FILE${NC}"
    echo -e "${YELLOW}Edit this file to configure notifications${NC}"
fi

# Reload systemd
sudo systemctl daemon-reload

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Installation Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "Commands:"
echo -e "  ${BLUE}Start service:${NC}    sudo systemctl start stock-ai"
echo -e "  ${BLUE}Stop service:${NC}     sudo systemctl stop stock-ai"
echo -e "  ${BLUE}Enable on boot:${NC}   sudo systemctl enable stock-ai"
echo -e "  ${BLUE}Check status:${NC}     sudo systemctl status stock-ai"
echo -e "  ${BLUE}View logs:${NC}        tail -f /var/log/stock-ai/stdout.log"
echo ""
echo -e "Manual run (for testing):"
echo -e "  ${BLUE}source $VENV_DIR/bin/activate${NC}"
echo -e "  ${BLUE}python main.py --once${NC}"
echo ""
echo -e "${YELLOW}Don't forget to:${NC}"
echo -e "  1. Configure notifications in $ENV_FILE"
echo -e "  2. Install Ollama for LLM analysis: curl -fsSL https://ollama.com/install.sh | sh"
echo -e "  3. Pull LLM model: ollama pull llama3"
echo ""
