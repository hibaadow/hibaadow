# PAINT PUPPET: free 2.5D animation for painted illustrations

Brings ChatGPT-made oil-paint illustrations to life by deforming the painting itself (so the brushwork is kept).
Free stack, works on an Intel Mac: Python 3, numpy, opencv-python, Pillow, scipy, soundfile, kokoro-onnx, ffmpeg.

    pip install numpy opencv-python pillow scipy soundfile kokoro-onnx
    brew install ffmpeg
    SCR=<folder with kokoro/kokoro-v1.0.onnx + voices-v1.0.bin> python kitchen_demo.py out/kitchen_demo.mp4

## Engine (`engine.py`)
- **Part**: a feathered region (polygon/ellipse) with a pivot "bone"; `motion(t) -> (angle, dx, dy, sx, sy)`.
  Parts chain via `parent` (elbow -> forearm -> knife hand). `radial_taper` keeps joints from tearing.
- **Field**: secondary motion as a displacement field (hair sway with lag down the locks, breathing).
- **Face**: blink (lid squash) and lip-sync (lower lip drop + mouth interior) driven by the voice's audio envelope.
- **Effects**: steam/smoke particles, candle flicker glow. **Camera**: slow cinematic push/pan.
- One backward map per frame + `cv2.remap` (~0.5 s/frame at 1672x941), then ffmpeg MP4 with audio.

## Demo (`kitchen_demo.py`)
10 s: she chops the pepper (forearm + wrist rotate, knife lifts and strikes, left hand steadies), pauses to talk
(lip-synced line in Mia's voice A), head nods and tilts, blinks, hair sways, breathing, steam rises from the pot,
candles flicker; knife hits, simmering, room tone and a soft piano bed in sync.

## Limits (honest)
Single 2D paintings: motion is 2.5D (small to medium moves). No turning around or walking across the room; new
poses need new illustrations. Next steps: auto-segmentation (rembg / Segment Anything, both free) to cut layers and
fill backgrounds, a rig editor (click to place bones/masks), scene timelines from a story script.
