import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {Background, Captions, ChapterCard, Disclosure, Presenter, ProgressBar} from './components/Chrome';
import {Beat} from './components/Visual';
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
  sfx?: Record<string, string>;
  title?: string;
};

const CHAPTER_CARD = 45; // frames

const Scenes: React.FC<{scenes: any[]; sfx?: Record<string, string>; vertical?: boolean}> = ({scenes, sfx, vertical}) => {
  let n = 0;
  return (
    <>
      {scenes.map((s, i) => (
        <Sequence key={i} from={s.from} durationInFrames={s.durationInFrames}>
          <Audio src={staticFile(s.audio)} />
          {(s.beats || [{from: 0, dur: s.durationInFrames, visual: s.visual}]).map((b: any, k: number) => {
            const idx = n++;
            return (
              <Sequence key={k} from={b.from} durationInFrames={Math.max(1, b.dur)}>
                <Beat v={b.visual} vertical={vertical} index={idx} />
                {sfx && idx > 0 ? <Audio src={staticFile(idx % 3 === 0 ? sfx['whoosh2.wav'] : sfx['whoosh.wav'])} volume={0.18} /> : null}
                {sfx && b.visual?.emoji ? (
                  <Sequence from={10}><Audio src={staticFile(sfx['pop.wav'])} volume={0.22} /></Sequence>
                ) : null}
              </Sequence>
            );
          })}
          <Captions words={s.words} vertical={vertical} />
        </Sequence>
      ))}
    </>
  );
};

// Music bed under the voice: fades in, gently fades out at the end
const Music: React.FC<{sfx?: Record<string, string>; total: number; level: number}> = ({sfx, total, level}) => {
  if (!sfx?.['music.wav']) return null;
  return (
    <Audio src={staticFile(sfx['music.wav'])} loop
      volume={(f) => level * interpolate(f, [0, 45, Math.max(46, total - 60), Math.max(47, total)], [0, 1, 1, 0],
        {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})} />
  );
};

export const Main: React.FC<Props> = (p) => (
  <AbsoluteFill style={{fontFamily: theme.font, color: theme.text}}>
    <Background />
    <Scenes scenes={p.scenes} sfx={p.sfx} />
    {p.chapters.map((c, i) => (
      <Sequence key={i} from={c.start} durationInFrames={CHAPTER_CARD}>
        <ChapterCard n={i + 1} name={c.name} />
        {p.sfx ? <Audio src={staticFile(p.sfx['whoosh.wav'])} volume={0.3} /> : null}
      </Sequence>
    ))}
    <ProgressBar chapters={p.chapters} total={p.totalFrames} />
    <Presenter src={p.presenter} />
    <Disclosure text={p.disclosure} />
    <Music sfx={p.sfx} total={p.totalFrames} level={0.07} />
    <div style={{position: 'absolute', left: 150, bottom: 26, fontSize: 20, color: theme.muted}}>{p.handle}</div>
  </AbsoluteFill>
);

const ReelEnd: React.FC<{handle: string}> = ({handle}) => {
  const frame = useCurrentFrame();
  const pulse = 1 + Math.sin(frame / 5) * 0.04;
  return (
    <AbsoluteFill style={{background: 'rgba(10,11,16,.92)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: 40}}>
      <div style={{fontSize: 84, fontWeight: 900, color: theme.text, textAlign: 'center', lineHeight: 1.05}}>FULL VIDEO</div>
      <div style={{fontSize: 56, fontWeight: 800, color: theme.bg, background: theme.accent, padding: '20px 44px', borderRadius: 24,
        transform: `scale(${pulse})`}}>▶ tap the video link</div>
      <div style={{fontSize: 44, color: theme.muted}}>Subscribe · {handle}</div>
    </AbsoluteFill>
  );
};

export const Reel: React.FC<Props> = (p) => (
  <AbsoluteFill style={{fontFamily: theme.font, color: theme.text}}>
    <Background />
    <Scenes scenes={p.scenes} sfx={p.sfx} vertical />
    <Presenter src={p.presenter} vertical />
    <Disclosure text={p.disclosure} vertical />
    <Sequence from={Math.max(0, p.totalFrames - 60)}><ReelEnd handle={p.handle} /></Sequence>
    <Music sfx={p.sfx} total={p.totalFrames} level={0.09} />
  </AbsoluteFill>
);

// Thumbnail: big 2-4 words + a tilted real screenshot of the tool + emoji + arrow (no fake faces)
export const Thumb: React.FC<{text: string; title: string; channel: string; image?: string | null; emoji?: string}> = ({text, channel, image, emoji}) => {
  const words = (text || '').split(' ');
  const longest = Math.max(4, ...words.map((w) => w.length));
  const size = Math.min(150, Math.floor((image ? 620 : 1100) / (0.62 * longest)));
  return (
    <AbsoluteFill style={{fontFamily: theme.font, background: theme.bg, overflow: 'hidden'}}>
      <AbsoluteFill style={{background: `radial-gradient(circle at 78% 45%, ${theme.accent}40 0%, transparent 55%)`}} />
      {image ? (
        <div style={{position: 'absolute', right: -150, top: 120, width: 640, height: 480, borderRadius: 26, overflow: 'hidden',
          border: `6px solid ${theme.accent}`, transform: 'rotate(5deg)', boxShadow: `0 0 80px ${theme.accent}66, 0 30px 60px rgba(0,0,0,.7)`}}>
          <Img src={staticFile(image)} style={{width: 900, objectFit: 'cover', objectPosition: 'top left'}} />
        </div>
      ) : null}
      {image ? (
        <svg width="210" height="140" viewBox="0 0 210 140" style={{position: 'absolute', left: 600, top: 330}}>
          <path d="M10 110 C 70 20, 130 20, 175 60" stroke={theme.accent} strokeWidth="16" fill="none" strokeLinecap="round" />
          <path d="M150 30 L 190 65 L 140 85 Z" fill={theme.accent} />
        </svg>
      ) : null}
      <div style={{position: 'absolute', left: 70, top: 0, bottom: 0, display: 'flex', alignItems: 'center', maxWidth: image ? 640 : 1100}}>
        <div style={{fontSize: size, fontWeight: 900, lineHeight: 0.95, letterSpacing: -4, textTransform: 'uppercase',
          textShadow: '0 8px 0 #000, 0 0 30px rgba(0,0,0,.8)'}}>
          {words.map((w, i, arr) => (
            <div key={i} style={{color: i === arr.length - 1 ? theme.accent : theme.text}}>{w}</div>
          ))}
        </div>
      </div>
      {emoji ? <div style={{position: 'absolute', right: 40, bottom: 30, fontSize: 150,
        fontFamily: '"Noto Color Emoji", sans-serif', transform: 'rotate(-8deg)'}}>{emoji}</div> : null}
      <div style={{position: 'absolute', left: 74, bottom: 40, fontSize: 32, color: theme.muted, fontWeight: 700}}>{channel}</div>
    </AbsoluteFill>
  );
};
