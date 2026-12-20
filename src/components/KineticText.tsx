import type { CSSProperties, ReactNode } from "react";
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { fredokaFont } from "../fonts";
import { COLORS } from "../theme";

type KineticTextProps = {
  children: ReactNode;
  color?: string;
  start?: number;
  end?: number;
  top?: number;
  left?: number;
  width?: number;
  fontSize?: number;
  align?: "left" | "center" | "right";
  style?: CSSProperties;
};

export const KineticText = ({
  children,
  color = COLORS.white,
  start = 0,
  end,
  top = 300,
  left = 80,
  width = 920,
  fontSize = 64,
  align = "center",
  style,
}: KineticTextProps) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame: Math.max(0, frame - start), fps, config: { damping: 14 } });
  const exit = end === undefined
    ? 1
    : interpolate(frame, [end, end + 6], [1, 0], {
        easing: Easing.bezier(0.4, 0, 0.2, 1),
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
  return (
    <div
      style={{
        position: "absolute",
        top,
        left,
        width,
        color,
        fontFamily: fredokaFont,
        fontSize,
        fontWeight: 600,
        lineHeight: 1.15,
        textAlign: align,
        whiteSpace: "pre-line",
        opacity: frame < start ? 0 : enter * exit,
        transform: `scale(${0.8 + enter * 0.2})`,
        ...style,
      }}
    >
      {children}
    </div>
  );
};
