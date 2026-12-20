import type { CSSProperties } from "react";
import { COLORS } from "../theme";

type ShadowProps = {
  scale?: number;
  opacity?: number;
  style?: CSSProperties;
};

export const Shadow = ({ scale = 1, opacity = 1, style }: ShadowProps) => (
  <svg
    width="300"
    height="420"
    viewBox="0 0 300 420"
    style={{
      opacity,
      transform: `scale(${scale})`,
      transformOrigin: "center",
      filter: `drop-shadow(0 0 18px ${COLORS.accent})`,
      ...style,
    }}
  >
    <path d="M95 220 L55 305 M205 220 L245 305 M120 340 L110 410 M180 340 L190 410" stroke={COLORS.accent} strokeWidth={4} strokeLinecap="round" fill="none" />
    <path
      d="M150 40 C90 40 70 110 75 190 C80 280 105 350 150 350 C195 350 220 280 225 190 C230 110 210 40 150 40 Z"
      fill="rgba(0,0,0,0.85)"
      stroke={COLORS.accent}
      strokeWidth={4}
    />
    <path d="M105 150 L135 150 M165 150 L195 150" stroke={COLORS.accent} strokeWidth={8} strokeLinecap="round" />
  </svg>
);
