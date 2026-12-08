import React from 'react';
import {AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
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

// Captions: groups of ~6 words, current word in accent colour
export const Captions: React.FC<{words: any[]; vertical?: boolean}> = ({words, vertical}) => {
  const frame = useCurrentFrame();
  if (!words?.length) return null;
  const size = vertical ? 6 : 8;
  let idx = words.findIndex((w) => frame >= w.s && frame < w.e);
  if (idx < 0) idx = words.findIndex((w) => w.s > frame) - 1;
  if (idx < 0) idx = frame < words[0].s ? 0 : words.length - 1;
  const start = Math.floor(idx / size) * size;
  const group = words.slice(start, start + size);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, bottom: vertical ? 330 : 70, display: 'flex', justifyContent: 'center'}}>
      <div style={{background: 'rgba(10,11,16,.78)', padding: '14px 28px', borderRadius: 18, maxWidth: vertical ? 940 : 1500,
        textAlign: 'center', fontSize: vertical ? 58 : 44, fontWeight: 800, color: theme.text, lineHeight: 1.25}}>
        {group.map((w, i) => (
          <span key={i} style={{color: start + i === idx ? theme.accent : theme.text}}>{w.text} </span>
        ))}
      </div>
    </div>
  );
};

// Small presenter card. Until the owner's lip-synced clip exists, a neutral placeholder is shown.
export const Presenter: React.FC<{src: string | null; vertical?: boolean}> = ({src, vertical}) => {
  const w = vertical ? 300 : 320;
  const pos: React.CSSProperties = vertical ? {top: 190, right: 60} : {bottom: 150, right: 80};
  const style: React.CSSProperties = {position: 'absolute', ...pos, width: w,
    height: w * 1.15, borderRadius: 28, overflow: 'hidden', border: `3px solid ${theme.accent}`, background: theme.panel,
    boxShadow: '0 20px 60px rgba(0,0,0,.6)'};
  if (src) {
    return <div style={style}><OffthreadVideo src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'cover'}} /></div>;
  }
  return (
    <div style={{...style, display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap: 8}}>
      <div style={{fontSize: 96, fontWeight: 800, color: theme.accent}}>AT</div>
      <div style={{fontSize: 18, color: theme.muted}}>presenter placeholder</div>
    </div>
  );
};

export const Background: React.FC = () => {
  const frame = useCurrentFrame();
  const x = 50 + Math.sin(frame / 240) * 20;
  return (
    <AbsoluteFill style={{background: `radial-gradient(circle at ${x}% 20%, ${theme.bg2} 0%, ${theme.bg} 60%)`}}>
      <AbsoluteFill style={{backgroundImage: `linear-gradient(${theme.line}33 1px, transparent 1px), linear-gradient(90deg, ${theme.line}33 1px, transparent 1px)`,
        backgroundSize: '80px 80px', opacity: 0.5}} />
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
