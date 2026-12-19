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
pip install pillow imageio-ffmpeg matplotlib numpy
python3 render/render.py
```

The scripts regenerate their MP4 files (edit colors, pacing or text in
`render/`).

## Overthinking Short

Music-only vertical Short with an original character and an original FluidR3
SoundFont instrumental. Narration is replaced by on-screen text. SoundFont
attribution is in [render/SOUNDFONT_NOTICES.md](render/SOUNDFONT_NOTICES.md).

Download: [overthinking_off_30s.mp4](https://github.com/chndshivaji-collab/rama-animation/raw/main/overthinking_off_30s.mp4)

- Duration: 30.00 s
- Resolution: 1080x1920 @ 24 fps
- Codec: H.264 (yuv420p) + AAC stereo, ~2.6 MB

```bash
python3 render/overthinking_off.py
```
