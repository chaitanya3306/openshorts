#!/bin/bash
# ============================================================
# OpenShorts WSL/Linux Setup (with GPU support)
# Run this inside WSL2 (Ubuntu) after installing Docker
# ============================================================

set -e

echo "============================================================"
echo "🚀 OpenShorts WSL/Linux Setup"
echo "============================================================"

# Check if running in WSL
if grep -qi microsoft /proc/version 2>/dev/null; then
    echo "✅ Running in WSL"
else
    echo "ℹ️  Not running in WSL (native Linux)"
fi

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found. Install with:"
    echo "   curl -fsSL https://get.docker.com | sh"
    echo "   sudo usermod -aG docker $USER"
    echo "   newgrp docker"
    exit 1
fi
echo "✅ Docker found: $(docker --version)"

# Check nvidia-container-toolkit
if ! docker run --rm --gpus all nvidia/cuda:12.4-base nvidia-smi &> /dev/null; then
    echo "⚠️  GPU not accessible in Docker. Installing nvidia-container-toolkit..."

    # Add NVIDIA container toolkit repository
    curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
    curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
        sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
        sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list

    sudo apt-get update
    sudo apt-get install -y nvidia-container-toolkit
    sudo nvidia-ctk runtime configure --runtime=docker
    sudo systemctl restart docker

    echo "✅ nvidia-container-toolkit installed and Docker restarted"
    echo "   Please re-run this script to verify GPU access"
    exit 0
else
    echo "✅ GPU accessible in Docker"
    docker run --rm --gpus all nvidia/cuda:12.4-base nvidia-smi --query-gpu=name,memory.total --format=csv
fi

# Check .env
if [ ! -f .env ]; then
    echo ""
    echo "📝 Creating .env from .env.example..."
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANT: Edit .env and add your GEMINI_API_KEY"
    echo "   Get it from: https://aistudio.google.com/apikey"
    echo ""
    read -p "Press Enter to open .env in nano..."
    nano .env
fi

# Build and start
echo ""
echo "🏗️  Building Docker images..."
docker compose build

echo ""
echo "🚀 Starting OpenShorts..."
docker compose up -d

echo ""
echo "============================================================"
echo "✅ OpenShorts is starting!"
echo "============================================================"
echo ""
echo "📊 Dashboard: http://localhost:5175"
echo "🔧 API:       http://localhost:8000"
echo "📖 API Docs:  http://localhost:8000/docs"
echo ""
echo "📝 To view logs: docker compose logs -f backend"
echo "🛑 To stop:      docker compose down"
echo ""