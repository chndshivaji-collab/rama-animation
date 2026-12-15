# Rama Animation

A 30-second cinematic Ramayana mini-movie rendered programmatically with
Python — five animated scenes with camera moves, crossfades, film grain,
vignette and letterbox framing:

1. **Ayodhya** — dawn over the palace, Rama in the court (slow push-in)
2. **The Bow of Shiva** — the swayamvara hall; Rama bends and breaks the bow
3. **Fourteen Years** — the exile, a tracking shot through the dusk forest
4. **The Leap** — the moonlit ocean crossing toward Lanka
5. **Rama** — the radiant divine form, closing title

## Video

Download: [rama_movie_30s.mp4](https://github.com/chndshivaji-collab/rama-animation/raw/main/rama_movie_30s.mp4)

- Duration: 30.00 s
- Resolution: 1280x720 @ 24 fps (letterboxed)
- Codec: H.264 (yuv420p), ~10 MB

The original single-scene walk loop is kept as
[rama_walk_30s.mp4](https://github.com/chndshivaji-collab/rama-animation/raw/main/rama_walk_30s.mp4)
(`render/render.py`).

## Re-rendering

```bash
pip install pillow imageio-ffmpeg
python3 render/render_movie.py                # full render -> rama_movie_30s.mp4
python3 render/render_movie.py --previews     # key frames only -> preview/*.jpg
```

Edit colors, poses, timing or titles directly in `render/render_movie.py`;
each scene is a `s<N>_draw` + `s<N>_cam` pair.
