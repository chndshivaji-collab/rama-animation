import { Easing, interpolate, useCurrentFrame } from "remotion";
import { COLORS } from "../theme";

type DustProps = {
  activeFrom?: number;
  count?: number;
  originX?: number;
  originY?: number;
  spread?: number;
};

export const Dust = ({ activeFrom = 0, count = 20, originX = 540, originY = 960, spread = 420 }: DustProps) => {
  const frame = useCurrentFrame();
  const local = frame - activeFrom;
  if (local < 0) {
    return null;
  }
  const progress = interpolate(local, [0, 60], [0, 1], {
    easing: Easing.bezier(0.4, 0, 0.2, 1),
    extrapolateRight: "clamp",
  });
  const opacity = interpolate(local, [0, 8, 60], [0, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <div style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
      {Array.from({ length: count }, (_, index) => {
        const angle = index * 2.399963;
        const distance = progress * spread * (0.45 + (index % 5) * 0.14);
        const x = originX + Math.cos(angle) * distance;
        const y = originY + Math.sin(angle) * distance - local * 1.5;
        const size = 6 + (index % 4) * 3;
        return (
          <div
            key={index}
            style={{
              position: "absolute",
              left: x,
              top: y,
              width: size,
              height: size,
              borderRadius: "50%",
              background: COLORS.accent,
              opacity,
              boxShadow: `0 0 12px ${COLORS.accent}`,
            }}
          />
        );
      })}
    </div>
  );
};
