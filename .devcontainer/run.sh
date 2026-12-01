#!/bin/bash
# OpenShorts Quick Run Script for Codespaces
# Usage: bash .devcontainer/run.sh "https://youtube.com/watch?v=..." [output_dir]

set -euo pipefail

VIDEO_URL="${1:-}"
OUTPUT_DIR="${2:-/workspace/output}"

if [[ -z "$VIDEO_URL" ]]; then
    echo "Usage: bash .devcontainer/run.sh \"https://youtube.com/watch?v=...\" [output_dir]"
    echo ""
    echo "Examples:"
    echo "  bash .devcontainer/run.sh \"https://youtube.com/watch?v=dQw4w9WgXcQ\""
    echo "  bash .devcontainer/run.sh \"https://youtube.com/watch?v=dQw4w9WgXcQ\" /workspace/my_clips"
    exit 1
fi

# Check API key
if [[ -z "${GEMINI_API_KEY:-}" ]]; then
    echo "❌ GEMINI_API_KEY not set!"
    echo "Run: export GEMINI_API_KEY='your-key-here'"
    exit 1
fi

mkdir -p "$OUTPUT_DIR"

echo "🎬 Processing: $VIDEO_URL"
echo "📁 Output: $OUTPUT_DIR"
echo "🤖 Whisper: ${WHISPER_MODEL:-medium}"
echo "🎮 GPU: $(python -c 'import torch; print("✅" if torch.cuda.is_available() else "❌ CPU only")')"
echo ""

# Run OpenShorts
python -u main.py \
    -u "$VIDEO_URL" \
    -o "$OUTPUT_DIR" \
    --format auto \
    2>&1 | tee "$OUTPUT_DIR/run.log"

echo ""
echo "✅ Done! Check clips in: $OUTPUT_DIR"
ls -la "$OUTPUT_DIR"/*.mp4 2>/dev/null | head -20