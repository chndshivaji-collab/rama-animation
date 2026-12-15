"""30-second animated scene: Rama, Lakshmana, Sita and Hanuman walking
along a mountain path at sunset. Renders frames with PIL and pipes
raw RGB frames to ffmpeg (via imageio-ffmpeg) to produce an MP4.
"""
import math
import os
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter

import matplotlib
FONT_BOLD = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf", "DejaVuSans-Bold.ttf")

W, H = 1280, 720
FPS = 24
DURATION = 30
FRAMES = FPS * DURATION
OUT = "/workspace/rama_walk_30s.mp4"

# ---- palette helpers -------------------------------------------------------

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

# sky colors: top / horizon, evolving as the sun sets
SKY_TOP_START = (38, 20, 74)      # deep violet
SKY_TOP_END = (20, 12, 46)
SKY_MID_START = (190, 78, 60)     # burnt orange
SKY_MID_END = (120, 40, 70)
SKY_HOR_START = (255, 170, 90)    # golden horizon
SKY_HOR_END = (200, 90, 80)

SIL = (18, 10, 30)                # silhouette color
SIL_FRONT = (10, 6, 20)           # foreground figures (slightly darker)

# ---- deterministic scenery -------------------------------------------------

def ridge(seed, base_y, amp, steps=24):
    """Return list of (x, y) points for a mountain ridge."""
    pts = []
    for i in range(steps + 1):
        x = i * W / steps
        t = i / steps
        y = base_y
        y += amp * math.sin(t * math.pi * (2.2 + seed * 0.7) + seed * 13.1)
        y += amp * 0.5 * math.sin(t * math.pi * (5.0 + seed) + seed * 3.7)
        y -= amp * 0.35 * max(0.0, math.sin(t * math.pi * 1.1 + seed))  # peaks
        pts.append((x, y))
    return pts

RIDGES = [
    ridge(1.0, 400, 70),
    ridge(2.3, 460, 55),
    ridge(3.7, 520, 40),
]
PATH_Y = 600  # where the walkers' feet are

CLOUDS = []
for i in range(7):
    CLOUDS.append({
        "x": (i * 233) % (W + 400) - 200,
        "y": 70 + (i * 67) % 220,
        "w": 140 + (i * 53) % 180,
        "h": 26 + (i * 17) % 26,
        "speed": 6 + (i * 5) % 14,
    })

BIRDS = []
for i in range(9):
    BIRDS.append({
        "x": (i * 173) % W,
        "y": 90 + (i * 47) % 200,
        "speed": 40 + (i * 11) % 45,
        "size": 6 + (i * 7) % 8,
        "phase": i * 1.3,
    })

STARS = []
for i in range(60):
    STARS.append(((i * 331) % W, (i * 197) % 260, ((i * 61) % 10) / 10))

# ---- drawing helpers -------------------------------------------------------

def draw_sky(img, p):
    """p in [0,1]: 0 = golden hour, 1 = deep dusk."""
    dr = ImageDraw.Draw(img)
    horizon = 560
    for y in range(0, horizon + 60):
        t = y / horizon
        if t < 0.55:
            k = t / 0.55
            top, mid = SKY_TOP_START, SKY_TOP_END
            c = lerp(lerp(top, mid, k), lerp(top, mid, k), 1)
            c = lerp(
                lerp(SKY_TOP_START, SKY_MID_START, k),
                lerp(SKY_TOP_END, SKY_MID_END, k),
                p,
            )
        else:
            k = (t - 0.55) / 0.45
            c = lerp(
                lerp(SKY_MID_START, SKY_HOR_START, k),
                lerp(SKY_MID_END, SKY_HOR_END, k),
                p,
            )
        dr.line([(0, y), (W, y)], fill=c)
    return dr


def draw_stars(dr, p):
    if p < 0.25:
        return
    a = min(1.0, (p - 0.25) / 0.5)
    for i, (x, y, tw) in enumerate(STARS):
        bright = 0.4 + 0.6 * abs(math.sin(i * 0.7))
        v = int(255 * a * bright)
        r = 1 if tw < 0.7 else 2
        dr.ellipse([x - r, y - r, x + r, y + r], fill=(v, v, v))


def draw_sun(img, dr, p):
    # sun sinks from y=430 to y=585 over the video
    sy = 430 + p * 155
    sx = W * 0.72
    r = 58
    # glow layers
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for gr, ga in ((r * 3.2, 45), (r * 2.0, 80), (r * 1.4, 110)):
        gd.ellipse([sx - gr, sy - gr, sx + gr, sy + gr], fill=(255, 180, 90, ga))
    glow = glow.filter(ImageFilter.GaussianBlur(18))
    img.paste(glow, (0, 0), glow)
    dr = ImageDraw.Draw(img)
    dr.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 214, 140))
    dr.ellipse([sx - r + 10, sy - r + 8, sx + r - 6, sy + r - 10], fill=(255, 236, 180))
    return dr


def draw_clouds(dr, frame):
    for c in CLOUDS:
        x = (c["x"] + c["speed"] * frame / FPS) % (W + 500) - 250
        y = c["y"]
        w, h = c["w"], c["h"]
        col = (70, 40, 80, 110)
        dr.ellipse([x - w / 2, y - h / 2, x + w / 2, y + h / 2], fill=col)
        dr.ellipse([x - w / 3, y - h, x + w / 3, y], fill=col)


def draw_birds(dr, frame):
    for b in BIRDS:
        x = (b["x"] + b["speed"] * frame / FPS) % (W + 120) - 60
        y = b["y"] + 12 * math.sin(frame / FPS * 2 + b["phase"])
        s = b["size"]
        flap = math.sin(frame / FPS * 9 + b["phase"])
        dy = flap * s * 0.55
        dr.line([(x - s, y + dy), (x, y)], fill=(30, 18, 40), width=2)
        dr.line([(x, y), (x + s, y + dy)], fill=(30, 18, 40), width=2)


def draw_ridges(dr, p):
    cols = [lerp((90, 48, 92), (34, 20, 52), p), lerp((66, 36, 78), (24, 14, 40), p), lerp((46, 26, 62), (16, 9, 28), p)]
    for pts, col in zip(RIDGES, cols):
        dr.polygon(pts + [(W, H), (0, H)], fill=col)


def draw_ground(dr, p):
    g = lerp((34, 20, 44), (14, 8, 24), p)
    dr.rectangle([0, 560, W, H], fill=g)
    # path: widening band toward the viewer
    path = lerp((56, 36, 62), (24, 14, 34), p)
    dr.polygon([(W * 0.36, 560), (W * 0.64, 560), (W * 1.1, H), (-W * 0.1, H)], fill=path)
    # small rocks
    for i in range(8):
        rx = (i * 407 + 120) % W
        ry = 575 + (i * 53) % 130
        rw = 5 + (i * 29) % 12
        dr.ellipse([rx - rw, ry - rw // 2, rx + rw, ry + rw // 2], fill=g)


def walker(dr, x, y, scale, phase, color, kind):
    """Draw a walking silhouette. (x, y) = feet center. kind in
    {rama, lakshmana, sita, hanuman}."""
    s = scale
    swing = math.sin(phase)
    swing2 = math.sin(phase + math.pi)
    body_h = 34 * s            # hip height
    leg_len = 34 * s
    torso = 30 * s
    head_r = 8.5 * s
    hip = y - leg_len
    sh = hip - torso           # shoulder line
    dark = color

    # legs
    for sw in (swing, swing2):
        kx = x + sw * 13 * s
        ky = hip + leg_len * 0.45
        fx = x + sw * 22 * s
        fy = y - max(0.0, sw) * 5 * s
        dr.line([(x, hip), (kx, ky)], fill=dark, width=int(7 * s))
        dr.line([(kx, ky), (fx, fy)], fill=dark, width=int(5 * s))
    # torso
    dr.line([(x, hip), (x, sh)], fill=dark, width=int(12 * s))
    # head
    dr.ellipse([x - head_r, sh - head_r * 2.4, x + head_r, sh - head_r * 0.4], fill=dark)
    # crown/tilak hint: small spike
    dr.polygon([(x - 3 * s, sh - head_r * 2.2), (x + 3 * s, sh - head_r * 2.2), (x, sh - head_r * 3.6)], fill=dark)

    # arms swing opposite to legs
    arm_sw = swing2
    ax = x + arm_sw * 10 * s
    dr.line([(x, sh + 3 * s), (ax, sh + 22 * s)], fill=dark, width=int(5 * s))
    dr.line([(x, sh + 3 * s), (x - arm_sw * 8 * s, sh + 20 * s)], fill=dark, width=int(5 * s))

    if kind in ("rama", "lakshmana"):
        # bow carried on the shoulder: arc behind the figure
        bx = x - 14 * s
        dr.arc([bx - 12 * s, sh - 26 * s, bx + 14 * s, sh + 26 * s], 250, 90,
               fill=dark, width=int(3.2 * s))
        # string
        dr.line([(bx + 6 * s, sh - 25 * s), (bx + 6 * s, sh + 25 * s)], fill=dark, width=1)
        # quiver
        dr.polygon([(x + 6 * s, sh + 4 * s), (x + 14 * s, sh + 8 * s),
                    (x + 10 * s, sh + 26 * s), (x + 2 * s, sh + 22 * s)], fill=dark)
    if kind == "rama":
        # slightly taller: a subtle top-knot halo spike
        dr.polygon([(x - 2 * s, sh - head_r * 3.4), (x + 2 * s, sh - head_r * 3.4),
                    (x, sh - head_r * 4.6)], fill=dark)
    if kind == "sita":
        # long skirt: replaces visible legs silhouette-wise, add behind
        dr.polygon([(x - 9 * s, hip), (x + 9 * s, hip), (x + 6 * s, y), (x - 6 * s, y)], fill=dark)
        # long plait down the back
        dr.line([(x - 6 * s, sh), (x - 9 * s, sh + 26 * s)], fill=dark, width=int(3.5 * s))
    if kind == "hanuman":
        # gada (mace) resting over the shoulder
        gx = x + 16 * s
        dr.line([(x + 4 * s, sh + 18 * s), (gx, sh - 18 * s)], fill=dark, width=int(3.5 * s))
        dr.ellipse([gx - 7 * s, sh - 30 * s, gx + 7 * s, sh - 16 * s], fill=dark)
        # tail: curling behind
        tx = x - 10 * s
        dr.arc([tx - 16 * s, hip - 42 * s, tx + 14 * s, hip + 6 * s], 60, 300,
               fill=dark, width=int(3.5 * s))


def draw_title(img, p):
    """p in [0,1] fade for the closing title."""
    if p <= 0:
        return
    from PIL import ImageFont
    a = min(1.0, p / 0.25)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    font_big = ImageFont.truetype(FONT_BOLD, 84)
    font_small = ImageFont.truetype(FONT_BOLD, 34)
    text = "Jai Shri Ram"
    bb = d.textbbox((0, 0), text, font=font_big)
    tx = (W - (bb[2] - bb[0])) / 2
    ty = 90
    alpha = int(230 * a)
    d.text((tx + 3, ty + 3), text, font=font_big, fill=(0, 0, 0, alpha))
    d.text((tx, ty), text, font=font_big, fill=(255, 220, 150, alpha))
    sub = "Rama  ·  Lakshmana  ·  Sita  ·  Hanuman"
    bb2 = d.textbbox((0, 0), sub, font=font_small)
    sx = (W - (bb2[2] - bb2[0])) / 2
    d.text((sx + 2, ty + 110 + 2), sub, font=font_small, fill=(0, 0, 0, int(180 * a)))
    d.text((sx, ty + 110), sub, font=font_small, fill=(240, 220, 220, int(200 * a)))
    img.paste(overlay, (0, 0), overlay)


# ---- render ----------------------------------------------------------------

def render_frame(frame):
    t = frame / FRAMES
    p = t  # dusk progress
    img = Image.new("RGB", (W, H), (0, 0, 0))
    dr = draw_sky(img, p)
    draw_stars(dr, p)
    dr = draw_sun(img, dr, p)
    draw_clouds(dr, frame)
    draw_birds(dr, frame)
    draw_ridges(dr, p)
    draw_ground(dr, p)

    # walking cycle: two steps per second
    phase = frame / FPS * math.pi * 2 * 0.9
    drift = (frame / FPS) * 8 - 120  # slow approach, group ends centered
    scale_ramp = (0.95 + 0.45 * t) * 1.5  # slowly approach the camera

    order = [
        ("lakshmana", -0.34, 0.86),
        ("sita", 0.30, 0.80),
        ("hanuman", 0.52, 0.92),
        ("rama", -0.02, 1.0),
    ]
    for i, (kind, xoff, rel) in enumerate(order):
        ph = phase + i * 0.9
        s = scale_ramp * rel
        x = W * 0.5 + xoff * W * 0.22 + drift
        y = PATH_Y - (1 - rel) * 12
        walker(dr, x, y, s, ph, SIL if rel < 0.9 else SIL_FRONT, kind)

    draw_title(img, max(0.0, (t - 0.82) / 0.18))
    return img


def main():
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ff, "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        OUT,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for f in range(FRAMES):
        img = render_frame(f)
        proc.stdin.write(img.tobytes())
        if f % 120 == 0:
            print(f"frame {f}/{FRAMES}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("done:", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
