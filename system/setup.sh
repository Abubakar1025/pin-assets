#!/bin/bash
# One-time setup for a fresh session: python deps, Kokoro voice model, Twemoji icons.
set -e
pip install --break-system-packages -q weasyprint kokoro-onnx soundfile cairosvg 2>/dev/null || true
mkdir -p /home/claude/tts /home/claude/icons
cd /home/claude/tts
[ -f kokoro-v1.0.onnx ] || curl -sSL -o kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f voices-v1.0.bin ] || curl -sSL -o voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
cd /home/claude/icons
[ -d package ] || (npm pack @twemoji/svg@15.0.0 -q >/dev/null && tar xzf twemoji-svg-15.0.0.tgz)
echo "setup ok"
