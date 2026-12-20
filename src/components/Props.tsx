import type { CSSProperties, ReactNode } from "react";
import { COLORS } from "../theme";

type PropsComponent = {
  style?: CSSProperties;
  children?: ReactNode;
};

export const Bed = ({ style }: PropsComponent) => (
  <div style={{ position: "absolute", left: 70, bottom: 300, width: 760, height: 220, borderRadius: 36, background: COLORS.secondary, opacity: 0.65, ...style }}>
    <div style={{ position: "absolute", left: 30, top: 28, width: 220, height: 90, borderRadius: 24, background: COLORS.white, opacity: 0.7 }} />
  </div>
);

export const Sofa = ({ style }: PropsComponent) => (
  <div style={{ position: "absolute", left: 90, bottom: 300, width: 720, height: 250, borderRadius: 48, background: COLORS.secondary, opacity: 0.55, ...style }}>
    <div style={{ position: "absolute", left: 50, top: -70, width: 620, height: 130, borderRadius: 42, background: COLORS.secondary, opacity: 0.7 }} />
  </div>
);

export const Desk = ({ style }: PropsComponent) => (
  <div style={{ position: "absolute", left: 100, bottom: 330, width: 760, height: 40, background: COLORS.secondary, ...style }}>
    <div style={{ position: "absolute", left: 60, top: 40, width: 30, height: 260, background: COLORS.secondary }} />
    <div style={{ position: "absolute", right: 60, top: 40, width: 30, height: 260, background: COLORS.secondary }} />
    <div style={{ position: "absolute", left: 180, top: -70, width: 180, height: 70, border: `5px solid ${COLORS.white}`, background: COLORS.deeper }} />
  </div>
);

export const Mirror = ({ children, style }: PropsComponent) => (
  <div style={{ position: "absolute", width: 520, height: 700, border: `8px solid ${COLORS.secondary}`, borderRadius: 260, background: COLORS.deeper, overflow: "hidden", ...style }}>
    {children}
  </div>
);

export const Window = ({ style }: PropsComponent) => (
  <div style={{ position: "absolute", width: 480, height: 560, border: `8px solid ${COLORS.secondary}`, background: COLORS.deeper, ...style }}>
    <div style={{ position: "absolute", left: 230, top: 0, width: 8, height: 560, background: COLORS.secondary }} />
    <div style={{ position: "absolute", left: 0, top: 270, width: 480, height: 8, background: COLORS.secondary }} />
    <div style={{ position: "absolute", right: 70, top: 70, width: 70, height: 70, borderRadius: "50%", background: COLORS.white, opacity: 0.8 }} />
  </div>
);

export const Glass = ({ style }: PropsComponent) => (
  <div style={{ position: "absolute", width: 120, height: 170, border: `6px solid ${COLORS.white}`, borderTop: "none", background: `${COLORS.secondary}55`, ...style }}>
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 100, background: `${COLORS.secondary}88` }} />
  </div>
);

export const Rooftop = ({ style }: PropsComponent) => (
  <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 430, background: COLORS.deeper, ...style }}>
    <div style={{ position: "absolute", left: 0, right: 0, top: -120, height: 120, background: `${COLORS.accent}33`, filter: "blur(30px)" }} />
    <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: 30, background: COLORS.secondary }} />
    <div style={{ position: "absolute", left: 80, top: -180, width: 130, height: 180, background: COLORS.deeper }} />
    <div style={{ position: "absolute", right: 100, top: -240, width: 170, height: 240, background: COLORS.deeper }} />
  </div>
);
