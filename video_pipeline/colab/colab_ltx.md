# Run LTX-Video free on Google Colab — v2 (low-RAM recipe)

Free Colab T4 (16 GB VRAM, ~12.7 GB system RAM). LTX-Video's T5-XXL text
encoder does NOT fit free-Colab RAM in fp16 (~9.5 GB + transformer), so
this version loads the text encoder in 8-bit. Two past failures are
addressed here: the Protobuf/SentencePiece tokenizer crash, and the
"crashed after using all available RAM" OOM.

Open https://colab.research.google.com, new notebook, run the cells in
order. **Cell A ends with a runtime restart — do not skip it.**

## Cell A — fix libraries, then RESTART

```python
!pip install -q -U protobuf sentencepiece bitsandbytes
print("Now click: Runtime -> Restart session  (the model cache survives)")
```

After it prints, use the menu: **Runtime → Restart session**. Do NOT use
"Disconnect and delete runtime" — that erases the 28 GB model download.

## Cell B — clone + load with 8-bit text encoder

```python
!git clone https://github.com/chndshivaji-collab/rama-animation.git
%cd rama-animation/video_pipeline

import gc, torch
from diffusers import LTXImageToVideoPipeline
from transformers import T5EncoderModel, BitsAndBytesConfig

gc.collect(); torch.cuda.empty_cache()

text_encoder = T5EncoderModel.from_pretrained(
    "Lightricks/LTX-Video",
    subfolder="text_encoder",
    quantization_config=BitsAndBytesConfig(load_in_8bit=True),
    dtype=torch.float16,
)

pipe = LTXImageToVideoPipeline.from_pretrained(
    "Lightricks/LTX-Video",
    dtype=torch.float16,
    text_encoder=text_encoder,
)
pipe.enable_model_cpu_offload()
pipe.vae.enable_tiling()
print("pipeline ready")
```

Notes:
- `dtype`, not `torch_dtype` (deprecated in current diffusers).
- No `device_map` anywhere — it conflicts with the offloader.
- If loading still crashes with RAM pressure, run `!rm -rf
  /root/.cache/huggingface/hub/models--Lightricks--LTX-Video/snapshots/*/transformer`
  is NOT needed — the crash came from the fp16 T5; the 8-bit load above
  is what fixes it.

## Cell C — generate the three shots (~10-25 min total)

```python
import os
from diffusers.utils import load_image, export_to_video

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
        width=768, height=448,      # multiples of 32
        num_frames=121,             # 121 frames @ 24 fps ~= 5.0 s
        num_inference_steps=40,
        generator=torch.Generator().manual_seed(42),
    ).frames[0]
    export_to_video(video, f"clips/{shot}.mp4", fps=24)
    print("done", shot)
```

If VRAM errors appear here (unlikely after the 8-bit load), drop to
`width=704, height=384` and `num_frames=97`.

## Cell D — download the clips

```python
!zip -q clips.zip clips/*.mp4
from google.colab import files
files.download("clips.zip")
```

## Cell E — assemble (optional, in Colab)

```python
!python3 assemble.py
```

Then download `out/reel_1080x1920.mp4`, or bring `clips.zip` back to the
chat and the assembly/QC happens there.

## If Colab keeps fighting

Plan B needs zero setup: open Hugging Face Spaces (huggingface.co/spaces,
search "Wan 2.2" or "LTX Video") and generate the three clips in the
browser on free ZeroGPU, then hand them over for assembly.
