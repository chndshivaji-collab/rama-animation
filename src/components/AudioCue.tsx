import { Audio, Sequence, staticFile } from "remotion";

type AudioCueProps = {
  src: string;
  from?: number;
  durationInFrames?: number;
  volume?: number;
};

export const AudioCue = ({ src, from = 0, durationInFrames, volume = 0.35 }: AudioCueProps) => (
  <Sequence from={from} durationInFrames={durationInFrames}>
    <Audio src={staticFile(src)} volume={volume} />
  </Sequence>
);
