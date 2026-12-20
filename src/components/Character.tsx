import type { CSSProperties } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS } from "../theme";

export type CharacterPose = "sleep" | "sit" | "slouch" | "stand" | "run" | "pushup" | "punch" | "lookUp";

type CharacterProps = {
  pose?: CharacterPose;
  eyelids?: number;
  headband?: boolean;
  breathe?: boolean;
  style?: CSSProperties;
};

const BODY_PATH = "M150 40 C90 40 70 110 75 190 C80 280 105 350 150 350 C195 350 220 280 225 190 C230 110 210 40 150 40 Z";

const POSE_TRANSFORMS: Record<CharacterPose, string> = {
  sleep: "rotate(-18 150 220) translate(0 35)",
  sit: "translate(0 35)",
  slouch: "rotate(8 150 220) translate(0 20)",
  stand: "",
  run: "rotate(-8 150 220)",
  pushup: "rotate(62 150 220) translate(0 65)",
  punch: "rotate(-5 150 220)",
  lookUp: "rotate(-4 150 220)",
};

export const Character = ({ pose = "stand", eyelids = 0, headband = false, breathe = false, style }: CharacterProps) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const breath = breathe ? 1 + 0.02 * Math.sin((frame / fps) * Math.PI * 2) : 1;
  const blink = frame % 110 < 6 ? 1 : 0;
  const lid = Math.max(eyelids, blink);
  const stroke = { stroke: COLORS.white, strokeWidth: 6, strokeLinecap: "round", fill: "none" } as const;
  const limbs = (() => {
    switch (pose) {
      case "sleep":
        return <path d="M95 230 L190 260 M205 230 L110 260 M120 340 L75 390 M180 340 L225 390" {...stroke} />;
      case "sit":
        return <path d="M95 220 L70 300 M205 220 L230 300 M120 340 L75 395 L160 395 M180 340 L225 395 L140 395" {...stroke} />;
      case "slouch":
        return <path d="M95 220 L125 155 M205 220 L175 155 M120 340 L105 410 M180 340 L195 410" {...stroke} />;
      case "run":
        return <path d="M95 220 L40 260 M205 220 L260 180 M120 340 L60 390 M180 340 L240 385" {...stroke} />;
      case "pushup":
        return <path d="M95 220 L60 390 M205 220 L240 390 M120 340 L80 405 M180 340 L220 405" {...stroke} />;
      case "punch":
        return <path d="M95 220 L45 300 M205 220 L285 180 M120 340 L110 410 M180 340 L190 410" {...stroke} />;
      default:
        return <path d="M95 220 L55 305 M205 220 L245 305 M120 340 L110 410 M180 340 L190 410" {...stroke} />;
    }
  })();
  return (
    <svg width="300" height="420" viewBox="0 0 300 420" style={style}>
      <g transform={`translate(0 ${210 * (1 - breath)}) scale(1 ${breath})`}>
        <g transform={POSE_TRANSFORMS[pose]}>
          {limbs}
          <path d={BODY_PATH} fill={COLORS.background} stroke={COLORS.white} strokeWidth={6} />
          <ellipse cx="120" cy="150" rx="18" ry={Math.max(2, 28 * (1 - lid))} fill={COLORS.white} />
          <ellipse cx="180" cy="150" rx="18" ry={Math.max(2, 28 * (1 - lid))} fill={COLORS.white} />
          {headband ? <rect x="80" y="92" width="140" height="18" rx="9" fill={COLORS.accent} transform="rotate(-5 150 100)" /> : null}
        </g>
      </g>
    </svg>
  );
};
