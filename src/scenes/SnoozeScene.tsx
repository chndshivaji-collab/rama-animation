import { useCurrentFrame } from "remotion";
import { AudioCue } from "../components/AudioCue";
import { Camera } from "../components/Camera";
import { Character } from "../components/Character";
import { Clock } from "../components/Clock";
import { KineticText } from "../components/KineticText";
import { Bed } from "../components/Props";
import { SceneBase } from "../components/SceneBase";
import { VoiceLine } from "../components/VoiceLine";
import { COLORS } from "../theme";

export const SnoozeScene = () => {
  const frame = useCurrentFrame();
  const sitting = frame >= 120;
  return (
    <SceneBase>
      <Camera from={1} to={1.08} duration={210}>
        <Bed />
        <Clock time={sitting ? "8:40" : "5:00"} top={500} left={580} ringing={frame < 90} />
        <Character pose={sitting ? "sit" : "sleep"} eyelids={sitting ? 0.2 : 1} breathe style={{ position: "absolute", left: 180, top: 850 }} />
        <KineticText color={COLORS.accent} start={30} end={180} top={300}>just ten more minutes...</KineticText>
      </Camera>
      <VoiceLine id="shadow_ten" start={1} color={COLORS.accent} />
      <AudioCue src="sfx/alarm.wav" durationInFrames={60} volume={0.35} />
      <AudioCue src="sfx/tap.wav" from={60} volume={0.35} />
      <AudioCue src="sfx/whoosh.wav" from={120} volume={0.35} />
      <AudioCue src="sfx/surprise.wav" from={135} volume={0.35} />
    </SceneBase>
  );
};
