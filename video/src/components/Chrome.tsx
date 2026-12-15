import React from 'react';
import {AbsoluteFill, OffthreadVideo, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {theme} from '../theme';

// Top progress bar: one segment per chapter, current chapter name lit up
export const ProgressBar: React.FC<{chapters: any[]; total: number}> = ({chapters, total}) => {
  const frame = useCurrentFrame();
  if (!chapters?.length) return null;
  return (
    <div style={{position: 'absolute', top: 36, left: 140, right: 140, display: 'flex', gap: 12}}>
      {chapters.map((c, i) => {
        const len = Math.max(1, c.end - c.start);
        const fill = Math.min(1, Math.max(0, (frame - c.start) / len));
        const active = frame >= c.start && frame < c.end;
        return (
          <div key={i} style={{flex: len / total}}>
            <div style={{height: 8, borderRadius: 4, background: theme.line, overflow: 'hidden'}}>
              <div style={{height: '100%', width: `${fill * 100}%`, background: theme.accent}} />
            </div>
            <div style={{marginTop: 10, fontSize: 20, fontWeight: 600, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
              color: active ? theme.text : theme.muted}}>{c.name}</div>
          </div>
        );
      })}
    </div>
  );
};

// Captions: short 3-4 word groups, each word pops in, the spoken word glows in the accent colour
export const Captions: React.FC<{words: any[]; vertical?: boolean}> = ({words, vertical}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (!words?.length) return null;
  const size = vertical ? 3 : 4;
  let idx = words.findIndex((w) => frame >= w.s && frame < w.e);
  if (idx < 0) idx = words.findIndex((w) => w.s > frame) - 1;
  if (idx < 0) idx = frame < words[0].s ? 0 : words.length - 1;
  const start = Math.floor(idx / size) * size;
  const group = words.slice(start, start + size);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, bottom: vertical ? 250 : 64, display: 'flex', justifyContent: 'center'}}>
      <div style={{textAlign: 'center', fontSize: vertical ? 74 : 54, fontWeight: 900, lineHeight: 1.15, maxWidth: vertical ? 960 : 1500,
        textTransform: 'uppercase', letterSpacing: -0.5}}>
        {group.map((w, i) => {
          const on = start + i === idx;
          const p = spring({frame: frame - w.s, fps, config: {damping: 12, stiffness: 220, mass: 0.5}});
          const seen = frame >= w.s;
          return (
            <span key={i} style={{display: 'inline-block', marginRight: 16, opacity: seen ? 1 : 0.0,
              transform: `scale(${seen ? 0.8 + 0.2 * p : 0.8}) translateY(${on ? -4 : 0}px)`,
              color: on ? theme.accent : theme.text,
              textShadow: '0 4px 0 #000, 0 0 24px rgba(0,0,0,.9), 3px 3px 0 #000, -3px -3px 0 #000, 3px -3px 0 #000, -3px 3px 0 #000'}}>{w.text}</span>
          );
        })}
      </div>
    </div>
  );
};

// Big chapter title card: a pattern break every few minutes
export const ChapterCard: React.FC<{n: number; name: string; vertical?: boolean}> = ({n, name}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const inP = spring({frame, fps, config: {damping: 16, stiffness: 160}});
  const out = interpolate(frame, [durationInFrames - 10, durationInFrames], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: theme.bg, opacity: out, display: 'flex', justifyContent: 'center', alignItems: 'center'}}>
      <AbsoluteFill style={{background: `radial-gradient(circle at 50% 50%, ${theme.accent}30, transparent 55%)`}} />
      <div style={{textAlign: 'center', transform: `scale(${0.8 + 0.2 * inP})`}}>
        <div style={{fontSize: 220, fontWeight: 900, color: theme.accent, lineHeight: 1, letterSpacing: -8}}>{String(n).padStart(2, '0')}</div>
        <div style={{fontSize: 90, fontWeight: 800, color: theme.text, marginTop: 10, clipPath: `inset(0 ${100 - inP * 100}% 0 0)`}}>{name}</div>
      </div>
    </AbsoluteFill>
  );
};

// Small presenter card. Until the owner's lip-synced clip exists, a neutral placeholder is shown.
export const Presenter: React.FC<{src: string | null; vertical?: boolean}> = ({src, vertical}) => {
  const w = vertical ? 300 : 320;
  const pos: React.CSSProperties = vertical ? {top: 190, right: 60} : {bottom: 150, right: 80};
  const style: React.CSSProperties = {position: 'absolute', ...pos, width: w,
    height: w * 1.15, borderRadius: 28, overflow: 'hidden', border: `3px solid ${theme.accent}`, background: theme.panel,
    boxShadow: '0 20px 60px rgba(0,0,0,.6)'};
  if (!src) return null; // faceless mode until the owner's video is ready
  return <div style={style}><OffthreadVideo src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'cover'}} /></div>;
};

export const Background: React.FC = () => {
  const frame = useCurrentFrame();
  const blob = (x: number, y: number, size: number, color: string, speed: number, phase: number) => {
    const bx = x + Math.sin(frame / speed + phase) * 8;
    const by = y + Math.cos(frame / (speed * 1.3) + phase) * 6;
    return <div style={{position: 'absolute', left: `${bx}%`, top: `${by}%`, width: size, height: size, marginLeft: -size / 2, marginTop: -size / 2,
      borderRadius: '50%', background: `radial-gradient(circle, ${color} 0%, transparent 70%)`, opacity: 0.55}} />;
  };
  const dots = Array.from({length: 26}, (_, i) => {
    const x = (i * 137.5) % 100;
    const y = ((i * 61.8 + frame * (0.03 + (i % 5) * 0.012)) % 110) - 5;
    return <div key={i} style={{position: 'absolute', left: `${x}%`, top: `${100 - y}%`, width: 4 + (i % 3) * 2, height: 4 + (i % 3) * 2,
      borderRadius: '50%', background: i % 4 === 0 ? theme.accent : '#8B91A5', opacity: 0.25}} />;
  });
  return (
    <AbsoluteFill style={{background: theme.bg, overflow: 'hidden'}}>
      {blob(20, 25, 1100, `${theme.accent}22`, 90, 0)}
      {blob(80, 70, 1200, '#6C5CE722', 110, 2)}
      {blob(60, 15, 800, '#00B4FF18', 70, 4)}
      <AbsoluteFill style={{backgroundImage: `linear-gradient(${theme.line}30 1px, transparent 1px), linear-gradient(90deg, ${theme.line}30 1px, transparent 1px)`,
        backgroundSize: '80px 80px', opacity: 0.45, transform: `translateY(${(frame * 0.3) % 80}px)`}} />
      {dots}
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,.55) 100%)'}} />
    </AbsoluteFill>
  );
};

export const Disclosure: React.FC<{text: string; vertical?: boolean}> = ({text, vertical}) => {
  const frame = useCurrentFrame();
  if (frame > 180) return null;
  return (
    <div style={{position: 'absolute', top: vertical ? 120 : 92, left: vertical ? 70 : 140, fontSize: vertical ? 26 : 20,
      color: theme.muted, border: `1px solid ${theme.line}`, padding: '6px 14px', borderRadius: 10, background: 'rgba(10,11,16,.7)'}}>
      {text}
    </div>
  );
};
