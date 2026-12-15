import React from 'react';
import {AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {theme} from '../theme';

const EMOJI_FONT = '"Noto Color Emoji", "Apple Color Emoji", "Segoe UI Emoji", sans-serif';
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const pop = (frame: number, fps: number, delay = 0, stiff = 140) =>
  spring({frame: frame - delay, fps, config: {damping: 14, stiffness: stiff, mass: 0.6}});
const ease = (frame: number, fps: number, delay = 0) =>
  spring({frame: frame - delay, fps, config: {damping: 200, stiffness: 120}});

// ---------- small building blocks ----------

const Heading: React.FC<{text?: string; size: number; delay?: number; align?: 'left' | 'center'}> = ({text, size, delay = 0, align = 'left'}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (!text) return null;
  // word-by-word rise, so even headings feel alive
  return (
    <div style={{fontSize: size, fontWeight: 800, color: theme.text, lineHeight: 1.06, letterSpacing: -1.5, textAlign: align}}>
      {text.split(' ').map((w, i) => {
        const p = ease(frame, fps, delay + i * 2.5);
        return (
          <span key={i} style={{display: 'inline-block', marginRight: size * 0.26, opacity: p,
            transform: `translateY(${(1 - p) * size * 0.5}px)`}}>{w}</span>
        );
      })}
    </div>
  );
};

export const EmojiBadge: React.FC<{emoji?: string; vertical?: boolean; delay?: number}> = ({emoji, vertical, delay = 6}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (!emoji) return null;
  const p = pop(frame, fps, delay, 180);
  const wobble = Math.sin((frame - delay) / 9) * 6;
  return (
    <div style={{position: 'absolute', right: vertical ? 80 : 150, top: vertical ? 300 : 150, fontSize: vertical ? 150 : 170,
      fontFamily: EMOJI_FONT, transform: `scale(${p}) rotate(${wobble * p}deg)`, filter: 'drop-shadow(0 20px 40px rgba(0,0,0,.5))'}}>
      {emoji}
    </div>
  );
};

// Animated mouse pointer that glides to a point and "clicks" (ripple)
const Cursor: React.FC<{x: number; y: number; start?: number}> = ({x, y, start = 8}) => {
  const frame = useCurrentFrame();
  const t = interpolate(frame, [start, start + 28], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const cx = interpolate(t, [0, 1], [x + 380, x]);
  const cy = interpolate(t, [0, 1], [y + 260, y]);
  const r = interpolate(frame, [start + 30, start + 48], [0, 70], clamp);
  const ro = interpolate(frame, [start + 30, start + 48], [0.8, 0], clamp);
  return (
    <>
      <div style={{position: 'absolute', left: x - r, top: y - r, width: r * 2, height: r * 2, borderRadius: '50%',
        border: `5px solid ${theme.accent}`, opacity: ro}} />
      <svg width="54" height="54" viewBox="0 0 24 24" style={{position: 'absolute', left: cx - 6, top: cy - 4,
        filter: 'drop-shadow(0 6px 10px rgba(0,0,0,.6))'}}>
        <path d="M4 2l16 9-7 2-3 7z" fill="#fff" stroke="#000" strokeWidth="1.3" strokeLinejoin="round" />
      </svg>
    </>
  );
};

// Highlight words from `marks` with an accent "marker" that sweeps in
const Marked: React.FC<{text: string; marks?: string[]; size: number; delay?: number; center?: boolean}> = ({text, marks = [], size, delay = 0, center}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const clean = (s: string) => s.toLowerCase().replace(/[^a-z0-9$%]/g, '');
  const low = marks.map(clean).filter((m) => m.length > 1);
  return (
    <div style={{fontSize: size, fontWeight: 800, lineHeight: 1.18, color: theme.text, letterSpacing: -1, textAlign: center ? 'center' : 'left'}}>
      {text.split(' ').map((w, i) => {
        const hit = low.some((m) => clean(w) === m || (m.length > 3 && clean(w).includes(m)));
        const p = pop(frame, fps, delay + i * 1.6, 200);
        const sweep = interpolate(frame, [delay + i * 1.6 + 6, delay + i * 1.6 + 14], [0, 100], clamp);
        return (
          <span key={i} style={{display: 'inline-block', marginRight: size * 0.25, opacity: Math.min(1, p * 1.2),
            transform: `translateY(${(1 - p) * 30}px) scale(${hit ? 0.9 + 0.1 * p : 1})`, position: 'relative',
            color: hit ? theme.bg : theme.text, padding: hit ? '0 12px' : undefined,
            background: hit ? `linear-gradient(90deg, ${theme.accent} ${sweep}%, transparent ${sweep}%)` : undefined,
            borderRadius: 10}}>{w}</span>
        );
      })}
    </div>
  );
};

// ---------- the visual types ----------

export const Visual: React.FC<{v: any; vertical?: boolean; presenter?: boolean}> = ({v, vertical}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const pad = vertical ? '330px 70px 560px 70px' : '160px 150px 230px 150px';
  const type = v?.type || 'title';
  const focus: number = v?.focus || 0;

  if (type === 'kinetic') {
    const style = v.style || 'center';
    const size = vertical ? 92 : (String(v.text || '').length > 90 ? 78 : 96);
    const bar = ease(frame, fps);
    return (
      <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: 'column', justifyContent: 'center',
        alignItems: style === 'center' ? 'center' : 'flex-start', gap: 30}}>
        {style !== 'center' ? <div style={{width: 160 * bar, height: 12, borderRadius: 6, background: theme.accent}} /> : null}
        <div style={{maxWidth: vertical ? 940 : (style === 'split' ? 1250 : 1550)}}>
          <Marked text={v.text || ''} marks={v.marks} size={size} center={style === 'center'} />
        </div>
        <EmojiBadge emoji={v.emoji} vertical={vertical} delay={10} />
      </AbsoluteFill>
    );
  }

  if (type === 'screen' && v.image) {
    const w = vertical ? 940 : 1500;
    const frameH = vertical ? 1000 : 640;
    const imgH = (v.imgH || 900) * (w / (v.imgW || 1440));
    const maxScroll = Math.max(0, imgH - frameH);
    // focus 0: scroll down the page; later beats: zoom into different parts with a cursor
    const spots = [[0.25, 0.2], [0.7, 0.3], [0.4, 0.55], [0.75, 0.7]];
    const [fx, fy] = spots[focus % spots.length];
    const zoom = focus ? interpolate(frame, [0, 24], [1, 1.55], {...clamp, easing: Easing.out(Easing.cubic)}) : 1;
    const scroll = focus ? Math.min(maxScroll, fy * imgH * 0.6) :
      interpolate(frame, [10, Math.max(11, durationInFrames - 10)], [0, Math.min(maxScroll, imgH * 0.45)], {...clamp, easing: Easing.inOut(Easing.quad)});
    const p = ease(frame, fps);
    return (
      <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: 'column', gap: 30, alignItems: 'center', justifyContent: 'center'}}>
        <div style={{width: w}}><Heading text={v.heading} size={vertical ? 66 : 58} /></div>
        <div style={{width: w, borderRadius: 26, overflow: 'hidden', border: `2px solid ${theme.line}`, background: '#fff',
          boxShadow: `0 40px 100px rgba(0,0,0,.6), 0 0 0 2px ${theme.accent}33, 0 0 80px ${theme.accent}22`, opacity: p,
          transform: `perspective(1800px) rotateX(${(1 - p) * 14}deg) translateY(${(1 - p) * 60}px)`}}>
          <div style={{height: 46, background: theme.panel, display: 'flex', alignItems: 'center', gap: 10, padding: '0 18px'}}>
            {['#FF5F57', '#FEBC2E', '#28C840'].map((c) => <div key={c} style={{width: 14, height: 14, borderRadius: 7, background: c}} />)}
            <div style={{marginLeft: 16, color: theme.muted, fontSize: 22, background: theme.bg, padding: '4px 16px', borderRadius: 8}}>
              🔒 {String(v.url || '').replace(/^https?:\/\//, '').slice(0, 55)}
            </div>
          </div>
          <div style={{height: frameH, overflow: 'hidden', position: 'relative'}}>
            <div style={{transform: `scale(${zoom})`, transformOrigin: `${fx * 100}% ${fy * 100}%`, width: w, height: frameH, position: 'relative'}}>
              <Img src={staticFile(v.image)} style={{width: w, height: imgH, transform: `translateY(${-scroll}px)`, display: 'block'}} />
            </div>
            {focus ? <Cursor x={fx * w} y={fy * frameH} /> : null}
          </div>
        </div>
        {v.highlight?.length ? (
          <div style={{display: 'flex', gap: 18, flexWrap: 'wrap', width: w}}>
            {v.highlight.map((h: string, i: number) => {
              const q = pop(frame, fps, 14 + i * 6);
              return <div key={i} style={{background: theme.accent, color: theme.bg, fontWeight: 800, fontSize: 36,
                padding: '10px 22px', borderRadius: 14, transform: `scale(${q})`}}>{h}</div>;
            })}
          </div>
        ) : null}
      </AbsoluteFill>
    );
  }

  if (type === 'bullets') {
    const items: string[] = v.items || [];
    const active = focus ? (focus - 1) % Math.max(1, items.length) : -1;
    return (
      <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 34}}>
        <Heading text={v.heading} size={vertical ? 84 : 88} />
        {items.map((it, i) => {
          const p = pop(frame, fps, focus ? 0 : 12 + i * 12);
          const on = active === i;
          const dim = active >= 0 && !on;
          return (
            <div key={i} style={{display: 'flex', alignItems: 'center', gap: 28, opacity: dim ? 0.35 : p,
              transform: `translateX(${(1 - p) * -60}px) scale(${on ? 1.06 : 1})`, transformOrigin: 'left center',
              background: on ? `${theme.accent}18` : 'transparent', borderRadius: 20, padding: on ? '14px 20px' : '0 20px',
              border: on ? `2px solid ${theme.accent}` : '2px solid transparent'}}>
              <div style={{width: 64, height: 64, borderRadius: 18, background: theme.accent, color: theme.bg, flex: '0 0 auto',
                fontWeight: 800, fontSize: 34, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{i + 1}</div>
              <div style={{fontSize: vertical ? 54 : 58, color: theme.text, fontWeight: 700}}>{it}</div>
            </div>
          );
        })}
        <EmojiBadge emoji={v.emoji} vertical={vertical} delay={20} />
      </AbsoluteFill>
    );
  }

  if (type === 'stat') {
    const p = pop(frame, fps);
    const raw = String(v.value || '');
    const m = raw.match(/([\d,.]+)/);
    let shown = raw;
    if (m) {
      const target = parseFloat(m[1].replace(/,/g, ''));
      const dec = (m[1].split('.')[1] || '').length;
      const cur = interpolate(frame, [4, 40], [0, target], {...clamp, easing: Easing.out(Easing.cubic)});
      shown = raw.replace(m[1], cur.toLocaleString('en-US', {minimumFractionDigits: dec, maximumFractionDigits: dec}));
    }
    return (
      <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center', gap: 20}}>
        <div style={{position: 'absolute', width: 900, height: 900, borderRadius: '50%', background: `radial-gradient(circle, ${theme.accent}33, transparent 65%)`,
          transform: `scale(${0.6 + 0.4 * p})`}} />
        <div style={{fontSize: vertical ? 220 : 280, fontWeight: 800, color: theme.accent, letterSpacing: -6,
          transform: `scale(${0.5 + 0.5 * p})`, textShadow: `0 0 90px ${theme.accent}66`}}>{shown}</div>
        <div style={{fontSize: vertical ? 56 : 62, color: theme.text, fontWeight: 700, maxWidth: 1300}}>{v.label}</div>
        {v.source ? <div style={{fontSize: 24, color: theme.muted}}>Source: {String(v.source).replace(/^https?:\/\//, '').split('/')[0]}</div> : null}
      </AbsoluteFill>
    );
  }

  if (type === 'compare') {
    const pick = focus ? (focus % 2 === 0 ? 'right' : 'left') : null;
    const col = (title: string, items: string[], side: 'left' | 'right', d: number) => {
      const p = pop(frame, fps, d);
      const on = pick === side;
      const off = pick && !on;
      return (
        <div style={{flex: 1, background: theme.panel, borderRadius: 30, padding: 50, border: `3px solid ${on || (!pick && side === 'right') ? theme.accent : theme.line}`,
          opacity: off ? 0.4 : 1, transform: `translateX(${(1 - p) * (side === 'left' ? -120 : 120)}px) scale(${on ? 1.04 : 1})`,
          boxShadow: on ? `0 0 70px ${theme.accent}44` : 'none'}}>
          <div style={{fontSize: 60, fontWeight: 800, color: side === 'right' ? theme.accent : theme.text, marginBottom: 30}}>{title}</div>
          {(items || []).map((t, i) => {
            const q = ease(frame, fps, d + 10 + i * 6);
            return <div key={i} style={{fontSize: 42, color: theme.text, margin: '16px 0', opacity: q, transform: `translateY(${(1 - q) * 20}px)`}}>
              {side === 'right' ? '✅' : '▫️'} {t}</div>;
          })}
        </div>
      );
    };
    const vs = pop(frame, fps, 16, 220);
    return (
      <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: vertical ? 'column' : 'row', gap: 70, alignItems: 'stretch', justifyContent: 'center'}}>
        {col(v.left, v.left_items, 'left', 0)}
        {col(v.right, v.right_items, 'right', 8)}
        <div style={{position: 'absolute', left: '50%', top: '52%', width: 130, height: 130, marginLeft: -65, marginTop: -65, borderRadius: '50%',
          background: theme.accent, color: theme.bg, fontWeight: 900, fontSize: 52, display: 'flex', alignItems: 'center', justifyContent: 'center',
          transform: `scale(${vs}) rotate(${(1 - vs) * -90}deg)`, boxShadow: `0 0 60px ${theme.accent}88`}}>VS</div>
      </AbsoluteFill>
    );
  }

  if (type === 'quote') {
    return (
      <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 30}}>
        <div style={{fontSize: 200, color: theme.accent, lineHeight: 0.5, fontWeight: 800, transform: `scale(${pop(frame, fps)})`, transformOrigin: 'left'}}>“</div>
        <Heading text={v.text} size={vertical ? 72 : 80} delay={4} />
        <div style={{fontSize: 38, color: theme.muted}}>— {v.by}</div>
      </AbsoluteFill>
    );
  }

  // title (default): big words + emoji
  return (
    <AbsoluteFill style={{padding: pad, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 30}}>
      <div style={{width: 160, height: 12, borderRadius: 6, background: theme.accent, transform: `scaleX(${ease(frame, fps)})`, transformOrigin: 'left'}} />
      <div style={{maxWidth: vertical ? 940 : 1400}}><Heading text={v.heading} size={vertical ? 112 : 128} /></div>
      {v.sub && !/^https?:/.test(v.sub) ? <div style={{fontSize: vertical ? 48 : 48, color: theme.muted, maxWidth: 1400,
        opacity: ease(frame, fps, 14)}}>{v.sub}</div> : null}
      <EmojiBadge emoji={v.emoji} vertical={vertical} delay={12} />
    </AbsoluteFill>
  );
};

// Every beat enters with a quick "whip" (slide + blur) and the camera slowly pushes in - nothing is ever static
export const Beat: React.FC<{v: any; vertical?: boolean; index: number}> = ({v, vertical, index}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const dir = index % 2 === 0 ? 1 : -1;
  const enter = interpolate(frame, [0, 9], [1, 0], {...clamp, easing: Easing.out(Easing.cubic)});
  const push = interpolate(frame, [0, durationInFrames], [1, 1.045]);
  const drift = interpolate(frame, [0, durationInFrames], [0, -14 * dir]);
  return (
    <AbsoluteFill style={{transform: `translateX(${enter * 140 * dir + drift}px) scale(${push - enter * 0.04})`,
      filter: enter > 0.02 ? `blur(${enter * 18}px)` : undefined, opacity: 1 - enter * 0.6}}>
      <Visual v={v} vertical={vertical} />
    </AbsoluteFill>
  );
};
