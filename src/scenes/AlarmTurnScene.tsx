import { useCurrentFrame } from "remotion";
import { AudioCue } from "../components/AudioCue";
import { Camera } from "../components/Camera";
import { Character } from "../components/Character";
import { Clock } from "../components/Clock";
import { SceneBase } from "../components/SceneBase";
import { COLORS } from "../theme";
import { bebasFont } from "../fonts";

export const AlarmTurnScene = () => {
  const frame = useCurrentFrame();
  const off = frame >= 60;
  return (
    <SceneBase>
      <Camera from={1.1} to={1} duration={120}>
        <Clock time={frame < 30 ? "4:59" : "5:00"} top={500} left={240} fontSize={180} ringing={!off} />
        <div style={{ position: "absolute", left: 650, top: 850, width: 220, height: 80, borderRadius: 18, background: off ? COLORS.secondary : COLORS.accent, color: COLORS.deeper, fontFamily: bebasFont, fontSize: 48, display: "flex", alignItems: "center", justifyContent: "center", transform: `translateY(${off ? 30 : 0}px)` }}>
          SNOOZE
        </div>
        <Character pose="stand" eyelids={0.4} style={{ position: "absolute", left: 390, top: 1050, transform: "scale(1.15)" }} />
      </Camera>
      <AudioCue src="sfx/alarm.wav" durationInFrames={60} volume={0.35} />
    </SceneBase>
  );
};
