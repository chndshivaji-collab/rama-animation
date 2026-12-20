import { AudioCue } from "../components/AudioCue";
import { Camera } from "../components/Camera";
import { Dust } from "../components/Dust";
import { KineticText } from "../components/KineticText";
import { SceneBase } from "../components/SceneBase";

export const HookScene = () => (
  <SceneBase>
    <Camera from={1} to={1.04} duration={90}>
      <KineticText top={700} fontSize={72}>Every morning began the same way.</KineticText>
      <Dust activeFrom={20} count={12} originY={1100} spread={180} />
    </Camera>
    <AudioCue src="sfx/drone.wav" volume={0.3} />
    <AudioCue src="sfx/heartbeat.wav" from={15} volume={0.35} />
  </SceneBase>
);
