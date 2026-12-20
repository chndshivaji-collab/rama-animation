import { Easing, interpolate, useCurrentFrame } from "remotion";
import { Camera } from "../components/Camera";
import { Character } from "../components/Character";
import { KineticText } from "../components/KineticText";
import { SceneBase } from "../components/SceneBase";
import { Shadow } from "../components/Shadow";
import { VoiceLine } from "../components/VoiceLine";
import { COLORS } from "../theme";

export const RealizationScene = () => {
  const frame = useCurrentFrame();
  const shadowScale = interpolate(frame, [0, 300], [1.4, 0.5], {
    easing: Easing.bezier(0.4, 0, 0.2, 1),
    extrapolateRight: "clamp",
  });
  return (
    <SceneBase>
      <Camera from={1} to={1.06} duration={300}>
        <div style={{ position: "absolute", left: 160, top: 400, width: 760, height: 1000, background: "radial-gradient(circle, rgba(255,255,255,0.16), transparent 65%)" }} />
        <Character pose={frame < 120 ? "sit" : "lookUp"} eyelids={frame < 120 ? 0.45 : 0.1} breathe style={{ position: "absolute", left: 390, top: 800 }} />
        <Shadow scale={shadowScale} opacity={0.65} style={{ position: "absolute", left: 540, top: 600 }} />
        <KineticText start={0} end={90} top={300}>He believed that voice for a year.</KineticText>
        <KineticText start={90} end={180} top={300}>But that voice was never you.</KineticText>
        <KineticText start={180} top={300}>It was only a habit.</KineticText>
      </Camera>
      <VoiceLine id="narrator_habit" start={0.5} color={COLORS.white} />
    </SceneBase>
  );
};
