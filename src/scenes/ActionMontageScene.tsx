import { Sequence, useCurrentFrame } from "remotion";
import { AudioCue } from "../components/AudioCue";
import { Camera } from "../components/Camera";
import { Character } from "../components/Character";
import { DayCounter } from "../components/DayCounter";
import { Dust } from "../components/Dust";
import { KineticText } from "../components/KineticText";
import { Desk, Glass, Window } from "../components/Props";
import { SceneBase } from "../components/SceneBase";
import { bebasFont } from "../fonts";
import { COLORS } from "../theme";
import { VoiceLine } from "../components/VoiceLine";

const FLYING_DAYS = [3, 21, 60, 120, 240];

export const ActionMontageScene = () => {
  const frame = useCurrentFrame();
  const rep = Math.min(10, Math.max(1, Math.floor((frame - 210) / 9) + 1));
  const flyingDay = Math.min(FLYING_DAYS.length - 1, Math.max(0, Math.floor((frame - 360) / 18)));
  return (
    <SceneBase>
      <Camera from={1} to={1.1} duration={540}>
        {frame < 60 ? (
          <>
            <Glass style={{ left: 650, top: 900 }} />
            <Character pose="stand" headband breathe style={{ position: "absolute", left: 250, top: 800 }} />
          </>
        ) : null}
        {frame >= 60 && frame < 120 ? (
          <>
            <Window style={{ left: 300, top: 500 }} />
            <Character pose="lookUp" headband breathe style={{ position: "absolute", left: 390, top: 900 }} />
          </>
        ) : null}
        {frame >= 120 && frame < 210 ? (
          <Character pose="run" headband breathe style={{ position: "absolute", left: 180 + (frame - 120) * 4, top: 800 }} />
        ) : null}
        {frame >= 210 && frame < 300 ? (
          <>
            <Character pose="pushup" headband breathe style={{ position: "absolute", left: 390, top: 900 }} />
            <KineticText top={300} fontSize={110} style={{ fontFamily: bebasFont }}>REP {rep}</KineticText>
          </>
        ) : null}
        {frame >= 300 && frame < 360 ? (
          <>
            <Desk />
            <Character pose="sit" headband breathe style={{ position: "absolute", left: 250, top: 800 }} />
          </>
        ) : null}
        {frame >= 360 && frame < 450 ? (
          <Character pose="stand" headband breathe style={{ position: "absolute", left: 390, top: 900 }} />
        ) : null}
        {frame >= 450 ? (
          <>
            <Character pose="run" headband breathe style={{ position: "absolute", left: 180 + Math.min(360, (frame - 450) * 4), top: 850 }} />
            <KineticText color={COLORS.accent} start={450} end={480} top={650} left={420} width={500}>tomorrow</KineticText>
            <KineticText color={COLORS.accent} start={480} end={510} top={650} left={600} width={400}>you're tired</KineticText>
            <Dust activeFrom={480} originX={650} originY={750} spread={300} />
            <Dust activeFrom={510} originX={750} originY={750} spread={300} />
          </>
        ) : null}
      </Camera>
      {frame >= 360 && frame < 450 ? (
        <Sequence from={360 + flyingDay * 18} durationInFrames={18}>
          <DayCounter day={FLYING_DAYS[flyingDay]} animate={false} />
        </Sequence>
      ) : null}
      <VoiceLine id="narrator_motivation" start={10} color={COLORS.white} />
      {[120, 135, 150, 165, 180, 195].map((from) => (
        <AudioCue key={from} src="sfx/footstep.wav" from={from} durationInFrames={8} volume={0.3} />
      ))}
      {FLYING_DAYS.map((day, index) => (
        <AudioCue key={day} src="sfx/shutter.wav" from={360 + index * 18} durationInFrames={10} volume={0.3} />
      ))}
      <AudioCue src="sfx/pop.wav" from={480} durationInFrames={10} volume={0.35} />
      <AudioCue src="sfx/pop.wav" from={510} durationInFrames={10} volume={0.35} />
    </SceneBase>
  );
};
