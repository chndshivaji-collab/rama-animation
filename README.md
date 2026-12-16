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

## Rama Breaks Shiva's Bow (15 s)

A 15-second retelling of the swayamvara moment in a flat-2D style: big-eyed
characters with thick outlines over painterly golden-court backdrops,
animated only where it matters. One shared court master is reframed by the
camera across four shots, plus a dedicated close-up master for the grip.

- Shots: the court → close-up of the grip → the lift → the bend and snap →
  petals and rejoicing
- Narrator lines as subtitles; letterbox, grain and vignette
- Fully synthesized soundtrack (pure Python + `wave`): accelerating drums,
  drone, riser, a held silence, the crack with string-whip, and a conch

Download: [rama_bow_15s.mp4](https://github.com/chndshivaji-collab/rama-animation/raw/main/rama_bow_15s.mp4)

- Duration: 15.00 s · 1280x720 @ 24 fps · H.264 + AAC, ~5 MB
- Dynamics (measured): drums −21.5 dB → silence −37.3 dB → crack −12.2 dB
  → conch −16.4 dB

```bash
python3 render/render_bow_15s.py                # full render -> rama_bow_15s.mp4
python3 render/render_bow_15s.py --previews     # key frames -> preview/*.jpg
python3 render/render_bow_15s.py --video-only   # skip the audio mux
```

The bow is a single `bow_shape()` bezier with a grip/lift/bend/snap state
machine; characters are drawn by one parametric `draw_figure()`.

## Re-rendering

```bash
pip install pillow imageio-ffmpeg
python3 render/render_movie.py                # full render -> rama_movie_30s.mp4
python3 render/render_movie.py --previews     # key frames only -> preview/*.jpg
```

Edit colors, poses, timing or titles directly in `render/render_movie.py`;
each scene is a `s<N>_draw` + `s<N>_cam` pair.
