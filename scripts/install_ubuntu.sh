#!/bin/bash
# =============================================================================
# Stock AI Trading Tool - Ubuntu Installation Script
# =============================================================================
# Supports Ubuntu 22.04 LTS and Ubuntu 24.04 LTS
#
# Usage:
#   chmod +x install_ubuntu.sh
#   ./install_ubuntu.sh
#
# Options:
#   --with-docker    Install Docker and set up containerized deployment
#   --with-gpu       Install GPU support (NVIDIA)
# =============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Parse arguments
WITH_DOCKER=false
WITH_GPU=false

for arg in "$@"; do
    case $arg in
        --with-docker)
            WITH_DOCKER=true
            ;;
        --with-gpu)
            WITH_GPU=true
            ;;
    esac
done

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Stock AI Trading Tool - Ubuntu Setup${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Detect Ubuntu version
if [ -f /etc/os-release ]; then
    . /etc/os-release
    UBUNTU_VERSION=$VERSION_ID
    echo -e "${GREEN}Detected: $PRETTY_NAME${NC}"
else
    echo -e "${YELLOW}Warning: Could not detect Ubuntu version${NC}"
    UBUNTU_VERSION="22.04"
fi
echo ""

# =============================================================================
# System Dependencies
# =============================================================================
echo -e "${YELLOW}Installing system dependencies...${NC}"
sudo apt-get update
sudo apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    python3-dev \
    build-essential \
    curl \
    wget \
    git \
    sqlite3

# Check Python version
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo -e "${GREEN}Python version: $PYTHON_VERSION${NC}"
echo ""

# =============================================================================
# Virtual Environment
# =============================================================================
echo -e "${YELLOW}Setting up Python virtual environment...${NC}"
cd "$PROJECT_DIR"

if [ -d "venv" ]; then
    echo "Virtual environment already exists"
else
    python3 -m venv venv
fi

source venv/bin/activate
pip install --upgrade pip
echo -e "${GREEN}Virtual environment activated${NC}"
echo ""

# =============================================================================
# Python Dependencies
# =============================================================================
echo -e "${YELLOW}Installing Python dependencies...${NC}"

if [ "$WITH_GPU" = true ]; then
    echo "Installing with GPU support..."
    pip install -r requirements.txt
else
    echo "Installing CPU-only version..."
    # Create a temporary requirements file with CPU-only TensorFlow
    sed 's/tensorflow>=/tensorflow-cpu>=/' requirements.txt > /tmp/requirements-cpu.txt
    pip install -r /tmp/requirements-cpu.txt
    rm /tmp/requirements-cpu.txt
fi
echo -e "${GREEN}Dependencies installed${NC}"
echo ""

# =============================================================================
# Create Directories
# =============================================================================
echo -e "${YELLOW}Creating data directories...${NC}"
mkdir -p "$PROJECT_DIR/stock_ai/data"
mkdir -p "$PROJECT_DIR/stock_ai/models"
mkdir -p "$PROJECT_DIR/stock_ai/data/csv_backup"
mkdir -p "$PROJECT_DIR/logs"
sudo mkdir -p /var/log/stock-ai
sudo chown $USER:$USER /var/log/stock-ai
echo -e "${GREEN}Directories created${NC}"
echo ""

# =============================================================================
# Environment File
# =============================================================================
if [ ! -f "$PROJECT_DIR/.env" ]; then
    echo -e "${YELLOW}Creating .env file from template...${NC}"
    cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
    chmod 600 "$PROJECT_DIR/.env"
    echo -e "${GREEN}.env file created - edit with your credentials${NC}"
fi
echo ""

# =============================================================================
# Ollama Installation
# =============================================================================
echo -e "${YELLOW}Installing Ollama...${NC}"

if command -v ollama &> /dev/null; then
    echo "Ollama already installed"
else
    curl -fsSL https://ollama.com/install.sh | sh
fi

# Start Ollama service
echo "Starting Ollama service..."
if systemctl is-active --quiet ollama; then
    echo "Ollama service already running"
else
    sudo systemctl enable ollama
    sudo systemctl start ollama
    sleep 5
fi

# Pull model
echo "Pulling Llama3 model (this may take a while)..."
ollama pull llama3 || echo -e "${YELLOW}Model pull failed - you can retry later: ollama pull llama3${NC}"
echo -e "${GREEN}Ollama setup complete${NC}"
echo ""

# =============================================================================
# Docker Installation (Optional)
# =============================================================================
if [ "$WITH_DOCKER" = true ]; then
    echo -e "${YELLOW}Installing Docker...${NC}"
    
    if command -v docker &> /dev/null; then
        echo "Docker already installed"
    else
        # Install Docker
        sudo apt-get install -y ca-certificates curl gnupg
        sudo install -m 0755 -d /etc/apt/keyrings
        curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
        sudo chmod a+r /etc/apt/keyrings/docker.gpg
        
        echo \
          "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
          $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
          sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
        
        sudo apt-get update
        sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
        
        # Add user to docker group
        sudo usermod -aG docker $USER
        echo -e "${GREEN}Docker installed - log out and back in to use without sudo${NC}"
    fi
    echo ""
fi

# =============================================================================
# Systemd Service Installation
# =============================================================================
echo -e "${YELLOW}Setting up systemd service...${NC}"
cd "$PROJECT_DIR/systemd"
chmod +x install_service.sh
./install_service.sh
echo ""

# =============================================================================
# Test Installation
# =============================================================================
echo -e "${YELLOW}Testing installation...${NC}"
cd "$PROJECT_DIR"
source venv/bin/activate
python -c "from stock_ai.config import CONFIG; print('Import test: OK')"
echo -e "${GREEN}Installation test passed${NC}"
echo ""

# =============================================================================
# Summary
# =============================================================================
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}INSTALLATION COMPLETE!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "Quick Start Commands:"
echo -e "  ${BLUE}cd $PROJECT_DIR${NC}"
echo -e "  ${BLUE}source venv/bin/activate${NC}"
echo -e "  ${BLUE}python main.py --once${NC}        # Run once"
echo -e "  ${BLUE}python main.py --symbol RELIANCE.NS${NC}  # Single stock"
echo ""
echo -e "Systemd Service Commands:"
echo -e "  ${BLUE}sudo systemctl start stock-ai${NC}    # Start service"
echo -e "  ${BLUE}sudo systemctl status stock-ai${NC}   # Check status"
echo -e "  ${BLUE}sudo systemctl stop stock-ai${NC}     # Stop service"
echo -e "  ${BLUE}journalctl -u stock-ai -f${NC}        # View logs"
echo ""

if [ "$WITH_DOCKER" = true ]; then
    echo -e "Docker Commands:"
    echo -e "  ${BLUE}docker-compose up -d${NC}             # Start with Docker"
    echo -e "  ${BLUE}docker-compose logs -f stock-ai${NC}  # View logs"
    echo -e "  ${BLUE}docker-compose down${NC}              # Stop"
    echo ""
fi

echo -e "${YELLOW}Don't forget to:${NC}"
echo -e "  1. Edit ${BLUE}.env${NC} file with your notification credentials"
echo -e "  2. Customize ${BLUE}stock_ai/config.py${NC} for your watchlist"
echo -e "  3. Run ${BLUE}ollama pull llama3${NC} if model download failed"
echo ""
