import { Composition } from "remotion";
import { Short } from "./Short";

export const RemotionRoot = () => (
  <Composition
    id="Short"
    component={Short}
    durationInFrames={2700}
    fps={30}
    width={1080}
    height={1920}
  />
);
