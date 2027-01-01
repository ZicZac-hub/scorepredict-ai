/* The match ball on the home page. Tap to kick it, drag to spin it. three.js (MIT) is in vendor/.
   It lies in a slight hollow of the grass: kicked or nudged it flies, bounces and truly rolls (it turns exactly as
   far as it travels), then comes back to its place with the printed name towards the reader. */
import * as THREE from './vendor/three-ball.min.js';

/* The night ground around the ball: what its surface reflects, and where the light comes from.
   The banks stand where they stand in the stadium picture. */
function surroundings() {
  const world = new THREE.Scene();
  const sky = new THREE.Mesh(new THREE.SphereGeometry(40, 24, 16), new THREE.MeshBasicMaterial({ color: 0x14233f, side: 1 }));
  world.add(sky);
  const plate = (w, h, x, y, z, color, power) => {
    const material = new THREE.MeshBasicMaterial({ color, side: 2 });
    material.color.multiplyScalar(power);
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), material);
    mesh.position.set(x, y, z); mesh.lookAt(0, 0, 0); world.add(mesh);
  };
  const turf = new THREE.Mesh(new THREE.PlaneGeometry(70, 70), new THREE.MeshBasicMaterial({ color: 0x467d1b }));
  turf.rotation.x = -Math.PI / 2; turf.position.y = -5; world.add(turf);
  plate(60, 9, 0, 3, -30, 0x1b2233, 1); plate(60, 9, 0, 3, 30, 0x232b3b, 1);           // the stands
  for (const x of [-22, -9, 6, 20]) plate(5, 1.6, x, 15, 26, 0xf4fbff, 62);            // near banks, behind the reader
  for (const x of [-24, 7, 24]) plate(4, 1.3, x, 12, -27, 0xeffaff, 46);               // far banks, as seen in the picture
  plate(1.2, 12, 27, 3, -12, 0x35d6dc, 7);                                            // cool edge light on the right
  return world;
}

/* ``calm()`` is true while decorative movement is paused. */
export async function start(wrap, calm = () => false) {
  const canvas = document.createElement('canvas');
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true }); }
  catch { return; }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = .92;

  const scene = new THREE.Scene();
  const light = new THREE.PMREMGenerator(renderer);
  scene.environment = light.fromScene(surroundings(), .02).texture;
  light.dispose();
  scene.environmentIntensity = .62;
  const key = new THREE.DirectionalLight(0xfbfdff, 1.75); key.position.set(-3.2, 4.6, 5); scene.add(key);
  const fill = new THREE.DirectionalLight(0xf2fbff, .55); fill.position.set(4.5, 3.6, 3.5); scene.add(fill);
  const rim = new THREE.DirectionalLight(0x4fe3e6, 2.3); rim.position.set(5.5, .8, -3.2); scene.add(rim);
  const back = new THREE.DirectionalLight(0xf2fbff, 1.5); back.position.set(-4.5, 3.4, -4); scene.add(back);
  scene.add(new THREE.HemisphereLight(0xe3edf5, 0x4f8a1c, .46));

  const load = src => new THREE.TextureLoader().loadAsync(src);
  const [map, bump] = await Promise.all([load('img/ball-map.webp?v=3'), load('img/ball-bump.webp?v=3')]);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = bump.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const ball = new THREE.Mesh(new THREE.SphereGeometry(1, 96, 64), new THREE.MeshPhysicalMaterial({
    map, bumpMap: bump, bumpScale: 1.5, roughness: .5, clearcoat: .28, clearcoatRoughness: .42,
  }));
  const group = new THREE.Group(); group.add(ball); scene.add(group);

  const shade = wrap.querySelector('.shade');                 // the shadow on the grass is part of the page: it follows the ball below

  /* The camera is low, near the grass. At rest the ball fills the box it stands in exactly; the
     canvas is larger, so a kicked ball has room to rise. The picture used as a fallback has the same frame. */
  const camera = new THREE.PerspectiveCamera(19.83, 1.28 / 1.65, .1, 50);
  camera.position.set(0, .95, 9.455); camera.lookAt(0, 0, 0);
  wrap.appendChild(canvas);
  const resize = () => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.setViewOffset(w, h, 0, -.1242 * h, w, h);
    show();
  };

  const rest = new THREE.Quaternion(), sway = new THREE.Quaternion(), turn = new THREE.Quaternion();
  const up = new THREE.Vector3(0, 1, 0), side = new THREE.Vector3(1, 0, 0), view = new THREE.Vector3(0, 0, 1), axis = new THREE.Vector3();
  const omega = new THREE.Vector3();
  // Lengths are in ball radii: height above the grass, x along it.
  let height = 0, speed = 0, x = 0, vx = 0, free = false, dragging = false, moved = 0, lx = 0, ly = 0, lt = 0, tap = 0;
  let born = 0, last = 0, clock = 0, next = 0, turnNo = 0, running = false, seen = false, skip = false;
  ball.quaternion.setFromAxisAngle(up, -.42);

  function show() {
    group.position.y = height;
    const px = x * wrap.clientWidth / 2, near = 1 - Math.min(1, height / 1.1);
    canvas.style.transform = x ? `translateX(${px.toFixed(2)}px)` : '';
    if (shade) { shade.style.transform = x || height ? `translateX(${px.toFixed(2)}px) scale(${(1.3 - .3 * near).toFixed(3)})` : ''; shade.style.opacity = (.3 + .7 * near).toFixed(3); }
    renderer.render(scene, camera);
  }
  /* How far it may roll to the left without touching the heading. */
  function room() {
    const title = wrap.parentElement && wrap.parentElement.querySelector('h1'), line = document.createRange();
    if (!title) return .4;
    line.selectNodeContents(title);
    return Math.max(0, Math.min(1.9, (wrap.getBoundingClientRect().left - line.getBoundingClientRect().right - 14) / (wrap.clientWidth / 2)));
  }
  function kick(power, along, spin) { speed = power; vx = along; free = true; omega.set(...spin); }
  function frame() {
    const t = performance.now() / 1000, dt = Math.min(.05, t - last || .016);
    if (!calm() && !dragging && !free && t > next) {            // now and then somebody plays it: a short hop, or a nudge that lets it roll
      next = t + 11; const way = room();
      if (turnNo++ % 2 === 0 || way < .25) kick(3.5, 0, [-8.5, 2.4, .6]); else kick(0, -Math.min(4.2, way * 2.9), [0, 0, 0]);
    }
    const busy = dragging || free || height > 0 || speed || vx || t - born < 2.6;
    if (!busy && calm()) { show(); return stop(); }          // paused: stay still, in the readable position
    if (!busy && (skip = !skip)) return;                     // a slow sway needs no more than thirty pictures a second
    last = t;
    if (height > 0 || speed) {
      speed -= 15 * dt; height += speed * dt;
      if (height <= 0) { height = 0; speed = speed < -1.1 ? -speed * .46 : 0; omega.multiplyScalar(.62); vx *= .8; }
    }
    const down = height < .01;
    if (x || vx) {
      if (down) vx += (-3.4 * x - 1.9 * vx) * dt;             // the hollow pulls it back, the grass slows it
      x += vx * dt;
      if (down && Math.abs(x) < .004 && Math.abs(vx) < .01) x = vx = 0;
    }
    if (!dragging) {
      if (down) omega.z += (-vx - omega.z) * Math.min(1, dt * 14);          // on the ground it rolls, it does not slide
      const pace = omega.length();
      if (pace > .004) ball.rotateOnWorldAxis(axis.copy(omega).divideScalar(pace), pace * dt);
      const drag = Math.exp(-dt * (down ? 2.1 : .5)); omega.x *= drag; omega.y *= drag; if (!down) omega.z *= drag;
      if (Math.hypot(omega.x, omega.y) < 2.4 && height < .05) {
        clock += dt;
        rest.setFromAxisAngle(up, .085 * Math.sin(clock * .55)).multiply(sway.setFromAxisAngle(side, .022 * Math.sin(clock * .41))).premultiply(turn.setFromAxisAngle(view, -x));
        ball.quaternion.slerp(rest, 1 - Math.exp(-dt * 3.1));
        if (free && !x && ball.quaternion.angleTo(rest) < .03) { free = false; omega.set(0, 0, 0); next = Math.max(next, t + 7); }
      }
    }
    show();
  }
  const wanted = () => seen && !document.hidden && canvas.isConnected;
  const step = () => { if (!running) return; frame(); if (running) requestAnimationFrame(step); };
  function go() { if (!running && wanted()) { running = true; last = performance.now() / 1000; requestAnimationFrame(step); } }
  function stop() { running = false; }
  const check = () => wanted() ? go() : stop();

  canvas.addEventListener('pointerdown', e => {
    dragging = true; free = true; moved = 0; lx = e.clientX; ly = e.clientY; lt = performance.now();
    tap = (e.clientX - canvas.getBoundingClientRect().left) / canvas.clientWidth - .5;
    canvas.setPointerCapture(e.pointerId); go();
  });
  canvas.addEventListener('pointermove', e => {
    if (!dragging) return;
    const now = performance.now(), dt = Math.max(8, now - lt) / 1000, dx = e.clientX - lx, dy = e.clientY - ly, k = 2.1 / wrap.clientWidth;
    moved += Math.abs(dx) + Math.abs(dy);
    ball.rotateOnWorldAxis(up, dx * k); ball.rotateOnWorldAxis(side, dy * k);
    omega.set(dy * k / dt, dx * k / dt, 0).clampLength(0, 16);
    lx = e.clientX; ly = e.clientY; lt = now;
  });
  const release = e => {
    if (!dragging) return;
    dragging = false;
    if (e.type === 'pointerup' && moved < 6) {                // a tap is a kick
const way = room(), push = -tap * 5 + (Math.random() - .5) * .5;            // hit on one side it goes to the other
      kick(4, Math.max(-Math.min(2.4, way * 1.5), Math.min(1.1, push)), [-8 - Math.random() * 3, -tap * 12, 0]); next = performance.now() / 1000 + 12;
    }
  };
  canvas.addEventListener('pointerup', release);
  canvas.addEventListener('pointercancel', release);          // the reader is scrolling the page

  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; check(); }).observe(wrap);
  document.addEventListener('visibilitychange', check);
  addEventListener('zz-motion', check);
  resize(); show();
  born = performance.now() / 1000; next = born + .5;
  wrap.classList.add('is-3d');
  // If the device takes the graphics memory back, the picture of the same ball is shown again.
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); stop(); wrap.classList.remove('is-3d'); if (shade) shade.style.transform = shade.style.opacity = ''; });
  canvas.addEventListener('webglcontextrestored', () => { wrap.classList.add('is-3d'); check(); });
}
