from array import array
from pathlib import Path
import math
import subprocess
import wave

ROOT = Path(__file__).resolve().parents[1]
VOICE_DIR = ROOT / "public" / "voice"
MUSIC_DIR = ROOT / "public" / "music"
SFX_DIR = ROOT / "public" / "sfx"
RATE = 22050
TAU = math.tau

VOICE_LINES = [
    ("shadow_ten", "Just ten more minutes.", "rms", 0.88, 1.08),
    ("shadow_monday", "Start on Monday.", "rms", 0.88, 1.04),
    ("shadow_ahead", "Everyone is ahead of you. Why bother?", "rms", 0.88, 1.08),
    ("shadow_who", "This is just who you are.", "rms", 0.88, 1.02),
    ("narrator_habit", "He believed that voice for a whole year. But that voice was never him. It was only a habit. And habits can be changed.", "slt", 1.0, 1.18),
    ("narrator_motivation", "Motivation starts you. Habit carries you.", "slt", 1.0, 1.02),
    ("narrator_smaller", "The voice is still there. It just gets smaller every day.", "slt", 1.0, 1.04),
    ("narrator_wins", "Which voice wins today?", "slt", 1.0, 1.0),
]

CHORDS = [
    (130.81, 164.81, 196.0),
    (110.0, 130.81, 164.81),
    (87.31, 130.81, 174.61),
    (98.0, 146.83, 196.0),
]


def write_wav(path, samples):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = array("h", (int(max(-1.0, min(1.0, sample)) * 32767) for sample in samples))
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(RATE)
        output.writeframes(data.tobytes())


def run(command):
    subprocess.run(command, check=True)


def noise(t):
    value = math.sin(t * 12345.6789) * 43758.5453
    return (value - math.floor(value)) * 2.0 - 1.0


def synthesize_voice(name, text, voice, pitch, tempo):
    raw = VOICE_DIR / f"{name}.wav"
    destination = VOICE_DIR / f"{name}.mp3"
    filters = []
    if pitch != 1.0:
        filters.append(f"asetrate=16000*{pitch}")
    filters.append("aresample=44100")
    if tempo != 1.0:
        filters.append(f"atempo={tempo}")
    run([
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"flite=text='{text}':voice={voice}",
        "-af",
        ",".join(filters),
        "-ar",
        "44100",
        "-y",
        str(raw),
    ])
    run([
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(raw),
        "-codec:a",
        "libmp3lame",
        "-q:a",
        "4",
        "-y",
        str(destination),
    ])
    raw.unlink()


def calm_sample(t):
    chord = CHORDS[int(t // 4) % len(CHORDS)]
    local = t % 4
    envelope = min(1.0, local / 0.8) * min(1.0, (4 - local) / 0.8)
    value = sum(math.sin(TAU * frequency * t) * 0.025 for frequency in chord)
    arp_phase = t % 0.5
    arp_frequency = chord[int(t // 0.5) % 3] * 2
    value += math.sin(TAU * arp_frequency * t) * math.exp(-4 * arp_phase) * 0.05
    return value * envelope


def energetic_sample(t):
    beat_phase = t % 0.5
    kick = math.sin(TAU * (75 * beat_phase + 35) * beat_phase) * math.exp(-18 * beat_phase) * 0.22
    hat_phase = (t + 0.25) % 0.5
    hat = noise(t) * math.exp(-50 * hat_phase) * 0.06 if hat_phase < 0.08 else 0.0
    bass_frequency = (55.0, 55.0, 65.41, 49.0)[int(t // 2) % 4]
    bass = math.sin(TAU * bass_frequency * t) * 0.08
    arp_phase = t % 0.25
    arp_frequency = (220.0, 261.63, 329.63, 261.63)[int(t // 0.25) % 4]
    arp = math.sin(TAU * arp_frequency * t) * math.exp(-10 * arp_phase) * 0.04
    return kick + hat + bass + arp


def make_music():
    calm = MUSIC_DIR / "music1.wav"
    energetic = MUSIC_DIR / "music2.wav"
    write_wav(calm, (calm_sample(index / RATE) for index in range(56 * RATE)))
    write_wav(energetic, (energetic_sample(index / RATE) for index in range(34 * RATE)))
    for source, destination in ((calm, MUSIC_DIR / "music1.mp3"), (energetic, MUSIC_DIR / "music2.mp3")):
        run([
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(source),
            "-codec:a",
            "libmp3lame",
            "-q:a",
            "5",
            "-y",
            str(destination),
        ])
        source.unlink()


def make_sfx():
    duration = 3.0
    write_wav(SFX_DIR / "drone.wav", (
        (math.sin(TAU * 55 * index / RATE) * 0.12 + math.sin(TAU * 82.5 * index / RATE) * 0.05)
        * min(1.0, index / RATE / 0.5)
        * min(1.0, (duration - index / RATE) / 0.5)
        for index in range(int(duration * RATE))
    ))

    def heartbeat_sample(t):
        value = 0.0
        for start in (0.0, 0.28):
            local = t - start
            if local >= 0:
                value += math.sin(TAU * 60 * local) * math.exp(-18 * local) * 0.5
        return value

    write_wav(SFX_DIR / "heartbeat.wav", (heartbeat_sample(index / RATE) for index in range(RATE)))
    write_wav(SFX_DIR / "alarm.wav", (
        math.sin(TAU * 880 * index / RATE) * 0.25 if (index / RATE) % 0.4 < 0.2 else 0.0
        for index in range(int(1.2 * RATE))
    ))
    write_wav(SFX_DIR / "tap.wav", (
        (noise(index / RATE) * 0.25 + math.sin(TAU * 1200 * index / RATE) * 0.2) * math.exp(-60 * index / RATE)
        for index in range(int(0.12 * RATE))
    ))
    write_wav(SFX_DIR / "whoosh.wav", (
        noise(index / RATE) * math.sin(math.pi * index / RATE / 0.6) ** 2 * 0.25
        for index in range(int(0.6 * RATE))
    ))
    write_wav(SFX_DIR / "surprise.wav", (
        (math.sin(TAU * (90 - 40 * index / RATE) * index / RATE) * 0.35 + noise(index / RATE) * 0.12) * math.exp(-8 * index / RATE)
        for index in range(int(0.5 * RATE))
    ))
    for name in ("phone_tick", "clock_tick"):
        write_wav(SFX_DIR / f"{name}.wav", (
            (noise(index / RATE) * 0.2 + math.sin(TAU * 1800 * index / RATE) * 0.15) * math.exp(-80 * index / RATE)
            for index in range(int(0.08 * RATE))
        ))
    write_wav(SFX_DIR / "shutter.wav", (
        noise(index / RATE) * (math.exp(-70 * (index / RATE)) + math.exp(-70 * (index / RATE - 0.09)) if index / RATE >= 0.09 else math.exp(-70 * (index / RATE))) * 0.25
        for index in range(int(0.18 * RATE))
    ))
    write_wav(SFX_DIR / "hum.wav", (
        (math.sin(TAU * 50 * index / RATE) * 0.16 + math.sin(TAU * 100 * index / RATE) * 0.06)
        * min(1.0, index / RATE / 0.4)
        * min(1.0, (3.0 - index / RATE) / 0.4)
        for index in range(int(3.0 * RATE))
    ))
    write_wav(SFX_DIR / "riser.wav", (
        math.sin(TAU * (200 * index / RATE + 500 * (index / RATE) ** 2) * index / RATE) * (index / RATE / 2.0) * 0.22
        for index in range(int(2.0 * RATE))
    ))
    write_wav(SFX_DIR / "drop.wav", (
        (math.sin(TAU * (90 - 50 * index / RATE) * index / RATE) * 0.4 + noise(index / RATE) * 0.08) * math.exp(-5 * index / RATE)
        for index in range(int(0.8 * RATE))
    ))
    write_wav(SFX_DIR / "footstep.wav", (
        (noise(index / RATE) * 0.18 + math.sin(TAU * 100 * index / RATE) * 0.2) * math.exp(-25 * index / RATE)
        for index in range(int(0.18 * RATE))
    ))
    write_wav(SFX_DIR / "pop.wav", (
        math.sin(TAU * (600 - 300 * index / RATE) * index / RATE) * math.exp(-35 * index / RATE) * 0.3
        for index in range(int(0.14 * RATE))
    ))
    write_wav(SFX_DIR / "wind.wav", (
        noise(index / RATE) * (0.08 + 0.04 * math.sin(TAU * 0.3 * index / RATE))
        for index in range(int(4.0 * RATE))
    ))
    write_wav(SFX_DIR / "chord.wav", (
        sum(math.sin(TAU * frequency * index / RATE) * 0.05 for frequency in (220.0, 277.18, 329.63))
        * min(1.0, index / RATE / 0.3)
        * min(1.0, (3.0 - index / RATE) / 0.8)
        for index in range(int(3.0 * RATE))
    ))


def main():
    for directory in (VOICE_DIR, MUSIC_DIR, SFX_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    for line in VOICE_LINES:
        synthesize_voice(*line)
    make_music()
    make_sfx()
    print(f"Generated {len(VOICE_LINES)} voice lines, 2 music beds, and 16 SFX files")


if __name__ == "__main__":
    main()
