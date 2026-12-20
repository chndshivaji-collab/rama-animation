import { useCurrentFrame } from "remotion";
import { AudioCue } from "../components/AudioCue";
import { Camera } from "../components/Camera";
import { Character } from "../components/Character";
import { Clock } from "../components/Clock";
import { Dust } from "../components/Dust";
import { KineticText } from "../components/KineticText";
import { SceneBase } from "../components/SceneBase";
import { bebasFont } from "../fonts";
import { COLORS } from "../theme";
import { VoiceLine } from "../components/VoiceLine";

export const TitleScene = () => {
  const frame = useCurrentFrame();
  if (frame >= 120) {
    return (
      <SceneBase>
        <Camera from={1} to={1.04} duration={60}>
          <Clock time="5:00" top={600} left={240} fontSize={180} ringing />
          <Character pose="sleep" eyelids={1} style={{ position: "absolute", left: 390, top: 1100 }} />
        </Camera>
        <AudioCue src="sfx/alarm.wav" from={30} durationInFrames={30} volume={0.35} />
      </SceneBase>
    );
  }
  return (
    <SceneBase>
      <Camera from={1} to={1.05} duration={120}>
        <Dust activeFrom={0} count={30} originY={1000} spread={500} />
        <KineticText top={400} fontSize={140} style={{ fontFamily: bebasFont }}>THE SMALL VOICE</KineticText>
        <KineticText start={15} top={650}>Which voice wins today?</KineticText>
        <KineticText start={30} top={800} fontSize={80} color={COLORS.accent} style={{ fontFamily: bebasFont }}>UTTISHTHA</KineticText>
      </Camera>
      <VoiceLine id="narrator_wins" start={0.5} color={COLORS.white} />
      <AudioCue src="sfx/chord.wav" durationInFrames={90} volume={0.3} />
    </SceneBase>
  );
};
