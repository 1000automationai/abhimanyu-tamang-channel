import React from 'react';
import {AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {theme} from '../theme';

const pop = (frame: number, fps: number, delay = 0) =>
  spring({frame: frame - delay, fps, config: {damping: 200, stiffness: 120}});

const Heading: React.FC<{text?: string; size: number; delay?: number}> = ({text, size, delay = 0}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = pop(frame, fps, delay);
  if (!text) return null;
  return (
    <div style={{fontSize: size, fontWeight: 800, color: theme.text, lineHeight: 1.08, letterSpacing: -1,
      opacity: p, transform: `translateY(${(1 - p) * 30}px)`}}>
      {text}
    </div>
  );
};

// Highlights the words listed in `marks` with the accent colour
const Marked: React.FC<{text: string; marks?: string[]}> = ({text, marks = []}) => {
  const low = marks.map((m) => m.toLowerCase());
  return (
    <>
      {text.split(' ').map((w, i) => {
        const hit = low.some((m) => w.toLowerCase().replace(/[^a-z0-9$%]/g, '').includes(m.replace(/[^a-z0-9$%]/g, '')) && m.length > 1);
        return (
          <span key={i} style={{color: hit ? theme.bg : undefined, background: hit ? theme.accent : undefined,
            padding: hit ? '0 10px' : undefined, borderRadius: 8}}>{w} </span>
        );
      })}
    </>
  );
};

export const Visual: React.FC<{v: any; vertical?: boolean; presenter?: boolean}> = ({v, vertical, presenter}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const big = vertical ? 92 : 96;
  // leave room for the presenter card (right side on 16:9, top-right on 9:16)
  const pad = presenter
    ? (vertical ? '560px 70px 480px 70px' : '150px 520px 220px 140px')
    : (vertical ? '300px 70px 480px 70px' : '150px 140px 220px 140px');
  const type = v?.type || 'title';

  if (type === 'screen' && v.image) {
    const zoom = interpolate(frame, [0, durationInFrames], [1.0, 1.08]);
    const p = pop(frame, fps);
    return (
      <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: 'column', gap: 36, justifyContent: 'center'}}>
        <Heading text={v.heading} size={vertical ? 68 : 60} />
        <div style={{borderRadius: 28, overflow: 'hidden', border: `2px solid ${theme.line}`,
          boxShadow: `0 30px 80px rgba(0,0,0,.55), 0 0 0 1px ${theme.accent}22`, opacity: p,
          transform: `translateY(${(1 - p) * 40}px)`, flex: vertical ? '0 0 auto' : 1, background: theme.panel}}>
          <div style={{height: 44, background: theme.panel, display: 'flex', alignItems: 'center', gap: 10, padding: '0 18px'}}>
            {['#FF5F57', '#FEBC2E', '#28C840'].map((c) => <div key={c} style={{width: 14, height: 14, borderRadius: 7, background: c}} />)}
            <div style={{marginLeft: 16, color: theme.muted, fontSize: 22}}>{String(v.url || '').replace(/^https?:\/\//, '').slice(0, 60)}</div>
          </div>
          <Img src={staticFile(v.image)} style={{width: '100%', height: vertical ? 'auto' : '100%', objectFit: 'cover',
            objectPosition: 'top', transform: `scale(${zoom})`, transformOrigin: 'top center'}} />
        </div>
        {v.highlight?.length ? (
          <div style={{display: 'flex', gap: 18, flexWrap: 'wrap'}}>
            {v.highlight.map((h: string, i: number) => {
              const q = pop(frame, fps, 12 + i * 6);
              return <div key={i} style={{background: theme.accent, color: theme.bg, fontWeight: 800, fontSize: 36,
                padding: '10px 22px', borderRadius: 14, opacity: q, transform: `scale(${0.8 + q * 0.2})`}}>{h}</div>;
            })}
          </div>
        ) : null}
      </AbsoluteFill>
    );
  }

  if (type === 'bullets') {
    return (
      <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 40}}>
        <Heading text={v.heading} size={big} />
        {(v.items || []).map((it: string, i: number) => {
          const p = pop(frame, fps, 10 + i * 10);
          return (
            <div key={i} style={{display: 'flex', alignItems: 'center', gap: 28, opacity: p, transform: `translateX(${(1 - p) * -40}px)`}}>
              <div style={{width: 58, height: 58, borderRadius: 16, background: theme.accent, color: theme.bg,
                fontWeight: 800, fontSize: 32, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{i + 1}</div>
              <div style={{fontSize: vertical ? 54 : 56, color: theme.text, fontWeight: 600}}>{it}</div>
            </div>
          );
        })}
      </AbsoluteFill>
    );
  }

  if (type === 'stat') {
    const p = pop(frame, fps);
    return (
      <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center', gap: 20}}>
        <div style={{fontSize: vertical ? 220 : 260, fontWeight: 800, color: theme.accent, letterSpacing: -6,
          transform: `scale(${0.7 + 0.3 * p})`, opacity: p, textShadow: `0 0 80px ${theme.accent}55`}}>{v.value}</div>
        <div style={{fontSize: vertical ? 56 : 60, color: theme.text, fontWeight: 600, maxWidth: 1300}}>{v.label}</div>
        {v.source ? <div style={{fontSize: 24, color: theme.muted}}>Source: {String(v.source).replace(/^https?:\/\//, '').slice(0, 70)}</div> : null}
      </AbsoluteFill>
    );
  }

  if (type === 'compare') {
    const col = (title: string, items: string[], hot: boolean, d: number) => {
      const p = pop(frame, fps, d);
      return (
        <div style={{flex: 1, background: theme.panel, borderRadius: 28, padding: 48, border: `2px solid ${hot ? theme.accent : theme.line}`,
          opacity: p, transform: `translateY(${(1 - p) * 40}px)`}}>
          <div style={{fontSize: 58, fontWeight: 800, color: hot ? theme.accent : theme.text, marginBottom: 28}}>{title}</div>
          {(items || []).map((t, i) => <div key={i} style={{fontSize: 40, color: theme.text, margin: '14px 0'}}>• {t}</div>)}
        </div>
      );
    };
    return (
      <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: vertical ? 'column' : 'row', gap: 40, alignItems: 'stretch', justifyContent: 'center'}}>
        {col(v.left, v.left_items, false, 0)}
        {col(v.right, v.right_items, true, 10)}
      </AbsoluteFill>
    );
  }

  if (type === 'quote') {
    return (
      <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 30}}>
        <div style={{fontSize: 160, color: theme.accent, lineHeight: 0.5, fontWeight: 800}}>“</div>
        <Heading text={v.text} size={vertical ? 72 : 76} />
        <div style={{fontSize: 36, color: theme.muted}}>— {v.by}</div>
      </AbsoluteFill>
    );
  }

  // title (default)
  return (
    <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 28}}>
      <div style={{width: 120, height: 10, borderRadius: 5, background: theme.accent, transform: `scaleX(${pop(frame, fps)})`, transformOrigin: 'left'}} />
      <Heading text={v.heading} size={vertical ? 110 : 120} />
      {v.sub ? <div style={{fontSize: vertical ? 48 : 46, color: theme.muted, maxWidth: 1400}}><Marked text={v.sub} /></div> : null}
    </AbsoluteFill>
  );
};
