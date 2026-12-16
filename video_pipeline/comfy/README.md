# Free local generation with ComfyUI + Wan 2.2

Runs on your own NVIDIA GPU — no API keys, no per-render cost. ComfyUI's
Wan 2.2 5B image-to-video workflow is documented as fitting in 8 GB of
VRAM with offloading (see https://docs.comfy.org/tutorials/video/wan/wan2_2).

## One-time setup (your machine)

1. Install ComfyUI (Desktop app, or `git clone` + `pip install -r
   requirements.txt` per https://docs.comfy.org).
2. Open ComfyUI and load the built-in template:
   **Workflow -> Browse Templates -> Video -> Wan 2.2 Image-to-Video**
   (the 5B variant). The template downloads its models automatically on
   first run — expect several GB to tens of GB of disk.
3. Load a test: drop one of this repo's `video_pipeline/assets/refs/*.png`
   into the image node, type any prompt, and queue it to confirm your
   setup renders.
4. Export the graph for automation: enable **Settings -> Dev mode**, then
   **Workflow -> Export (API)** and save it as
   `video_pipeline/comfy/workflow_api.json` (this folder).
5. In that JSON, set two placeholders:
   - the image-load node's `"image"` value -> `"REF_IMAGE"`
   - the positive prompt node's `"text"` value -> `"SHOT_PROMPT"`
   The generator fills both per shot (the reference image is uploaded to
   ComfyUI automatically).

## Per shot (your machine, ComfyUI running)

    cd video_pipeline
    python3 generate_shot.py shot1 --provider comfy
    python3 generate_shot.py shot2 --provider comfy
    python3 generate_shot.py shot3 --provider comfy

The script queues the workflow on `http://127.0.0.1:8188` (loopback only,
override with `--comfy-url`), polls until your GPU finishes, and writes
`clips/shotN.mp4`.

Wan 2.2 I2V generates a fixed length per run (about 5 s at its native
frame count); trim/pad in assembly if a clip drifts from 5.0 s.

## Assembly

Either run `python3 assemble.py` on your machine, or commit/push the three
clips and the assembled reel is produced from them elsewhere — the FFmpeg
assembly is identical whichever machine runs it.

Tip: `--provider dry` works everywhere with no GPU at all and produces
labelled placeholder clips, useful for rehearsing timing before spending
GPU hours.
