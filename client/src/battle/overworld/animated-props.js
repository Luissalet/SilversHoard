// Animated decoration for gym maps: a torch, a fountain, a flower bed and a banner in the gym's type colour. They are drawn here, in
// code, frame by frame (no picture files), so they look the same in both map looks, in the editor and on the friends' playable page.
// Like buildings they stand on the map as solid props (sizes match gymmap.PROPS). With "reduce motion" they stay on one frame.

export const ANIMATED_PROPS = { torch: [1, 1], fountain: [2, 2], flowers: [1, 1], banner: [1, 2] };

const reduced = () => typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

/** Draw one animated prop with its top-left corner at (px, py) on tiles of ts pixels, at time t (ms). */
export function drawAnimatedProp(x, kind, px, py, ts, t, accent = "#d9443b") {
  const time = reduced() ? 0 : t;
  const u = ts / 16;   // one "pixel" of a 16 px tile
  const box = (cx, cy, w, h, color) => { x.fillStyle = color; x.fillRect(px + cx * u, py + cy * u, w * u, h * u); };
  x.save();
  if (kind === "torch") {
    const f = Math.floor(time / 110) % 4;                      // four flame frames
    box(3, 14, 10, 2, "rgba(0,0,0,.22)");
    box(6, 9, 4, 6, "#6b5a4a"); box(4, 7, 8, 3, "#8a7866"); box(4, 7, 8, 1, "#a89684");
    const lean = [0, 1, 0, -1][f], tall = [6, 7, 5, 7][f];
    box(5 + lean * 0.5, 7 - tall, 6, tall, "#e8742a");
    box(6 + lean, 8 - tall + 1, 4, tall - 1, "#f6b13a");
    box(7 + lean, 9 - tall + 2, 2, tall - 3, "#fff1a8");
    if (f % 2) box(9 + lean, 7 - tall - 1, 1, 1, "#f6b13a"); else box(6 - lean, 7 - tall, 1, 1, "#e8742a");
  } else if (kind === "fountain") {
    const W = 32;                                              // two by two tiles
    const f = Math.floor(time / 140) % 6;
    box(1, 28, 30, 3, "rgba(0,0,0,.22)");
    box(2, 18, W - 4, 11, "#9a9488"); box(2, 18, W - 4, 2, "#c9c3b6");
    box(4, 20, W - 8, 7, "#3f7fb5");
    box(5 + (f % 3) * 2, 22, 6, 1, "rgba(255,255,255,.45)"); box(W - 13 - (f % 3) * 2, 24, 6, 1, "rgba(255,255,255,.35)");
    box(14, 9, 4, 11, "#b0aa9e"); box(11, 8, 10, 2, "#c9c3b6");
    const jet = [8, 9, 10, 9, 8, 7][f];
    box(15, 8 - jet, 2, jet, "#9fd3ff");
    box(15, 8 - jet, 2, 1, "#ffffff");
    for (let k = 0; k < 3; k++) {                               // falling drops, each a step further along
      const s = (f + k * 2) % 6;
      box(12 - s, 4 + s * 2, 1, 1, "#cfeaf6"); box(19 + s, 4 + s * 2, 1, 1, "#cfeaf6");
    }
  } else if (kind === "flowers") {
    const f = Math.floor(time / 260) % 4;
    const sway = [0, 1, 0, -1];
    box(1, 12, 14, 3, "#6b4a2b"); box(1, 12, 14, 1, "#8a6238");
    const heads = [[3, "#d9443b"], [7, "#f2d14b"], [11, "#e889c0"]];
    heads.forEach(([hx, color], k) => {
      const s = sway[(f + k) % 4];
      box(hx + 1, 7, 1, 5, "#3f8f4a"); box(hx + 2, 9, 2, 1, "#4fa35a");
      box(hx + s, 4, 3, 3, color); box(hx + 1 + s, 5, 1, 1, "#fff7d6");
    });
  } else if (kind === "banner") {
    const f = Math.floor(time / 150) % 4;
    box(3, 29, 10, 3, "rgba(0,0,0,.22)");
    box(4, 2, 2, 28, "#6b4520"); box(3, 1, 4, 2, "#e8c45a");
    const wave = [[0, 1, 2, 1], [1, 2, 1, 0], [2, 1, 0, 1], [1, 0, 1, 2]][f];
    for (let k = 0; k < 4; k++) {
      x.fillStyle = accent; x.fillRect(px + (6 + k * 2) * u, py + (4 + wave[k]) * u, 2 * u, 12 * u);
      x.fillStyle = "rgba(0,0,0,.18)"; x.fillRect(px + (6 + k * 2) * u, py + (14 + wave[k]) * u, 2 * u, 2 * u);
    }
    box(8, 8 + wave[1], 4, 4, "rgba(255,255,255,.75)");
  }
  x.restore();
}

const frames = new Map();

/** A still of the prop at frame time t as a data URL (for the editor and the swatches); null outside a browser. */
export function animatedPropFrame(kind, t = 0, accent = "#d9443b") {
  if (typeof document === "undefined" || !ANIMATED_PROPS[kind]) return null;
  const step = Math.floor(t / 110) % 12;
  const key = `${kind}|${accent}|${step}`;
  let url = frames.get(key);
  if (!url) {
    const [pw, ph] = ANIMATED_PROPS[kind];
    const c = document.createElement("canvas");
    c.width = pw * 32; c.height = ph * 32;
    const ctx = c.getContext("2d");
    ctx.imageSmoothingEnabled = false;
    drawAnimatedProp(ctx, kind, 0, 0, 32, step * 110, accent);
    url = c.toDataURL();
    frames.set(key, url);
  }
  return url;
}
