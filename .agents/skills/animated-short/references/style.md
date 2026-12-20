# Style values

## Colours (UTTISHTHA)
- Background: #0B1426 (navy), deeper layer #070D1A
- Accent / inner voice / excuses: #F5B841 (gold) with glow `drop-shadow(0 0 18px #F5B841)`
- Truth text, outlines: #FFFFFF
- Soft secondary: #8FA3C7 (furniture, props)
- Sunrise ending: #F5B841 to #FF8A4C glow behind the character

## Fonts
- Bebas Neue: DAY counters, title card, big single words (140-220 px)
- Fredoka (or Poppins): scene text and captions (56-72 px, weight 600)
- Inter: small labels only

## Character spec (Character.tsx props)
- `pose`: "sleep" | "sit" | "slouch" | "stand" | "run" | "pushup" | "punch" | "lookUp"
- `eyelids`: 0 (open) to 1 (closed); tired = 0.45
- `headband`: boolean (gold band after the turn)
- `breathe`: boolean (idle loop)
- Body: rounded bean path ~260x380 px, white 6 px stroke, fill #0B1426; arms/legs simple 6 px lines with round caps.

## Shadow spec (Shadow.tsx props)
- Same silhouette as Character, fill #000000 at 85%, outline accent 4 px + glow
- `scale`: 0.1 (coin size, end) to 3 (ceiling-tall, low point)
- Eyes: two small accent slits

## Recurring props
Clock (digital, accent LEDs), phone (screen glow #8FA3C7 on face), mirror, sofa, desk, bed, window, staircase, rooftop/summit.

## Text animation
- In: spring scale 0.8 to 1 + opacity, 8 frames
- Out: opacity to 0, 6 frames
- Excuse words in the montage float in, then turn into gold dust (20 small circles flying out) when the character walks through them.
