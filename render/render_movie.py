#!/usr/bin/env python3
"""Cinematic 30s Ramayana mini-movie: 5 scenes, camera moves, crossfades,
film grain, vignette and letterbox. Pure Pillow + imageio-ffmpeg.

Usage:
    python3 render/render_movie.py                 # full 30s render -> rama_movie_30s.mp4
    python3 render/render_movie.py --previews      # key frames only -> preview/*.jpg
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont
import imageio_ffmpeg

W, H = 1280, 720
FPS = 24
DUR = 30.0
OVERLAP = 0.8                       # crossfade length
SCENE_D = (DUR + 4 * OVERLAP) / 5   # 6.64 s per scene
MW, MH = 1920, 1080                 # master canvas per scene
BAR = 62                            # letterbox bar height

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEW_DIR = os.path.join(ROOT, "preview")
OUT_MP4 = os.path.join(ROOT, "rama_movie_30s.mp4")


# ---------------------------------------------------------------- utilities
def clamp(v, a, b):
    return max(a, min(b, v))


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mix_col(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


_RADIAL = None


def radial():
    """256x256 gradient, 0 at centre -> 255 at edge."""
    global _RADIAL
    if _RADIAL is None:
        _RADIAL = Image.radial_gradient("L")
    return _RADIAL


def vgrad(size, top, bottom):
    w, h = size
    img = Image.new("RGB", (1, h))
    dr = ImageDraw.Draw(img)
    for y in range(h):
        dr.point((0, y), fill=mix_col(top, bottom, y / max(1, h - 1)))
    return img.resize((w, h))


def glow(img, cx, cy, rx, ry, color, max_alpha):
    """Soft elliptical light composited onto img (fades to 0 at edges)."""
    rx, ry = int(rx), int(ry)
    if rx < 2 or ry < 2:
        return
    box = (int(cx) - rx, int(cy) - ry, int(cx) + rx, int(cy) + ry)
    m = radial().resize((2 * rx, 2 * ry))
    a = m.point(lambda v: int(max_alpha * max(0.0, (179.0 - v) / 179.0) ** 1.7))
    tile = Image.new("RGB", (2 * rx, 2 * ry), color)
    img.paste(tile, (box[0], box[1]), a)


def rot_pt(p, ang, around):
    s, c = math.sin(ang), math.cos(ang)
    dx, dy = p[0] - around[0], p[1] - around[1]
    return (around[0] + dx * c - dy * s, around[1] + dx * s + dy * c)


def stroke(dr, pts, width, col):
    """Capsule polyline: round-jointed thick line + cap dots."""
    if len(pts) < 2:
        return
    dr.line([tuple(p) for p in pts], fill=col, width=int(width), joint="curve")
    r = width / 2
    for p in (pts[0], pts[-1]):
        dr.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)


def bulge_pt(a, b, amount, side=1):
    """Midpoint of a,b pushed sideways (perpendicular)."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy) or 1.0
    return (mx - side * amount * dy / ln, my + side * amount * dx / ln)


def load_font(size, bold=True):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


# ---------------------------------------------------------------- figures
def draw_person(dr, x, ground, h, col, *, facing=1, ph=None, pose=None,
                crown=False, lw_scale=1.0):
    """Silhouette figure anchored at (x, ground) with height h.

    Pose targets are RELATIVE: legs to (x, ground), arms to the shoulder,
    in units of h. ph -> walking cycle phase; pose -> explicit pose dict.
    """
    if pose is None:
        pose = walk_pose(ph or 0.0)

    hip = (x, ground - 0.50 * h)
    sh = (x + facing * pose.get("lean", 0.0) * h, ground - 0.82 * h)
    head_r = 0.072 * h
    head_c = (sh[0] + facing * pose.get("head_dx", 0.02) * h,
              ground - 0.935 * h)
    lw = max(3, int(0.075 * h * lw_scale))

    def lim(a, b, bulge, side):
        mid = bulge_pt(a, b, bulge, side)
        stroke(dr, [a, mid, b], lw, col)

    for leg_key in ("f1", "f2"):
        fx, fy = pose[leg_key]
        foot = (x + fx * h, ground + fy * h)
        lim(hip, foot, pose.get("knee", 0.05) * h, -facing)
        toe = (foot[0] + facing * 0.055 * h, foot[1] + 1)
        stroke(dr, [foot, toe], lw, col)

    stroke(dr, [hip, sh], int(lw * 1.35), col)

    for arm_key in ("a1", "a2"):
        ax, ay = pose[arm_key]
        hand = (sh[0] + ax * h * facing, sh[1] + ay * h)
        lim(sh, hand, pose.get("elbow", 0.05) * h, -facing)

    dr.ellipse([head_c[0] - head_r, head_c[1] - head_r,
                head_c[0] + head_r, head_c[1] + head_r], fill=col)
    if crown:
        cw = head_r * 1.15
        cy = head_c[1] - head_r * 0.72
        for k in (-1, 0, 1):
            tx = head_c[0] + k * cw * 0.62
            ty = cy - (head_r * 1.15 if k == 0 else head_r * 0.7)
            dr.polygon([(tx - cw * 0.28, cy), (tx + cw * 0.28, cy),
                        (tx, ty)], fill=col)
    return head_c, sh, hip


def walk_pose(ph, arm_amp=0.11, leg_amp=0.17, lift=0.10):
    s = math.sin(ph)
    c = math.cos(ph)
    y0 = 0.0
    f1 = (leg_amp * s, y0 - lift * max(0.0, s))
    f2 = (-leg_amp * s, y0 - lift * max(0.0, -s))
    return {
        "f1": f1, "f2": f2,
        "a1": (arm_amp * s, 0.30 - 0.03 * abs(c)),
        "a2": (-arm_amp * s, 0.30 - 0.03 * abs(c)),
        "knee": 0.055, "elbow": 0.05,
        "lean": 0.015,
    }


def standing_pose(arm_drop=0.28):
    return {
        "f1": (-0.06, 0.0), "f2": (0.06, 0.0),
        "a1": (0.11, arm_drop), "a2": (-0.11, arm_drop),
        "knee": 0.03, "elbow": 0.03, "lean": 0.0, "head_dx": 0.0,
    }


def namaste_pose():
    return {
        "f1": (-0.05, 0.0), "f2": (0.05, 0.0),
        "a1": (0.075, 0.235), "a2": (0.105, 0.25),
        "knee": 0.03, "elbow": 0.11, "lean": 0.0, "head_dx": 0.0,
    }


# ---------------------------------------------------------------- scenery
def mountains(dr, w, h, base_y, amp, col, seed, x_off=0.0, span=None):
    rnd = random.Random(seed)
    span = span or w
    n = 9
    pts = []
    for i in range(n + 1):
        px = ((i / n) * span - x_off) % span
        if i == n:
            px = span
        py = base_y - amp * (0.35 + 0.65 * rnd.random())
        pts.append((px, py))
    pts = sorted(pts)
    poly = [(-50, h)] + [(x, y) for x, y in pts if -60 <= x <= w + 60] + \
           [(w + 50, h)]
    dr.polygon(poly, fill=col)


def tree(dr, x, base_y, s, col):
    tw = 0.10 * s
    dr.polygon([(x - tw, base_y), (x + tw, base_y),
                (x + tw * 0.4, base_y - 0.62 * s),
                (x - tw * 0.4, base_y - 0.62 * s)], fill=col)
    for (dx, dy, r) in ((-0.13, 0.56, 0.22), (0.13, 0.53, 0.24),
                        (0.0, 0.74, 0.26)):
        dr.ellipse([x + dx * s - r * s, base_y - dy * s - r * s * 0.8,
                    x + dx * s + r * s, base_y - dy * s + r * s * 0.8],
                   fill=col)


def stars(dr, w, h, seed, ymax, n=90, t=0.0):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(0, ymax)
        tw = 0.55 + 0.45 * math.sin(t * 2.1 + rnd.uniform(0, 6.28))
        a = int(200 * tw)
        r = rnd.choice((1, 1, 1, 2))
        dr.ellipse([x - r, y - r, x + r, y + r], fill=(a, a, a))


# ---------------------------------------------------------------- scene 1
def s1_draw(lt, img, dr, cam):
    z = cam[2]
    dr = ImageDraw.Draw(img)
    img.paste(vgrad((MW, MH), (38, 24, 66), (255, 158, 74)), (0, 0))

    sun_x, sun_y = MW * 0.70, MH * 0.66
    glow(img, sun_x, sun_y, 620, 480, (255, 190, 90), 150)
    dr = ImageDraw.Draw(img)
    dr.ellipse([sun_x - 64, sun_y - 64, sun_x + 64, sun_y + 64],
               fill=(255, 236, 180))

    mountains(dr, MW, MH, MH * 0.60, 130, (84, 48, 84), 11, cam[0] * 0.06)

    palace = (44, 26, 58)
    base_y = MH * 0.72
    for (bx, bw, bh) in ((0.05, 0.16, 0.30), (0.24, 0.13, 0.40),
                         (0.40, 0.20, 0.34), (0.63, 0.14, 0.44),
                         (0.80, 0.15, 0.28)):
        x0, ww, hh = bx * MW, bw * MW, bh * MH
        dr.rectangle([x0, base_y - hh, x0 + ww, base_y], fill=palace)
        dome_r = ww * 0.42
        dcx = x0 + ww / 2
        dr.ellipse([dcx - dome_r, base_y - hh - dome_r * 1.2,
                    dcx + dome_r, base_y - hh + dome_r * 0.3], fill=palace)
        dr.polygon([(dcx - dome_r, base_y - hh - dome_r * 0.45),
                    (dcx + dome_r, base_y - hh - dome_r * 0.45),
                    (dcx, base_y - hh - dome_r * 1.9)], fill=palace)
        for wy in range(int(base_y - hh * 0.8), int(base_y - 30), 70):
            for wx in range(int(x0 + 18), int(x0 + ww - 24), 46):
                dr.rectangle([wx, wy, wx + 12, wy + 26], fill=(255, 200, 120))

    x_off = cam[0] * 0.10
    pl = (30, 18, 44)
    ground_y = MH * 0.86
    for px in (0.06, 0.94):
        cx = px * MW - x_off * (1 if px > 0.5 else -1)
        dr.rectangle([cx - 34, MH * 0.10, cx + 34, ground_y], fill=pl)
        dr.rectangle([cx - 52, MH * 0.085, cx + 52, MH * 0.115], fill=pl)
        dr.rectangle([cx - 52, ground_y - 26, cx + 52, ground_y + 10], fill=pl)

    dr.rectangle([MW * 0.30, ground_y - 14, MW * 0.70, ground_y + 40],
                 fill=(52, 30, 52))

    fig_col = (22, 12, 34)
    hx = MW * 0.50 - x_off * 0.3
    glow(img, hx, ground_y - 170, 300, 240, (255, 210, 130), 70)
    dr = ImageDraw.Draw(img)
    draw_person(dr, hx - 150, ground_y, 190, fig_col, facing=1,
                pose=namaste_pose(), lw_scale=1.05)
    draw_person(dr, hx + 150, ground_y, 185, fig_col, facing=-1,
                pose=namaste_pose(), lw_scale=1.05)
    draw_person(dr, hx, ground_y, 235, fig_col, facing=1,
                pose=namaste_pose(), crown=True, lw_scale=1.1)

    rnd = random.Random(5)
    for _ in range(40):
        px = (rnd.uniform(0, MW) - cam[0] * 0.25) % MW
        py = rnd.uniform(MH * 0.25, MH * 0.9) - (lt * 8 % MH)
        py = (py % (MH * 0.7)) + MH * 0.2
        r = rnd.uniform(1, 2.6)
        a = int(90 + 60 * math.sin(lt * 2 + px))
        dr.ellipse([px - r, py - r, px + r, py + r], fill=(255, 224, 160, a))


def s1_cam(lt):
    u = smooth(lt / SCENE_D)
    return (MW / 2, MH * 0.56, 1.0 + 0.20 * u)


# ---------------------------------------------------------------- scene 2
BOW_T1 = (1210.0, 368.0)
BOW_T2 = (1210.0, 852.0)
SNAP_T = 3.6


def bezier(p0, p1, p2, t):
    mt = 1 - t
    return (mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
            mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1])


def bow_points(bend):
    mid = (1310.0 + 80.0 * bend, 610.0)
    ctrl = (2 * mid[0] - (BOW_T1[0] + BOW_T2[0]) / 2,
            2 * mid[1] - (BOW_T1[1] + BOW_T2[1]) / 2)
    pts = [bezier(BOW_T1, ctrl, BOW_T2, i / 36) for i in range(37)]
    return pts, mid


def s2_draw(lt, img, dr, cam):
    img.paste(vgrad((MW, MH), (16, 16, 38), (58, 52, 74)), (0, 0))
    dr = ImageDraw.Draw(img)

    floor_y = 880
    dr.rectangle([0, floor_y, MW, MH], fill=(64, 58, 78))
    for i in range(1, 7):
        y = floor_y + (MH - floor_y) * (i / 7) ** 1.4
        dr.line([(0, y), (MW, y)], fill=(52, 46, 66), width=3)
    for i in range(-6, 13):
        x0 = MW / 2 + i * 150 - cam[0] * 0.15
        dr.line([(x0, floor_y), (MW / 2 + i * 420 - cam[0] * 0.15, MH)],
                fill=(52, 46, 66), width=3)

    shafts = Image.new("RGBA", (MW, MH), (0, 0, 0, 0))
    sdr = ImageDraw.Draw(shafts)
    for (sx, sw) in ((0.30, 190), (0.70, 240)):
        x0 = sx * MW - cam[0] * 0.1
        sdr.polygon([(x0, 0), (x0 + sw, 0), (x0 + sw * 0.35, floor_y),
                     (x0 - sw * 0.05, floor_y)], fill=(255, 226, 160, 40))
    img.paste(shafts, (0, 0), shafts)
    dr = ImageDraw.Draw(img)

    wall = (30, 28, 54)
    for px in (0.10, 0.90):
        cx = px * MW - cam[0] * 0.1
        dr.rectangle([cx - 40, 0, cx + 40, floor_y], fill=wall)
        dr.rectangle([cx - 58, 0, cx + 58, 26], fill=wall)

    stand = (26, 24, 46)
    dr.rectangle([1040, 300, 1062, floor_y], fill=stand)
    dr.rectangle([1400, 300, 1422, floor_y], fill=stand)
    dr.rectangle([1030, floor_y - 16, 1432, floor_y], fill=stand)

    gold = (208, 168, 82)
    string_col = (235, 225, 200)
    if lt < SNAP_T:
        bend = smooth((lt - 2.6) / 1.0) if lt > 2.6 else 0.0
        pts, mid = bow_points(bend)
        stroke(dr, pts, 16, gold)
        dr.line([BOW_T1, BOW_T2], fill=string_col, width=4)
        for tip in (BOW_T1, BOW_T2):
            dr.ellipse([tip[0] - 9, tip[1] - 9, tip[0] + 9, tip[1] + 9],
                       fill=gold)
    else:
        bt = lt - SNAP_T
        ang = 0.85 * smooth(bt / 0.7)
        upper = bow_points(1.0)[0][:19]
        lower = bow_points(1.0)[0][18:]
        fall = smooth(bt / 0.7)
        h1t = [rot_pt(p, -ang, BOW_T1) for p in upper]
        h1t = [(p[0] - 50 * fall, p[1] + 400 * fall) for p in h1t]
        h2t = [rot_pt(p, ang, BOW_T2) for p in lower]
        h2t = [(p[0] + 40 * fall, p[1] + 20 * fall) for p in h2t]
        stroke(dr, h1t, 14, gold)
        stroke(dr, h2t, 14, gold)
        if bt < 0.45:
            m1, m2 = h1t[-1], h2t[0]
            dr.line([m1, m2], fill=string_col, width=3)

    flash_a = max(0.0, 1.0 - (lt - SNAP_T) / 0.55) if lt >= SNAP_T else 0.0
    if flash_a > 0:
        flash_a = flash_a ** 1.6
        glow(img, 1210, 610, 900 * (1 + (1 - flash_a)), 700, (255, 250, 235),
             int(235 * flash_a))
        dr = ImageDraw.Draw(img)

    if lt < 2.6:
        pose = walk_pose(lt * 5.2)
        rx = lerp(240, 1150, smooth(lt / 2.6))
    elif lt < SNAP_T:
        pose = {
            "f1": (-0.07, 0.0), "f2": (0.07, 0.0),
            "a1": (0.27, 0.02), "a2": (0.20, 0.30),
            "knee": 0.03, "elbow": 0.05, "lean": 0.03, "head_dx": 0.02,
        }
        rx = 1150
    else:
        pose = {
            "f1": (-0.06, 0.0), "f2": (0.06, 0.0),
            "a1": (0.14, -0.42), "a2": (-0.10, -0.40),
            "knee": 0.03, "elbow": 0.05, "lean": 0.0, "head_dx": 0.0,
        }
        rx = 1150

    if lt > SNAP_T + 0.2:
        ga = smooth((lt - SNAP_T - 0.2) / 1.2)
        glow(img, 1150, 640, 520 * ga + 120, 460 * ga + 100, (255, 216, 140),
             int(95 * ga))
        dr = ImageDraw.Draw(img)

    draw_person(dr, rx, 960, 330, (20, 18, 40), facing=1, pose=pose,
                crown=True, lw_scale=1.05)

    rnd = random.Random(9)
    if lt > SNAP_T:
        sa = max(0.0, 1.0 - (lt - SNAP_T) / 2.2)
        for _ in range(26):
            px = 1210 + rnd.uniform(-260, 260) + rnd.uniform(-1, 1) * lt * 40
            py = 610 + rnd.uniform(-300, 300) - (lt - SNAP_T) * rnd.uniform(60, 160)
            r = rnd.uniform(1.5, 3.5)
            dr.ellipse([px - r, py - r, px + r, py + r],
                       fill=(255, 240, 190))


def s2_cam(lt):
    if lt < 2.6:
        u = smooth(lt / 2.6)
        return (lerp(MW * 0.30, MW * 0.53, u), MH * 0.55, 1.15)
    u = smooth((lt - 2.6) / (SCENE_D - 2.6))
    return (lerp(MW * 0.53, MW * 0.56, u), MH * 0.52, 1.15 + 0.22 * u)


# ---------------------------------------------------------------- scene 3
def s3_draw(lt, img, dr, cam):
    img.paste(vgrad((MW, MH), (30, 22, 62), (214, 104, 58)), (0, 0))
    dr = ImageDraw.Draw(img)

    sun_x = MW * 0.18 - cam[0] * 0.05
    sun_y = MH * 0.68
    glow(img, sun_x, sun_y, 420, 300, (255, 170, 90), 140)
    dr = ImageDraw.Draw(img)
    dr.ellipse([sun_x - 46, sun_y - 46, sun_x + 46, sun_y + 46],
               fill=(255, 214, 140))

    mountains(dr, MW, MH, MH * 0.62, 110, (66, 40, 74), 21, cam[0] * 0.10)

    ground_y = 850
    dr.rectangle([0, ground_y, MW, MH], fill=(30, 22, 44))
    dr.rectangle([0, ground_y, MW, ground_y + 14], fill=(46, 34, 58))

    far = (36, 26, 56)
    for i in range(14):
        x = ((i * 262 - cam[0] * 0.45) % (MW + 700)) - 350
        tree(dr, x, ground_y - 8, 250 + (i % 3) * 55, far)

    midc = (24, 18, 42)
    for i in range(9):
        x = ((i * 380 - cam[0] * 0.75) % (MW + 900)) - 450
        tree(dr, x, ground_y + 40, 380 + (i % 4) * 70, midc)

    near = (14, 11, 28)
    for i in range(4):
        x = ((i * 640 - cam[0] * 1.05) % (MW + 1300)) - 650
        tree(dr, x, MH + 30, 760 + (i % 2) * 120, near)

    figs = ((MW * 0.40, 320, 1, True), (MW * 0.52, 282, 1, False),
            (MW * 0.63, 305, 1, False))
    col = (10, 8, 22)
    for i, (fx, fh, fc, is_rama) in enumerate(figs):
        pose = walk_pose(lt * 4.6 + i * 2.1)
        draw_person(dr, fx, ground_y + 6, fh, col, facing=fc, pose=pose,
                    crown=is_rama, lw_scale=1.05)
        if is_rama:
            bow_dx, bow_dy = 0.16 * fh, -0.30 * fh
            p0 = (fx + fc * 0.02 * fh, ground_y - 0.80 * fh)
            p1 = (p0[0] + fc * 0.34 * fh, p0[1] + 0.34 * fh)
            stroke(dr, [p0, p1], 7, col)

    rnd = random.Random(31)
    for _ in range(26):
        fx = ((rnd.uniform(0, MW) - cam[0] * 0.9) % MW)
        fy = rnd.uniform(MH * 0.35, ground_y)
        pul = 0.5 + 0.5 * math.sin(lt * 2.4 + fx * 0.05)
        r = 1.6 + 1.6 * pul
        dr.ellipse([fx - r, fy - r, fx + r, fy + r],
                   fill=(255, 232, 130, int(200 * pul)))


def s3_cam(lt):
    u = smooth(lt / SCENE_D)
    cx = lerp(MW * 0.44, MW * 0.58, u)
    sway = 6 * math.sin(lt * 0.9)
    return (cx + sway, MH * 0.56, 1.22)


# ---------------------------------------------------------------- scene 4
S4_MW = 3840
LEAP_T = 5.4


def s4_draw(lt, img, dr, cam):
    img.paste(vgrad((S4_MW, MH), (5, 8, 26), (24, 34, 66)), (0, 0))
    dr = ImageDraw.Draw(img)
    stars(dr, S4_MW, MH, 77, MH * 0.55, n=160, t=lt)

    moon_x, moon_y = 2900, 260
    glow(img, moon_x, moon_y, 520, 460, (200, 215, 255), 120)
    dr = ImageDraw.Draw(img)
    dr.ellipse([moon_x - 74, moon_y - 74, moon_x + 74, moon_y + 74],
               fill=(238, 244, 255))
    for (mx, my, mr) in ((moon_x - 22, moon_y - 14, 13),
                         (moon_x + 18, moon_y + 22, 10),
                         (moon_x + 30, moon_y - 30, 7)):
        dr.ellipse([mx - mr, my - mr, mx + mr, my + mr],
                   fill=(214, 224, 244))

    sea_y = 620
    img.paste(vgrad((S4_MW, MH - sea_y), (36, 48, 88), (10, 14, 34)),
               (0, sea_y))
    dr = ImageDraw.Draw(img)

    for i in range(8):
        y = sea_y + 18 + (i / 8) ** 1.6 * (MH - sea_y)
        ph = lt * 1.1 + i * 0.9
        amp = 5 + i * 2
        pts = [(x, y + amp * math.sin(x / 150 + ph))
               for x in range(0, int(S4_MW), 120)]
        dr.line(pts, fill=(26, 34, 62), width=3)

    path = Image.new("RGBA", (S4_MW, MH - sea_y), (0, 0, 0, 0))
    pdr = ImageDraw.Draw(path)
    rnd = random.Random(4)
    for _ in range(70):
        y = rnd.uniform(6, MH - sea_y - 4)
        depth = (y - 6) / max(1.0, MH - sea_y - 10)
        spread = 60 + 260 * depth
        px = moon_x + rnd.uniform(-spread, spread)
        wln = rnd.uniform(20, 70) * (0.5 + depth)
        a = int(95 * (1 - depth * 0.55) * (0.5 + 0.5 * math.sin(lt * 1.8 + px * 0.02)))
        pdr.line([(px - wln / 2, y), (px + wln / 2, y)],
                 fill=(190, 205, 240, a), width=2)
    img.paste(path, (0, sea_y), path)
    dr = ImageDraw.Draw(img)

    lanka_x = 3560
    lk = (12, 14, 30)
    for (bx, bw, bh) in ((-70, 130, 60), (40, 90, 95), (120, 150, 55),
                         (250, 80, 80), (320, 130, 48)):
        dr.rectangle([lanka_x + bx, sea_y - bh, lanka_x + bx + bw, sea_y],
                     fill=lk)
    dr.polygon([(lanka_x + 40, sea_y - 95), (lanka_x + 130, sea_y - 95),
                (lanka_x + 85, sea_y - 150)], fill=lk)
    dr.polygon([(lanka_x + 270, sea_y - 80), (lanka_x + 330, sea_y - 80),
                (lanka_x + 300, sea_y - 120)], fill=lk)

    u = clamp(lt / LEAP_T, 0.0, 1.0)
    hx = lerp(-260, S4_MW + 260, u)
    hy = 520 - 150 * math.sin(math.pi * u) + 14 * math.sin(lt * 2.2)
    if u < 1.0:
        du = 0.02
        dx = lerp(-260, S4_MW + 260, u + du) - hx
        dy = (520 - 150 * math.sin(math.pi * (u + du))) - \
             (520 - 150 * math.sin(math.pi * u))
        theta = math.atan2(dy, dx)
    else:
        theta = 0.35

    fh = 330
    cx_, cy_ = hx, hy
    ca, sa = math.cos(theta), math.sin(theta)

    def T(p):
        return (cx_ + p[0] * ca - p[1] * sa, cy_ + p[0] * sa + p[1] * ca)

    hip_l = (0.0, 0.0)
    sh_l = (0.20 * fh, -0.16 * fh)
    head_l = (0.33 * fh, -0.24 * fh)
    hand1_l = (0.46 * fh, -0.13 * fh)
    hand2_l = (0.42 * fh, -0.02 * fh)
    foot1_l = (-0.34 * fh, 0.10 * fh)
    foot2_l = (-0.24 * fh, 0.20 * fh)

    col = (8, 8, 20)
    lw = int(0.055 * fh)
    stroke(dr, [T(hip_l), T(sh_l)], int(lw * 1.4), col)
    stroke(dr, [T(sh_l), T(hand1_l)], lw, col)
    stroke(dr, [T(sh_l), T(hand2_l)], lw, col)
    stroke(dr, [T(hip_l), T(foot1_l)], lw, col)
    stroke(dr, [T(hip_l), T(foot2_l)], lw, col)
    hr = 0.075 * fh
    hc = T(head_l)
    dr.ellipse([hc[0] - hr, hc[1] - hr, hc[0] + hr, hc[1] + hr], fill=col)
    tail0 = T((-0.10 * fh, -0.10 * fh))
    tail1 = T((-0.46 * fh, -0.34 * fh + 0.10 * fh * math.sin(lt * 6)))
    stroke(dr, [tail0, T((-0.28 * fh, -0.18 * fh)), tail1], int(lw * 0.8), col)

    if u > 0.02 and u < 1.0:
        glow(img, cx_ - 70, cy_ + 10, 320, 150, (255, 244, 214), 46)
        glow(img, cx_, cy_ - 20, 140, 100, (255, 250, 235), 60)

    if lt > LEAP_T:
        ga = smooth((lt - LEAP_T) / 1.0)
        lx = lerp(-260, S4_MW + 260, 1.0)
        glow(img, min(lx, S4_MW - 200), 500, 420 * ga, 300 * ga,
             (255, 230, 170), int(90 * ga))


def s4_cam(lt):
    u = clamp(lt / LEAP_T, 0.0, 1.0)
    hx = lerp(-260, S4_MW + 260, u)
    cx = clamp(hx + 110, MW / 2, S4_MW - MW / 2)
    if lt > LEAP_T:
        cx = S4_MW - MW / 2
    return (cx, MH * 0.56, 1.2)


# ---------------------------------------------------------------- scene 5
_RAYS = None


def rays_layer():
    global _RAYS
    if _RAYS is None:
        layer = Image.new("RGBA", (MW, MH), (0, 0, 0, 0))
        dr = ImageDraw.Draw(layer)
        c = (MW / 2, MH * 0.46)
        for k in range(14):
            a0 = k * (360 / 14)
            dr.polygon(
                [(c[0], c[1]),
                 (c[0] + 1400 * math.cos(math.radians(a0 - 2.6)),
                  c[1] + 1400 * math.sin(math.radians(a0 - 2.6))),
                 (c[0] + 1400 * math.cos(math.radians(a0 + 2.6)),
                  c[1] + 1400 * math.sin(math.radians(a0 + 2.6)))],
                fill=(255, 222, 150, 26))
        _RAYS = layer
    return _RAYS


def s5_draw(lt, img, dr, cam):
    img.paste(vgrad((MW, MH), (8, 12, 30), (22, 26, 52)), (0, 0))
    rays = rays_layer().rotate(lt * 4.0, resample=Image.BILINEAR,
                               center=(MW / 2, MH * 0.46))
    img.paste(rays, (0, 0), rays)

    glow(img, MW / 2, MH * 0.50, 720, 620, (255, 214, 130), 95)
    glow(img, MW / 2, MH * 0.50, 380, 330, (255, 232, 170), 120)
    dr = ImageDraw.Draw(img)

    ground_y = MH * 0.84
    ga = smooth((lt - 0.4) / 1.4)
    fig_col = mix_col((60, 40, 24), (236, 196, 118), ga)
    pose = standing_pose()
    sh_el = Image.new("RGBA", (MW, MH), (0, 0, 0, 0))
    ImageDraw.Draw(sh_el).ellipse([MW / 2 - 150, ground_y - 26,
                                   MW / 2 + 150, ground_y + 26],
                                  fill=(0, 0, 0, 110))
    img.paste(sh_el, (0, 0), sh_el)
    dr = ImageDraw.Draw(img)
    draw_person(dr, MW / 2, ground_y, 470, fig_col, facing=1, pose=pose,
                crown=True, lw_scale=1.0)

    hand_x = MW / 2 - 0.06 * 470
    hand_y = ground_y - 0.52 * 470
    p0 = (hand_x - 10, hand_y - 14)
    p1 = (p0[0] + 26, p0[1] + 0.55 * 470)
    stroke(dr, [p0, p1], 9, fig_col)
    dr.line([(p0[0] + 20, p0[1] + 6), (p0[0] + 20, p0[1] + 0.55 * 470 - 8)],
            fill=mix_col((120, 90, 50), (255, 240, 200), ga), width=3)

    rnd = random.Random(53)
    for _ in range(44):
        sp = rnd.uniform(30, 90)
        px = MW / 2 + rnd.uniform(-560, 560)
        py = (ground_y - ((lt * sp + rnd.uniform(0, 900)) % 900))
        r = rnd.uniform(1.2, 3.2)
        tw = 0.5 + 0.5 * math.sin(lt * 3 + px * 0.03)
        if abs(px - MW / 2) < 300 and py > ground_y - 560:
            continue
        dr.ellipse([px - r, py - r, px + r, py + r],
                   fill=(255, 236, 170, int(210 * tw)))


def s5_cam(lt):
    u = smooth(lt / SCENE_D)
    return (MW / 2, MH * 0.52, 1.28 - 0.28 * u)


# ---------------------------------------------------------------- assembly
SCENES = [
    {"draw": s1_draw, "cam": s1_cam, "title": "AYODHYA"},
    {"draw": s2_draw, "cam": s2_cam, "title": "THE BOW OF SHIVA"},
    {"draw": s3_draw, "cam": s3_cam, "title": "FOURTEEN YEARS"},
    {"draw": s4_draw, "cam": s4_cam, "title": "THE LEAP", "wide": True},
    {"draw": s5_draw, "cam": s5_cam, "title": ""},
]
STARTS = [i * (SCENE_D - OVERLAP) for i in range(5)]

_TITLE_FONT = None


def title_font():
    global _TITLE_FONT
    if _TITLE_FONT is None:
        _TITLE_FONT = load_font(44)
    return _TITLE_FONT


def render_scene_frame(i, lt):
    sc = SCENES[i]
    wide = sc.get("wide", False)
    mw = S4_MW if wide else MW
    img = Image.new("RGB", (mw, MH), (0, 0, 0))
    cx, cy, zoom = sc["cam"](lt)
    win_w, win_h = mw / zoom, MH / zoom
    cx = clamp(cx, win_w / 2, mw - win_w / 2)
    cy = clamp(cy, win_h / 2, MH - win_h / 2)
    cam = (cx, cy, zoom)
    dr = ImageDraw.Draw(img)
    sc["draw"](lt, img, dr, cam)

    box = (int(cx - win_w / 2), int(cy - win_h / 2),
           int(cx + win_w / 2), int(cy + win_h / 2))
    frame = img.crop(box).resize((W, H), Image.LANCZOS)
    return frame


def render_frame(t):
    active = []
    for i in range(5):
        lt = t - STARTS[i]
        if 0 <= lt < SCENE_D:
            active.append((i, lt))
    if not active:
        active = [(4, SCENE_D - 0.001)]

    frames = [(i, lt, render_scene_frame(i, lt)) for i, lt in active]

    if len(frames) == 1:
        frame = frames[0][2]
    else:
        k = smooth((t - STARTS[frames[1][0]]) / OVERLAP)
        frame = Image.blend(frames[0][2], frames[1][2], k)

    grain = Image.effect_noise((W, H), 26).convert("RGB")
    frame = Image.blend(frame, grain, 0.045)

    vign = radial().resize((W, H)).point(lambda v: int(110 * (v / 255) ** 2))
    frame.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), vign)

    dr = ImageDraw.Draw(frame)
    dr.rectangle([0, 0, W, BAR], fill=(0, 0, 0))
    dr.rectangle([0, H - BAR, W, H], fill=(0, 0, 0))

    si, lt, _ = frames[0]
    title = SCENES[si]["title"]
    if title and 0.7 < lt < 3.4:
        a = smooth((lt - 0.7) / 0.5) * smooth((3.4 - lt) / 0.5)
        fnt = title_font()
        tw = dr.textlength(title, font=fnt)
        tx, ty = 84, H - BAR - 78
        dr.text((tx + 2, ty + 2), title, font=fnt,
                fill=(int(20 * a), int(14 * a), int(10 * a)))
        dr.text((tx, ty), title, font=fnt,
                fill=(int(255 * a), int(238 * a), int(205 * a)))
        dr.line([(tx, ty + 58), (tx + tw, ty + 58)],
                fill=(int(220 * a), int(180 * a), int(110 * a)), width=2)

    if si == 4 and lt > 3.0:
        a = smooth((lt - 3.0) / 1.3)
        fnt = load_font(116)
        word = "R A M A"
        tw = dr.textlength(word, font=fnt)
        tx, ty = (W - tw) / 2, H * 0.14
        tlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(tlay).text((tx, ty), word, font=fnt,
                                  fill=(255, 240, 200, int(255 * a)))
        frame.paste(tlay, (0, 0), tlay)
        dr = ImageDraw.Draw(frame)

    if t < 0.9:
        a = 1.0 - smooth(t / 0.9)
        frame = Image.blend(frame, Image.new("RGB", (W, H), (0, 0, 0)), a)
    if t > DUR - 1.3:
        a = smooth((t - (DUR - 1.3)) / 1.3)
        frame = Image.blend(frame, Image.new("RGB", (W, H), (0, 0, 0)), a)
    return frame


def main():
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    if "--previews" in sys.argv:
        times = [0.25, 2.0, 4.6, 6.6, 8.0, 9.6, 11.0, 13.5, 16.5, 19.0,
                 21.5, 23.5, 26.0, 28.6, 29.7]
        for tt in times:
            render_frame(tt).save(
                os.path.join(PREVIEW_DIR, f"f{tt:04.1f}.jpg"), quality=82)
            print("preview", tt)
        return

    n_frames = int(round(DUR * FPS))
    writer = imageio_ffmpeg.write_frames(
        OUT_MP4, (W, H), fps=FPS, bitrate=2_800_000,
        pix_fmt_out="yuv420p",
        output_params=["-movflags", "+faststart"])
    writer.send(None)
    for n in range(n_frames):
        writer.send(render_frame(n / FPS).tobytes())
        if n % 120 == 0:
            print(f"frame {n}/{n_frames}", flush=True)
    writer.close()
    print("wrote", OUT_MP4)


if __name__ == "__main__":
    main()
