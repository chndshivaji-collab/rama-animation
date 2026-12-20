from pathlib import Path
import json
from faster_whisper import WhisperModel

ROOT = Path(__file__).resolve().parents[1]
VOICE_DIR = ROOT / "public" / "voice"

SOURCE_LINES = {
    "shadow_ten": "Just ten more minutes.",
    "shadow_monday": "Start on Monday.",
    "shadow_ahead": "Everyone is ahead of you. Why bother?",
    "shadow_who": "This is just who you are.",
    "narrator_habit": "He believed that voice for a whole year. But that voice was never him. It was only a habit. And habits can be changed.",
    "narrator_motivation": "Motivation starts you. Habit carries you.",
    "narrator_smaller": "The voice is still there. It just gets smaller every day.",
    "narrator_wins": "Which voice wins today?",
}

WORD_GROUPS = {
    "shadow_ten": [["Just"], ["10"], ["more"], ["minutes."]],
    "shadow_ahead": [["Every", "one"], ["is"], ["ahead"], ["of"], ["you,"], ["why"], ["bother?"]],
    "narrator_motivation": [["Motivation"], ["starts"], ["you,"], ["cat", "it"], ["carries"], ["you."]],
}


def main():
    model = WhisperModel("base", device="cpu", compute_type="int8")
    timings = {}
    for audio in sorted(VOICE_DIR.glob("*.mp3")):
        segments, _ = model.transcribe(
            str(audio),
            language="en",
            beam_size=5,
            word_timestamps=True,
        )
        recognized = [
            {
                "word": word.word.strip(),
                "start": round(word.start, 3),
                "end": round(word.end, 3),
            }
            for segment in segments
            for word in segment.words or []
        ]
        source_words = SOURCE_LINES[audio.stem].split()
        groups = WORD_GROUPS.get(audio.stem)
        aligned = []
        if groups is None:
            if len(source_words) != len(recognized):
                raise ValueError(f"Word count mismatch for {audio.stem}")
            for source, word in zip(source_words, recognized):
                aligned.append({"word": source, "start": word["start"], "end": word["end"]})
        else:
            if len(source_words) != len(groups):
                raise ValueError(f"Group count mismatch for {audio.stem}")
            for source, group in zip(source_words, groups):
                words = [word for word in recognized if word["word"] in group]
                if len(words) != len(group):
                    raise ValueError(f"Unable to align {audio.stem}: {source}")
                aligned.append({
                    "word": source,
                    "start": words[0]["start"],
                    "end": words[-1]["end"],
                })
        timings[audio.stem] = aligned
        print(audio.stem, " ".join(word["word"] for word in aligned))
    (VOICE_DIR / "timings.json").write_text(json.dumps(timings, indent=2) + "\n")


if __name__ == "__main__":
    main()
