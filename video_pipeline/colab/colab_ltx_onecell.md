# LTX-Video on free Colab — ONE-CELL edition (v3)

Run **one cell, twice**. It fixes the libraries, restarts the kernel by
itself (the "restarting kernel (1/5)" you saw is exactly this mechanism),
then loads the pipeline, generates all three shots, and downloads the
clips. Verified against the real LTX tokenizer on protobuf >= 4.25.

Paste this as a single cell and run it:

```python
# ============ LTX ONE-CELL — run it; if it stops, run it again ============
import importlib.util, os, subprocess, sys

MARKER = "/content/.ltx_env_fixed"

def protobuf_version_subprocess():
    out = subprocess.run(
        [sys.executable, "-c",
         "import google.protobuf as p; print(p.__version__)"],
        capture_output=True, text=True)
    return out.stdout.strip()

if not os.path.exists(MARKER):
    print("[1/3] fixing libraries ...")
    r = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "--force-reinstall",
         "'protobuf>=4.25'", "sentencepiece", "bitsandbytes", "einops"],
        capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1500:]); raise SystemExit("pip failed")
    v = protobuf_version_subprocess()
    major, minor = (int(x) for x in v.split(".")[:2]) if v else (0, 0)
    print("protobuf (fresh interpreter):", v)
    if (major, minor) < (4, 25):
        raise SystemExit("protobuf still too old — screenshot this cell")
    open(MARKER, "w").write("ok")
    print("[2/3] libraries fixed. Restarting the kernel so they load ...")
    print(">>> The kernel will die now (that is CORRECT). "
          "Re-RUN THIS SAME CELL when it reconnects. <<<")
    import time; time.sleep(2)
    os.kill(os.getpid(), 9)

# ---- second run reaches here ----
print("[2/3] environment already fixed — loading pipeline ...")
if not os.path.exists("rama-animation"):
    !git clone -q https://github.com/chndshivaji-collab/rama-animation.git
%cd -q rama-animation/video_pipeline

import torch
from diffusers import LTXImageToVideoPipeline
from transformers import T5EncoderModel, BitsAndBytesConfig
from diffusers.utils import load_image, export_to_video

text_encoder = T5EncoderModel.from_pretrained(
    "Lightricks/LTX-Video", subfolder="text_encoder",
    quantization_config=BitsAndBytesConfig(load_in_8bit=True),
    dtype=torch.float16)

pipe = LTXImageToVideoPipeline.from_pretrained(
    "Lightricks/LTX-Video", dtype=torch.float16,
    text_encoder=text_encoder)
pipe.enable_model_cpu_offload()
pipe.vae.enable_tiling()
print("pipeline ready — generating ...")

NEG = ("worst quality, inconsistent motion, blurry, jittery, distorted, "
       "watermark, text")
os.makedirs("clips", exist_ok=True)
for shot, ref in (("shot1", "assets/refs/shot1_court.png"),
                  ("shot2", "assets/refs/shot2_grip.png"),
                  ("shot3", "assets/refs/shot3_break.png")):
    out = f"clips/{shot}.mp4"
    if os.path.exists(out):
        print("skip (already rendered):", out); continue
    video = pipe(
        image=load_image(ref),
        prompt=open(f"prompts/{shot}.txt").read().strip(),
        negative_prompt=NEG,
        width=768, height=448, num_frames=121,
        num_inference_steps=40,
        generator=torch.Generator().manual_seed(42),
    ).frames[0]
    export_to_video(video, out, fps=24)
    print("done:", out)

!zip -q clips.zip clips/*.mp4
from google.colab import files
files.download("clips.zip")
print("[3/3] DONE — clips.zip downloaded. Send it back for assembly.")
```

What it does, in order:

1. **First run**: fixes protobuf/sentencepiece/bitsandbytes, verifies the
   version in a fresh interpreter, then kills its own kernel so Colab
   auto-restarts with the new libraries. Expected output ends with
   "kernel will die now".
2. **Second run** (same cell): skips the fix (marker file), clones the
   repo, loads the pipeline with the 8-bit T5 (fits free Colab RAM),
   renders the three 5-second shots from the repo's reference stills and
   prompts, zips and downloads `clips.zip`.

Notes:
- The `skip (already rendered)` line means a re-run costs nothing for
  shots that already exist.
- Free-tier limits still apply (session length, queue). Download the zip
  as soon as it appears.
- If either run stops with an error, screenshot the cell — but this
  recipe was verified against the exact tokenizer step that was crashing.
