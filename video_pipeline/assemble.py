#!/usr/bin/env python3
"""Assemble generated clips into the final vertical reel with FFmpeg.

    python3 assemble.py                 # assemble from clips/ + narration/ + music
    python3 assemble.py --selftest      # build dummy inputs, run, verify (free)

Inputs (all optional except clips):
    clips/shot1.mp4, shot2.mp4, ...   generated clips, in filename order
    narration/narration_1.wav, ...    narration, one file per line, in order
    assets/music.mp3|.wav             bed music, looped under everything
    assets/sfx/*.wav                  one-shot effects, played in order
    narration/subtitles.srt           burned onto the picture
Output: out/reel_1080x1920.mp4 (1080x1920 @ 24 fps, loudness-normalized AAC)
"""
import argparse
import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 24
OUT = os.path.join(HERE, "out", "reel_1080x1920.mp4")
FONT_DIR = os.path.join(HERE, "assets", "fonts")
FONT_BOLD = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")


def find_font():
    for p in (FONT_BOLD,
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return p
    return None


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit("ffmpeg failed:\n" + p.stderr[-2000:])
    return p


def probe(path):
    p = subprocess.run([ffmpeg(), "-i", path], capture_output=True,
                       text=True)
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", p.stderr)
    v = re.search(r"Video: (\w+).*?, (\d+x\d+)", p.stderr)
    a = re.search(r"Audio: (\w+)", p.stderr)
    secs = None
    if dur:
        secs = int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + \
            float(dur.group(3))
    return {"seconds": secs, "video": v.groups() if v else None,
            "audio": a.group(1) if a else None}


def normalize_clips(clips, tmpdir):
    outs = []
    for i, c in enumerate(clips):
        o = os.path.join(tmpdir, f"norm_{i}.mp4")
        run([ffmpeg(), "-y", "-loglevel", "error", "-i", c,
             "-vf", (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
                     f"crop={W}:{H},fps={FPS},setsar=1"),
             "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
             "-pix_fmt", "yuv420p", o])
        outs.append(o)
    return outs


def concat(norm, tmpdir):
    lst = os.path.join(tmpdir, "concat.txt")
    with open(lst, "w") as f:
        for o in norm:
            f.write(f"file '{o}'\n")
    o = os.path.join(tmpdir, "concat.mp4")
    run([ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", lst, "-c", "copy", o])
    return o


def build_audio_filters(narr, music, sfx, base=1):
    """Audio inputs start after the video concat (input 0)."""
    inputs, chains, idx = [], [], base
    mix_ins = []
    if music:
        inputs += ["-stream_loop", "-1", "-i", music]
        chains.append(f"[{idx}:a]volume=0.18[mus]")
        mix_ins.append("[mus]")
        idx += 1
    for i, n in enumerate(narr):
        inputs += ["-i", n]
        chains.append(f"[{idx}:a]volume=1.0[n{i}]")
        mix_ins.append(f"[n{i}]")
        idx += 1
    for i, s in enumerate(sfx):
        inputs += ["-i", s]
        chains.append(f"[{idx}:a]adelay={i * 5000}|{i * 5000}[s{i}]")
        mix_ins.append(f"[s{i}]")
        idx += 1
    if not mix_ins:
        return inputs, "anullsrc=r=44100:cl=mono[dummy]", None
    n = len(mix_ins)
    fc = ";".join(chains) + ";" + "".join(mix_ins) + \
        f"amix=inputs={n}:duration=longest:dropout_transition=0[mixa]"
    return inputs, fc, "[mixa]"


def assemble(clips, narr, music, sfx, srt, out):
    tmpdir = os.path.join(HERE, "out", "_tmp")
    os.makedirs(tmpdir, exist_ok=True)
    norm = normalize_clips(clips, tmpdir)
    concatd = concat(norm, tmpdir)

    ff = ffmpeg()
    cmd = [ff, "-y", "-loglevel", "error", "-i", concatd]
    a_in, a_fc, a_label = build_audio_filters(narr, music, sfx)
    cmd += a_in

    fc = []
    vlabel = "0:v"
    if srt:
        srt_arg = srt.replace(os.sep, "/").replace("'", r"\'")
        fc.append(f"[0:v]subtitles='{srt_arg}':fontsdir='{FONT_DIR}'"
                  ":force_style='FontName=DejaVu Sans,Fontsize=16,"
                  "BorderStyle=1,Outline=2,Shadow=0,MarginV=60'[vout]")
        vlabel = "[vout]"
    if a_label:
        fc.append(a_fc)
        fc.append(f"{a_label}loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
    else:
        fc.append(a_fc)
        a_out = "[dummy]"
    cmd += ["-filter_complex", ";".join(fc)]
    cmd += ["-map", vlabel, "-map", a_out if not a_label else "[aout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-r", str(FPS), "-movflags", "+faststart", "-shortest", out]
    run(cmd)
    return out


def selftest():
    tmp = os.path.join(HERE, "out", "_selftest")
    os.makedirs(tmp, exist_ok=True)
    ff = ffmpeg()
    font = find_font()
    clips = []
    for i in range(3):
        c = os.path.join(tmp, f"shot{i + 1}.mp4")
        vf = "null"
        if os.path.exists(font):
            vf = (f"drawtext=fontfile={font}:text='SHOT {i + 1}':"
                  "fontcolor=white:fontsize=110:x=(w-text_w)/2:"
                  "y=(h-text_h)/2:box=1:boxcolor=black@0.5")
        run([ff, "-y", "-loglevel", "error",
             "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=24:d=5",
             "-vf", vf, "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", c])
        clips.append(c)
    narr = os.path.join(tmp, "narration_1.wav")
    run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i",
         "sine=frequency=330:duration=3", narr])
    music = os.path.join(tmp, "music.wav")
    run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i",
         "sine=frequency=110:duration=20", music])
    srt = os.path.join(tmp, "subtitles.srt")
    with open(srt, "w") as f:
        f.write("1\n00:00:00,500 --> 00:00:04,000\nSelf-test line one\n\n"
                "2\n00:00:05,000 --> 00:00:09,000\nSelf-test line two\n\n"
                "3\n00:00:10,000 --> 00:00:14,000\nSelf-test line three\n")
    out = assemble(clips, [narr], music, [], srt,
                   os.path.join(HERE, "out", "selftest_reel.mp4"))
    info = probe(out)
    print("selftest OK ->", out)
    print("  ", info)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    if args.selftest:
        selftest()
        return

    clips = sorted(glob.glob(os.path.join(HERE, "clips", "shot*.mp4")))
    if not clips:
        raise SystemExit("no clips in clips/ — run generate_shot.py first")
    narr = sorted(glob.glob(os.path.join(HERE, "narration", "narration_*.wav")) +
                  glob.glob(os.path.join(HERE, "narration", "narration_*.mp3")))
    music = None
    for pat in ("assets/music.mp3", "assets/music.wav", "assets/music.m4a"):
        if os.path.exists(os.path.join(HERE, pat)):
            music = os.path.join(HERE, pat)
            break
    sfx = sorted(glob.glob(os.path.join(HERE, "assets", "sfx", "*.wav")))
    srt = os.path.join(HERE, "narration", "subtitles.srt")
    srt = srt if os.path.exists(srt) else None

    print(f"clips={len(clips)} narration={len(narr)} music={bool(music)} "
          f"sfx={len(sfx)} subs={bool(srt)}")
    out = assemble(clips, narr, music, sfx, srt, args.out)
    print("assembled ->", out)
    print("  ", probe(out))


if __name__ == "__main__":
    main()
