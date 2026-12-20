import type { ReactNode } from "react";
import { AbsoluteFill } from "remotion";
import { COLORS } from "../theme";

export const SceneBase = ({ children, background = COLORS.background }: { children: ReactNode; background?: string }) => (
  <AbsoluteFill style={{ background, overflow: "hidden" }}>{children}</AbsoluteFill>
);
