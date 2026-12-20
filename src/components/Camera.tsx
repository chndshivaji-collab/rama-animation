import type { CSSProperties, ReactNode } from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";

type CameraProps = {
  children: ReactNode;
  from?: number;
  to?: number;
  duration?: number;
  style?: CSSProperties;
};

export const Camera = ({ children, from = 1, to = 1.08, duration = 90, style }: CameraProps) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [0, duration], [0, 1], {
    easing: Easing.bezier(0.4, 0, 0.2, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const driftX = Math.sin(frame / 18) * 18;
  const driftY = Math.cos(frame / 27) * 12;
  return (
    <AbsoluteFill style={{ overflow: "hidden", ...style }}>
      <AbsoluteFill style={{ transform: `translate(${driftX}px, ${driftY}px) scale(${from + (to - from) * progress})` }}>
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
