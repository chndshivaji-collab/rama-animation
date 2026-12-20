import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { bebasFont } from "../fonts";
import { COLORS } from "../theme";

export const DayCounter = ({ day, animate = true }: { day: number; animate?: boolean }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const scale = animate ? spring({ frame, fps, config: { damping: 14 } }) : 1;
  return (
    <div
      style={{
        position: "absolute",
        top: 170,
        left: 60,
        fontFamily: bebasFont,
        fontSize: 110,
        lineHeight: 1,
        color: COLORS.white,
        letterSpacing: 4,
        transform: `scale(${scale})`,
        transformOrigin: "left top",
        textShadow: `0 0 18px ${COLORS.accent}`,
      }}
    >
      DAY {day}
    </div>
  );
};
