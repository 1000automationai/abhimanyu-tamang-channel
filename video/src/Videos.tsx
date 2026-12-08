import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile} from 'remotion';
import {Background, Captions, Disclosure, Presenter, ProgressBar} from './components/Chrome';
import {Visual} from './components/Visual';
import {theme} from './theme';

export type Props = {
  fps: number;
  totalFrames: number;
  channel: string;
  handle: string;
  disclosure: string;
  chapters: any[];
  scenes: any[];
  presenter: string | null;
  title?: string;
};

const Scenes: React.FC<{scenes: any[]; vertical?: boolean}> = ({scenes, vertical}) => (
  <>
    {scenes.map((s, i) => (
      <Sequence key={i} from={s.from} durationInFrames={s.durationInFrames}>
        <Audio src={staticFile(s.audio)} />
        <Visual v={s.visual} vertical={vertical} />
        <Captions words={s.words} vertical={vertical} />
      </Sequence>
    ))}
  </>
);

export const Main: React.FC<Props> = (p) => (
  <AbsoluteFill style={{fontFamily: theme.font, color: theme.text}}>
    <Background />
    <Scenes scenes={p.scenes} />
    <ProgressBar chapters={p.chapters} total={p.totalFrames} />
    <Presenter src={p.presenter} />
    <Disclosure text={p.disclosure} />
    <div style={{position: 'absolute', left: 140, bottom: 30, fontSize: 20, color: theme.muted}}>{p.handle}</div>
  </AbsoluteFill>
);

export const Reel: React.FC<Props> = (p) => (
  <AbsoluteFill style={{fontFamily: theme.font, color: theme.text}}>
    <Background />
    <Scenes scenes={p.scenes} vertical />
    <Presenter src={p.presenter} vertical />
    <Disclosure text={p.disclosure} vertical />
    <div style={{position: 'absolute', left: 0, right: 0, bottom: 200, textAlign: 'center', fontSize: 34, fontWeight: 800, color: theme.accent}}>
      Full video on {p.handle}
    </div>
  </AbsoluteFill>
);

export const Thumb: React.FC<{text: string; title: string; channel: string}> = ({text, channel}) => (
  <AbsoluteFill style={{fontFamily: theme.font, background: theme.bg, padding: 90, display: 'flex', justifyContent: 'center'}}>
    <AbsoluteFill style={{background: `radial-gradient(circle at 75% 40%, ${theme.accent}33 0%, transparent 55%)`}} />
    <div style={{fontSize: 190, fontWeight: 800, lineHeight: 0.95, letterSpacing: -6, color: theme.text, maxWidth: 1150, textTransform: 'uppercase'}}>
      {text.split(' ').map((w, i, arr) => (
        <span key={i} style={{color: i === arr.length - 1 ? theme.accent : theme.text}}>{w} </span>
      ))}
    </div>
    <div style={{position: 'absolute', right: 90, bottom: 90, width: 420, height: 480, borderRadius: 40,
      border: `6px solid ${theme.accent}`, background: theme.panel, display: 'flex', alignItems: 'center', justifyContent: 'center',
      fontSize: 150, fontWeight: 800, color: theme.accent}}>AT</div>
    <div style={{position: 'absolute', left: 90, bottom: 70, fontSize: 36, color: theme.muted}}>{channel}</div>
  </AbsoluteFill>
);
