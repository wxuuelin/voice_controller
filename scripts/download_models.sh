#!/usr/bin/env bash
# 下载 voice_controller 所需的全部 sherpa-onnx 离线模型(共约 600MB,只需运行一次)
# 用法: bash scripts/download_models.sh
set -euo pipefail

PKG_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODEL_DIR="$PKG_DIR/model"
mkdir -p "$MODEL_DIR/TTS_Model"

download() { # download <url> <输出文件>
  if [ -e "$2" ]; then
    echo "✔ 已存在,跳过: ${2#"$MODEL_DIR"/}"
  else
    echo "⬇ 下载: $(basename "$2")"
    curl -fL --retry 3 --progress-bar -o "$2" "$1"
  fi
}

# 1. KWS 关键词唤醒模型(36MB)
download "https://github.com/k2-fsa/sherpa-onnx/releases/download/kws-models/sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01.tar.bz2" \
         "$MODEL_DIR/kws.tar.bz2"
[ -d "$MODEL_DIR/sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01" ] || \
  tar -xjf "$MODEL_DIR/kws.tar.bz2" -C "$MODEL_DIR"

# 2. STT 中文语音识别模型(351MB)
download "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-zipformer-ctc-zh-int8-2025-07-03.tar.bz2" \
         "$MODEL_DIR/stt.tar.bz2"
[ -d "$MODEL_DIR/sherpa-onnx-zipformer-ctc-zh-int8-2025-07-03" ] || \
  tar -xjf "$MODEL_DIR/stt.tar.bz2" -C "$MODEL_DIR"

# 3. TTS 中英文合成模型(73MB)
download "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/matcha-icefall-zh-en.tar.bz2" \
         "$MODEL_DIR/tts.tar.bz2"
[ -d "$MODEL_DIR/TTS_Model/matcha-icefall-zh-en" ] || {
  tar -xjf "$MODEL_DIR/tts.tar.bz2" -C "$MODEL_DIR"
  mv "$MODEL_DIR/matcha-icefall-zh-en" "$MODEL_DIR/TTS_Model/"
}

# 4. TTS 声码器(52MB)
download "https://github.com/k2-fsa/sherpa-onnx/releases/download/vocoder-models/vocos-16khz-univ.onnx" \
         "$MODEL_DIR/TTS_Model/vocos-16khz-univ.onnx"

rm -f "$MODEL_DIR/kws.tar.bz2" "$MODEL_DIR/stt.tar.bz2" "$MODEL_DIR/tts.tar.bz2"

# 校验目录结构是否与 config.yaml 中的路径一致
fail=0
for p in \
  "$MODEL_DIR/sherpa-onnx-zipformer-ctc-zh-int8-2025-07-03" \
  "$MODEL_DIR/sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01" \
  "$MODEL_DIR/TTS_Model/matcha-icefall-zh-en" \
  "$MODEL_DIR/TTS_Model/vocos-16khz-univ.onnx" \
  "$MODEL_DIR/BiXiong_Dog"; do
  [ -e "$p" ] && echo "✔ $p" || { echo "✘ 缺失: $p"; fail=1; }
done

echo
if [ "$fail" -eq 0 ]; then
  echo "🎉 全部模型就绪!"
  echo "提示: config.yaml 中模型路径为绝对路径,请改成你机器上的实际路径。"
else
  echo "⚠ 部分模型缺失,请检查上方输出后重新运行本脚本。"
  exit 1
fi
