import { AudioCue } from "../components/AudioCue";
import { Camera } from "../components/Camera";
import { Character } from "../components/Character";
import { KineticText } from "../components/KineticText";
import { Mirror } from "../components/Props";
import { SceneBase } from "../components/SceneBase";
import { Shadow } from "../components/Shadow";
import { VoiceLine } from "../components/VoiceLine";
import { COLORS } from "../theme";

export const MirrorScene = () => (
  <SceneBase>
    <Camera from={1} to={1.08} duration={240}>
      <Mirror style={{ left: 280, top: 500 }}>
        <Shadow scale={2.2} style={{ position: "absolute", left: 80, top: 120 }} />
      </Mirror>
      <Character pose="lookUp" eyelids={0.2} breathe style={{ position: "absolute", left: 70, top: 900 }} />
      <KineticText color={COLORS.accent} top={300}>this is just who you are.</KineticText>
    </Camera>
    <VoiceLine id="shadow_who" start={1} color={COLORS.accent} />
    <AudioCue src="sfx/hum.wav" durationInFrames={90} volume={0.3} />
  </SceneBase>
);
