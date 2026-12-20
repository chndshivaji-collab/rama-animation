import { AudioCue } from "../components/AudioCue";
import { Camera } from "../components/Camera";
import { Character } from "../components/Character";
import { DayCounter } from "../components/DayCounter";
import { KineticText } from "../components/KineticText";
import { Sofa } from "../components/Props";
import { SceneBase } from "../components/SceneBase";
import { Shadow } from "../components/Shadow";
import { VoiceLine } from "../components/VoiceLine";
import { COLORS } from "../theme";

export const DayOneScene = () => (
  <SceneBase>
    <Camera from={1} to={1.06} duration={240}>
      <Sofa />
      <Character pose="sit" eyelids={0.45} breathe style={{ position: "absolute", left: 250, top: 800 }} />
      <div style={{ position: "absolute", left: 460, top: 900, width: 150, height: 220, borderRadius: 24, background: COLORS.secondary, boxShadow: `0 0 50px ${COLORS.secondary}`, transform: "rotate(12deg)" }} />
      <Shadow scale={0.35} style={{ position: "absolute", left: 480, top: 690 }} />
      <KineticText color={COLORS.accent} top={320}>start on Monday.</KineticText>
    </Camera>
    <DayCounter day={1} />
    <VoiceLine id="shadow_monday" start={1} color={COLORS.accent} />
    <AudioCue src="sfx/phone_tick.wav" from={30} volume={0.25} />
    <AudioCue src="sfx/phone_tick.wav" from={75} volume={0.25} />
    <AudioCue src="sfx/phone_tick.wav" from={120} volume={0.25} />
  </SceneBase>
);
