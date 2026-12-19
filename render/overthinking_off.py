import math
import os
import subprocess
import tempfile
import urllib.request
import wave

import imageio_ffmpeg
import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 24
DURATION = 30
FRAMES = FPS * DURATION
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "overthinking_off_30s.mp4")
FONT_BOLD = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf", "DejaVuSans-Bold.ttf")
FONT_REGULAR = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf", "DejaVuSans.ttf")

NAVY = (11, 20, 38)
NAVY_2 = (20, 34, 58)
NAVY_3 = (29, 47, 76)
GOLD = (245, 184, 65)
GOLD_DARK = (166, 116, 38)
GOLD_LIGHT = (255, 222, 154)
CREAM = (246, 241, 228)
MUTED = (166, 178, 198)
BOX = (154, 108, 58)
SKIN = (222, 170, 126)
HAIR = (24, 27, 36)
HOODIE = (35, 55, 88)
PAPER = (239, 231, 211)
INK = (30, 42, 62)

STARTS = [0, 3, 8, 12, 16, 21, 25, 28]
ENDS = [3, 8, 12, 16, 21, 25, 28, 30]
SCENE_TEXT = [
    ["Your brain is not", "a storage box."],
    ["The bill. The exam.", "What she said.", "What you should’ve said."],
    ["At night, it all", "plays again."],
    ["Take a paper.", "Write every thought down."],
    ["Add one small step—", "or write ‘not today’."],
    ["Now the paper is holding", "it for you."],
    ["5 minutes. Every night.", "Try it."],
    ["YOUR BRAIN IS", "NOT A STORAGE BOX"],
]
SCENE_SIZES = [68, 56, 68, 64, 62, 60, 68, 72]


def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def get_font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, max(1, int(size)))


def make_background():
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    top = np.array(NAVY, dtype=np.float32)[None, None, :]
    bottom = np.array((5, 10, 22), dtype=np.float32)[None, None, :]
    row = top * (1 - y) + bottom * y
    arr = np.repeat(row, W, axis=1).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


BASE_BG = make_background()
DUST = [((i * 193 + 71) % W, (i * 317 + 113) % H, 1 + (i % 3), 4 + (i % 7)) for i in range(42)]


def draw_dust(dr, frame):
    for i, (x, y, r, speed) in enumerate(DUST):
        yy = (y - frame / FPS * speed) % H
        xx = x + 12 * math.sin(frame / FPS * 0.35 + i)
        color = GOLD_DARK if i % 4 == 0 else NAVY_3
        dr.ellipse([xx - r, yy - r, xx + r, yy + r], fill=color)


def rotated_rect(cx, cy, w, h, angle):
    ca, sa = math.cos(angle), math.sin(angle)
    points = []
    for x, y in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]:
        points.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return points


def draw_box(dr, cx, cy, w, h, angle=0, label=None, label_size=24):
    points = rotated_rect(cx, cy, w, h, angle)
    dr.polygon(points, fill=BOX, outline=GOLD_DARK)
    dr.line([points[0], points[1]], fill=GOLD_LIGHT, width=max(2, int(w * 0.035)))
    dr.line([points[0], points[3]], fill=GOLD_DARK, width=max(2, int(w * 0.025)))
    if label:
        dr.multiline_text((cx, cy), label, font=get_font(label_size), fill=CREAM, anchor="mm", align="center", spacing=2)


def draw_scene_text(img, lines, size, local_t):
    a = ease(local_t / 0.55)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(overlay)
    y = 176 + int(22 * (1 - a))
    alpha = int(255 * a)
    line_height = int(size * 1.18)
    for i, line in enumerate(lines):
        f = get_font(size)
        dr.text((W / 2 + 3, y + i * line_height + 3), line, font=f, fill=(0, 0, 0, int(alpha * 0.55)), anchor="mt")
        dr.text((W / 2, y + i * line_height), line, font=f, fill=(*CREAM, alpha), anchor="mt")
    img.paste(overlay, (0, 0), overlay)


def draw_head_room(dr, local_t, packed=True, labels=False, empty=False, breath=0.0):
    cx, cy = 540, 890
    shoulder_y = 1210 + breath
    dr.ellipse([165, shoulder_y, 915, shoulder_y + 500], fill=HOODIE)
    dr.rectangle([475, 1110, 605, 1300 + breath], fill=SKIN)
    dr.line([475, 1190, 605, 1190], fill=GOLD_DARK, width=8)
    if empty:
        for i in range(7, 0, -1):
            r = 55 * i
            color = tuple(int(lerp(NAVY_2[j], GOLD_DARK[j], 0.05 * (8 - i))) for j in range(3))
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    dr.ellipse([225, 500, 855, 1220], fill=NAVY_2 if not empty else None, outline=GOLD, width=8)
    if empty:
        dr.ellipse([245, 520, 835, 1200], outline=GOLD_DARK, width=3)
    dr.ellipse([805, 810, 875, 950], fill=SKIN)
    dr.line([842, 850, 910, 910, 842, 950], fill=GOLD, width=7)
    if not packed:
        dr.arc([735, 780, 810, 845], 10, 170, fill=HAIR, width=6)
        dr.arc([690, 970, 790, 1040], 15, 155, fill=SKIN, width=5)
        return
    positions = [
        (-150, -220), (0, -220), (150, -220),
        (-150, -100), (0, -100), (150, -100),
        (-150, 20), (0, 20), (150, 20),
        (-110, 140), (30, 140),
    ]
    labels_by_index = {
        0: ("BILL", 0.4),
        1: ("EXAM", 1.2),
        2: ("WHAT SHE\nSAID", 2.0),
        4: ("WHAT I\nSHOULD’VE\nSAID", 2.8),
    }
    for i, (x, y) in enumerate(positions):
        bob = 4 * math.sin(local_t * 2 + i)
        angle = 0.04 * math.sin(i * 1.7 + local_t)
        label = None
        label_size = 24
        if labels and i in labels_by_index:
            text, start = labels_by_index[i]
            if local_t >= start:
                label = text
                label_size = 20 if i == 4 else 23
        draw_box(dr, cx + x, cy + y + bob, 132, 88, angle, label, label_size)
    squeeze = ease(local_t / 1.4)
    if squeeze > 0:
        draw_box(dr, 745, 1110, 120 * squeeze, 82 * squeeze, -0.18 + 0.08 * math.sin(local_t * 3))
    if empty:
        dr.arc([735, 780, 810, 845], 10, 170, fill=HAIR, width=6)
    else:
        dr.ellipse([755, 790, 795, 825], fill=CREAM)
        dr.ellipse([772, 798, 790, 822], fill=HAIR)
    dr.arc([690, 970, 790, 1040], 15, 155, fill=SKIN, width=5)


def scene_head(img, local_t):
    dr = ImageDraw.Draw(img)
    draw_head_room(dr, local_t, packed=True)


def scene_labels(img, local_t):
    dr = ImageDraw.Draw(img)
    draw_head_room(dr, local_t + 3, packed=True, labels=True)


def draw_bed(dr, local_t, sleeping=False):
    dr.rectangle([0, 1450, W, H], fill=(7, 13, 26))
    dr.rectangle([105, 1280, 975, 1480], fill=(45, 35, 38), outline=GOLD_DARK, width=5)
    dr.rectangle([130, 1190, 950, 1320], fill=(80, 70, 82))
    dr.rectangle([155, 1135, 420, 1260], fill=PAPER)
    dr.polygon([(390, 1200), (950, 1200), (950, 1390), (350, 1390)], fill=(112, 82, 45))
    dr.line([(390, 1200), (350, 1390)], fill=GOLD_DARK, width=5)
    dr.ellipse([205, 1050, 405, 1250], fill=SKIN)
    dr.pieslice([195, 1035, 415, 1255], 180, 345, fill=HAIR)
    dr.ellipse([185, 1130, 230, 1210], fill=SKIN)
    if sleeping:
        dr.arc([300, 1110, 360, 1160], 10, 170, fill=HAIR, width=5)
        dr.arc([315, 1170, 375, 1210], 15, 155, fill=HAIR, width=4)
    else:
        dr.ellipse([310, 1105, 365, 1140], fill=CREAM)
        dr.ellipse([335, 1110, 355, 1135], fill=HAIR)
        dr.line([(320, 1190), (370, 1190)], fill=HAIR, width=4)
    dr.rectangle([790, 1260, 980, 1300], fill=(62, 45, 38))
    dr.rectangle([875, 1050, 895, 1260], fill=GOLD_DARK)
    lamp_color = GOLD if sleeping and local_t < 1.2 else MUTED
    if sleeping:
        lamp_color = GOLD_DARK if local_t > 1.2 else GOLD
    dr.polygon([(815, 1050), (955, 1050), (925, 950), (845, 950)], fill=lamp_color)
    dr.rectangle([770, 1160, 970, 1215], fill=NAVY_3, outline=GOLD_DARK, width=4)
    dr.line([(790, 1160), (950, 1160)], fill=GOLD, width=4)


def scene_bed(img, local_t):
    dr = ImageDraw.Draw(img)
    draw_bed(dr, local_t, sleeping=False)
    for i in range(6):
        angle = local_t * 1.4 + i * math.tau / 6
        x = 540 + math.cos(angle) * 250
        y = 770 + math.sin(angle) * 95
        draw_box(dr, x, y, 118, 78, angle + 0.4)


def scene_notebook(img, local_t):
    dr = ImageDraw.Draw(img)
    dr.ellipse([350, 480, 730, 850], fill=SKIN)
    dr.pieslice([335, 460, 745, 850], 180, 350, fill=HAIR)
    dr.arc([455, 650, 515, 700], 10, 170, fill=HAIR, width=5)
    dr.arc([565, 650, 625, 700], 10, 170, fill=HAIR, width=5)
    dr.ellipse([250, 800, 830, 1320], fill=HOODIE)
    dr.line([(350, 950), (260, 1240)], fill=SKIN, width=48)
    dr.line([(730, 950), (820, 1240)], fill=SKIN, width=48)
    dr.rectangle([90, 1320, 990, 1390], fill=(74, 52, 38), outline=GOLD_DARK, width=5)
    dr.rectangle([150, 1390, 185, 1710], fill=(54, 39, 34))
    dr.rectangle([895, 1390, 930, 1710], fill=(54, 39, 34))
    dr.polygon([(220, 1160), (540, 1200), (540, 1530), (220, 1480)], fill=PAPER, outline=GOLD_DARK)
    dr.polygon([(540, 1200), (860, 1160), (860, 1480), (540, 1530)], fill=PAPER, outline=GOLD_DARK)
    dr.line([(540, 1200), (540, 1530)], fill=GOLD_DARK, width=5)
    for i in range(6):
        p = clamp((local_t - i * 0.35) / 1.8)
        if 0 < p < 1:
            side = -1 if i % 2 == 0 else 1
            start_x, start_y = 540, 460
            control_x, control_y = 540 + side * 650, 650
            end_x, end_y = 350 + (i % 3) * 170, 1260
            x = (1 - p) ** 2 * start_x + 2 * (1 - p) * p * control_x + p ** 2 * end_x
            y = (1 - p) ** 2 * start_y + 2 * (1 - p) * p * control_y + p ** 2 * end_y
            draw_box(dr, x, y, 90 * (1 - p) + 24, 60 * (1 - p) + 18, p * math.tau)
        if local_t > 1.1 + i * 0.35:
            y = 1240 + (i // 2) * 80
            x = 300 if i % 2 == 0 else 590
            dr.line([(x, y), (x + 170, y + 8)], fill=GOLD_DARK, width=7)


def scene_steps(img, local_t):
    dr = ImageDraw.Draw(img)
    dr.rectangle([135, 500, 955, 1510], fill=(0, 0, 0))
    dr.rectangle([120, 480, 940, 1490], fill=PAPER, outline=GOLD, width=7)
    dr.text((530, 570), "TONIGHT’S LIST", font=get_font(46), fill=INK, anchor="mm")
    dr.line([(190, 640), (870, 640)], fill=GOLD_DARK, width=4)
    items = [("call tomorrow 10 AM", 0.4), ("study 1 page", 1.4), ("not today", 2.4)]
    for i, (text, start) in enumerate(items):
        a = ease((local_t - start) / 0.5)
        if a <= 0:
            continue
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        y = 770 + i * 220 + int(25 * (1 - a))
        alpha = int(255 * a)
        if i == 2:
            od.ellipse([190, y - 42, 274, y + 42], fill=(*GOLD_DARK, alpha))
            od.ellipse([220, y - 52, 290, y + 18], fill=(*PAPER, alpha))
        else:
            od.ellipse([190, y - 42, 274, y + 42], fill=(*GOLD, alpha))
            od.line([(210, y), (232, y + 22), (258, y - 22)], fill=(*INK, alpha), width=8)
        od.text((310, y), text, font=get_font(44), fill=(*INK, alpha), anchor="lm")
        img.paste(overlay, (0, 0), overlay)


def scene_relax(img, local_t):
    dr = ImageDraw.Draw(img)
    breath = 10 * math.sin(local_t * 1.5)
    draw_head_room(dr, local_t, packed=False, empty=True, breath=breath)


def scene_sleep(img, local_t):
    dr = ImageDraw.Draw(img)
    draw_bed(dr, local_t, sleeping=True)


def scene_loop(img, local_t):
    dr = ImageDraw.Draw(img)
    draw_head_room(dr, local_t + 1, packed=True)


VISUALS = [scene_head, scene_labels, scene_bed, scene_notebook, scene_steps, scene_relax, scene_sleep, scene_loop]


def render_scene(index, local_t):
    img = BASE_BG.copy()
    dr = ImageDraw.Draw(img)
    draw_dust(dr, int((STARTS[index] + local_t) * FPS))
    VISUALS[index](img, local_t)
    draw_scene_text(img, SCENE_TEXT[index], SCENE_SIZES[index], local_t)
    return img


def draw_chrome(img, t):
    dr = ImageDraw.Draw(img)
    dr.text((80, 82), "OVERTHINKING OFF", font=get_font(32), fill=GOLD, anchor="lm")
    dr.text((1000, 82), "07", font=get_font(32), fill=GOLD, anchor="rm")
    dr.text((W / 2, 1785), "UTTISHTHA", font=get_font(28), fill=MUTED, anchor="mm")
    dr.rectangle([80, 1845, 1000, 1857], fill=NAVY_3)
    dr.rectangle([80, 1845, 80 + 920 * clamp(t / DURATION), 1857], fill=GOLD)


def render_frame(frame):
    t = frame / FPS
    index = max(i for i, start in enumerate(STARTS) if t >= start)
    local_t = t - STARTS[index]
    img = render_scene(index, local_t)
    if index > 0 and local_t < 0.35:
        previous = render_scene(index - 1, ENDS[index - 1] - STARTS[index - 1])
        img = Image.blend(previous, img, ease(local_t / 0.35))
        flash = math.sin(math.pi * local_t / 0.35) * 0.12
        img = Image.blend(img, Image.new("RGB", (W, H), GOLD), flash)
    if t < 0.5:
        img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, t / 0.5)
    draw_chrome(img, t)
    return img


SOUNDFONT_DIR = os.path.join(ROOT, "render", "soundfonts")
SOUNDFONT_URL = "https://raw.githubusercontent.com/gleitz/midi-js-soundfonts/gh-pages/FluidR3_GM"
FLAT_NAMES = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
SAMPLE_CACHE = {}


def note_name(midi):
    return f"{FLAT_NAMES[midi % 12]}{midi // 12 - 1}"


def soundfont_sample(instrument, midi):
    key = (instrument, midi)
    if key in SAMPLE_CACHE:
        return SAMPLE_CACHE[key]
    directory = os.path.join(SOUNDFONT_DIR, instrument)
    os.makedirs(directory, exist_ok=True)
    filename = note_name(midi) + ".mp3"
    path = os.path.join(directory, filename)
    if not os.path.exists(path):
        url = f"{SOUNDFONT_URL}/{instrument}/{filename}"
        with urllib.request.urlopen(url, timeout=30) as response:
            data = response.read()
        with open(path, "wb") as output:
            output.write(data)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    decoded = subprocess.run(
        [ff, "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "44100", "-"],
        check=True,
        capture_output=True,
    ).stdout
    sample = np.frombuffer(decoded, dtype=np.float32).copy()
    SAMPLE_CACHE[key] = sample
    return sample


def add_sample(audio, sr, sample, start, duration, amp, pan=0.0, kind="pluck"):
    begin = int(start * sr)
    count = min(int(duration * sr), len(audio) - begin)
    if count <= 0:
        return
    if len(sample) < count:
        signal = np.tile(sample, int(np.ceil(count / len(sample))))[:count]
    else:
        signal = sample[:count]
    t = np.arange(count, dtype=np.float32) / sr
    if kind == "pad":
        env = np.minimum(t / 0.6, 1.0) * np.minimum((duration - t) / 0.8, 1.0)
    elif kind == "hit":
        env = np.minimum(t / 0.01, 1.0) * np.exp(-t * 1.2)
    else:
        env = np.minimum(t / 0.01, 1.0) * np.minimum((duration - t) / 0.15, 1.0)
    signal = signal * np.clip(env, 0, 1) * amp
    left = math.sqrt((1 - pan) / 2)
    right = math.sqrt((1 + pan) / 2)
    audio[begin:begin + count, 0] += signal * left
    audio[begin:begin + count, 1] += signal * right


def make_music(path):
    sr = 44100
    audio = np.zeros((sr * DURATION, 2), dtype=np.float32)
    chords = [
        [50, 53, 57],
        [46, 50, 53],
        [53, 57, 60],
        [48, 52, 55],
        [43, 46, 50],
        [45, 49, 52],
    ]
    basses = [38, 34, 41, 36, 31, 33]
    melodies = [
        [74, 77, 76, 72],
        [74, 77, 81, 79],
        [72, 76, 77, 76],
        [71, 74, 76, 74],
        [70, 74, 77, 74],
        [73, 76, 79, 76],
    ]
    for ci, chord in enumerate(chords):
        start = ci * 5.0
        for ni, note in enumerate(chord):
            sample = soundfont_sample("string_ensemble_1-mp3", note)
            add_sample(audio, sr, sample, start, 5.2, 0.055, pan=(ni - 1) * 0.25, kind="pad")
        bass = soundfont_sample("acoustic_grand_piano-mp3", basses[ci])
        add_sample(audio, sr, bass, start, 4.5, 0.16)
        for step in range(10):
            note = chord[(step + ci) % 3] + 12 + (12 if step % 4 == 0 else 0)
            sample = soundfont_sample("acoustic_grand_piano-mp3", note)
            add_sample(audio, sr, sample, start + step * 0.5, 1.6, 0.10, pan=(-0.45 if step % 2 else 0.45))
        for mi, note in enumerate(melodies[ci]):
            sample = soundfont_sample("acoustic_grand_piano-mp3", note)
            add_sample(audio, sr, sample, start + 0.25 + mi * 1.25, 1.4, 0.12, pan=0.1)
    hits = [(0, 38, 0.20), (8, 34, 0.16), (12, 41, 0.12), (16, 36, 0.14), (21, 31, 0.12), (25, 33, 0.16), (28, 38, 0.18)]
    for start, note, amp in hits:
        sample = soundfont_sample("timpani-mp3", note)
        add_sample(audio, sr, sample, start, 2.5, amp, kind="hit")
    fade_in = np.minimum(np.arange(len(audio)) / (sr * 1.0), 1.0)
    fade_out = np.minimum((len(audio) - np.arange(len(audio))) / (sr * 2.0), 1.0)
    audio *= (fade_in * fade_out)[:, None]
    peak = float(np.max(np.abs(audio)))
    if peak > 0:
        audio *= 0.88 / peak
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(path, "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(sr)
        wav.writeframes(pcm.tobytes())


def main():
    audio_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    audio_path = audio_file.name
    audio_file.close()
    make_music(audio_path)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ff, "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", audio_path,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-t", str(DURATION), "-movflags", "+faststart", OUT,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for frame in range(FRAMES):
            proc.stdin.write(render_frame(frame).tobytes())
            if frame % 120 == 0:
                print(f"frame {frame}/{FRAMES}", flush=True)
        proc.stdin.close()
        code = proc.wait()
        if code != 0:
            raise RuntimeError(f"ffmpeg exited with {code}")
    finally:
        if os.path.exists(audio_path):
            os.remove(audio_path)
    print("done:", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
