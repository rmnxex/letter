const assets = window.animationFrames;
const canvas = document.querySelector('#canvas');
const ctx = canvas.getContext('2d', { alpha: false });
const art = document.querySelector('#art');
const next = document.querySelector('#next');
const music = document.querySelector('#music');
const sound = document.querySelector('#sound');
const scene = document.querySelector('#scene');
const letter = document.querySelector('#letter');
const printed = document.querySelector('#printed');
const accessibleLetter = document.querySelector('#accessible-letter');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
const letterText = window.letterText?.trim() || 'Add your message to letter.js.';

let stage = 'heart';
let started = performance.now();
let lastFrame = null;
let canAdvance = false;
let mutedByChoice = false;
music.volume = .45;

function updateSoundControl() {
  sound.textContent = music.paused ? 'Play music' : 'Mute music';
  sound.setAttribute('aria-pressed', String(!music.paused));
}

function playMusic() {
  music.play().then(updateSoundControl, updateSoundControl);
}

sound.addEventListener('click', () => {
  if (music.paused) {
    mutedByChoice = false;
    playMusic();
  } else {
    mutedByChoice = true;
    music.pause();
    updateSoundControl();
  }
});

function clear() {
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
}

function heartRows() {
  const rows = [];
  let phraseIndex = 0;
  for (let y = -204; y <= 204; y += 17) {
    const words = [];
    const crossings = [];
    assets.heart.forEach(([ax, ay], i) => {
      const [bx, by] = assets.heart[(i + 1) % assets.heart.length];
      if ((ay > y) !== (by > y)) crossings.push(ax + (bx - ax) * (y - ay) / (by - ay));
    });
    crossings.sort((a, b) => a - b);
    for (let i = 0; i < crossings.length; i += 2) {
      const left = crossings[i] + 2;
      const width = crossings[i + 1] - left - 2;
      for (const size of [14, 10, 7]) {
        const font = `bold ${size}px "Segoe UI", system-ui, sans-serif`;
        ctx.font = font;
        let used = 0;
        const selected = [];
        while (true) {
          const pad = selected.length ? 6 : 0;
          let chosen = null;
          for (let offset = 0; offset < assets.phrases.length; offset++) {
            const index = (phraseIndex + offset) % assets.phrases.length;
            const phrase = assets.phrases[index];
            const measure = ctx.measureText(phrase).width;
            if (used + pad + measure <= width) {
              chosen = { phrase, measure };
              phraseIndex = (index + 1) % assets.phrases.length;
              break;
            }
          }
          if (!chosen) break;
          selected.push(chosen);
          used += chosen.measure + pad;
        }
        if (!selected.length) continue;
        let x = left + canvas.width / 2;
        const extra = width - used;
        const gap = selected.length > 1 ? 6 + extra / (selected.length - 1) : 0;
        if (selected.length === 1) x += extra / 2;
        for (const { phrase, measure } of selected) {
          words.push({ phrase, x, y: y + canvas.height / 2, font });
          x += measure + gap;
        }
        break;
      }
    }
    rows.push(words);
  }
  return rows;
}

const rows = heartRows();
function drawHeart(count) {
  clear();
  ctx.fillStyle = '#ff3f52';
  ctx.textBaseline = 'middle';
  for (const row of rows.slice(0, count)) {
    for (const word of row) {
      ctx.font = word.font;
      ctx.fillText(word.phrase, word.x, word.y);
    }
  }
}

function drawAscii(clip, frame) {
  clear();
  const lineHeight = Math.min(15.5, (canvas.height - 12) / clip.rows);
  const colWidth = lineHeight / 2;
  const xMargin = (canvas.width - colWidth * clip.cols) / 2;
  const yMargin = (canvas.height - lineHeight * clip.rows) / 2;
  ctx.font = `${colWidth / .602}px Consolas, "Courier New", monospace`;
  ctx.textBaseline = 'middle';
  for (let i = 0; i < frame.length; i++) {
    if (frame[i] === ' ') continue;
    const packed = frame.charCodeAt(i) - 33;
    ctx.fillStyle = clip.colors[Math.floor(packed / assets.glyphs.length)];
    const glyph = assets.glyphs[packed % assets.glyphs.length];
    ctx.fillText(glyph, xMargin + colWidth * (i % clip.cols), yMargin + lineHeight * (Math.floor(i / clip.cols) + .5));
  }
}

function ready(label) {
  if (canAdvance) return;
  canAdvance = true;
  art.disabled = false;
  art.setAttribute('aria-disabled', 'false');
  art.setAttribute('aria-label', label);
  next.textContent = label;
  next.disabled = false;
  next.hidden = false;
}

function tick(now) {
  // A queued animation frame can have a timestamp older than the click that starts a scene.
  const elapsed = Math.max(0, now - started);
  if (stage === 'letter') return;
  if (stage === 'heart') {
    const count = reducedMotion ? rows.length : Math.min(rows.length, Math.floor(elapsed / 75));
    if (lastFrame !== count) {
      drawHeart(count);
      lastFrame = count;
    }
    if (count === rows.length) ready('Open the heart');
  } else {
    const clip = assets[stage];
    const introSpeed = stage === 'bouquet' ? 1.35 : 1;
    const frameTime = elapsed * assets.fps / 1000;
    const introEnd = clip.intro.length / introSpeed;
    const index = reducedMotion ? clip.intro.length : Math.floor(frameTime < introEnd
      ? frameTime * introSpeed : clip.intro.length + frameTime - introEnd);
    const frame = index < clip.intro.length ? clip.intro[index] : clip.loop[(index - clip.intro.length) % clip.loop.length];
    if (frame !== lastFrame) {
      drawAscii(clip, frame);
      lastFrame = frame;
    }
    if (index >= clip.intro.length) ready(stage === 'ring' ? 'Open the ring' : 'Open the letter');
  }
  requestAnimationFrame(tick);
}

function showLetter() {
  scene.hidden = true;
  letter.hidden = false;
  const message = letterText;
  accessibleLetter.textContent = message;
  if (reducedMotion) {
    printed.textContent = message;
    return;
  }
  const characters = typeof Intl.Segmenter === 'function'
    ? [...new Intl.Segmenter(undefined, { granularity: 'grapheme' }).segment(message)].map(part => part.segment)
    : Array.from(message);
  let position = 0;
  const text = printed.appendChild(document.createTextNode(''));
  printed.classList.add('typing');
  function type() {
    const char = characters[position++];
    text.appendData(char);
    if (position === characters.length) {
      printed.classList.remove('typing');
      return;
    }
    if (printed.getBoundingClientRect().bottom > innerHeight - 28) window.scrollBy(0, 36);
    setTimeout(type, /[.!?\n]/.test(char) ? 160 : 29);
  }
  type();
}

function advance() {
  if (!canAdvance) return;
  stage = { heart: 'ring', ring: 'bouquet', bouquet: 'letter' }[stage];
  canAdvance = false;
  lastFrame = null;
  started = performance.now();
  art.disabled = true;
  art.setAttribute('aria-disabled', 'true');
  art.setAttribute('aria-label', stage === 'ring' ? 'Ring forming' : 'Bouquet growing');
  next.hidden = stage !== 'bouquet';
  next.disabled = true;
  if (stage === 'bouquet') next.textContent = 'Growing the bouquet…';
  if (stage === 'letter') showLetter();
}

art.addEventListener('click', advance);
next.addEventListener('click', advance);
document.addEventListener('click', event => {
  if (event.target !== sound && !mutedByChoice && music.paused) playMusic();
});
playMusic();
requestAnimationFrame(tick);
