#!/usr/bin/env python3
"""UTTISHTHA Short 03 — "Phone at Night" (40 s, 1080x1920 vertical).

Flat 2D motivational short, original art. Scenes follow the script pack
(uttishtha/short03_phone_at_night.md), re-timed to the narration.

    python3 render/render_phone_short.py --previews   # key frames
    python3 render/render_phone_short.py              # full render (video only)
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEW_DIR = os.path.join(ROOT, "preview")
OUT_VIDEO = os.path.join(ROOT, "uttishtha", "phone_morning_video.mp4")

MW, MH = 540, 960          # master canvas (upscaled x2 on export)
W, H = 1080, 1920          # output
FPS = 24
DUR = 40.0

NIGHT = (11, 20, 38)       # #0B1426
NIGHT2 = (16, 28, 51)
GLOWBLUE = (127, 180, 255)
GOLD = (245, 184, 65)      # #F5B841
SKIN = (232, 185, 138)
HAIR = (28, 24, 26)
TEE = (58, 72, 104)
BLANKET = (42, 59, 94)
GREY = (140, 148, 156)
SHADOW = (20, 24, 52)

FONT_BOLD = os.path.join(ROOT, "video_pipeline", "assets", "fonts",
                         "DejaVuSans-Bold.ttf")
from PIL import ImageFont  # noqa: E402
_font_cache = {}


def font(sz):
    if sz not in _font_cache:
        _font_cache[sz] = ImageFont.truetype(FONT_BOLD, sz)
    return _font_cache[sz]


def clamp(x, a, b):
    return max(a, min(b, x))


def lerp(a, b, u):
    return a + (b - a) * clamp(u, 0.0, 1.0)


def smooth(u):
    u = clamp(u, 0.0, 1.0)
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = clamp(u, 0.0, 1.0)
    return 1 - (1 - u) ** 3


def mix_col(c1, c2, u):
    u = clamp(u, 0.0, 1.0)
    return tuple(int(lerp(c1[i], c2[i], u)) for i in range(3))


def glow_layer(size):
    return Image.new("RGBA", size, (0, 0, 0, 0))


def add_glow(img, layer, radius):
    blurred = layer.filter(ImageFilter.GaussianBlur(radius))
    img.paste(blurred, (0, 0), blurred)


def rrect(dr, box, r, **kw):
    dr.rounded_rectangle(box, radius=r, **kw)


def draw_centered(dr, y, text, f, fill, anchor="ma"):
    dr.text((MW / 2, y), text, font=f, fill=fill, anchor=anchor)


# ---------------------------------------------------------------- scenes
def scene_room_base(t, warm=0.0, grey=0.0):
    """Dark bedroom gradient; warm/grey grading hooks."""
    base = mix_col(mix_col(NIGHT, (110, 118, 128), grey * 0.55),
                   (60, 40, 24), warm * 0.35)
    img = Image.new("RGB", (MW, MH), base)
    dr = ImageDraw.Draw(img)
    for y in range(MH):
        u = y / MH
        c = mix_col(base, mix_col((4, 8, 18), (30, 30, 34), grey * 0.5), u)
        dr.line([(0, y), (MW, y)], fill=c)
    return img, dr


def draw_guy_in_bed(img, dr, t, blanket_up=0.0, tired=0.0):
    """Guy lying in bed, head on pillow at right, phone in hand."""
    bx = 300
    dr.rounded_rectangle([60, 640, 500, 960], 40, fill=(52, 40, 46))
    dr.rounded_rectangle([60, 640, 500, 700], 40, fill=(64, 50, 56))
    dr.ellipse([bx - 95, 600, bx + 95, 690], fill=(222, 216, 204))
    hx, hy = bx + 42, 610
    glow = glow_layer(img.size)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([hx - 40, hy - 40, hx + 120, hy + 90],
               fill=GLOWBLUE + (70,))
    add_glow(img, glow, 30)
    phone_x, phone_y = hx + 55, hy - 6
    rrect(dr, [phone_x - 12, phone_y - 22, phone_x + 12, phone_y + 24],
          6, fill=(10, 12, 20), outline=(30, 34, 52), width=2)
    rrect(dr, [phone_x - 8, phone_y - 17, phone_x + 8, phone_y + 18],
          4, fill=mix_col((191, 217, 255), (255, 255, 255), 0.2))
    face_col = mix_col(SKIN, (150, 180, 230), 0.35)
    dr.ellipse([hx - 34, hy - 36, hx + 34, hy + 36], fill=face_col)
    dr.pieslice([hx - 36, hy - 40, hx + 36, hy + 30], 180, 360, fill=HAIR)
    lid = 3 + 4 * tired
    dr.line([hx - 18, hy - 4 + lid, hx - 6, hy - 4 + lid], fill=(60, 44, 40), width=3)
    dr.line([hx + 6, hy - 4 + lid, hx + 18, hy - 4 + lid], fill=(60, 44, 40), width=3)
    dr.arc([hx - 8, hy + 8, hx + 8, hy + 20], 20, 160,
           fill=(120, 80, 70), width=3)
    dr.rounded_rectangle([60, 690 - int(40 * blanket_up),
                          500, 960], 34, fill=BLANKET)
    dr.line([60, 690 - int(40 * blanket_up), 500,
             690 - int(40 * blanket_up)], fill=(56, 76, 116), width=6)
    return hx, hy


def draw_shadow_hand_sun(img, dr, t, u):
    """Shadow arm out of the phone, dragging a golden sunrise away."""
    if u <= 0:
        return
    sx, sy = lerp(150, 402, smooth(u / 1.0)), lerp(430, 560, smooth(u / 1.0))
    sr = lerp(30, 9, smooth(u / 1.0))
    px, py = 400, 580
    n = 16
    for i in range(n):
        f = i / (n - 1)
        x = lerp(px, sx, f) + 8 * math.sin(f * 4 + t * 2) * (1 - f)
        y = lerp(py, sy, f) - 40 * math.sin(f * math.pi)
        r = lerp(17, 9, f)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=SHADOW)
    dr.ellipse([sx - 10, sy - 12, sx + 14, sy + 8], fill=SHADOW)
    for a in (-30, -5, 20):
        dr.ellipse([sx - 4 + a * 0.3, sy - 16, sx + 6 + a * 0.3, sy - 4],
                   fill=SHADOW)
    gl = glow_layer(img.size)
    gd = ImageDraw.Draw(gl)
    gd.ellipse([sx - sr * 2, sy - sr * 2, sx + sr * 2, sy + sr * 2],
               fill=GOLD + (120,))
    add_glow(img, gl, 18)
    dr.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=GOLD)
    dr.ellipse([sx - sr * 0.7, sy - sr * 0.7, sx + sr * 0.7, sy + sr * 0.7],
               fill=mix_col(GOLD, (255, 236, 180), 0.5))


def scene1(img, dr, t):
    hx, hy = draw_guy_in_bed(img, dr, t, tired=smooth(t / 4))
    draw_shadow_hand_sun(img, dr, t, u=(t - 1.0) / 3.0)
    a = smooth((t - 0.4) / 0.6) * smooth((4.0 - t) / 0.5)
    if a > 0.02:
        f = font(26)
        dr.text((MW / 2, 90), "YOUR PHONE IS STEALING", font=f,
                fill=(255, 255, 255, 1), anchor="ma")
        dr.text((MW / 2, 128), "YOUR MORNING", font=f,
                fill=mix_col((255, 255, 255), GOLD, 0.4), anchor="ma")
        return a
    return 0.0


def scene2(img, dr, t):
    u = t - 4.0
    px0, py0, px1, py1 = 60, 150, 480, 900
    rrect(dr, [px0, py0, px1, py1], 36, fill=(8, 12, 22),
          outline=(40, 50, 78), width=4)
    rrect(dr, [px0 + 10, py0 + 10, px1 - 10, py1 - 10], 28, fill=(22, 35, 59))
    dr.ellipse([px1 - 60, py0 + 22, px1 - 40, py0 + 42], fill=(10, 14, 26))
    flick = (u % 1.1) / 1.1
    ncards = 6
    for i in range(ncards):
        age = flick + i * (1.1 / ncards)
        if age > 1.1:
            continue
        e = ease_out(age / 1.1)
        cy = py1 - 60 - e * (py1 - py0 + 320)
        cx = px0 + 34 + (6 if i % 2 else -6) * math.sin(age * 9 + i)
        rrect(dr, [cx, cy, cx + 352, cy + 230], 20, fill=(34, 48, 78))
        rrect(dr, [cx + 16, cy + 16, cx + 336, cy + 140], 12,
              fill=mix_col((52, 70, 108), GLOWBLUE, 0.18))
        rrect(dr, [cx + 16, cy + 156, cx + 240, cy + 172], 8, fill=(70, 88, 122))
        rrect(dr, [cx + 16, cy + 184, cx + 190, cy + 200], 8, fill=(54, 68, 98))
    th = 20 * math.sin(u * 3)
    rrect(dr, [px1 - 130 + th * 0.4, py1 - 120 + abs(th) * 0.6,
               px1 - 60 + th * 0.4, py1 - 40], 24, fill=SKIN)


def scene3(img, dr, t):
    u = t - 10.5
    if u < 2.2:
        cx, cy, r = 270, 430, 150
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(210, 205, 190))
        dr.ellipse([cx - r, cy - r, cx + r, cy + r],
                   outline=(30, 36, 60), width=10)
        for k in range(12):
            a = k * math.pi / 6
            dr.line([cx + 0.82 * r * math.sin(a), cy - 0.82 * r * math.cos(a),
                     cx + 0.94 * r * math.sin(a), cy - 0.94 * r * math.cos(a)],
                    fill=(60, 66, 88), width=5)
        ang = u * 14.0
        for g in range(5):
            fa = ang - g * 0.25
            w = 10 - g * 2
            col = (20, 24, 44) if g == 0 else (90, 100, 130)
            dr.line([cx, cy,
                     cx + 0.9 * r * math.sin(fa), cy - 0.9 * r * math.cos(fa)],
                    fill=col, width=max(2, w))
        dr.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(20, 24, 44))
    else:
        e = smooth((u - 2.2) / 2.0)
        dr.rounded_rectangle([70, 240, 470, 640], 60,
                             fill=mix_col(SKIN, (150, 180, 230), 0.4))
        dr.rounded_rectangle([70, 240, 470, 400], 60, fill=HAIR)
        for ex in (180, 360):
            dr.ellipse([ex - 52, 430, ex + 52, 534], fill=(238, 236, 228))
            dr.ellipse([ex - 24, 458, ex + 24, 506], fill=(80, 60, 48))
            dr.pieslice([ex - 56, 430 - int(60 * e), ex + 56, 534],
                        0, 180, fill=mix_col(SKIN, (150, 180, 230), 0.4))
            dr.arc([ex - 52, 452, ex + 52, 530], 180, 360,
                   fill=(60, 44, 40), width=6)
        dr.arc([240, 560, 300, 620], 30, 150, fill=(120, 80, 70), width=5)


def scene4(img, dr, t):
    u = t - 14.5
    warm = 0.0
    if u >= 3.0:
        warm = smooth((u - 3.0) / 2.0)
    img2 = Image.new("RGB", img.size, (0, 0, 0))
    d2 = ImageDraw.Draw(img2)
    grey = smooth(u / 3.5)
    grey = clamp(grey, 0, 0.6)
    d2.rectangle([0, 0, MW, MH], fill=mix_col(NIGHT, (110, 118, 128), grey))
    d2.rectangle([40, 110, 250, 430], fill=(90, 98, 108))
    d2.rectangle([48, 118, 242, 422], fill=(150, 158, 166))
    d2.line([145, 118, 145, 422], fill=(70, 76, 86), width=6)
    d2.line([48, 270, 242, 270], fill=(70, 76, 86), width=6)
    d2.rounded_rectangle([330, 560, 520, 700], 16, fill=(86, 62, 48))
    jx = 6 * math.sin(u * 40) * (1 - smooth(u / 3.2))
    ax, ay = 425 + jx, 500
    d2.rounded_rectangle([ax - 42, ay - 34, ax + 42, ay + 30], 12,
                         fill=(220, 214, 200))
    d2.pieslice([ax - 34, ay - 58, ax - 2, ay - 26], 180, 360,
                fill=(190, 184, 170))
    d2.pieslice([ax + 2, ay - 58, ax + 34, ay - 26], 180, 360,
                fill=(190, 184, 170))
    for a in range(3):
        rr = 52 + a * 16 + 3 * math.sin(u * 12 + a)
        d2.arc([ax - rr, ay - 52 - rr, ax + rr, ay + 32 + rr],
               -60 + 40 * a, 40 + 40 * a, fill=GOLD, width=4)
    dr.ellipse([ax - 16, ay - 6, ax + 16, ay + 22], fill=(40, 36, 34))
    dr.line([ax, ay + 22, ax, ay + 34], fill=(40, 36, 34), width=6)
    bu = smooth((u - 1.6) / 1.6)
    hx, hy = draw_guy_in_bed(img2, d2, t, blanket_up=bu, tired=1.0)
    img.paste(img2, (0, 0))


def scene5(img, dr, t):
    u = t - 19.5
    dr.rectangle([0, 0, MW, MH], fill=(6, 9, 15))
    r1 = smooth(u / 0.6)
    if u < 3.2:
        x = lerp(MW, MW / 2 - 40, ease_out(r1))
        dr.text((x, 360), "DISCIPLINE", font=font(58), fill=(226, 230, 238),
                anchor="ma")
        if u > 1.2:
            s = smooth((u - 1.2) / 0.35)
            w = 190 * s
            dr.line([MW / 2 - 30 - w / 2 + 30, 396,
                     MW / 2 - 30 + 30 + w / 2 - 160, 396 + 0], fill=0) if False else None
            cx, cy = MW / 2 + 118, 392
            dr.line([cx - 22 * s, cy - 22 * s, cx + 22 * s, cy + 22 * s],
                    fill=(220, 70, 70), width=10)
            dr.line([cx + 22 * s, cy - 22 * s, cx - 22 * s, cy + 22 * s],
                    fill=(220, 70, 70), width=10)
    if u > 2.6:
        r2 = smooth((u - 2.6) / 0.6)
        x = lerp(MW, MW / 2, ease_out(r2))
        a = int(255 * r2)
        dr.text((x, 500), "CHARGER", font=font(66), fill=GOLD + (), anchor="ma")
        cx, cy = MW / 2 + 210, 540
        s = smooth((u - 3.1) / 0.35) if u > 3.1 else 0
        dr.line([cx - 26 * s, cy - 4, cx - 6 * s, cy + 18 * s],
                fill=(120, 220, 140), width=12)
        dr.line([cx - 6 * s, cy + 18 * s, cx + 30 * s, cy - 22 * s],
                fill=(120, 220, 140), width=12)
    cu = smooth((u - 0.8) / 1.2)
    if cu > 0:
        gl = glow_layer(img.size)
        gd = ImageDraw.Draw(gl)
        pts = [(150, 960), (190, 800), (140, 700), (210, 640), (250, 600)]
        for i in range(len(pts) - 1):
            gd.line([pts[i], pts[i + 1]], fill=GOLD + (200,), width=12)
        add_glow(img, gl, 16)
        for i in range(len(pts) - 1):
            dr.line([pts[i], pts[i + 1]], fill=GOLD, width=7)


def scene6(img, dr, t):
    u = t - 25.0
    dr.rectangle([0, 0, MW, MH], fill=(24, 34, 56))
    dr.rectangle([0, 700, MW, MH], fill=(40, 32, 30))
    d2 = ImageDraw.Draw(img)
    if u < 3.0:
        d2.rectangle([0, 0, MW, MH], fill=(28, 40, 64))
        d2.rectangle([0, 760, MW, MH], fill=(52, 44, 42))
        d2.rounded_rectangle([300, 380, 380, 500], 12, fill=(210, 210, 205))
        for i in range(2):
            d2.ellipse([322 + i * 36, 440, 340 + i * 36, 458], fill=(40, 44, 52))
        plug = ease_out(clamp(u / 1.6, 0, 1))
        phone_x = lerp(520, 340, plug)
        phone_y = lerp(620, 424, plug)
        d2.rounded_rectangle([phone_x - 60, phone_y, phone_x, phone_y + 116],
                             14, fill=(12, 14, 22), outline=(40, 46, 70), width=3)
        d2.rounded_rectangle([phone_x - 54, phone_y + 8, phone_x - 6,
                              phone_y + 108], 10, fill=(30, 42, 66))
        if plug >= 1:
            m = 60
            d2.pieslice([phone_x - 52, phone_y + 20, phone_x - 8, phone_y + 64],
                        90, 270, fill=(200, 220, 255))
            d2.ellipse([phone_x - 52, phone_y + 20, phone_x - 8, phone_y + 64],
                       fill=(30, 42, 66))
            d2.ellipse([phone_x - 60, phone_y + 24, phone_x, phone_y + 84],
                       fill=(30, 42, 66))
            d2.pieslice([phone_x - 50, phone_y + 26, phone_x - 10, phone_y + 66],
                        60, 300, fill=(210, 225, 255))
            gl = glow_layer(img.size)
            gd = ImageDraw.Draw(gl)
            gd.ellipse([phone_x - 90, phone_y - 20, phone_x + 20, phone_y + 140],
                       fill=(180, 210, 255, 60))
            add_glow(img, gl, 22)
        arm_y = phone_y + 40
        d2.rounded_rectangle([phone_x, arm_y - 16, MW, arm_y + 16],
                             16, fill=SKIN)
    else:
        v = u - 3.0
        d2.rounded_rectangle([250, 560, 470, 720], 18, fill=(96, 70, 52))
        d2.rectangle([260, 720, 460, 736], fill=(70, 52, 40))
        book = ease_out(clamp(v / 1.2, 0, 1))
        by = lerp(300, 500, book)
        bx = 300
        d2.rounded_rectangle([bx - 80, by - 26, bx + 80, by + 26], 8,
                             fill=(181, 101, 29))
        d2.rectangle([bx - 80, by - 6, bx + 80, by + 6], fill=(238, 226, 205))
        d2.rectangle([bx + 60, by - 26, bx + 80, by + 26], fill=(140, 78, 22))
        if book >= 1:
            gl = glow_layer(img.size)
            gd = ImageDraw.Draw(gl)
            gd.ellipse([80, 240, 220, 400], fill=GOLD + (90,))
            add_glow(img, gl, 30)
            d2.ellipse([110, 270, 190, 350], fill=(255, 214, 130))
            d2.rounded_rectangle([60, 120, 240, 480], 14, fill=(70, 60, 90))
            d2.rounded_rectangle([66, 126, 234, 474], 12, fill=(120, 150, 220))
        d2.rounded_rectangle([380, 420, MW, 470], 20, fill=(24, 34, 56))


def scene7(img, dr, t):
    u = t - 31.0
    warm = smooth(u / 4.0)
    img2 = Image.new("RGB", img.size, (0, 0, 0))
    d2 = ImageDraw.Draw(img2)
    base = mix_col((70, 80, 92), (250, 200, 120), warm * 0.8)
    for y in range(MH):
        d2.line([(0, y), (MW, y)],
                fill=mix_col(base, mix_col((30, 36, 52), (250, 170, 90), warm),
                             y / MH))
    d2.rectangle([60, 120, 480, 560], fill=(240, 236, 224))
    day = clamp(int(u / 0.36) + 1, 1, 10)
    fl = (u % 0.36) / 0.36
    flipping = 0 < fl < 0.6 and day > 1
    if flipping:
        p = ease_out(fl / 0.6)
        h = int(440 * p)
        d2.rectangle([60, 560 - h, 480, 560], fill=(236, 232, 218))
        d2.line([60, 560 - h, 480, 560 - h], fill=(150, 150, 150), width=6)
    d2.rectangle([60, 120, 480, 200], fill=(196, 74, 64))
    d2.text((270, 128), "DAY", font=font(44), fill=(255, 240, 230), anchor="ma")
    if not flipping:
        d2.text((270, 250), str(day), font=font(170), fill=(40, 46, 70),
                anchor="ma")
    sun_y = lerp(700, 520, warm)
    gl = glow_layer(img.size)
    gd = ImageDraw.Draw(gl)
    gd.ellipse([180, sun_y - 90, 360, sun_y + 90], fill=GOLD + (150,))
    add_glow(img2, gl, 26)
    d2.ellipse([220, sun_y - 50, 320, sun_y + 50], fill=GOLD)
    img.paste(img2, (0, 0))


def scene8(img, dr, t):
    u = t - 35.0
    draw_guy_in_bed(img, dr, t, tired=0.2)
    gl = glow_layer(img.size)
    gd = ImageDraw.Draw(gl)
    gd.ellipse([370, 540, 540, 700], fill=GLOWBLUE + (70,))
    add_glow(img, gl, 30)
    draw_shadow_hand_sun(img, dr, t, u=min(0.85, u / 3.0))
    if u > 2.0:
        f = font(30)
        dr.text((MW / 2, 200), "Remember.", font=f,
                fill=mix_col((200, 210, 230), GOLD, 0.5), anchor="ma")


SCENES = [(0.0, scene1), (4.0, scene2), (10.5, scene3), (14.5, scene4),
          (19.5, scene5), (25.0, scene6), (31.0, scene7), (35.0, scene8),
          (40.0, scene8)]


def render_frame(t):
    idx = 0
    for i, (t0, _) in enumerate(SCENES):
        if t >= t0:
            idx = i
    img, dr = scene_room_base(t)
    SCENES[idx][1](img, dr, t)

    grain = Image.effect_noise((MW, MH), 18).convert("RGB")
    img = Image.blend(img, grain, 0.04)

    vign = Image.new("L", (MW, MH), 0)
    dv = ImageDraw.Draw(vign)
    dv.ellipse([-160, -160, MW + 160, MH + 160], fill=255)
    vign = vign.filter(ImageFilter.GaussianBlur(90))
    black = Image.new("RGB", (MW, MH), (0, 0, 0))
    img = Image.composite(img, black, vign.point(lambda v: int(60 + v * 0.76)))

    frame = img.resize((W, H), Image.LANCZOS)
    if t < 0.5:
        frame = Image.blend(frame, Image.new("RGB", (W, H), (0, 0, 0)),
                            1.0 - smooth(t / 0.5))
    if t > DUR - 0.7:
        frame = Image.blend(frame, Image.new("RGB", (W, H), (0, 0, 0)),
                            smooth((t - (DUR - 0.7)) / 0.7))
    return frame


def build_music(path, sr=44100):
    import random
    import wave
    n = int(DUR * sr)
    buf = [0.0] * n
    for i in range(n):
        t = i / sr
        v = 0.0
        v += 0.09 * math.sin(2 * math.pi * 55 * t) * (0.8 + 0.2 * math.sin(2 * math.pi * 0.25 * t))
        if t < 10.5 or t >= 35.0:
            v += 0.05 * math.sin(2 * math.pi * 110.3 * t)
        if 19.5 <= t < 25.0:
            e = (t - 19.5) / 5.5
            v += 0.05 * e * math.sin(2 * math.pi * (160 + 120 * e) * t)
        if 25.0 <= t < 35.0:
            e = smooth((t - 25.0) / 2.0)
            fade = 1.0 - smooth((t - 33.4) / 1.6)
            v += e * fade * (0.055 * math.sin(2 * math.pi * 130.8 * t) +
                             0.045 * math.sin(2 * math.pi * 164.8 * t + 0.5) +
                             0.04 * math.sin(2 * math.pi * 196.0 * t + 1.0))
        if t >= 35.0:
            v += 0.05 * math.sin(2 * math.pi * 65.4 * t)
        buf[i] = v
    rnd = random.Random(9)
    for _ in range(24):
        t0 = rnd.uniform(0.5, 10.2)
        i0 = int(t0 * sr)
        for j in range(int(0.003 * sr)):
            if i0 + j < n:
                buf[i0 + j] += 0.04 * (rnd.random() * 2 - 1) * math.exp(-j / (0.0008 * sr))
    for k in range(8):
        bt = 10.5 + k * 0.5
        i0 = int(bt * sr)
        for j in range(int(0.012 * sr)):
            if i0 + j < n:
                buf[i0 + j] += 0.18 * math.exp(-j / (0.004 * sr)) * \
                    math.sin(2 * math.pi * 2000 * j / sr)
    for k in range(10):
        bt = 14.6 + k * 0.5
        i0 = int(bt * sr)
        for j in range(int(0.16 * sr)):
            if i0 + j < n:
                th = j / sr
                env = math.exp(-th / 0.07) * (0.5 + 0.5 * math.sin(2 * math.pi * 30 * th))
                buf[i0 + j] += 0.22 * env * math.sin(2 * math.pi * 880 * th)
    for k, f in enumerate((261.6, 329.6, 392.0, 523.3)):
        i0 = int((31.0 + k * 0.5) * sr)
        for j in range(int(2.0 * sr)):
            if i0 + j < n:
                th = j / sr
                buf[i0 + j] += 0.10 * math.exp(-th / 0.9) * \
                    math.sin(2 * math.pi * f * th)
    peak = max(abs(x) for x in buf) or 1.0
    g = 0.72 / peak
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"".join(
            int(clamp(x * g, -1.0, 1.0) * 32767).to_bytes(2, "little",
                                                          signed=True)
            for x in buf))


def main():
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(OUT_VIDEO), exist_ok=True)
    if "--previews" in sys.argv:
        for tt in (1.8, 6.5, 12.0, 17.0, 21.5, 26.8, 33.0, 37.5):
            render_frame(tt).resize((W // 2, H // 2), Image.LANCZOS).save(
                os.path.join(PREVIEW_DIR, f"phone{tt:05.2f}.jpg"), quality=88)
            print("preview", tt, flush=True)
        return

    import imageio_ffmpeg
    n_frames = int(round(DUR * FPS))
    writer = imageio_ffmpeg.write_frames(
        OUT_VIDEO, (W, H), fps=FPS, bitrate=4_200_000, pix_fmt_out="yuv420p",
        output_params=["-movflags", "+faststart"])
    writer.send(None)
    for nf in range(n_frames):
        writer.send(render_frame(nf / FPS).tobytes())
        if nf % 120 == 0:
            print(f"frame {nf}/{n_frames}", flush=True)
    writer.close()
    print("video track done:", OUT_VIDEO, flush=True)


if __name__ == "__main__":
    main()
