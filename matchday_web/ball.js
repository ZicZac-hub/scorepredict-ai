/* The 3D ball on the home page. Tap to kick it, drag to spin it. three.js (MIT) is in vendor/. */
import * as THREE from './vendor/three-ball.min.js';

const { RoomEnvironment } = THREE;
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

function shadowTexture() {
  const cv = document.createElement('canvas'); cv.width = cv.height = 128;
  const ctx = cv.getContext('2d'), g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  g.addColorStop(0, 'rgba(0,0,0,.85)'); g.addColorStop(.45, 'rgba(0,0,0,.4)'); g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(cv);
}

export async function start(wrap) {
  const canvas = document.createElement('canvas');
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' }); }
  catch { return; }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.75;

  const camera = new THREE.PerspectiveCamera(28, 0.78, 0.1, 50);
  camera.position.set(0, 1.1, 9.5);
  camera.lookAt(0, -0.3, 0);

  const key = new THREE.DirectionalLight(0xfff3dc, 2.4); key.position.set(-3, 5, 4); scene.add(key);
  const rim = new THREE.DirectionalLight(0x5fe08f, 1.6); rim.position.set(3.5, -0.5, -3); scene.add(rim);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x0b3d22, 0.35));

  // The panels and the printed name are ready-made pictures, so a phone does not draw 2 million points.
  const load = src => new THREE.TextureLoader().loadAsync(src);
  const [map, bump] = await Promise.all([load('img/ball-map.webp'), load('img/ball-bump.webp')]);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = bump.anisotropy = renderer.capabilities.getMaxAnisotropy();
  const ballMat = new THREE.MeshPhysicalMaterial({
    map, bumpMap: bump, bumpScale: 3,
    roughness: 0.42, clearcoat: 0.55, clearcoatRoughness: 0.28,
  });
  const group = new THREE.Group();
  const ball = new THREE.Mesh(new THREE.SphereGeometry(1, 128, 96), ballMat);
  ball.rotation.set(0.22, -Math.PI / 2, -0.08);
  group.add(ball); scene.add(group);

  const floorY = -1.75;
  const shadow = new THREE.Mesh(
    new THREE.PlaneGeometry(2.4, 2.4),
    new THREE.MeshBasicMaterial({ map: shadowTexture(), transparent: true, depthWrite: false })
  );
  shadow.rotation.x = -Math.PI / 2; shadow.position.y = floorY + 0.001; scene.add(shadow);

  wrap.appendChild(canvas);
  const resize = () => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix();
  };
  new ResizeObserver(resize).observe(canvas);
  resize();

  let inView = true;
  new IntersectionObserver(([e]) => { inView = e.isIntersecting; }).observe(wrap);

  const baseOmega = new THREE.Vector3(0.12, 0.9, 0);
  const upright = ball.quaternion.clone();
  const yawOnly = new THREE.Quaternion(), tmpQ = new THREE.Quaternion(), yAxis = new THREE.Vector3(0, 1, 0);
  const omega = baseOmega.clone();
  let boost = 0, amp = 0.8, cycleStart = performance.now() / 1000;
  let dragging = false, moved = 0, lx = 0, ly = 0, lt = 0;

  canvas.addEventListener('pointerdown', e => {
    dragging = true; moved = 0; lx = e.clientX; ly = e.clientY; lt = performance.now();
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', e => {
    if (!dragging) return;
    const now = performance.now(), dt = Math.max(1, now - lt) / 1000;
    const dx = e.clientX - lx, dy = e.clientY - ly;
    moved += Math.abs(dx) + Math.abs(dy);
    ball.rotateOnWorldAxis(new THREE.Vector3(0, 1, 0), dx * 0.012);
    ball.rotateOnWorldAxis(new THREE.Vector3(1, 0, 0), dy * 0.012);
    omega.set(dy * 0.012 / dt, dx * 0.012 / dt, 0).clampLength(0, 18);
    lx = e.clientX; ly = e.clientY; lt = now;
  });
  const release = () => {
    if (!dragging) return;
    dragging = false;
    if (moved < 6) {
      boost = 0.85;
      omega.add(new THREE.Vector3(-6 - Math.random() * 4, (Math.random() - .5) * 8, (Math.random() - .5) * 3));
    }
  };
  canvas.addEventListener('pointerup', release);
  canvas.addEventListener('pointercancel', release);

  const axis = new THREE.Vector3();
  let last = performance.now() / 1000;
  renderer.setAnimationLoop(() => {
    const t = performance.now() / 1000, dt = Math.min(0.05, t - last); last = t;
    if (document.hidden || !inView || !canvas.offsetParent) return;

    let hgt = 0;
    if (!reduceMotion) {
      let period = 1.15 * Math.sqrt(amp / 0.8);
      if (t - cycleStart >= period) {
        cycleStart = t;
        amp = 0.8 + boost; boost = 0;
        period = 1.15 * Math.sqrt(amp / 0.8);
      }
      const p = (t - cycleStart) / period;
      hgt = amp * 4 * p * (1 - p);
    }
    const contact = reduceMotion ? 0 : 1 - Math.min(1, hgt / 0.12);
    const sy = 1 - 0.09 * contact, sxz = 1 + 0.05 * contact;
    group.scale.set(sxz, sy, sxz);
    group.position.y = floorY + sy + hgt;

    const lift = hgt / 1.65;
    shadow.scale.setScalar(1.35 - 0.45 * lift);
    shadow.material.opacity = 0.8 - 0.45 * lift;

    if (!dragging) {
      omega.lerp(reduceMotion ? baseOmega.clone().multiplyScalar(0.25) : baseOmega, 1 - Math.exp(-dt * 0.9));
      const speed = omega.length();
      if (speed > 1e-4) ball.rotateOnWorldAxis(axis.copy(omega).divideScalar(speed), speed * dt);
      // After a kick or drag, ease the tilt back so the printed name rolls past level and readable.
      const fwd = new THREE.Vector3(0, 0, 1).applyQuaternion(ball.quaternion);
      const yaw = Math.atan2(fwd.x, fwd.z);
      yawOnly.setFromAxisAngle(yAxis, yaw).multiply(tmpQ.copy(upright).premultiply(
        new THREE.Quaternion().setFromAxisAngle(yAxis, -Math.atan2(
          new THREE.Vector3(0, 0, 1).applyQuaternion(upright).x,
          new THREE.Vector3(0, 0, 1).applyQuaternion(upright).z))));
      if (omega.length() < 2.5) ball.quaternion.slerp(yawOnly, 1 - Math.exp(-dt * 0.8));
    }
    renderer.render(scene, camera);
  });

  wrap.classList.add('is-3d');
  // If the phone takes the graphics memory back, show the photo again.
  canvas.addEventListener('webglcontextlost', () => { renderer.setAnimationLoop(null); wrap.classList.remove('is-3d'); });
}
