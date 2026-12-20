import { useCurrentFrame } from "remotion";
import { bebasFont } from "../fonts";
import { COLORS } from "../theme";

type ClockProps = {
  time: string;
  top?: number;
  left?: number;
  fontSize?: number;
  ringing?: boolean;
};

export const Clock = ({ time, top = 300, left = 60, fontSize = 120, ringing = false }: ClockProps) => {
  const frame = useCurrentFrame();
  return (
    <div
      style={{
        position: "absolute",
        top,
        left,
        padding: "18px 30px",
        border: `4px solid ${COLORS.accent}`,
        borderRadius: 24,
        background: COLORS.deeper,
        color: COLORS.accent,
        fontFamily: bebasFont,
        fontSize,
        lineHeight: 1,
        letterSpacing: 5,
        boxShadow: `0 0 24px ${COLORS.accent}`,
        transform: ringing ? `translateX(${Math.sin(frame * 2.4) * 5}px)` : undefined,
      }}
    >
      {time}
    </div>
  );
};
