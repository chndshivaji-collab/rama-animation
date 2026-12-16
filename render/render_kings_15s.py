#!/usr/bin/env python3
"""15s "The Kings Fail": warriors attempt to lift Shiva's bow and fail,
setting up Rama's feat. Reuses the painterly court, bow and figure system
from render_bow_15s. Pure Pillow + imageio-ffmpeg.

    python3 render/render_kings_15s.py [--previews]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_bow_15s import (  # noqa: E402
    MW, MH, W, H, FPS, BAR, INK, FLOOR_COL, FLOOR_Y,
    clamp, lerp, smooth, mix_col, vgrad, glow, stroke, outline_stroke,
    bulge_pt, load_font, draw_court, draw_bow, draw_sage, draw_extras,
    draw_figure, watch_pose, walk_pose, RAMA_CFG, SITA_CFG, radial,
    bow_state, bow_shape, draw_subtitle, Image, ImageDraw, ImageFilter,
)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEW_DIR = os.path.join(ROOT, "preview")
OUT = os.path.join(ROOT, "rama_kings_15s.mp4")

DUR = 15.0
GRIP_X = 940
KINGS = (
    dict(name="king1", h=340, cloth=(120, 60, 90), skirt=(104, 52, 82),
         skin=(238, 192, 150), hair=(24, 18, 16), enter=0.0),
    dict(name="king2", h=310, cloth=(52, 84, 128), skirt=(44, 72, 112),
         skin=(210, 160, 118), hair=(40, 26, 18), enter=5.0),
    dict(name="king3", h=380, cloth=(96, 96, 60), skirt=(84, 84, 52),
         skin=(196, 148, 112), hair=(18, 14, 12), enter=10.0),
)


def king_pose(u, facing=1, h=340):
    """Phases: walk-in (0-2.2), grip+strain (2.2-4.0), stumble (4.0-4.8),
    walk-off (4.8-5.0+)."""
    if u < 2.2:
        p = walk_pose(u * 5.4)
        p["lean"] = 0.03
        return "walk", p, lerp(260 + (facing < 0) * 0, GRIP_X, smooth(u / 2.2))
    if u < 4.0:
        s = smooth((u - 2.2) / 0.5)
        shake = 2.6 * math.sin(u * 30) * s
        p = {
            "f1": (-0.09, 0.0), "f2": (0.09, 0.0),
            "a1": (0.30, -0.24), "a2": (0.22, -0.28),
            "elbow1": 0.12, "elbow2": 0.14,
            "knee": 0.06,
            "lean": 0.05 * s, "head_dx": 0.02,
        }
        return "strain", p, GRIP_X + shake
    if u < 4.8:
        s = smooth((u - 4.0) / 0.8)
        p = {
            "f1": (-0.10, -0.06 * (1 - s)), "f2": (0.12, 0.0),
            "a1": (0.34, -0.38 + 0.10 * s), "a2": (0.10, -0.42),
            "elbow1": 0.10, "elbow2": 0.12,
            "knee": 0.05,
            "lean": -0.05 * s, "head_dx": -0.01,
        }
        return "stumble", p, GRIP_X + 55 * s
    s = smooth((u - 4.8) / 1.4)
    p = walk_pose(u * 4.2)
    return "leave", p, GRIP_X + 55 + 900 * s


def draw_kings(img, dr, t):
    for k in KINGS:
        u = t - k["enter"]
        if u < 0 or u > 6.6:
            continue
        cfg = dict(skin=k["skin"], hair=k["hair"], cloth=k["cloth"],
                   sash=mix_col(k["cloth"], INK, 0.4), skirt=k["skirt"],
                   crown=False, kind="king")
        ph, pose, x = king_pose(u)
        mk = "effort" if ph == "strain" else "smile"
        draw_figure(img, dr, x, FLOOR_Y + 10, k["h"], cfg, pose, facing=1,
                    floor_col=FLOOR_COL, mouth_kind=mk,
                    look=0.5 if ph in ("strain", "stumble") else 0.2)


def draw_watchers(img, dr, t):
    draw_figure(img, dr, 1290, FLOOR_Y + 10, 345, RAMA_CFG,
                watch_pose(0.9 + 0.1 * math.sin(t * 0.8)), facing=1,
                floor_col=FLOOR_COL, look=0.6)
    draw_figure(img, dr, 1452, FLOOR_Y + 14, 318, SITA_CFG,
                watch_pose(1.0), facing=-1, floor_col=FLOOR_COL,
                mouth_kind="smile", look=-0.4)


def cam(t):
    u = smooth(t / DUR)
    return (960, lerp(575, 560, u), 1.18 + 0.08 * u)


def render_frame(t):
    master = Image.new("RGB", (MW, MH), (0, 0, 0))
    dr = ImageDraw.Draw(master)
    draw_court(master, dr, t)
    dr = ImageDraw.Draw(master)
    draw_bow(dr, master, 0.0)
    dr = ImageDraw.Draw(master)
    draw_sage(master, dr, t)
    draw_extras(master, dr, t)
    draw_kings(master, dr, t)
    draw_watchers(master, dr, t)

    cx, cy, zoom = cam(t)
    win_w, win_h = MW / zoom, MH / zoom
    cx = clamp(cx, win_w / 2, MW - win_w / 2)
    cy = clamp(cy, win_h / 2, MH - win_h / 2)
    frame = master.crop((int(cx - win_w / 2), int(cy - win_h / 2),
                         int(cx + win_w / 2), int(cy + win_h / 2))
                        ).resize((W, H), Image.LANCZOS)

    grain = Image.effect_noise((W, H), 24).convert("RGB")
    frame = Image.blend(frame, grain, 0.045)
    vign = radial().resize((W, H)).point(lambda v: int(105 * (v / 255) ** 2))
    frame.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), vign)

    dr = ImageDraw.Draw(frame)
    dr.rectangle([0, 0, W, BAR], fill=(0, 0, 0))
    dr.rectangle([0, H - BAR, W, H], fill=(0, 0, 0))

    sub = None
    if 0.6 <= t <= 4.4:
        sub = ("Warriors and kings came from across the land -", 0.6, 4.4)
    elif 5.6 <= t <= 13.6:
        sub = ("But none could even lift the bow of Shiva.", 5.6, 13.6)
    if sub:
        a = smooth((t - sub[1]) / 0.35) * smooth((sub[2] - t) / 0.35)
        draw_subtitle(dr, frame, sub[0], a)

    if t < 0.5:
        frame = Image.blend(frame, Image.new("RGB", (W, H), (0, 0, 0)),
                            1.0 - smooth(t / 0.5))
    return frame


def build_audio(path, sr=44100):
    import random
    import wave
    n = int(DUR * sr)
    buf = [0.0] * n
    for i in range(n):
        t = i / sr
        lfo = 0.75 + 0.25 * math.sin(t * 1.6)
        v = 0.07 * lfo * math.sin(2 * math.pi * 110 * t)
        v += 0.045 * math.sin(2 * math.pi * 164.8 * t + 0.6)
        buf[i] = v * smooth(t / 0.4) * (1.0 - smooth((t - (DUR - 0.8)) / 0.8))
    for k in KINGS:
        u0 = k["enter"]
        for bt in (u0 + 2.3, u0 + 2.6, u0 + 2.95, u0 + 3.3, u0 + 3.6):
            i0 = int(bt * sr)
            for j in range(int(0.16 * sr)):
                th = j / sr
                f = lerp(150, 70, min(1.0, th / 0.09))
                if i0 + j < n:
                    buf[i0 + j] += 0.4 * math.exp(-th / 0.05) * \
                        math.sin(2 * math.pi * f * th)
        i0 = int((u0 + 4.05) * sr)
        for j in range(int(0.7 * sr)):
            th = j / sr
            f = lerp(260, 110, min(1.0, th / 0.6))
            if i0 + j < n:
                buf[i0 + j] += 0.16 * math.exp(-th / 0.35) * \
                    math.sin(2 * math.pi * f * th)
    rnd = random.Random(17)
    for _ in range(30):
        i0 = int(rnd.uniform(0, DUR - 0.1) * sr)
        for j in range(int(0.004 * sr)):
            if i0 + j < n:
                buf[i0 + j] += 0.05 * (rnd.random() * 2 - 1) * \
                    math.exp(-j / (0.001 * sr))
    peak = max(abs(x) for x in buf) or 1.0
    g = 0.80 / peak
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"".join(
            int(clamp(x * g, -1.0, 1.0) * 32767).to_bytes(
                2, "little", signed=True) for x in buf))


def main():
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    if "--previews" in sys.argv:
        for tt in (0.8, 1.6, 2.9, 3.6, 6.4, 8.2, 11.6, 13.2):
            render_frame(tt).save(
                os.path.join(PREVIEW_DIR, f"kings{tt:05.2f}.jpg"), quality=85)
            print("preview", tt, flush=True)
        return

    import imageio_ffmpeg
    import subprocess
    video_path = OUT.replace(".mp4", "_video.mp4")
    n_frames = int(round(DUR * FPS))
    writer = imageio_ffmpeg.write_frames(
        video_path, (W, H), fps=FPS, bitrate=2_800_000, pix_fmt_out="yuv420p",
        output_params=["-movflags", "+faststart"])
    writer.send(None)
    for nf in range(n_frames):
        writer.send(render_frame(nf / FPS).tobytes())
        if nf % 120 == 0:
            print(f"frame {nf}/{n_frames}", flush=True)
    writer.close()
    build_audio(OUT.replace(".mp4", "_audio.wav"))
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    final = OUT
    subprocess.run(
        [ff, "-y", "-loglevel", "error",
         "-i", OUT.replace(".mp4", "_video.mp4"), "-i",
         OUT.replace(".mp4", "_audio.wav"),
         "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
         "-movflags", "+faststart", final],
        check=True)
    os.remove(OUT.replace(".mp4", "_video.mp4"))
    os.remove(OUT.replace(".mp4", "_audio.wav"))
    print("wrote", final)


if __name__ == "__main__":
    main()
