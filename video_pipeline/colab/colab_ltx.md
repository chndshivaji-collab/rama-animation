# Run LTX-Video free on Google Colab

Free Colab gives a T4 GPU (16 GB VRAM) — enough for LTX-Video's 2B model
in fp16 with CPU offload. Nothing installs on your laptop.

Open https://colab.research.google.com, create a new notebook, and paste
the cells below in order. Expect roughly 3-8 minutes per 5 s clip
(estimate — varies with queue and settings).

Colab sessions disconnect after a few hours: **download your clips as
soon as they render** (the last cell zips everything).

## Cell 1 — setup (~2 min)

```python
!git clone https://github.com/chndshivaji-collab/rama-animation.git
%cd rama-animation/video_pipeline
!pip install -q diffusers transformers accelerate imageio-ffmpeg safetensors einops
```

## Cell 2 — generate the three shots (~10-25 min total)

```python
import os, torch
from diffusers import LTXImageToVideoPipeline
from diffusers.utils import load_image, export_to_video

# 2B base checkpoint; if Lightricks lists a newer 2B/distilled checkpoint
# on their HF page, prefer it and verify VRAM still fits the T4.
pipe = LTXImageToVideoPipeline.from_pretrained(
    "Lightricks/LTX-Video", torch_dtype=torch.float16)  # T4 has no bf16
pipe.enable_model_cpu_offload()

NEG = ("worst quality, inconsistent motion, blurry, jittery, distorted, "
       "watermark, text")
os.makedirs("clips", exist_ok=True)

for shot, ref in (("shot1", "assets/refs/shot1_court.png"),
                  ("shot2", "assets/refs/shot2_grip.png"),
                  ("shot3", "assets/refs/shot3_break.png")):
    prompt = open(f"prompts/{shot}.txt").read().strip()
    image = load_image(ref)
    video = pipe(
        image=image,
        prompt=prompt,
        negative_prompt=NEG,
        width=768, height=448,      # multiples of 32; landscape like the refs
        num_frames=121,             # 121 frames @ 24 fps ~= 5.0 s
        num_inference_steps=40,
        generator=torch.Generator().manual_seed(42),
    ).frames[0]
    export_to_video(video, f"clips/{shot}.mp4", fps=24)
    print("done", shot)
```

Tips:
- The prompts in `prompts/shotN.txt` are long and specific on purpose —
  LTX depends on detailed prompts for coherent motion.
- If you hit VRAM errors, drop to `width=704, height=384` or
  `num_frames=97`, and add `pipe.vae.enable_tiling()`.
- Change the seed per shot for variety; keep it fixed to iterate on one shot.

## Cell 3 — download the clips

```python
!zip -q clips.zip clips/*.mp4
from google.colab import files
files.download("clips.zip")
```

## Cell 4 — assemble the finished reel (optional, in Colab)

```python
!ffmpeg -version > /dev/null 2>&1 || apt-get -qq install -y ffmpeg > /dev/null
# Place narration wavs in narration/ and music in assets/ if you have them.
!python3 assemble.py            # portrait 1080x1920
# For a landscape full video instead, see ../README.md
```

Or bring `clips.zip` back to your laptop / this chat and the assembly runs
anywhere.

## Costs and limits

- Free tier: T4 sessions last a few hours and can disconnect; the queue
  for GPUs can be long at peak times. Save outputs often.
- Never enter API keys or personal credentials in Colab notebooks you do
  not fully understand.
