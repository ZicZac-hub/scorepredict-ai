'use strict';
/* Movement only: floodlit dust, confetti, tilting cards, the sliding tab marker, the opening
   screen and the ball. Nothing here reads or changes a prediction. */
window.zzMotion = (() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const ease = 'cubic-bezier(.2,.8,.2,1)';
  const $ = id => document.getElementById(id);

  /* ---------- opening screen: once a visit, and never longer than the data needs */
  const splash = $('splash');
  let seen = false, opened = performance.now();
  try { seen = sessionStorage.getItem('zz-opened') === '1'; sessionStorage.setItem('zz-opened', '1'); } catch (e) { /* storage off */ }
  let waiting = !seen && !still;
  if (!waiting) splash.remove();
  function lift() {
    if (!waiting) return;
    waiting = false; splash.classList.add('gone');
    setTimeout(() => splash.remove(), 700);
  }
  splash.addEventListener('click', lift);
  setTimeout(lift, 6000);
  /* How long the page's own entrance should wait for the opening screen, in ms. */
  function ready() {
    if (!waiting) return 0;
    const left = Math.max(0, 1700 - (performance.now() - opened));
    setTimeout(lift, left);
    return left;
  }

  /* ---------- dust in the floodlights, camera flashes, confetti */
  const dust = $('dust'), fx = $('fx'), dctx = dust.getContext('2d'), fctx = fx.getContext('2d');
  let W = 0, H = 0, bits = [], flashes = [], last = 0, falling = false;
  function size() {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    W = innerWidth; H = innerHeight;
    for (const c of [dust, fx]) { c.width = W * dpr; c.height = H * dpr; c.getContext('2d').setTransform(dpr, 0, 0, dpr, 0, 0); }
  }
  const motes = Array.from({ length: innerWidth < 760 ? 36 : 70 }, () => ({ x: Math.random(), y: Math.random(), r: Math.random() * 1.6 + 0.3, v: Math.random() * 0.008 + 0.0026, a: Math.random() * 6.28 }));
  function drift(now) {
    requestAnimationFrame(drift);
    if (document.hidden || now - last < 32) return;   // about 30 frames a second is plenty for dust
    last = now;
    dctx.clearRect(0, 0, W, H);
    dctx.fillStyle = '#FFF8DC';
    for (const m of motes) {
      m.y -= m.v; m.a += 0.02;
      if (m.y < -0.02) { m.y = 1.02; m.x = Math.random(); }
      dctx.globalAlpha = 0.25 + Math.sin(m.a * 2) * 0.2;
      dctx.beginPath(); dctx.arc((m.x + Math.sin(m.a) * 0.01) * W, m.y * H, m.r, 0, 6.283); dctx.fill();
    }
    if (Math.random() < 0.1) flashes.push({ x: Math.random() * W, y: H * (0.04 + Math.random() * 0.32), t: 1 });
    dctx.globalAlpha = 1;
    flashes = flashes.filter(f => (f.t -= 0.16) > 0);
    for (const f of flashes) {
      const g = dctx.createRadialGradient(f.x, f.y, 0, f.x, f.y, 10);
      g.addColorStop(0, `rgba(255,255,255,${f.t})`); g.addColorStop(1, 'rgba(255,255,255,0)');
      dctx.fillStyle = g; dctx.fillRect(f.x - 10, f.y - 10, 20, 20);
    }
  }
  function fall() {
    fctx.clearRect(0, 0, W, H);
    bits = bits.filter(b => b.life > 0 && b.y < H + 20);
    for (const b of bits) {
      b.vy += 0.28; b.vx *= 0.985; b.x += b.vx; b.y += b.vy; b.rot += b.vr; b.life -= 0.006;
      fctx.save(); fctx.translate(b.x, b.y); fctx.rotate(b.rot); fctx.scale(1, Math.cos(b.rot * 2));
      fctx.globalAlpha = Math.min(1, b.life * 2); fctx.fillStyle = b.c; fctx.fillRect(-b.w / 2, -b.h / 2, b.w, b.h); fctx.restore();
    }
    falling = bits.length > 0;
    if (falling) requestAnimationFrame(fall);
  }
  /* For a verified hit only, once for each pick in a visit. */
  const cheered = new Set();
  function cheer(node, key) {
    if (still || cheered.has(key)) return;
    cheered.add(key);
    setTimeout(() => {
      if (!node.isConnected) return;
      const r = node.getBoundingClientRect(), cols = ['#FFD23F', '#16A05A', '#FFFFFF', '#0C3B27'];
      for (let i = 0; i < 140; i++) {
        const ang = -Math.PI / 2 + (Math.random() - 0.5) * 2.2, sp = Math.random() * 9 + 5;
        bits.push({ x: r.left + r.width / 2, y: Math.min(H - 40, r.top + r.height / 2), vx: Math.cos(ang) * sp, vy: Math.sin(ang) * sp, w: Math.random() * 6 + 4, h: Math.random() * 10 + 5, rot: Math.random() * 6, vr: (Math.random() - 0.5) * 0.4, c: cols[i % 4], life: 1 });
      }
      if (!falling) { falling = true; fall(); }
    }, 650);
  }

  /* ---------- cards that lean towards the pointer */
  if (matchMedia('(hover: hover)').matches && !still) {
    let leaning = null;
    const rest = () => { if (leaning) { leaning.classList.remove('tilting'); leaning.style.transform = ''; leaning = null; } };
    addEventListener('pointermove', e => {
      const c = e.target.closest && e.target.closest('.tilt');
      if (c !== leaning) rest();
      if (!c) return;
      leaning = c;
      const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
      c.classList.add('tilting');
      c.style.transform = `perspective(900px) rotateX(${(0.5 - y) * 6}deg) rotateY(${(x - 0.5) * 7}deg) translateY(-3px)`;
      c.style.setProperty('--gx', x * 100 + '%'); c.style.setProperty('--gy', y * 100 + '%');
    });
    document.documentElement.addEventListener('pointerleave', rest);
  }
  function ripple(e) {
    if (still) return;
    const node = e.currentTarget, r = node.getBoundingClientRect(), s = Math.max(r.width, r.height) * 2.2, spot = document.createElement('span');
    spot.className = 'ripple';
    Object.assign(spot.style, { width: s + 'px', height: s + 'px', left: e.clientX - r.left - s / 2 + 'px', top: e.clientY - r.top - s / 2 + 'px' });
    node.append(spot); spot.addEventListener('animationend', () => spot.remove());
  }

  /* ---------- the gold marker that stretches from one tab to the next */
  let was = null;
  function pill(box, node, target, move) {
    const n = box.getBoundingClientRect(), b = target.getBoundingClientRect();
    const r = { left: b.left - n.left, top: b.top - n.top, width: b.width, height: b.height };
    if (!r.width) return;
    const px = q => ({ left: q.left + 'px', top: q.top + 'px', width: q.width + 'px', height: q.height + 'px' });
    if (move && was && !still && (was.left !== r.left || was.top !== r.top)) {
      const u = { left: Math.min(was.left, r.left), top: Math.min(was.top, r.top) };
      u.width = Math.max(was.left + was.width, r.left + r.width) - u.left;
      u.height = Math.max(was.top + was.height, r.top + r.height) - u.top;
      node.animate([px(was), { ...px(u), offset: 0.42 }, { ...px(r), offset: 0.82 }, px(r)], { duration: 620, easing: ease });
    }
    Object.assign(node.style, px(r)); was = r;
  }

  /* ---------- a page coming in: cards rise in turn, bars fill, counters count */
  function enter(page, side) {
    const wait = ready();
    const fill = [...page.querySelectorAll('[data-w]')], rings = [...page.querySelectorAll('[data-ring]')];
    const settle = () => {
      fill.forEach(b => { b.style.width = b.dataset.w + '%'; });
      rings.forEach(c => { c.style.strokeDashoffset = 226 * (1 - c.dataset.ring); });
    };
    if (still) return settle();
    let i = 0;
    for (const node of page.querySelectorAll('.page>*,.home-grid>.col>*,.tiles>*,.match-grid>*,.side-grid>*')) {
      if (node.matches('.home-grid,.tiles,.match-grid,.side-grid')) continue;
      node.classList.add('reveal');
      node.style.setProperty('--wait', wait + Math.min(i++, 12) * 55 + 'ms');
    }
    if (side) page.animate([{ transform: `translateX(${side * 60}px)` }, { transform: 'none' }], { duration: 600, easing: ease });
    fill.forEach(b => { b.style.width = '0'; }); rings.forEach(c => { c.style.strokeDashoffset = 226; });
    setTimeout(settle, wait + 380);
    for (const node of page.querySelectorAll('[data-count]')) {
      const end = node.textContent, goal = +node.dataset.count, tail = node.dataset.tail;
      setTimeout(() => {
        const t0 = performance.now();
        const tick = t => {
          const p = Math.min((t - t0) / 1400, 1);
          node.textContent = p < 1 ? Math.round(goal * (1 - Math.pow(1 - p, 4))) + tail : end;
          if (p < 1) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      }, wait + 300);
    }
  }
  function settled(page) {
    page.querySelectorAll('[data-w]').forEach(b => { b.style.width = b.dataset.w + '%'; });
    page.querySelectorAll('[data-ring]').forEach(c => { c.style.strokeDashoffset = 226 * (1 - c.dataset.ring); });
  }

  /* ---------- one ball for the whole visit: a photo first, the real 3D ball once it has loaded */
  let ball = null;
  function ballBox() {
    if (ball) return ball;
    ball = document.createElement('div');
    ball.className = 'ball-wrap'; ball.setAttribute('aria-hidden', 'true');
    ball.innerHTML = '<div class="photo-ball"><img src="img/ball-photo.webp" alt=""></div>';
    if (!still && !(navigator.connection && navigator.connection.saveData)) {
      const load = () => import('./ball.js?v=1').then(m => m.start(ball)).catch(() => { /* the photo stays */ });
      setTimeout(() => ('requestIdleCallback' in window ? requestIdleCallback(load, { timeout: 2000 }) : load()), waiting ? 1800 : 300);
    }
    return ball;
  }

  size(); addEventListener('resize', size);
  if (!still) requestAnimationFrame(drift);
  return { still, enter, settled, pill, ripple, cheer, ballBox };
})();
