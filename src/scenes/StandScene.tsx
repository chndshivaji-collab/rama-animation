import { AudioCue } from "../components/AudioCue";
import { Camera } from "../components/Camera";
import { Character } from "../components/Character";
import { Dust } from "../components/Dust";
import { KineticText } from "../components/KineticText";
import { SceneBase } from "../components/SceneBase";
import { bebasFont } from "../fonts";

export const StandScene = () => (
  <SceneBase>
    <Camera from={1} to={1.08} duration={120}>
      <Character pose="stand" headband breathe style={{ position: "absolute", left: 390, top: 750 }} />
      <KineticText top={300} fontSize={180} style={{ fontFamily: bebasFont }}>DAY 1.</KineticText>
      <Dust activeFrom={90} originY={1000} spread={360} />
    </Camera>
    <AudioCue src="sfx/heartbeat.wav" durationInFrames={60} volume={0.35} />
    <AudioCue src="sfx/riser.wav" from={30} durationInFrames={60} volume={0.35} />
    <AudioCue src="sfx/drop.wav" from={90} durationInFrames={30} volume={0.4} />
  </SceneBase>
);
