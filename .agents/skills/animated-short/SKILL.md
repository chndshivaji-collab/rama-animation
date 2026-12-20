---
name: animated-short
description: Build minimal 2D animated motivation Shorts (Day One Films "Discipline" style) with Remotion from a script or scene table. Use when the user asks to make, animate, render or fix a Short, reel or animated motivation video.
---

# Animated Short (minimal 2D, inner-voice style)

You turn a script into a finished 1080x1920 MP4 with Remotion. The look: one simple bean-shaped character, a dark background, ONE glowing accent colour for the "inner voice", two-colour text, a DAY counter, slow first half, fast montage second half, title card.
Make an original video in this STYLE. Never copy another creator's story, lines, characters or music 1:1.

## Workflow (always in this order)
1. Read the script / scene table the user gives (a .md file in the project or pasted text). If there is none, ask for it.
2. Write `plan.md`: every scene with start-end seconds, visual, on-screen text, voice line, sound effect. Show it to the user and wait for OK.
3. Set up once: `npx create-video@latest --blank` (TypeScript), then `npm i @remotion/google-fonts @remotion/media-utils @remotion/transitions`. Need Node 20+ and FFmpeg.
4. Build the reusable components (below), then one `<Sequence>` per scene in `src/Short.tsx`.
5. Run `npx remotion studio`, tell the user to check it, fix scene by scene.
6. Only after the user says OK: `npx remotion render Short out/<name>.mp4 --codec h264 --crf 18`.
7. Run the Quality checklist. Report anything you could not do.

## Project layout
```
assets/voice/   narrator.mp3, shadow.mp3 (or one voice.mp3)
assets/music/   music1.mp3 (calm), music2.mp3 (energetic)
assets/sfx/     whoosh, pop, tick, alarm, riser, drop, heartbeat, shutter, wind, chime...
src/components/ Character.tsx, Shadow.tsx, DayCounter.tsx, KineticText.tsx, Clock.tsx, Camera.tsx, Dust.tsx
src/scenes/     one file per scene
src/Short.tsx   timeline
plan.md         scene table
```
Files in `assets/` go to `public/` so `staticFile()` can load them.

## Style rules (read references/style.md for exact values)
- Canvas 1080x1920, 30 fps. Safe area: keep text 160 px from top, 380 px from bottom (YouTube UI).
- Background near-black navy, flat vector shapes, no gradients except soft glows.
- Character: SVG bean body, white 6 px outline, two big oval eyes, no mouth unless needed. Same component in every scene; mood comes from props (eyelids, slouch, headband).
- Inner voice (Shadow): dark silhouette of the character with a glowing accent outline. Props `scale` and `opacity`: it grows while he gives in, shrinks when he acts.
- Text: excuses / inner voice = accent colour; truth / narrator = white. Words appear one line at a time synced to the voice.
- DAY counter top-left in Bebas Neue, changes with a shutter click.
- NOTHING static. Every shot has at least one of: camera push (scale 1 to 1.08), parallax layers, squash-and-stretch, idle breathing (body scaleY 1 to 1.02 loop), blinking, particles.
- Easing: `spring({damping: 14})` for pops, `Easing.bezier(0.4,0,0.2,1)` for moves. No linear moves.

## Pacing
- 0-3 s hook: black screen + one white line OR the strongest image. Never a logo first.
- First half: shots 4-8 s, slow, piano + ticking.
- The turn: 1 s of near silence, then alarm / heartbeat / riser.
- Second half: shots 0.5-2 s, cuts on the beat, DAY counter racing.
- End: title card 3-5 s, then cut back to the first image so it loops.

## Audio
- Voice is king: music -18 dB under voice (volume ~0.15), SFX 0.3-0.4, voice 1.0.
- Get word timings with Whisper (`npx remotion add @remotion/install-whisper-cpp` or `openai-whisper`) and drive captions and text pops from them. Never guess timings.
- SFX map: whoosh = scene change, pop = text appears, tick/shutter = DAY counter, riser = 1 s before the main line, drop = turn moment, chime/ding = win, wind = summit/ending, heartbeat = tension.
- Fade music in/out over 15 frames with `interpolate` on volume. No copyrighted music: only files the user put in assets/music.

## Quality checklist (before telling the user it is done)
- [ ] Duration matches the plan within 0.5 s; voice not cut off at the end
- [ ] Every scene moves (scrub the preview: no frame frozen more than 1 s)
- [ ] Character looks the same in every scene
- [ ] All text inside the safe area, readable on a phone (min 56 px)
- [ ] Captions match the voice word by word
- [ ] Voice clearly louder than music and SFX
- [ ] Last frame flows into the first frame (loop)
- [ ] Rendered file plays: `ffprobe out/<name>.mp4` shows 1080x1920, 30 fps, audio track

## Fixing problems
- Fonts missing: use `@remotion/google-fonts/BebasNeue` and `.../Fredoka`, call `loadFont()`.
- Audio not found: file must be in `public/`, load with `staticFile("voice/narrator.mp3")`.
- Render slow: `--concurrency=50%`; preview at half resolution with `--scale=0.5`.
- Text pops out of sync: re-run Whisper, never shift by hand.
