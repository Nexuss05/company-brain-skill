// Pixel-dither helpers for the README images: 4 px cells, ordered 4x4 Bayer dithering, three inks.
// Render with assets/src/render.sh (headless Chrome).
const INK = {
  bg: "#06040e", violet: "#7c48ff", white: "#f4f0ff",
  light: "#b296ff", muted: "#d6d0f0", panel: "#100b22",
};
// Language: render.sh opens every page as name.html?lang=en and name.html?lang=it.
// An element with data-it gets that HTML in place of its English content; an img with data-it-src swaps its source.
const LANG = new URLSearchParams(location.search).get("lang") || "en";
if (LANG !== "en") {
  document.documentElement.lang = LANG;
  document.querySelectorAll("[data-" + LANG + "]").forEach((el) => { el.innerHTML = el.getAttribute("data-" + LANG); });
  document.querySelectorAll("[data-" + LANG + "-src]").forEach((el) => { el.src = el.getAttribute("data-" + LANG + "-src"); });
}
const BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]];

function rng(seed) {
  let s = seed >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
}
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const smooth = (e0, e1, x) => { const t = clamp((x - e0) / (e1 - e0)); return t * t * (3 - 2 * t); };

// Smooth 1-D value noise in [0, 1], period 64 * scale px.
function noise1(seed, scale = 120) {
  const r = rng(seed), pts = Array.from({ length: 64 }, r);
  return (x) => {
    const p = x / scale, i = Math.floor(p), f = p - i, s = f * f * (3 - 2 * f);
    const a = pts[((i % 64) + 64) % 64], b = pts[(((i + 1) % 64) + 64) % 64];
    return a + (b - a) * s;
  };
}

// A canvas the size of the page, behind everything else.
function backdrop() {
  const c = document.createElement("canvas");
  c.width = document.body.clientWidth; c.height = document.body.clientHeight;
  c.className = "backdrop";
  document.body.prepend(c);
  const ctx = c.getContext("2d");
  ctx.fillStyle = INK.bg; ctx.fillRect(0, 0, c.width, c.height);
  return ctx;
}

// f(x, y) -> 0..2: 0 background, 1 violet, 2 white; values in between are dithered.
function dither(ctx, f, cell = 4) {
  const W = ctx.canvas.width, H = ctx.canvas.height;
  for (let j = 0; j * cell < H; j++) {
    for (let i = 0; i * cell < W; i++) {
      const t = f(i * cell + cell / 2, j * cell + cell / 2);
      if (!(t > 0)) continue;
      const thr = (BAYER[j % 4][i % 4] + 0.5) / 16;
      let ink = null;
      if (t < 1) { if (t > thr) ink = INK.violet; }
      else if (t < 2) ink = (t - 1 > thr) ? INK.white : INK.violet;
      else ink = INK.white;
      if (ink) { ctx.fillStyle = ink; ctx.fillRect(i * cell, j * cell, cell, cell); }
    }
  }
}

// Sparse single-cell "stars" inside a box, kept out of the given rectangles.
function stars(ctx, n, seed, box, avoid = []) {
  const r = rng(seed);
  for (let k = 0; k < n; k++) {
    const x = Math.round((box[0] + r() * (box[2] - box[0])) / 4) * 4;
    const y = Math.round((box[1] + r() * (box[3] - box[1])) / 4) * 4;
    if (avoid.some((a) => x >= a[0] && x <= a[2] && y >= a[1] && y <= a[3])) continue;
    ctx.fillStyle = r() < 0.55 ? INK.white : INK.violet;
    ctx.fillRect(x, y, 4, 4);
  }
}

// Replace the text of every .dither-text element with a dithered drawing of it
// (white on top, violet at the bottom, 2 px cells), like letters made of pixels.
function ditherText() {
  document.querySelectorAll(".dither-text").forEach((el) => {
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    const w = Math.ceil(r.width) + 8, h = Math.ceil(r.height) + 8;
    const c = document.createElement("canvas"); c.width = w; c.height = h;
    const x = c.getContext("2d");
    x.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    x.textBaseline = "middle"; x.fillStyle = "#fff";
    x.fillText(el.textContent, 2, h / 2);
    const a = x.getImageData(0, 0, w, h).data;
    x.clearRect(0, 0, w, h);
    const cell = 2;
    for (let j = 0; j * cell < h; j++) {
      for (let i = 0; i * cell < w; i++) {
        const px = i * cell + 1, py = j * cell + 1;
        if (a[(py * w + px) * 4 + 3] < 128) continue;
        const t = 1 + clamp(1 - (py - 6) / (h - 12)) * 0.95;   // white at the top, violet at the bottom
        const thr = (BAYER[j % 4][i % 4] + 0.5) / 16;
        x.fillStyle = (t - 1 > thr) ? INK.white : INK.violet;
        x.fillRect(i * cell, j * cell, cell, cell);
      }
    }
    c.style.cssText = `display:inline-block;vertical-align:middle;width:${w}px;height:${h}px;margin:-4px 0 -4px -2px`;
    el.replaceWith(c);
  });
}
