#!/bin/bash
set -euo pipefail

echo "🚀 Setting up OpenShorts in GitHub Codespaces..."

# 1. System dependencies
apt-get update -qq && apt-get install -y -qq \
    ffmpeg \
    libsm6 libxext6 libxrender-dev libglib2.0-0 \
    libgl1-mesa-glx \
    libnvidia-encode-550 \
    nvidia-cuda-toolkit \
    2>/dev/null

# Verify NVENC
echo "🔍 Checking NVENC..."
ffmpeg -hide_banner -encoders | grep -E "nvenc|h264_nvenc|hevc_nvenc" || echo "⚠️ NVENC not found (GPU may not be attached)"

# 2. Python dependencies
echo "📦 Installing Python dependencies..."
pip install --upgrade pip setuptools wheel -q

# Install PyTorch with CUDA 12.1
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121 -q

# Install OpenShorts requirements
pip install -r requirements.txt -q

# Install additional deps for GPU transcription
pip install faster-whisper==1.2.1 ctranslate2==4.4.0 -q

# 3. Verify GPU access
echo "🔍 Verifying GPU..."
python -c "
import torch
print(f'CUDA available: {torch.cuda.is_available()}')
if torch.cuda.is_available():
    print(f'GPU: {torch.cuda.get_device_name(0)}')
    print(f'VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB')
    print(f'CUDA version: {torch.version.cuda}')
"

# 4. Verify faster-whisper GPU
echo "🔍 Testing faster-whisper GPU..."
python -c "
from faster_whisper import WhisperModel
try:
    model = WhisperModel('tiny', device='cuda', compute_type='float16')
    print('✅ faster-whisper GPU works')
except Exception as e:
    print(f'⚠️ faster-whisper GPU test failed: {e}')
"

# 5. Create output directory
mkdir -p /workspace/output

# 6. Download YOLO model (pre-cache)
echo "📥 Pre-caching YOLO model..."
python -c "
from ultralytics import YOLO
YOLO('yolov8n.pt')
print('✅ YOLO model cached')
" 2>/dev/null || echo "⚠️ YOLO download failed (will download on first run)"

echo ""
echo "✅ OpenShorts Codespaces setup complete!"
echo ""
echo "📋 Next steps:"
echo "  1. Set your Gemini API key:"
echo "     export GEMINI_API_KEY='your-key-here'"
echo ""
echo "  2. Run OpenShorts on a YouTube video:"
echo "     python -u main.py -u 'https://youtube.com/watch?v=YOUR_ID' -o /workspace/output --format auto"
echo ""
echo "  3. Or run on a local file (upload to /workspace first):"
echo "     python -u main.py -i /workspace/your_video.mp4 -o /workspace/output --format auto"
echo ""
echo "  4. Clips will be in /workspace/output/"
echo ""
echo "💡 Tips:"
echo "  - WHISPER_MODEL=medium (set in devcontainer) for best Hindi/English"
echo "  - NVENC encoding auto-used when GPU available"
echo "  - Output persists in /workspace/output volume"