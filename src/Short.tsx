import { AbsoluteFill, Audio, interpolate, Sequence, staticFile } from "remotion";
import { AlarmTurnScene } from "./scenes/AlarmTurnScene";
import { ActionMontageScene } from "./scenes/ActionMontageScene";
import { Day46Scene } from "./scenes/Day46Scene";
import { DayOneScene } from "./scenes/DayOneScene";
import { HookScene } from "./scenes/HookScene";
import { MirrorScene } from "./scenes/MirrorScene";
import { MontageDaysScene } from "./scenes/MontageDaysScene";
import { RealizationScene } from "./scenes/RealizationScene";
import { SnoozeScene } from "./scenes/SnoozeScene";
import { StandScene } from "./scenes/StandScene";
import { SunriseScene } from "./scenes/SunriseScene";
import { TitleScene } from "./scenes/TitleScene";
import { COLORS } from "./theme";

export const Short = () => (
  <AbsoluteFill style={{ background: COLORS.background }}>
    <Sequence durationInFrames={1680}>
      <Audio
        src={staticFile("music/music1.mp3")}
        volume={(frame) => interpolate(frame, [0, 15, 1650, 1680], [0, 0.15, 0.15, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })}
      />
    </Sequence>
    <Sequence from={1680} durationInFrames={1020}>
      <Audio
        src={staticFile("music/music2.mp3")}
        volume={(frame) => interpolate(frame, [0, 15, 990, 1020], [0, 0.15, 0.15, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })}
      />
    </Sequence>
    <Sequence durationInFrames={90}><HookScene /></Sequence>
    <Sequence from={90} durationInFrames={210}><SnoozeScene /></Sequence>
    <Sequence from={300} durationInFrames={240}><DayOneScene /></Sequence>
    <Sequence from={540} durationInFrames={240}><Day46Scene /></Sequence>
    <Sequence from={780} durationInFrames={240}><MontageDaysScene /></Sequence>
    <Sequence from={1020} durationInFrames={240}><MirrorScene /></Sequence>
    <Sequence from={1260} durationInFrames={300}><RealizationScene /></Sequence>
    <Sequence from={1560} durationInFrames={120}><AlarmTurnScene /></Sequence>
    <Sequence from={1680} durationInFrames={120}><StandScene /></Sequence>
    <Sequence from={1800} durationInFrames={540}><ActionMontageScene /></Sequence>
    <Sequence from={2340} durationInFrames={180}><SunriseScene /></Sequence>
    <Sequence from={2520} durationInFrames={180}><TitleScene /></Sequence>
  </AbsoluteFill>
);
