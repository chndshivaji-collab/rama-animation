#!/usr/bin/env python3
"""15-second "Rama Breaks Shiva's Bow": flat 2D characters with big eyes
over painterly golden-court backdrops, thick outlines, animation only where
it matters. 5 shots on one shared court master (plus a dedicated close-up
master), a bezier bow with grip/lift/bend/snap choreography, petals,
shockwave rings, narrator subtitles and a fully synthesized soundtrack.

Usage:
    python3 render/render_bow_15s.py                 # -> rama_bow_15s.mp4
    python3 render/render_bow_15s.py --previews      # key frames -> preview/
    python3 render/render_bow_15s.py --video-only    # skip audio mux
"""
import math
import os
import random
import subprocess
import sys
import wave

from PIL import Image, ImageDraw, ImageFilter, ImageFont
import imageio_ffmpeg

W, H = 1280, 720
FPS = 24
DUR = 15.0
MW, MH = 1920, 1080                 # court master canvas
CU_W, CU_H = 1920, 1080             # close-up master canvas
BAR = 58                            # letterbox bar height

SHOTS = [(0.0, 3.6), (3.6, 6.8), (6.8, 9.2), (9.2, 11.4), (11.4, 15.0)]
SNAP_T = 10.55                      # inside shot D

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEW_DIR = os.path.join(ROOT, "preview")
TMP_MP4 = os.path.join(ROOT, "rama_bow_15s_video.mp4")
OUT_MP4 = os.path.join(ROOT, "rama_bow_15s.mp4")
WAV_TMP = os.path.join(ROOT, "rama_bow_15s_audio.wav")

INK = (43, 28, 20)                  # thick outline colour
GOLD = (222, 178, 84)
GOLD_HI = (250, 216, 130)
STRING_COL = (238, 228, 202)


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
    if len(pts) < 2:
        return
    dr.line([tuple(p) for p in pts], fill=col, width=int(width), joint="curve")
    r = width / 2
    for p in (pts[0], pts[-1]):
        dr.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)


def outline_stroke(dr, pts, width, col, out=INK, ow=6):
    stroke(dr, pts, width + ow, out)
    stroke(dr, pts, width, col)


def bulge_pt(a, b, amount, side=1):
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy) or 1.0
    return (mx - side * amount * dy / ln, my + side * amount * dx / ln)


def bezier(p0, p1, p2, t):
    mt = 1 - t
    return (mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
            mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1])


def load_font(size, bold=True):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


# ---------------------------------------------------------------- bow state
BOW_T1 = (1100.0, 320.0)            # top tip, relaxed
BOW_T2 = (1100.0, 840.0)            # bottom tip, relaxed
BOW_MID0 = (1062.0, 580.0)          # belly (opens toward Rama on the left)
GRIP_T = 7.4                        # shot C: hands close on the grip
LIFT_T = 7.9
BEND_T = 9.2


def bow_shape(bend, lift=0.0, tilt=0.0, n=36):
    """Bezier bow: tips pull inward as bend grows, belly pushes left."""
    t1 = (BOW_T1[0] + 36 * bend, BOW_T1[1] + 62 * bend)
    t2 = (BOW_T2[0] + 36 * bend, BOW_T2[1] - 62 * bend)
    mid = (BOW_MID0[0] - 44 * bend, BOW_MID0[1])
    ctrl = (2 * mid[0] - (t1[0] + t2[0]) / 2, 2 * mid[1] - (t1[1] + t2[1]) / 2)
    pts = [bezier(t1, ctrl, t2, i / n) for i in range(n + 1)]
    anchor = mid
    if tilt or lift:
        pts = [(p[0], p[1] - lift) for p in pts]
        pts = [rot_pt(p, tilt, anchor) for p in pts]
        t1, t2, mid = rot_pt(t1, tilt, anchor), rot_pt(t2, tilt, anchor), mid
    return pts, mid, t1, t2


def bow_state(lt):
    """-> (mode, bend, lift, tilt) where mode in rest/held/lifted/bent/snapped."""
    if lt < GRIP_T:
        return "rest", 0.0, 0.0, 0.0
    if lt < LIFT_T:
        return "held", 0.04 * smooth((lt - GRIP_T) / 0.5), 0.0, 0.0
    if lt < BEND_T:
        u = smooth((lt - LIFT_T) / 0.9)
        return "lifted", 0.08 + 0.06 * u, 30 * u, 0.10 * u
    if lt < SNAP_T:
        u = smooth((lt - BEND_T) / (SNAP_T - BEND_T))
        v = 0.035 * math.sin(lt * 46)
        return "bent", 0.14 + 0.80 * u + v, 30.0, 0.12
    return "snapped", 1.0, 30.0, 0.12


def draw_bow(dr, img, lt):
    """The court bow. Drawn exactly once per frame; returns grip point."""
    mode, bend, lift, tilt = bow_state(lt)

    if mode == "snapped":
        u = lt - SNAP_T
        pts, mid, t1, t2 = bow_shape(1.0, lift, tilt)
        up_half = pts[:19]
        lo_half = pts[18:]
        fall = smooth((u - 0.12) / 0.85)

        up = [rot_pt(p, -0.55 * smooth(u / 0.7), t1) for p in up_half]
        dy = 942 - max(p[1] for p in up)
        up = [(p[0] - 60 * fall, p[1] + dy * fall) for p in up]

        lo = [rot_pt(p, 0.45 * smooth(u / 0.7), t2) for p in lo_half]
        dy2 = 948 - max(p[1] for p in lo)
        dx2 = clamp(1300 - max(p[0] for p in lo), -400, 0)
        lo = [(p[0] + dx2 * fall, p[1] + dy2 * fall) for p in lo]

        outline_stroke(dr, up, 16, GOLD, ow=7)
        outline_stroke(dr, lo, 16, GOLD, ow=7)
        for half in (up, lo):
            for f in (0.18, 0.52, 0.86):
                i = int(f * (len(half) - 1) + 0.5)
                p = half[clamp(i, 0, len(half) - 1)]
                draw_ornament(dr, p, 8)

        if u < 0.55:
            whip = Image.new("RGBA", (MW, MH), (0, 0, 0, 0))
            wdr = ImageDraw.Draw(whip)
            k = 1.0 - u / 0.55
            s0 = up[0]
            c1 = (s0[0] - 150 * k, s0[1] - 260 * k * math.sin(u * 34))
            c2 = (s0[0] - 40 * k, s0[1] - 420 * k)
            wpts = [bezier(s0, c1, c2, i / 12) for i in range(13)]
            wdr.line([tuple(p) for p in wpts], fill=STRING_COL, width=3)
            img.paste(whip, (0, 0), whip)

        return (up[-1][0] + lo[0][0]) / 2, (up[-1][1] + lo[0][1]) / 2

    pts, mid, t1, t2 = bow_shape(bend, lift, tilt)

    if mode in ("rest", "held"):
        dr.line([t1, t2], fill=STRING_COL, width=4)
    outline_stroke(dr, pts, 18, GOLD, ow=7)
    for tip in (t1, t2):
        dr.ellipse([tip[0] - 10, tip[1] - 10, tip[0] + 10, tip[1] + 10],
                   fill=GOLD_HI, outline=INK, width=3)
    for f in (0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9):
        i = int(f * 36 + 0.5)
        draw_ornament(dr, pts[i], 7)

    gy = pts[18][1]
    for dy in (-34, -22, 22, 34):
        p = bezier(pts[18], (2 * mid[0] - (t1[0] + t2[0]) / 2,
                             2 * mid[1] - (t1[1] + t2[1]) / 2),
                   t2, 0.5)
        d = (0, dy)
        dr.line([(p[0] - 16 + d[0] * 0.2, p[1] + dy),
                 (p[0] + 16 + d[0] * 0.2, p[1] + dy)],
                fill=mix_col(GOLD, INK, 0.45), width=5)
    return mid[0], mid[1]


def draw_ornament(dr, p, r):
    dr.polygon([(p[0], p[1] - r), (p[0] + r, p[1]), (p[0], p[1] + r),
                (p[0] - r, p[1])], fill=GOLD_HI, outline=INK)


# ---------------------------------------------------------------- figures
def shadow_ellipse(dr, x, ground, w, floor_col):
    dr.ellipse([x - w, ground - 12, x + w, ground + 14],
               fill=mix_col(floor_col, (10, 6, 8), 0.55))


def eye(dr, hx, hy, r, facing, look=0.0):
    ew, eh = r * 0.62, r * 0.50
    ex, ey = hx + facing * r * 0.34, hy - r * 0.02
    dr.ellipse([ex - ew, ey - eh, ex + ew, ey + eh], fill=(255, 250, 242),
               outline=INK, width=3)
    pr = eh * 0.62
    px = ex + facing * ew * 0.42 + facing * look * ew * 0.2
    dr.ellipse([px - pr, ey - pr, px + pr, ey + pr], fill=(28, 18, 16))
    dr.ellipse([px - pr * 0.35 - pr * 0.2, ey - pr * 0.55,
                px - pr * 0.2, ey - pr * 0.25], fill=(255, 255, 255))
    brow_y = ey - eh - r * 0.16
    dr.line([(ex - ew * 0.9, brow_y + r * 0.05),
             (ex + ew * 0.9, brow_y - r * 0.04)], fill=INK, width=3)


def mouth(dr, hx, hy, r, facing, kind="smile"):
    mx, my = hx + facing * r * 0.42, hy + r * 0.42
    if kind == "smile":
        dr.arc([mx - r * 0.22, my - r * 0.16, mx + r * 0.22, my + r * 0.18],
               15, 165, fill=INK, width=3)
    elif kind == "effort":
        dr.line([(mx - r * 0.18, my), (mx + r * 0.18, my - r * 0.05)],
                fill=INK, width=4)
    else:
        dr.ellipse([mx - r * 0.1, my - r * 0.08, mx + r * 0.1, my + r * 0.1],
                   fill=INK)


def limb(dr, a, b, width, col, bulge=0.10, side=1):
    mid = bulge_pt(a, b, bulge, side)
    outline_stroke(dr, [a, mid, b], width, col)


def hand(dr, p, r, col):
    dr.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col,
               outline=INK, width=3)


def crown(dr, hc, r):
    gold, cy = GOLD_HI, hc[1] - r * 0.78
    w = r * 1.05
    dr.polygon([(hc[0] - w, cy), (hc[0] + w, cy),
                (hc[0] + w, cy - r * 0.22), (hc[0] - w, cy - r * 0.22)],
               fill=gold, outline=INK)
    for k, hgt in ((-1, 0.55), (0, 0.95), (1, 0.55)):
        tx = hc[0] + k * w * 0.62
        dr.polygon([(tx - w * 0.2, cy - r * 0.2), (tx + w * 0.2, cy - r * 0.2),
                    (tx, cy - r * hgt)], fill=gold, outline=INK)
    dr.ellipse([hc[0] - r * 0.14, cy - r * 0.34, hc[0] + r * 0.14,
                cy - r * 0.06], fill=(214, 60, 60), outline=INK)


RAMA_CFG = dict(skin=(226, 178, 138), hair=(26, 20, 18), cloth=(222, 168, 70),
                sash=(178, 52, 48), skirt=(214, 162, 66), crown=True,
                kind="rama")
SITA_CFG = dict(skin=(244, 200, 162), hair=(30, 22, 20), cloth=(206, 78, 108),
                sash=(250, 214, 130), skirt=(196, 70, 100), crown=False,
                kind="sita")
SAGE_CFG = dict(skin=(224, 186, 150), hair=(220, 216, 208),
                cloth=(146, 96, 52), sash=(120, 74, 40), skirt=(134, 88, 48),
                crown=False, kind="sage")
EXTRA_CFG = dict(skin=(210, 166, 130), hair=(30, 22, 18), cloth=(94, 62, 96),
                 sash=(70, 46, 72), skirt=(88, 58, 90), crown=False,
                 kind="extra")


def draw_figure(img, dr, x, ground, h, cfg, pose, facing=1, floor_col=(0, 0, 0),
                mouth_kind="smile", look=0.0):
    """Big-eyed flat-2D character, thick outlines, anchored at (x, ground)."""
    lw = max(5, int(0.062 * h))
    skin = cfg["skin"]

    reach = pose.get("reach")
    sh = (x + facing * pose.get("lean", 0.0) * h, ground - 0.80 * h)
    hip = (x, ground - 0.46 * h)
    head_r = 0.092 * h
    hc = (sh[0] + facing * pose.get("head_dx", 0.01) * h,
          ground - 0.945 * h)

    shadow_ellipse(dr, x, ground, 0.16 * h, floor_col)

    if cfg["kind"] == "sage":
        robe = cfg["cloth"]
        dr.polygon([(hip[0] - 0.15 * h, ground),
                    (hip[0] + 0.15 * h, ground),
                    (sh[0] + 0.10 * h, sh[1]),
                    (sh[0] - 0.10 * h, sh[1])], fill=robe, outline=INK)
    else:
        sw = 0.15 * h
        hem = ground - 0.13 * h
        dr.polygon([(hip[0] - sw, hip[1] - 0.02 * h),
                    (hip[0] + sw, hip[1] - 0.02 * h),
                    (hip[0] + sw * 0.75, hem),
                    (hip[0] - sw * 0.75, hem)],
                   fill=cfg["skirt"], outline=INK)
        for key, sgn in (("f1", -1), ("f2", 1)):
            fx, fy = pose[key]
            foot = (x + fx * h, ground + fy * h)
            limb(dr, (x + sgn * 0.05 * h, hem), foot,
                 int(lw * 1.15), skin, pose.get("knee", 0.05) * h, -facing)
            stroke(dr, [foot, (foot[0] + facing * 0.055 * h, foot[1] + 2)],
                   int(lw * 0.9), skin)

    outline_stroke(dr, [hip, sh], int(lw * 1.5), cfg["cloth"], ow=7)
    if cfg["kind"] in ("rama", "sita"):
        dr.line([(sh[0] - facing * 0.09 * h, sh[1] + 0.02 * h),
                 (sh[0] + facing * 0.06 * h, sh[1] + 0.16 * h)],
                fill=cfg["sash"], width=int(lw * 0.8))

    h1 = h2 = None
    for k, key in (("h1", "a1"), ("h2", "a2")):
        tgt = reach.get(k) if reach else None
        if tgt:
            end = tgt
        else:
            ax, ay = pose[key]
            end = (sh[0] + ax * h * facing, sh[1] + ay * h)
        if k == "h1":
            h1 = end
        else:
            h2 = end
        limb(dr, sh, end, lw, skin, pose.get(f"elbow{k[1]}", 0.09) * h, facing)

    for p in (h1, h2):
        if p:
            hand(dr, p, lw * 0.62, skin)

    neck_t = (sh[0] + (hc[0] - sh[0]) * 0.45, sh[1] - 0.045 * h)
    dr.rectangle([neck_t[0] - lw * 0.35, neck_t[1] - lw,
                  neck_t[0] + lw * 0.35, neck_t[1] + lw],
                 fill=skin, outline=INK)

    hr = head_r
    back = -facing
    dr.ellipse([hc[0] - hr * (1.30 if back < 0 else 0.88), hc[1] - hr * 1.12,
                hc[0] + hr * (1.30 if back > 0 else 0.88), hc[1] + hr * 1.05],
               fill=cfg["hair"], outline=INK, width=3)
    face_r = hr * 0.92
    fc = (hc[0] + facing * hr * 0.16, hc[1] + hr * 0.10)
    dr.ellipse([fc[0] - face_r, fc[1] - face_r, fc[0] + face_r, fc[1] + face_r],
               fill=skin, outline=INK, width=3)
    if cfg["kind"] == "sita":
        dr.ellipse([fc[0] - facing * face_r * 0.1 - face_r * 0.5,
                    fc[1] - face_r * 1.05,
                    fc[0] - facing * face_r * 0.1 + face_r * 0.5,
                    fc[1] - face_r * 0.1], fill=cfg["hair"])
        dr.ellipse([fc[0] + facing * 0.05 * face_r - 3,
                    fc[1] - face_r * 0.62,
                    fc[0] + facing * 0.05 * face_r + 3,
                    fc[1] - face_r * 0.3], fill=(214, 60, 60), outline=INK)
    if cfg["kind"] == "sage":
        dr.ellipse([fc[0] + facing * face_r * 0.2 - face_r * 0.45,
                    fc[1] - face_r * 0.95,
                    fc[0] + facing * face_r * 0.2 + face_r * 0.55,
                    fc[1] - face_r * 0.15], fill=cfg["hair"], outline=INK, width=2)
        beard_c = (fc[0] - facing * face_r * 0.18, fc[1] + face_r * 0.55)
        dr.ellipse([beard_c[0] - face_r * 0.5, beard_c[1] - face_r * 0.2,
                    beard_c[0] + face_r * 0.42, beard_c[1] + face_r * 0.85],
                   fill=(226, 222, 214), outline=INK, width=2)

    eye(dr, fc[0], fc[1], face_r, facing, look)
    if cfg["kind"] == "rama":
        crown(dr, fc, face_r)
    elif cfg["kind"] == "sage":
        dr.ellipse([hc[0] - hr * 0.55, hc[1] - hr * 1.35,
                    hc[0] + hr * 0.55, hc[1] - hr * 0.75],
                   fill=cfg["cloth"], outline=INK, width=2)
    mouth(dr, fc[0], fc[1], face_r, facing, mouth_kind)
    return hc, sh, hip, (h1, h2)


def walk_pose(ph, arm_amp=0.12, leg_amp=0.16, lift=0.10):
    s, c = math.sin(ph), math.cos(ph)
    return {
        "f1": (leg_amp * s, -lift * max(0.0, s)),
        "f2": (-leg_amp * s, -lift * max(0.0, -s)),
        "a1": (arm_amp * s, 0.28),
        "a2": (-arm_amp * s, 0.28),
        "elbow1": 0.07, "elbow2": 0.07,
        "lean": 0.02, "head_dx": 0.0,
    }


def watch_pose(clasp=1.0):
    return {
        "f1": (-0.06, 0.0), "f2": (0.06, 0.0),
        "a1": (lerp(0.17, 0.14, clasp), lerp(0.27, 0.24, clasp)),
        "a2": (lerp(0.03, 0.07, clasp), lerp(0.29, 0.28, clasp)),
        "elbow1": 0.09, "elbow2": 0.10,
        "knee": 0.03,
        "lean": 0.0, "head_dx": 0.0,
    }


def joy_pose():
    return {
        "f1": (-0.06, 0.0), "f2": (0.06, 0.0),
        "a1": (0.16, -0.25), "a2": (0.26, -0.18),
        "elbow1": 0.08, "elbow2": 0.10,
        "knee": 0.03,
        "lean": 0.0, "head_dx": 0.0,
    }


def triumph_pose():
    return {
        "f1": (-0.07, 0.0), "f2": (0.07, 0.0),
        "a1": (0.30, -0.28), "a2": (0.22, -0.40),
        "elbow1": 0.06, "elbow2": 0.08,
        "knee": 0.03,
        "lean": 0.0, "head_dx": 0.0,
    }


# ---------------------------------------------------------------- court set
PILLARS = (150, 640, 1280, 1810)
FLOOR_Y = 900
FLOOR_COL = (94, 58, 40)
PEDESTAL_X = 1108


def draw_court(img, dr, lt):
    img.paste(vgrad((MW, MH), (122, 66, 32), (56, 30, 26)), (0, 0))
    dr = ImageDraw.Draw(img)

    for px in PILLARS:
        pw = 66
        dr.rectangle([px - pw, 0, px + pw, FLOOR_Y], fill=(176, 108, 52),
                     outline=INK, width=3)
        dr.rectangle([px - pw, 0, px + pw, 26], fill=(150, 90, 44))
        for band_y in (150, 420, 690):
            dr.rectangle([px - pw - 10, band_y, px + pw + 10, band_y + 22],
                         fill=GOLD, outline=INK, width=2)
        dr.rectangle([px - pw - 16, FLOOR_Y - 26, px + pw + 16, FLOOR_Y],
                     fill=(120, 72, 38), outline=INK, width=2)

    for x0, x1 in ((PILLARS[1] + 70, PILLARS[2] - 70),):
        garland = Image.new("RGBA", (MW, MH), (0, 0, 0, 0))
        gdr = ImageDraw.Draw(garland)
        for i in range(9):
            gx0 = x0 + i * (x1 - x0) / 9
            gx1 = gx0 + (x1 - x0) / 9
            sag = 60 + 26 * math.sin(i * 1.7)
            gdr.arc([gx0 - 30, 60 - sag * 0.4, gx1 + 30, 60 + sag],
                    20, 160, fill=(196, 96, 60, 220), width=9)
            gdr.ellipse([gx0 - 40, 52, gx0 - 16, 76], fill=(236, 170, 80, 255),
                        outline=(43, 28, 20, 255), width=2)
        img.paste(garland, (0, 0), garland)
        dr = ImageDraw.Draw(img)

    dr.rectangle([0, FLOOR_Y, MW, MH], fill=FLOOR_COL)
    dr.rectangle([0, FLOOR_Y, MW, FLOOR_Y + 12], fill=(120, 76, 50))
    for i in range(1, 6):
        y = FLOOR_Y + (MH - FLOOR_Y) * (i / 6) ** 1.35
        dr.line([(0, y), (MW, y)], fill=(80, 48, 34), width=3)
    for i in range(-5, 14):
        x0 = i * 240
        dr.line([(x0, FLOOR_Y), (MW / 2 + (x0 - MW / 2) * 2.1, MH)],
                fill=(80, 48, 34), width=3)

    glow(img, BOW_MID0[0], BOW_MID0[1] - 60, 470, 380, (255, 210, 120), 88)
    dr = ImageDraw.Draw(img)

    stand = (74, 44, 34)
    dr.rectangle([PEDESTAL_X - 12, 300, PEDESTAL_X + 12, FLOOR_Y - 6],
                 fill=stand, outline=INK, width=3)
    dr.polygon([(PEDESTAL_X - 90, 700), (PEDESTAL_X + 90, 700),
                (PEDESTAL_X + 58, 664), (PEDESTAL_X - 58, 664)],
               fill=stand, outline=INK)
    dr.rectangle([PEDESTAL_X - 150, FLOOR_Y - 34, PEDESTAL_X + 150, FLOOR_Y],
                 fill=stand, outline=INK, width=3)
    dr.rectangle([PEDESTAL_X - 120, FLOOR_Y - 52, PEDESTAL_X + 120,
                  FLOOR_Y - 30], fill=(94, 56, 42), outline=INK, width=2)

    if lt >= SNAP_T:
        u = lt - SNAP_T
        for k in range(3):
            r = (u - k * 0.12) * 1500
            if r <= 10:
                continue
            a = int(150 * max(0.0, 1.0 - (u - k * 0.12) / 0.85))
            if a <= 0:
                continue
            ring = Image.new("RGBA", (MW, MH), (0, 0, 0, 0))
            rdr = ImageDraw.Draw(ring)
            rdr.ellipse([PEDESTAL_X - r, 640 - r * 0.62,
                         PEDESTAL_X + r, 640 + r * 0.62],
                        outline=(255, 240, 200, a), width=7)
            img.paste(ring, (0, 0), ring)
            dr = ImageDraw.Draw(img)


def draw_extras(img, dr, lt):
    for ex, eh_, ph in ((400, 210, 1.3), (1560, 220, 2.9)):
        pose = watch_pose(clasp=0.6 + 0.4 * math.sin(lt * 0.7 + ph))
        draw_figure(img, dr, ex, FLOOR_Y + 8, eh_, EXTRA_CFG, pose,
                    facing=1 if ex < 900 else -1, floor_col=FLOOR_COL,
                    mouth_kind="oh")


def draw_sage(img, dr, lt):
    pose = {
        "f1": (-0.05, 0.0), "f2": (0.05, 0.0),
        "a1": (0.10, 0.30), "a2": (0.02, 0.28),
        "elbow1": 0.08, "elbow2": 0.08,
        "lean": 0.0, "head_dx": 0.0,
    }
    draw_figure(img, dr, 200, FLOOR_Y + 4, 330, SAGE_CFG, pose, facing=1,
                floor_col=FLOOR_COL, look=0.6)


def draw_rama(img, dr, lt):
    if lt < GRIP_T:
        u = smooth(lt / GRIP_T)
        rx = lerp(480, 950, u)
        pose = walk_pose(lt * 5.0)
        draw_figure(img, dr, rx, FLOOR_Y + 10, 345, RAMA_CFG, pose, facing=1,
                    floor_col=FLOOR_COL, look=0.3)
        return

    if lt < SNAP_T:
        pts, mid, _, _ = bow_shape(*bow_state(lt)[1:])
        gp = pts[18]
        reach = {"h1": (gp[0] - 14, gp[1] - 26), "h2": (gp[0] - 14, gp[1] + 30)}
        pose = {
            "f1": (-0.08, 0.0), "f2": (0.08, 0.0),
            "elbow1": 0.10, "elbow2": 0.13,
            "knee": 0.03,
            "lean": 0.03, "head_dx": 0.02, "reach": reach,
        }
        mk = "effort" if lt > BEND_T else "smile"
        draw_figure(img, dr, 950, FLOOR_Y + 10, 345, RAMA_CFG, pose, facing=1,
                    floor_col=FLOOR_COL, mouth_kind=mk)
    else:
        pose = triumph_pose()
        draw_figure(img, dr, 960, FLOOR_Y + 10, 345, RAMA_CFG, pose, facing=1,
                    floor_col=FLOOR_COL, mouth_kind="smile", look=0.4)


def draw_sita(img, dr, lt):
    if lt < SNAP_T:
        clasp = smooth((lt - 2.0) / 1.6)
        pose = watch_pose(clasp)
        mk = "smile"
    else:
        pose = joy_pose()
        mk = "smile"
    draw_figure(img, dr, 1452, FLOOR_Y + 14, 318, SITA_CFG, pose, facing=-1,
                floor_col=FLOOR_COL, mouth_kind=mk, look=-0.3 if lt < SNAP_T else 0.2)


def draw_petals(img, dr, lt):
    lay = Image.new("RGBA", (MW, MH), (0, 0, 0, 0))
    pdr = ImageDraw.Draw(lay)
    pal = ((255, 176, 132), (255, 214, 150), (244, 148, 130), (255, 240, 214))

    if lt >= SNAP_T:
        u = lt - SNAP_T
        rnd = random.Random(41)
        n = 64
        for i in range(n):
            t0 = i * 0.02
            life = u - t0
            if life <= 0 or life > 2.9:
                continue
            ang = rnd.uniform(-2.45, -0.65)
            sp = rnd.uniform(190, 460)
            vx, vy = sp * math.cos(ang), sp * math.sin(ang)
            px = 1030 + vx * life
            py = 600 + vy * life + 520 * life * life
            rot = rnd.uniform(0, 6.28) + life * rnd.uniform(3, 7)
            fl = 26 * math.sin(life * 6 + i)
            py += fl
            a = int(255 * clamp((2.9 - life) / 0.7, 0.0, 1.0))
            sz = rnd.uniform(7, 13)
            ca, sa = math.cos(rot), math.sin(rot)
            pts = []
            for (dx, dy) in ((-sz, 0), (0, -sz * 0.45), (sz, 0), (0, sz * 0.45)):
                pts.append((px + dx * ca - dy * sa, py + dx * sa + dy * ca))
            pdr.polygon(pts, fill=(*pal[i % 4], a), outline=(120, 60, 40, a))

        rnd2 = random.Random(43)
        for i in range(22):
            sp = rnd2.uniform(24, 70)
            px = rnd2.uniform(0, MW)
            py = ((lt * sp + rnd2.uniform(0, 1100)) % 1150) - 60
            sway = 40 * math.sin(lt * 1.3 + px * 0.01)
            sz = rnd2.uniform(6, 10)
            pdr.polygon([(px + sway - sz, py), (px + sway, py - sz * 0.45),
                         (px + sway + sz, py), (px + sway, py + sz * 0.45)],
                        fill=(*pal[i % 4], 210), outline=(120, 60, 40, 160))

    img.paste(lay, (0, 0), lay)


def draw_flash(img, lt):
    if lt < SNAP_T:
        return
    u = lt - SNAP_T
    fa = max(0.0, 1.0 - u / 0.5) ** 1.5
    if fa <= 0:
        return
    glow(img, 1030, 610, 950 * (1.3 - fa), 720, (255, 250, 235),
         int(235 * fa))


# ---------------------------------------------------------------- shot B
CU_T1 = (700.0, 110.0)
CU_T2 = (700.0, 1010.0)
CU_MID = (618.0, 560.0)


def cu_bow_pts(bend):
    t1 = (CU_T1[0] + 40 * bend, CU_T1[1] + 70 * bend)
    t2 = (CU_T2[0] + 40 * bend, CU_T2[1] - 70 * bend)
    mid = (CU_MID[0] - 50 * bend, CU_MID[1])
    ctrl = (2 * mid[0] - (t1[0] + t2[0]) / 2, 2 * mid[1] - (t1[1] + t2[1]) / 2)
    return [bezier(t1, ctrl, t2, i / 40) for i in range(41)], mid, t1, t2


def draw_closeup(lt, img):
    lt -= SHOTS[1][0]
    img.paste(vgrad((CU_W, CU_H), (40, 22, 24), (128, 74, 38)), (0, 0))
    dr = ImageDraw.Draw(img)

    for px, pw in ((120, 90), (1720, 110)):
        dr.rectangle([px - pw, 0, px + pw, CU_H], fill=(158, 96, 48),
                     outline=INK, width=4)
        for band_y in (140, 520, 900):
            dr.rectangle([px - pw - 14, band_y, px + pw + 14, band_y + 30],
                         fill=GOLD, outline=INK, width=3)

    shafts = Image.new("RGBA", (CU_W, CU_H), (0, 0, 0, 0))
    sdr = ImageDraw.Draw(shafts)
    sdr.polygon([(520, 0), (900, 0), (760, CU_H), (420, CU_H)],
                fill=(255, 222, 150, 42))
    img.paste(shafts, (0, 0), shafts)
    dr = ImageDraw.Draw(img)

    glow(img, 640, 560, 520, 480, (255, 212, 124), 95)
    dr = ImageDraw.Draw(img)

    bend = 0.05 + 0.06 * smooth(lt / 3.2)
    pts, mid, t1, t2 = cu_bow_pts(bend)
    dr.line([t1, t2], fill=STRING_COL, width=5)
    outline_stroke(dr, pts, 30, GOLD, ow=9)
    dr.line([t1, t2], fill=STRING_COL, width=5)
    for tip in (t1, t2):
        dr.ellipse([tip[0] - 17, tip[1] - 17, tip[0] + 17, tip[1] + 17],
                   fill=GOLD_HI, outline=INK, width=4)
    for f in (0.08, 0.2, 0.32, 0.68, 0.8, 0.92):
        draw_ornament(dr, pts[int(f * 40 + 0.5)], 13)
    gp = pts[20]
    for dy in (-58, -38, 38, 58):
        dr.line([(gp[0] - 26, gp[1] + dy), (gp[0] + 26, gp[1] + dy)],
                fill=mix_col(GOLD, INK, 0.45), width=7)

    h = 900
    skin = RAMA_CFG["skin"]
    lw = 52
    sh = (330, 660)
    hc = (300, 350)

    reach1 = smooth((lt - 0.55) / 0.9)
    reach2 = smooth((lt - 1.65) / 0.9)
    h1_t = (gp[0] - 6, gp[1] - 48)
    h2_t = (gp[0] - 6, gp[1] + 52)
    rest1 = (sh[0] + 0.20 * h, sh[1] + 0.02 * h)
    rest2 = (sh[0] + 0.10 * h, sh[1] + 0.24 * h)
    p1 = (lerp(rest1[0], h1_t[0], reach1), lerp(rest1[1], h1_t[1], reach1))
    p2 = (lerp(rest2[0], h2_t[0], reach2), lerp(rest2[1], h2_t[1], reach2))

    pull = 26 * smooth((lt - 2.2) / 0.9)
    p1 = (p1[0] - pull, p1[1])
    p2 = (p2[0] - pull * 0.9, p2[1])
    if lt > 2.4:
        p1 = (p1[0], p1[1] + 3.0 * math.sin(lt * 42))
        p2 = (p2[0], p2[1] + 3.0 * math.sin(lt * 42 + 1.0))

    limb(dr, sh, p1, lw, skin, 70, 1)
    limb(dr, sh, p2, lw, skin, 52, 1)
    hand(dr, p1, 34, skin)
    hand(dr, p2, 34, skin)

    outline_stroke(dr, [(310, CU_H + 40), sh], int(lw * 1.7), RAMA_CFG["cloth"],
                   ow=9)
    dr.line([(sh[0] - 70, sh[1] + 6), (sh[0] + 40, sh[1] + 130)],
            fill=RAMA_CFG["sash"], width=40)

    hr = 120
    dr.ellipse([hc[0] - hr * 1.1 - 20, hc[1] - hr * 1.12,
                hc[0] + hr * 1.1 + 55, hc[1] + hr * 1.06],
               fill=RAMA_CFG["hair"], outline=INK, width=4)
    fc = (hc[0] + 22, hc[1] + 12)
    dr.ellipse([fc[0] - hr * 0.9, fc[1] - hr * 0.9, fc[0] + hr * 0.9,
                fc[1] + hr * 0.9], fill=skin, outline=INK, width=4)
    ear = (fc[0] - hr * 0.75, fc[1] + hr * 0.05)
    dr.ellipse([ear[0] - 16, ear[1] - 26, ear[0] + 16, ear[1] + 26],
               fill=skin, outline=INK, width=3)
    eye(dr, fc[0], fc[1], hr, 1,
        look=smooth((lt - 0.3) / 0.8) * 0.8)
    crown(dr, fc, hr)
    mouth(dr, fc[0], fc[1], hr, 1,
          "effort" if lt > 2.2 else "smile")


def closeup_cam(lt):
    lt -= SHOTS[1][0]
    u = smooth(lt / 3.2)
    return (lerp(700, 640, u), lerp(560, 545, u), 1.18 + 0.24 * u)


# ---------------------------------------------------------------- cameras
def court_cam(lt):
    si = shot_index(lt)
    if si == 0:
        u = smooth(lt / SHOTS[0][1])
        return (lerp(880, 940, u), 590, 1.16 + 0.08 * u)
    if si == 2:
        u = smooth((lt - SHOTS[2][0]) / (SHOTS[2][1] - SHOTS[2][0]))
        return (lerp(1010, 1030, u), 560, 1.22 - 0.04 * u)
    if si == 3:
        u = smooth((lt - SHOTS[3][0]) / (SHOTS[3][1] - SHOTS[3][0]))
        return (1040, 555, 1.02 + 0.05 * u)
    u = smooth((lt - SHOTS[4][0]) / (SHOTS[4][1] - SHOTS[4][0]))
    return (lerp(1050, 1010, u), 570, 1.14 - 0.05 * u)


def shot_index(lt):
    for i, (a, b) in enumerate(SHOTS):
        if a <= lt < b:
            return i
    return len(SHOTS) - 1


def render_frame(t):
    si = shot_index(t)
    mw = MW
    if si == 1:
        master = Image.new("RGB", (CU_W, CU_H), (0, 0, 0))
        draw_closeup(t, master)
        cx, cy, zoom = closeup_cam(t)
        mw = CU_W
    else:
        master = Image.new("RGB", (MW, MH), (0, 0, 0))
        dr = ImageDraw.Draw(master)
        draw_court(master, dr, t)
        dr = ImageDraw.Draw(master)
        draw_bow(dr, master, t)
        dr = ImageDraw.Draw(master)
        draw_sage(master, dr, t)
        draw_extras(master, dr, t)
        draw_rama(master, dr, t)
        draw_sita(master, dr, t)
        draw_flash(master, t)
        dr = ImageDraw.Draw(master)
        draw_petals(master, dr, t)
        cx, cy, zoom = court_cam(t)

    if SNAP_T <= t < SNAP_T + 0.45:
        k = (1.0 - (t - SNAP_T) / 0.45) * 14
        cx += k * math.sin(t * 91)
        cy += k * math.cos(t * 83)

    win_w, win_h = mw / zoom, MH / zoom
    cx = clamp(cx, win_w / 2, mw - win_w / 2)
    cy = clamp(cy, win_h / 2, MH - win_h / 2)
    box = (int(cx - win_w / 2), int(cy - win_h / 2),
           int(cx + win_w / 2), int(cy + win_h / 2))
    frame = master.crop(box).resize((W, H), Image.LANCZOS)

    grain = Image.effect_noise((W, H), 24).convert("RGB")
    frame = Image.blend(frame, grain, 0.045)

    vign = radial().resize((W, H)).point(lambda v: int(105 * (v / 255) ** 2))
    frame.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), vign)

    dr = ImageDraw.Draw(frame)
    dr.rectangle([0, 0, W, BAR], fill=(0, 0, 0))
    dr.rectangle([0, H - BAR, W, H], fill=(0, 0, 0))

    sub = subtitle_for(t)
    if sub:
        a = smooth((t - sub[1]) / 0.35) * smooth((sub[2] - t) / 0.35)
        draw_subtitle(dr, frame, sub[0], a)

    if t < 0.5:
        frame = Image.blend(frame, Image.new("RGB", (W, H), (0, 0, 0)),
                            1.0 - smooth(t / 0.5))
    if t > DUR - 0.8:
        frame = Image.blend(frame, Image.new("RGB", (W, H), (0, 0, 0)),
                            smooth((t - (DUR - 0.8)) / 0.8))
    return frame


SUBTITLES = [
    ("In King Janaka's golden court, the bow of Shiva waited.",
     0.7, 3.3),
    ("Many kings had failed to even move it.", 4.0, 6.5),
    ("Rama took hold of the divine bow - and drew.", 7.3, 10.2),
    ("It broke with a thunderclap - and the gods rejoiced.",
     11.9, 14.4),
]

_SUB_FONT = None


def subtitle_for(t):
    for s in SUBTITLES:
        if s[1] - 0.2 <= t <= s[2] + 0.2:
            return s
    return None


def draw_subtitle(dr, frame, text, a):
    global _SUB_FONT
    if _SUB_FONT is None:
        _SUB_FONT = load_font(34)
    if a <= 0.01:
        return
    tw = dr.textlength(text, font=_SUB_FONT)
    pad = 18
    bx0, bx1 = (W - tw) / 2 - pad, (W + tw) / 2 + pad
    by0, by1 = H - BAR - 62, H - BAR - 12
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([bx0, by0, bx1, by1], radius=10,
                         fill=(12, 8, 6, int(150 * a)))
    ld.text(((W - tw) / 2, by0 + 8), text, font=_SUB_FONT,
            fill=(255, 240, 210, int(255 * a)))
    frame.paste(lay, (0, 0), lay)


# ---------------------------------------------------------------- audio
def build_soundtrack(path, dur=DUR, sr=44100):
    n = int(dur * sr)
    buf = [0.0] * n
    silence_a, silence_b = 9.95, SNAP_T

    def env(t):
        e = 1.0
        e *= smooth(t / 0.4)
        e *= 1.0 - smooth((t - (dur - 1.0)) / 1.0)
        duck = smooth((t - silence_a) / 0.18) * (1.0 - smooth((t - silence_b) / 0.10))
        e *= 1.0 - 0.94 * duck
        return e

    for i in range(n):
        t = i / sr
        v = 0.0
        lfo = 0.75 + 0.25 * math.sin(t * 1.9)
        v += 0.085 * lfo * math.sin(2 * math.pi * 110.0 * t)
        v += 0.055 * lfo * math.sin(2 * math.pi * 164.8 * t + 0.6)
        v += 0.030 * math.sin(2 * math.pi * 220.0 * t + 1.2)
        if t > SNAP_T + 0.3:
            u = t - SNAP_T - 0.3
            v += 0.045 * min(1.0, u / 1.2) * math.sin(2 * math.pi * 261.6 * t)
            v += 0.028 * min(1.0, u / 1.2) * math.sin(2 * math.pi * 392.0 * t)
        if 4.0 <= t < silence_a:
            u = (t - 4.0) / (silence_a - 4.0)
            ru = u ** 2.2
            v += 0.11 * ru * math.sin(2 * math.pi * (180 + 760 * u * u) * t)
            v += 0.055 * ru * math.sin(2 * math.pi * (93.0 + 120 * u) * t)
        if t >= SNAP_T:
            u = t - SNAP_T
            if u < 0.045:
                v += 0.85 * (1.0 - u / 0.045) * math.sin(2 * math.pi * 210 * u * 90)
            v += 0.5 * math.exp(-u / 0.07) * math.sin(2 * math.pi * 820 * u * 18)
            v += 0.55 * math.exp(-u / 0.30) * math.sin(
                2 * math.pi * lerp(240, 70, min(1.0, u / 0.30)) * t)
            v += 0.35 * math.exp(-u / 0.5) * math.sin(2 * math.pi * 58 * t)
        if 11.3 <= t < 14.9:
            u = t - 11.3
            ca = min(1.0, u / 0.5) * (1.0 - smooth((u - 2.6) / 1.0))
            vib = 6.0 * math.sin(2 * math.pi * 5.3 * t)
            v += 0.16 * ca * math.sin(2 * math.pi * (493.9 + vib) * t)
            v += 0.10 * ca * math.sin(2 * math.pi * (492.0 - vib * 0.6) * t)
            v += 0.06 * ca * math.sin(2 * math.pi * (987.8 + vib) * t)
            v += 0.035 * ca * math.sin(2 * math.pi * (740.0) * t + 0.8)
        buf[i] = v * env(t)

    beat_t = 0.5
    interval = 0.60
    while beat_t < silence_a - 0.05:
        u = beat_t / (silence_a - 0.5)
        interval = lerp(0.60, 0.30, min(1.0, u))
        acc = 1.0 if int(round((beat_t - 0.5) / interval)) % 4 == 0 else 0.62
        i0 = int(beat_t * sr)
        dur_hit = 0.22 if acc > 0.8 else 0.14
        for k in range(int(dur_hit * sr)):
            th = k / sr
            f = lerp(165 if acc > 0.8 else 140, 66, min(1.0, th / 0.10))
            a = acc * math.exp(-th / (0.055 if acc > 0.8 else 0.035))
            j = i0 + k
            if j < n:
                buf[j] += 0.5 * a * math.sin(2 * math.pi * f * th)
        rnd = random.Random(int(beat_t * 1000))
        for k in range(int(0.006 * sr)):
            j = i0 + k
            if j < n:
                buf[j] += 0.16 * acc * (rnd.random() * 2 - 1) * \
                    math.exp(-k / (0.002 * sr))
        beat_t += interval

    peak = max(abs(x) for x in buf) or 1.0
    g = 0.86 / peak
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"".join(
            int(clamp(x * g, -1.0, 1.0) * 32767).to_bytes(2, "little", signed=True)
            for x in buf))


# ---------------------------------------------------------------- main
def main():
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    if "--previews" in sys.argv:
        times = [0.8, 2.6, 4.3, 5.9, 7.4, 8.6, 9.9, 10.62, 11.7, 13.2, 14.5]
        for tt in times:
            render_frame(tt).save(
                os.path.join(PREVIEW_DIR, f"bow{tt:05.2f}.jpg"), quality=85)
            print("preview", tt, flush=True)
        return

    video_only = "--video-only" in sys.argv
    n_frames = int(round(DUR * FPS))
    writer = imageio_ffmpeg.write_frames(
        TMP_MP4, (W, H), fps=FPS, bitrate=2_800_000, pix_fmt_out="yuv420p",
        output_params=["-movflags", "+faststart"])
    writer.send(None)
    for nf in range(n_frames):
        writer.send(render_frame(nf / FPS).tobytes())
        if nf % 120 == 0:
            print(f"frame {nf}/{n_frames}", flush=True)
    writer.close()
    print("wrote", TMP_MP4, flush=True)

    if video_only:
        os.replace(TMP_MP4, OUT_MP4)
        print("wrote", OUT_MP4)
        return

    build_soundtrack(WAV_TMP)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [ff, "-y", "-loglevel", "error", "-i", TMP_MP4, "-i", WAV_TMP,
         "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
         "-movflags", "+faststart", OUT_MP4],
        check=True)
    os.remove(TMP_MP4)
    os.remove(WAV_TMP)
    print("wrote", OUT_MP4)


if __name__ == "__main__":
    main()
