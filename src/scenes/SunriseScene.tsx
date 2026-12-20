import { AudioCue } from "../components/AudioCue";
import { Camera } from "../components/Camera";
import { Character } from "../components/Character";
import { KineticText } from "../components/KineticText";
import { Rooftop } from "../components/Props";
import { SceneBase } from "../components/SceneBase";
import { Shadow } from "../components/Shadow";
import { VoiceLine } from "../components/VoiceLine";
import { COLORS } from "../theme";

export const SunriseScene = () => (
  <SceneBase>
    <Camera from={1} to={1.06} duration={180}>
      <div style={{ position: "absolute", left: 240, top: 500, width: 600, height: 600, borderRadius: "50%", background: COLORS.accent, opacity: 0.45, filter: "blur(80px)" }} />
      <Rooftop />
      <Character pose="stand" headband breathe style={{ position: "absolute", left: 300, top: 800 }} />
      <Shadow scale={0.18} style={{ position: "absolute", left: 700, top: 790 }} />
      <KineticText top={300}>Same voice. Smaller every day.</KineticText>
    </Camera>
    <VoiceLine id="narrator_smaller" start={0.5} color={COLORS.white} />
    <AudioCue src="sfx/wind.wav" durationInFrames={120} volume={0.25} />
  </SceneBase>
);
