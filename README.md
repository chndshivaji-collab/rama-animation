# Rama Animation

A 30-second animated scene of Rama, Lakshmana, Sita and Hanuman walking
along a mountain path at sunset, rendered programmatically with Python.

## Video

Download: [rama_walk_30s.mp4](https://github.com/chndshivaji-collab/rama-animation/raw/main/rama_walk_30s.mp4)

- Duration: 30.00 s
- Resolution: 1280x720 @ 24 fps
- Codec: H.264 (yuv420p), ~1.3 MB

## Re-rendering

```bash
pip install pillow imageio-ffmpeg matplotlib
python3 render/render.py
```

The script regenerates `rama_walk_30s.mp4` (edit colors, pacing or text in
`render/render.py`).
