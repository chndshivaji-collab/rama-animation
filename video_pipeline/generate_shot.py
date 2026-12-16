#!/usr/bin/env python3
"""Generate one shot of the reel via a video API, or a free dry-run placeholder.

Usage:
    python3 generate_shot.py shot1 --provider dry              # no credits
    python3 generate_shot.py shot1 --provider fal [--model fal-ai/wan-i2v]
    python3 generate_shot.py shot1 --provider runway [--model gen4_turbo]

API keys are read from environment variables only (FAL_KEY, RUNWAY_API_KEY).
They are never printed, logged, or committed. Default output:
clips/<shot>.mp4
"""
import argparse
import base64
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from make_shotlist import SHOTS  # noqa: E402

RUNWAY_VERSION = "2024-11-06"


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def data_uri(path):
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f"data:image/png;base64,{b64}"


def shot_by_id(sid):
    for s in SHOTS:
        if s["id"] == sid:
            return s
    raise SystemExit(f"unknown shot '{sid}' (choose from {[s['id'] for s in SHOTS]})")


def gen_dry(shot, out, dur):
    """Free placeholder clip so the pipeline can be tested without credits."""
    label = f"{shot['id']}  {shot['title']}".replace("'", "\u2019")
    font = os.path.join(HERE, "assets", "fonts", "DejaVuSans-Bold.ttf")
    if not os.path.exists(font):
        font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    draw = []
    if os.path.exists(font):
        draw = ["-vf",
                f"drawtext=fontfile={font}:text='{label}':fontcolor=white:"
                f"fontsize=44:x=(w-text_w)/2:y=(h-text_h)/2:box=1:"
                f"boxcolor=black@0.5"]
    cmd = [ffmpeg(), "-y", "-loglevel", "error",
           "-f", "lavfi", "-i",
           f"color=c=0x4a2e1e:s=1080x1920:r=24:d={dur}",
           *draw, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
           out]
    subprocess.run(cmd, check=True)
    print(f"[dry] wrote placeholder {out} ({dur}s, no credits spent)")


def download(url, out):
    import requests
    r = requests.get(url, timeout=300)
    r.raise_for_status()
    with open(out, "wb") as f:
        f.write(r.content)
    print("downloaded", out, f"({len(r.content) / 1e6:.1f} MB)")


def gen_fal(shot, out, dur, model):
    try:
        import fal_client
    except ImportError:
        raise SystemExit("pip install fal-client")
    if not os.environ.get("FAL_KEY"):
        raise SystemExit("FAL_KEY is not set. Export it or put it in a "
                         "secret; never paste it into chat.")
    args = {
        "prompt": open(shot["prompt_file"]).read().strip(),
        "image_url": data_uri(os.path.join(HERE, shot["ref"])),
        "duration": str(int(dur)),
    }
    print(f"[fal] submitting {model} ...")
    result = fal_client.subscribe(model, arguments=args, with_logs=False)
    url = (result.get("video") or {}).get("url") or result.get("video_url")
    if not url:
        raise SystemExit(f"unexpected fal response keys: {list(result)}")
    download(url, out)


def gen_runway(shot, out, dur, model):
    import requests
    key = os.environ.get("RUNWAY_API_KEY")
    if not key:
        raise SystemExit("RUNWAY_API_KEY is not set. Export it or put it in "
                         "a secret; never paste it into chat.")
    headers = {"Authorization": f"Bearer {key}",
               "X-Runway-Version": RUNWAY_VERSION}
    payload = {
        "model": model,
        "promptImage": data_uri(os.path.join(HERE, shot["ref"])),
        "promptText": open(shot["prompt_file"]).read().strip(),
        "duration": int(dur),
        "ratio": "720:1280",
    }
    r = requests.post("https://api.dev.runwayml.com/v1/image_to_video",
                      headers=headers, json=payload, timeout=60)
    r.raise_for_status()
    task = r.json()["id"]
    print(f"[runway] task {task}: polling ...")
    import time
    while True:
        time.sleep(6)
        t = requests.get(f"https://api.dev.runwayml.com/v1/tasks/{task}",
                         headers=headers, timeout=60).json()
        status = t["status"]
        print("  ", status)
        if status == "SUCCEEDED":
            download(t["output"][0], out)
            return
        if status == "FAILED":
            raise SystemExit(f"runway task failed: {t.get('failure')}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shot")
    ap.add_argument("--provider", default="dry",
                    choices=["dry", "fal", "runway"])
    ap.add_argument("--model", default=None,
                    help="e.g. fal-ai/wan-i2v | gen4_turbo")
    ap.add_argument("--dur", type=float, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    shot = shot_by_id(args.shot)
    dur = args.dur or shot["dur"]
    out = args.out or os.path.join(HERE, "clips", f"{shot['id']}.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)

    if args.provider == "dry":
        gen_dry(shot, out, dur)
    elif args.provider == "fal":
        gen_fal(shot, out, dur, args.model or "fal-ai/wan-i2v")
    else:
        gen_runway(shot, out, dur, args.model or "gen4_turbo")


if __name__ == "__main__":
    main()
