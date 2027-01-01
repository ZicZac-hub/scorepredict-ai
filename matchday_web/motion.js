'use strict';
/* Movement only: the sliding tab marker, page changes, changed values, confetti for a verified hit, the
   opening screen and the ball. Nothing here reads or changes a prediction. */
window.zzMotion = (() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const ease = 'cubic-bezier(.2,.8,.2,1)';
  const $ = id => document.getElementById(id);

  /* ---------- pause: stops every decorative loop, remembered on this device */
  let paused = false;
  try { paused = localStorage.getItem('zz-calm') === '1'; } catch (e) { /* storage off */ }
  const calm = () => still || paused;
  const mark = () => document.documentElement.classList.toggle('calm', calm());
  mark();
  function pause(value) {
    paused = value; mark();
    try { localStorage.setItem('zz-calm', value ? '1' : '0'); } catch (e) { /* storage off */ }
    dispatchEvent(new Event('zz-motion'));
  }

  /* ---------- opening screen: only while the first data is on its way, never a moment longer */
  const splash = $('splash');
  let seen = false, waiting = true;
  try { seen = sessionStorage.getItem('zz-opened') === '1'; sessionStorage.setItem('zz-opened', '1'); } catch (e) { /* storage off */ }
  function lift() {
    if (!waiting) return;
    waiting = false;
    if (still) return splash.remove();
    splash.classList.add('gone'); setTimeout(() => splash.remove(), 260);
  }
  if (seen) { waiting = false; splash.remove(); }
  splash.addEventListener('click', lift);
  setTimeout(lift, 6000);

  /* ---------- confetti: for a verified hit only, once for each pick in a visit */
  const fx = $('fx'), fctx = fx.getContext('2d');
  let W = 0, H = 0, bits = [], falling = false;
  function size() {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    W = innerWidth; H = innerHeight; fx.width = W * dpr; fx.height = H * dpr; fctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  function fall() {
    fctx.clearRect(0, 0, W, H);
    bits = bits.filter(b => b.life > 0 && b.y < H + 20);
    for (const b of bits) {
      b.vy += 0.28; b.vx *= 0.985; b.x += b.vx; b.y += b.vy; b.rot += b.vr; b.life -= 0.009;
      fctx.save(); fctx.translate(b.x, b.y); fctx.rotate(b.rot); fctx.scale(1, Math.cos(b.rot * 2));
      fctx.globalAlpha = Math.min(1, b.life * 2); fctx.fillStyle = b.c; fctx.fillRect(-b.w / 2, -b.h / 2, b.w, b.h); fctx.restore();
    }
    falling = bits.length > 0;
    if (falling) requestAnimationFrame(fall); else { fctx.clearRect(0, 0, W, H); fx.width = fx.height = 1; }
  }
  const cheered = new Set();
  function cheer(node, key) {
    if (calm() || cheered.has(key)) return;
    cheered.add(key);
    setTimeout(() => {
      if (!node.isConnected) return;
      size();
      const r = node.getBoundingClientRect(), cols = ['#F8CD64', '#56E7AD', '#F5F8F4', '#1C7D5B'];
      for (let i = 0; i < 90; i++) {
        const ang = -Math.PI / 2 + (Math.random() - 0.5) * 2.2, sp = Math.random() * 8 + 4;
        bits.push({ x: r.left + r.width / 2, y: Math.min(H - 40, r.top + 120), vx: Math.cos(ang) * sp, vy: Math.sin(ang) * sp, w: Math.random() * 5 + 3, h: Math.random() * 9 + 4, rot: Math.random() * 6, vr: (Math.random() - 0.5) * 0.4, c: cols[i % 4], life: 1 });
      }
      if (!falling) { falling = true; fall(); }
    }, 320);
  }

  /* ---------- the marker that slides from one tab to the next */
  const spots = new Map();
  function pill(box, node, target, move, name = 'tabs') {
    const n = box.getBoundingClientRect(), b = target.getBoundingClientRect();
    const r = { left: b.left - n.left, top: b.top - n.top, width: b.width, height: b.height }, was = spots.get(name);
    if (!r.width) return;
    const px = q => ({ left: q.left + 'px', top: q.top + 'px', width: q.width + 'px', height: q.height + 'px' });
    if (move && was && !still && (was.left !== r.left || was.top !== r.top)) node.animate([px(was), px(r)], { duration: 240, easing: ease });
    Object.assign(node.style, px(r)); spots.set(name, r);
  }

  /* ---------- a page coming in: one short slide of the whole page, in the direction of the tab */
  const settled = page => {
    page.querySelectorAll('[data-w]').forEach(b => { b.style.width = b.dataset.w + '%'; });
    page.querySelectorAll('[data-ring]').forEach(c => { c.style.strokeDashoffset = 226 * (1 - c.dataset.ring); });
  };
  function enter(page, side) {
    lift(); settled(page);
    if (still) return;
    page.animate([{ opacity: 0.35, transform: side ? `translateX(${side * 22}px)` : 'translateY(6px)' }, { opacity: 1, transform: 'none' }], { duration: 260, easing: ease });
  }
  /* An update on an open page: light up only the values that are different now. */
  const values = page => new Map([...page.querySelectorAll('[data-v]')].map(x => [x.dataset.v, x.textContent]));
  function changed(page, before) {
    if (still) return;
    for (const node of page.querySelectorAll('[data-v]')) {
      if (before.has(node.dataset.v) && before.get(node.dataset.v) !== node.textContent)
        node.animate([{ backgroundColor: 'rgba(86,231,173,.55)' }, { backgroundColor: 'rgba(86,231,173,0)' }], { duration: 1400, easing: 'ease-out' });
    }
  }

  /* ---------- one ball for the whole visit: its picture first, the real 3D ball once it has loaded */
  let ball = null;
  function ballBox() {
    if (ball) return ball;
    ball = document.createElement('div');
    ball.className = 'ball-wrap'; ball.setAttribute('aria-hidden', 'true');
    ball.innerHTML = '<img class="shade" src="img/ball-shadow.webp" alt=""><div class="ball-still"><img src="img/ball-photo.webp?v=3" alt=""></div><div class="blades"></div>';
    if (!still && !(navigator.connection && navigator.connection.saveData)) {
      const load = () => import('./ball.js?v=3').then(m => m.start(ball, calm)).catch(() => { /* the picture stays */ });
      setTimeout(() => ('requestIdleCallback' in window ? requestIdleCallback(load, { timeout: 2000 }) : load()), 200);
    }
    return ball;
  }
  return { still, calm, paused: () => paused, pause, lift, enter, settled, values, changed, pill, cheer, ballBox, stadium: () => window.zzStadium && window.zzStadium.box(calm) };
})();
