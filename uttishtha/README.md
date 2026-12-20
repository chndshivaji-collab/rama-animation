# UTTISHTHA shorts

Short 03 — "Phone at Night" (script: short03_phone_at_night.md)

- phone_morning_40s.mp4 — final vertical 1080x1920, 40 s:
  narration (neural TTS, en-US-GuyNeural) + synthesized score + burned
  subtitles. Scenes re-timed to fit the narration naturally.
- narration/*.mp3 — the 8 narration lines (regenerate: edge-tts, free)
- music_40s.wav — synthesized score (night drone, ticks, alarm, riser,
  warm pad, bells)
- subtitles.srt — burned into the final; edit and re-run the mux to change

Render: python3 render/render_phone_short.py  (pure Pillow + ffmpeg, CPU)
Mux:    see git history / PR #2 description for the ffmpeg command.

Publishing kit (from the script pack):
- Title: Your Phone Is Stealing Your Morning #shorts
- Description: Waking up tired every day? It started last night, with one
  more reel. Tonight, charge your phone outside your room and put a book
  where it was. Try it for 10 days. Follow UTTISHTHA for daily energy.
- Hashtags: #shorts #motivation #morningroutine #phoneaddiction
  #discipline #selfimprovement #sleep #productivity #uttishtha
- Pinned comment: Who's charging their phone outside the room tonight?
  Comment "DAY 1"
