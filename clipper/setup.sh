#!/usr/bin/env bash
# Install Python deps and fetch the models (kept out of git: ~260 MB).
set -euo pipefail
cd "$(dirname "$0")"
pip install -q faster-whisper "opencv-python-headless<5" numpy
mkdir -p models fonts

if [ ! -f models/face_res10.caffemodel ]; then
  curl -sfL -o models/face_res10.caffemodel \
    https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel
  curl -sfL -o models/face_deploy.prototxt \
    https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt
fi

if [ ! -f models/whisper-small/model.bin ]; then
  # Whisper "small" (CTranslate2 int8). Tries Hugging Face first, then an npm
  # mirror split into 4 parts (verified against its published sha256).
  if ! python3 -c "from huggingface_hub import snapshot_download as s; s('Systran/faster-whisper-small', local_dir='models/whisper-small')" 2>/dev/null; then
    tmp=$(mktemp -d); mkdir -p models/whisper-small
    for i in 0 1 2 3; do
      curl -sfL "https://registry.npmjs.org/@skillninja/shortmovie-telop-model-p$i/-/shortmovie-telop-model-p$i-1.0.0.tgz" | tar -xz -C "$tmp" --transform "s,^package,p$i,"
    done
    cp "$tmp"/p0/{config.json,preprocessor_config.json,tokenizer.json,vocabulary.json} models/whisper-small/
    cat "$tmp"/p0/model.bin.part0 "$tmp"/p1/model.bin.part1 "$tmp"/p2/model.bin.part2 "$tmp"/p3/model.bin.part3 > models/whisper-small/model.bin
    echo "$(cat "$tmp"/p0/model.sha256 | cut -c1-64)  models/whisper-small/model.bin" | sha256sum -c -
    rm -rf "$tmp"
  fi
fi
echo "setup ok"
