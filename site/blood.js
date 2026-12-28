const title = document.querySelector('h1');
const pour = title.querySelector('.pour');
const canvas = pour.querySelector('canvas');
const ctx = canvas.getContext('2d');
const glyphs = document.createElement('canvas');
const stain = document.createElement('canvas').getContext('2d');
const hint = document.querySelector('#hint');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const drops = [];
let mask, em, width, height, frame, last;

// Sample the actual glyph positions, including kerning and the tighter “It” run.
// Only the mask needs a pixel read, once per layout, at CSS pixel resolution.
function layout() {
  cancelAnimationFrame(frame);
  frame = 0;
  drops.length = 0;
  const box = canvas.getBoundingClientRect();
  width = Math.ceil(box.width);
  height = Math.ceil(box.height);
  const scale = Math.min(devicePixelRatio, 2);
  canvas.width = width * scale;
  canvas.height = height * scale;
  ctx.scale(scale, scale);
  pour.disabled = reduced.matches;
  if (reduced.matches || !width || !height) return;

  stain.canvas.width = glyphs.width = width;
  stain.canvas.height = glyphs.height = height;
  const ink = glyphs.getContext('2d');
  const font = getComputedStyle(title);
  em = parseFloat(font.fontSize);
  ink.font = `${font.fontWeight} ${font.fontSize} ${font.fontFamily}`;
  const baseline = title.querySelector('.baseline').getBoundingClientRect().top - box.top;
  const walker = document.createTreeWalker(title.querySelector('.letters'), NodeFilter.SHOW_TEXT);
  const range = new Range();
  while (walker.nextNode()) {
    const node = walker.currentNode;
    for (let i = 0; i < node.length; i++) {
      range.setStart(node, i);
      range.setEnd(node, i + 1);
      ink.fillText(node.data[i], range.getBoundingClientRect().left - box.left, baseline);
    }
  }
  mask = ink.getImageData(0, 0, width, height).data;
  // Start with a pour before the first CSS animation cycle finishes.
  title.querySelectorAll('.drip').forEach(drip);
}

function solid(x, y) {
  return x >= 0 && x < width && y >= 0 && y < height && mask[(Math.floor(y) * width + Math.floor(x)) * 4 + 3] > 110;
}

function release(x, y, radius) {
  if (!mask || reduced.matches || drops.length >= 36 || document.hidden) return;
  drops.push({ x, y, radius, speed: 0, cling: 0, wet: false, trail: [] });
  if (!frame) {
    last = performance.now();
    frame = requestAnimationFrame(tick);
  }
}

function tick(now) {
  const dt = Math.max(0, Math.min(.05, (now - last) / 1000));
  last = now;
  ctx.clearRect(0, 0, width, height);
  // Keep the dry pigment on the letters, even after the wet trail evaporates.
  ctx.drawImage(stain.canvas, 0, 0);
  ctx.globalCompositeOperation = 'destination-in';
  ctx.drawImage(glyphs, 0, 0);
  ctx.globalCompositeOperation = 'source-over';
  for (let i = drops.length - 1; i >= 0; i--) {
    const d = drops[i];
    const r = d.radius;
    if (d.y < height) {
      // Integrate in single-pixel steps so a fast bead can't skip a thin stroke.
      d.speed = d.wet ? 5 * r : d.speed + 8 * em * dt;
      for (let left = d.speed * dt; left > 0; left--) {
        const next = d.y + Math.min(left, 1);
        if (solid(d.x, next)) {
          if (!d.wet) left = 1;
          d.wet = true;
          d.cling = 0;
        } else if (d.wet) {
          // Stay on a sloping edge while there is ink within reach. At a
          // local low point surface tension holds the bead before it falls.
          let offset = 1;
          while (offset <= r && !solid(d.x - offset, next) && !solid(d.x + offset, next)) offset++;
          if (offset <= r) {
            d.x += solid(d.x - offset, next) ? -offset : offset;
          } else {
            d.cling += dt;
            if (d.cling < .022 * em / r) break;
            d.wet = false;
          }
        }
        d.y = next;
      }
      if (d.wet) {
        // Coalesce touching beads, conserving their combined area up to a cap.
        for (let j = 0; j < i; j++) {
          const other = drops[j];
          if (other.wet && Math.hypot(d.x - other.x, d.y - other.y) < r + other.radius) {
            other.radius = Math.min(em * .075, Math.hypot(r, other.radius));
            d.y = height;
            break;
          }
        }
        const previous = d.trail.at(-1);
        if (d.y < height && (!previous || d.y - previous.y >= 1)) {
          d.trail.push({ x: d.x, y: d.y, time: now });
          const spread = previous ? r * 1.4 : r * 2.4;
          const pigment = stain.createRadialGradient(d.x, d.y, 0, d.x, d.y, spread);
          pigment.addColorStop(0, '#980404c0');
          pigment.addColorStop(1, '#d0080800');
          stain.fillStyle = pigment;
          stain.fillRect(d.x - spread, d.y - spread, spread * 2, spread * 2);
        }
      }
    }
    while (d.trail.length && now - d.trail[0].time > 2400) d.trail.shift();
    if (d.y >= height && !d.trail.length) {
      drops.splice(i, 1);
      continue;
    }
    for (const p of d.trail) {
      const fade = 1 - (now - p.time) / 2400;
      ctx.fillStyle = `rgba(155,0,0,${fade * .7})`;
      ctx.beginPath();
      ctx.arc(p.x, p.y, r * .8 * fade, 0, Math.PI * 2);
      ctx.fill();
    }
    if (d.y >= height) continue;
    ctx.globalAlpha = Math.max(0, Math.min(1, (height - d.y - em * .14) / (em * .22)));
    const shine = ctx.createRadialGradient(d.x - r * .32, d.y - r * .48, 0, d.x, d.y, r * 1.1);
    shine.addColorStop(0, '#ffe8da');
    shine.addColorStop(.24, '#ff2416');
    shine.addColorStop(1, '#650000');
    ctx.fillStyle = shine;
    ctx.beginPath();
    ctx.ellipse(d.x, d.y, r, r * (1.2 + Math.min(.65, d.speed / (4 * em))), 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalAlpha = 1;
  }
  frame = drops.length ? requestAnimationFrame(tick) : 0;
}

function drip(strand) {
  const tip = strand.getBoundingClientRect();
  const box = canvas.getBoundingClientRect();
  release(tip.left + tip.width / 2 - box.left, tip.bottom - box.top, em * (.04 + Math.random() * .02));
}

title.addEventListener('animationiteration', event => {
  if (event.animationName === 'draw') drip(event.target);
});

let previousX, previousY, spacing;
function paint(event) {
  const box = pour.getBoundingClientRect();
  const x = event.clientX - box.left;
  const y = event.clientY - box.top;
  if (x < 0 || x > width || y < 0 || y > box.height) return;
  if (event.type === 'pointermove' && Math.hypot(x - previousX, y - previousY) < spacing) return;
  spacing = em * (.16 + Math.random() * .32);
  previousX = x;
  previousY = y;
  release(x, y, em * (.023 + Math.random() * .037));
}
pour.onpointerdown = event => {
  if (event.button !== 0) return;
  hint.classList.add('used');
  pour.setPointerCapture(event.pointerId);
  paint(event);
};
pour.onpointermove = event => { if (event.buttons & 1) paint(event); };
pour.onclick = event => {
  hint.classList.add('used');
  if (!event.detail) release(width * (.15 + Math.random() * .7), height * .45, em * .06);
};
reduced.addEventListener('change', layout);
await document.fonts.ready;
new ResizeObserver(layout).observe(title);
