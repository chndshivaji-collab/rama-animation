import { Audio, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import rawTimings from "../../public/voice/timings.json";
import { fredokaFont } from "../fonts";
import { COLORS } from "../theme";

type WordTiming = {
  word: string;
  start: number;
  end: number;
};

const timings = rawTimings as Record<string, WordTiming[]>;

type VoiceLineProps = {
  id: string;
  start?: number;
  color?: string;
  top?: number;
};

const Caption = ({ id, color, top }: { id: string; color: string; top: number }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = timings[id] ?? [];
  const firstStart = (words[0]?.start ?? 0) * fps;
  return (
    <div
      style={{
        position: "absolute",
        left: 70,
        top,
        width: 940,
        display: "flex",
        flexWrap: "wrap",
        justifyContent: "center",
        gap: "8px 14px",
        padding: "18px 24px",
        borderRadius: 20,
        background: "rgba(7,13,26,0.72)",
        color,
        fontFamily: fredokaFont,
        fontSize: 56,
        fontWeight: 600,
        lineHeight: 1.2,
        opacity: frame >= firstStart ? 1 : 0,
      }}
    >
      {words.map((word, index) => {
        const wordFrame = frame - word.start * fps;
        const pop = spring({ frame: Math.max(0, wordFrame), fps, config: { damping: 14 } });
        return (
          <span
            key={`${word.word}-${index}`}
            style={{
              display: "inline-block",
              opacity: wordFrame >= 0 ? pop : 0,
              transform: `scale(${0.8 + pop * 0.2})`,
            }}
          >
            {word.word}
          </span>
        );
      })}
    </div>
  );
};

export const VoiceLine = ({ id, start = 0, color = COLORS.white, top = 1200 }: VoiceLineProps) => {
  const words = timings[id] ?? [];
  const lastEnd = words[words.length - 1]?.end ?? 1;
  const durationInFrames = Math.max(30, Math.ceil((lastEnd + 0.5) * 30));
  return (
    <Sequence from={Math.round(start * 30)} durationInFrames={durationInFrames}>
      <Audio src={staticFile(`voice/${id}.mp3`)} volume={1} />
      <Caption id={id} color={color} top={top} />
    </Sequence>
  );
};
