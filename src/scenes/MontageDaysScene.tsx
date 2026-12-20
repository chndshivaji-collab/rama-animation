import { Sequence, useCurrentFrame } from "remotion";
import { AudioCue } from "../components/AudioCue";
import { Camera } from "../components/Camera";
import { Character, type CharacterPose } from "../components/Character";
import { DayCounter } from "../components/DayCounter";
import { Bed, Sofa, Window } from "../components/Props";
import { SceneBase } from "../components/SceneBase";
import { Shadow } from "../components/Shadow";

const DAYS = [90, 130, 200, 280, 365];
const POSES: CharacterPose[] = ["sleep", "sit", "slouch", "lookUp", "stand"];

export const MontageDaysScene = () => {
  const frame = useCurrentFrame();
  const cut = Math.min(DAYS.length - 1, Math.floor(frame / 48));
  return (
    <SceneBase>
      <Camera from={1.02} to={1.12} duration={240}>
        {cut === 0 ? <Bed /> : null}
        {cut === 1 || cut === 2 ? <Sofa /> : null}
        {cut >= 3 ? <Window style={{ left: 300, top: 500 }} /> : null}
        <Character pose={POSES[cut]} eyelids={cut < 2 ? 0.45 : 0.1} breathe style={{ position: "absolute", left: 390, top: 850 }} />
        <Shadow scale={0.6 + cut * 0.45} opacity={0.9} style={{ position: "absolute", left: 520, top: 500 }} />
      </Camera>
      <Sequence from={cut * 48} durationInFrames={48}>
        <DayCounter day={DAYS[cut]} />
      </Sequence>
      {DAYS.map((day, index) => (
        <AudioCue key={day} src="sfx/shutter.wav" from={index * 48} durationInFrames={12} volume={0.35} />
      ))}
    </SceneBase>
  );
};
