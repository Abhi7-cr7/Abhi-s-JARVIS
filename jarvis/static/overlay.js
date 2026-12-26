// Light effects drawn on a transparent canvas. The photo itself is never altered.
import { layout } from "./layout.js";

const TAU = Math.PI * 2;
const CYAN = "110,220,245", AMBER = "255,170,60", RED = "255,80,70";

export function createOverlay(canvas, photo, getState, getLevel) {
  const ctx = canvas.getContext("2d");
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  let w = 0, h = 0, level = 0, spin = 0, last = performance.now(), errorAt = 0, previous = "idle";

  const resize = () => {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    w = photo.clientWidth; h = photo.clientHeight;
    canvas.width = w * dpr; canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  new ResizeObserver(resize).observe(photo);
  resize();

  const px = (p) => (p / 100) * w, py = (p) => (p / 100) * h;

  function glow(x, y, r, color, alpha) {
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(${color},${alpha})`);
    g.addColorStop(1, `rgba(${color},0)`);
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  }

  function arc(x, y, r, from, length, color, alpha, width) {
    ctx.strokeStyle = `rgba(${color},${alpha})`;
    ctx.lineWidth = Math.max(1, px(width));
    ctx.beginPath(); ctx.arc(x, y, r, from, from + length); ctx.stroke();
  }

  function frame(now) {
    const dt = Math.min((now - last) / 1000, 0.05);
    last = now;
    const state = getState();
    if (state === "error" && previous !== "error") errorAt = now;
    previous = state;

    const still = calm.matches;
    const t = still ? 0 : now / 1000;
    level += (getLevel() - level) * 0.3;
    const speed = still ? 0 : { idle: 0.15, listening: 0.4, thinking: 2.6, speaking: 0.6, error: 0 }[state];
    spin += speed * dt;

    ctx.clearRect(0, 0, w, h);
    ctx.lineCap = "round";
    const c = layout.core, x = px(c.x), y = py(c.y);
    const breath = still ? 0.5 : (Math.sin(t * 1.6) + 1) / 2;
    const voice = state === "speaking" || state === "listening" ? level : 0;
    const flicker = state === "error" && !still && now - errorAt < 1200 ? (Math.sin(now / 45) > 0 ? 1 : 0.25) : 1;
    const color = state === "error" ? (now - errorAt < 600 ? RED : AMBER) : CYAN;

    ctx.globalCompositeOperation = "lighter";
    glow(x, y, px(c.glow) * (1.4 + 0.35 * breath + 1.5 * voice), color, (0.22 + 0.18 * breath + 0.4 * voice) * flicker);

    // Arcs that ride on the photo's own rings.
    c.radii.forEach((radius, i) => {
      const dir = i % 2 ? -1 : 1;
      const start = spin * dir * (1 + i * 0.18) + i * 1.7;
      const strength = (state === "idle" ? 0.22 : state === "thinking" ? 0.8 : 0.45) * flicker;
      arc(x, y, px(radius), start, 0.55, color, strength, 0.14);
      arc(x, y, px(radius), start + Math.PI, 0.3, color, strength * 0.6, 0.09);
    });

    if (state === "speaking") {
      for (let i = 0; i < 3; i++) {
        const p = still ? i / 3 : (t * 0.9 + i / 3) % 1;
        arc(x, y, px(4.4 + p * 8), 0, TAU, color, (1 - p) * level * 0.8, 0.12);
      }
    }

    // Waveform over the one in the photo.
    const wv = layout.wave, step = px(wv.width) / wv.bars;
    if (state !== "idle") {
      for (let i = 0; i < wv.bars; i++) {
        const shape = Math.sin((Math.PI * (i + 0.5)) / wv.bars) ** 2;
        const wobble = still ? 0.7 : 0.55 + 0.45 * Math.sin(t * 11 + i * 1.9) * Math.sin(t * 5 + i * 0.7);
        const amount = state === "thinking" ? 0.18 : state === "error" ? 0.08 : level;
        const size = Math.max(1, py(wv.height) * shape * amount * wobble);
        ctx.fillStyle = `rgba(${color},${0.85 * flicker})`;
        ctx.fillRect(px(wv.x) + i * step, py(wv.y) - size / 2, Math.max(1, step * 0.28), size);
      }
    }

    // Mic ring, status panel scan line, "system online" dots.
    const m = layout.mic;
    if (state === "listening") arc(px(m.x), py(m.y), px(m.r) * (1.08 + 0.2 * level), 0, TAU, color, 0.9, 0.16);

    const s = layout.status;
    if (!still) {
      const sy = py(s.y) + ((t * 0.18) % 1) * py(s.height);
      const g = ctx.createLinearGradient(px(s.x), 0, px(s.x + s.width), 0);
      g.addColorStop(0, `rgba(${color},0)`); g.addColorStop(0.5, `rgba(${color},.3)`); g.addColorStop(1, `rgba(${color},0)`);
      ctx.fillStyle = g;
      ctx.fillRect(px(s.x), sy, px(s.width), Math.max(1, px(0.06)));
    }
    const o = layout.online;
    glow(px(o.x), py(o.y), px(0.7), color, 0.3 + 0.5 * breath);
    glow(px(o.x2), py(o.y), px(0.7), color, 0.3 + 0.5 * breath);

    ctx.globalCompositeOperation = "source-over";
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
