import { AudioCue } from "../components/AudioCue";
import { Camera } from "../components/Camera";
import { Character } from "../components/Character";
import { DayCounter } from "../components/DayCounter";
import { KineticText } from "../components/KineticText";
import { Desk } from "../components/Props";
import { SceneBase } from "../components/SceneBase";
import { Shadow } from "../components/Shadow";
import { VoiceLine } from "../components/VoiceLine";
import { COLORS } from "../theme";

export const Day46Scene = () => (
  <SceneBase>
    <Camera from={1} to={1.08} duration={240}>
      <Desk />
      <Character pose="slouch" eyelids={0.45} breathe style={{ position: "absolute", left: 250, top: 800 }} />
      <Shadow scale={1.4} opacity={0.85} style={{ position: "absolute", left: 500, top: 500 }} />
      <KineticText color={COLORS.accent} top={320}>everyone is ahead of you.</KineticText>
    </Camera>
    <DayCounter day={46} />
    <VoiceLine id="shadow_ahead" start={1} color={COLORS.accent} />
    <AudioCue src="sfx/clock_tick.wav" from={30} volume={0.3} />
    <AudioCue src="sfx/clock_tick.wav" from={90} volume={0.3} />
    <AudioCue src="sfx/clock_tick.wav" from={150} volume={0.3} />
    <AudioCue src="sfx/clock_tick.wav" from={210} volume={0.3} />
  </SceneBase>
);
