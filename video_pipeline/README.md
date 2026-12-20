# Video production pipeline

Director/workflow agent (this assistant) + an external video generator +
FFmpeg assembly. The agent plans, prices, prompts, and assembles; the paid
generation happens only through the provider APIs below, only after the
shot list and cost estimate are approved.

## Layout

    make_shotlist.py        timed shot list + cost estimate (read-only)
    prompts/shotN.txt       image-to-video prompt per shot
    assets/refs/            style/character reference stills (from render_bow_15s)
    narration/              narration script, timings, subtitles.srt
    generate_shot.py        one shot -> clips/shotN.mp4 (dry | comfy | fal | runway)
    assemble.py             clips + narration + music + subs -> out/reel_1080x1920.mp4

FREE route: `--provider comfy` renders on your own NVIDIA GPU via a local
ComfyUI + Wan 2.2 (setup: `comfy/README.md`). No keys, no cost.

## Order of work (per reel)

1. `python3 make_shotlist.py` — review the shot list and cost estimate.
   Approve before any paid generation.
2. Check the reference stills in `assets/refs/` — same reference goes to
   every shot to limit character drift.
3. `python3 generate_shot.py shot1 --provider dry` for all shots — free
   placeholder clips, lets you approve timing/pacing with zero credits.
4. Set your API key as an environment secret (`FAL_KEY` or
   `RUNWAY_API_KEY`, see `.env.example`), then per shot:
   `python3 generate_shot.py shot1 --provider fal` (or `--provider runway`).
   Model and price: verify on the provider's pricing page first.
5. Drop narration files into `narration/` (one per shot, see
   `narration/bow_15s.md`) and optional bed music at `assets/music.wav`.
6. `python3 assemble.py` — normalizes to 1080x1920 @ 24 fps, concatenates,
   mixes narration over music, burns subtitles, loudness-normalizes to
   -16 LUFS, and prints duration/resolution/audio verification.
7. `python3 assemble.py --selftest` runs the whole assembly on dummy
   inputs — free end-to-end check of the FFmpeg chain.

## Keys and safety

- Keys live in environment variables or secrets only. `.env` is
  gitignored; never paste keys into chat, prompts, or instructions.
- Generation costs money only when you run `generate_shot.py` with
  `--provider fal|runway` after approving the estimate.
- No GPU in this environment: local ComfyUI/Wan 2.2 stays on your own
  machine if you prefer that route; this pipeline consumes whatever clips
  land in `clips/`, regardless of where they were generated.
- `assets/fonts/` vendors DejaVu Sans (free Bitstream Vera license) so
  subtitle burn-in and placeholder labels work on machines with no
  system fonts.
