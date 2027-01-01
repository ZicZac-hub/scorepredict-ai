'use strict';
/* The stadium behind the home heading. The picture has empty screens; what runs on them is drawn here as light:
   the big name on the ribbon and on the two boards, and the names running along the ring and the pitch.
   Everything is in the coordinates of the original picture (2576 wide), so it scales, moves and crops with it.
   Decoration only: it knows nothing about a match. */
window.zzStadium = (() => {
  /* Part of the original picture in each file: left, top, right, bottom. */
  const CAMS = {wide:[0,60,2576,1400],tall:[790,0,2090,1370]};
  const LIGHT = [240,905], RIBBON = [550, 716], LOOP = 12;       // rows covered by led-*.webp; the ribbon's rows; seconds
  const BOARDS = [[[188, 341], [459, 421], [447, 534], [173, 481]], [[2148, 424], [2422, 346], [2428, 486], [2154, 539]]];
  /* A running ribbon at steps along the stand: x, baseline, lean, capital height, names passed so far. */
  const RUNS = {ring:[[206,269.0,5.3,18.9,-0.213],[306,325.2,5.0,18.2,0.402],[405,371.3,4.7,17.6,1.025],[505,408.5,4.3,17.1,1.656],[605,437.7,4.0,16.6,2.294],[705,460.1,3.7,16.2,2.939],[804,476.9,3.4,15.9,3.589],[904,489.0,3.1,15.6,4.243],[1004,497.4,2.8,15.4,4.901],[1104,502.8,2.5,15.3,5.56],[1203,505.9,2.3,15.2,6.221],[1303,506.8,2.0,15.2,6.881],[1403,505.7,1.7,15.3,7.54],[1502,502.4,1.5,15.4,8.197],[1602,496.7,1.2,15.6,8.85],[1702,487.9,1.0,15.9,9.499],[1802,475.6,0.8,16.2,10.142],[1901,458.9,0.6,16.6,10.778],[2001,437.0,0.4,17.1,11.408],[2101,409.4,0.2,17.7,12.028],[2201,375.4,-0.0,18.3,12.64],[2300,334.7,-0.2,18.9,13.243],[2400,287.3,-0.4,19.7,13.834]],left:[[0,886.3,2.5,22.0,-0.284],[101,885.7,2.4,20.8,0.189],[201,885.2,2.3,19.7,0.678],[302,884.7,2.3,18.8,1.183],[402,884.1,2.2,17.9,1.703],[503,883.6,2.1,17.1,2.24],[603,883.2,2.1,16.4,2.791],[704,882.7,2.0,15.8,3.356],[804,882.3,2.0,15.3,3.934],[905,882.0,1.9,14.9,4.523],[1005,881.7,1.9,14.6,5.123],[1106,881.5,1.9,14.4,5.731]],net:[[1126,881.4,1.9,14.3,0.0],[1255,881.2,1.9,14.2,0.792],[1384,881.1,1.9,14.3,1.591]],right:[[1402,881.1,1.9,14.3,-0.139],[1500,881.1,1.9,14.5,0.469],[1598,881.2,1.9,14.8,1.076],[1696,881.4,1.9,15.1,1.681],[1793,881.6,1.9,15.6,2.281],[1891,882.0,2.0,16.1,2.875],[1989,882.4,2.0,16.7,3.462],[2087,882.8,2.0,17.4,4.039],[2185,883.4,2.1,18.3,4.606],[2282,884.0,2.1,19.2,5.161],[2380,884.7,2.2,20.2,5.703],[2478,885.5,2.3,21.3,6.231],[2576,886.4,2.3,22.4,6.745]]};
  const ready = src => new Promise((done, failed) => { const im = new Image(); im.onload = () => done(im); im.onerror = failed; im.src = src; });

  const VERTEX = `#version 300 es
    in vec2 at; in vec2 uv; in float show; uniform vec4 box; out vec2 st; out vec2 here; out float seen;
    void main() { st = uv; here = at; seen = show; vec2 p = (at - box.xy) / (box.zw - box.xy) * 2. - 1.; gl_Position = vec4(p.x, -p.y, 0., 1.); }`;
  /* ``mode`` 0: names running along. 1: the ribbon. 2: the big boards. */
  const PIXEL = `#version 300 es
    precision highp float; in vec2 st; in vec2 here; in float seen; out vec4 ink;
    uniform sampler2D art; uniform int mode; uniform float time, shift, dot; 
    void main() {
      if (mode == 0) { vec2 p = vec2(st.x + shift, st.y); ink = (texture(art, p) + texture(art, p, 2.5) * .4) * seen; return; }
      float t = mod(time, ${LOOP}.), w = 1., h = 0., edge = 0.;
      float u = mode == 1 ? (here.x + (here.y - 667.) * .21) / 2576. : .2 + fract(here.x / 2000.) * .3;
      if (time >= 0.) {
        float front = t / 2.3 * 1.24 - .12, back = (t - 10.) / 2. * 1.5 - .25;
        w = .2 + .8 * smoothstep(0., .05, front - u) * (1. - smoothstep(0., .4, back - u));
        float far = (u - ((t - 5.6) / 3. * 1.3 - .15)) / .05; h = exp(-far * far);
        float lead = (front - u) / .009; edge = mode == 1 ? exp(-lead * lead) * step(t, 2.4) : 0.;
      }
      vec4 c = texture(art, st), glow = texture(art, st, 3.2);
      vec2 cell = fract(gl_FragCoord.xy / dot) - .5;            // the diodes: a fine grid of points, never a pattern over the whole picture
      float led = dot > 2.5 ? 1. - .3 * smoothstep(.1, .5, max(abs(cell.x), abs(cell.y))) : 1.;
      c.rgb = mix(c.rgb, vec3(c.a), h * .45);
      ink = c * w * led + glow * (.34 * w + .75 * h);
      float inside = smoothstep(628., 631., here.y) * (1. - smoothstep(703., 706., here.y)) * smoothstep(826., 840., here.x) * (1. - smoothstep(1650., 1668., here.x));
      ink += vec4(.97, .8, .39, 1.) * edge * .5 * inside * led;
      ink = min(ink, vec4(1.));
    }`;

  let node = null, calm = () => false;
  function box(isCalm) {
    if (node) return node;
    calm = isCalm || calm;
    node = document.createElement('div'); node.className = 'stadium'; node.setAttribute('aria-hidden', 'true'); node.setAttribute('data-new', 'true');
    const wide = matchMedia('(min-width:700px)'), build = () => stand(wide.matches ? 'wide' : 'tall');
    wide.addEventListener('change', build); build();
    return node;
  }

  let end = () => {};
  function stand(cam) {
    end();
    const [x0, y0, x1, y1] = CAMS[cam], tall = y1 - y0;
    const plate = document.createElement('div'), photo = new Image(), canvas = document.createElement('canvas');
    plate.className = `plate ${cam}`; plate.style.cssText = `--x:${x0};--y:${y0};--w:${x1 - x0};--h:${tall}`;
    photo.alt = ''; photo.decoding = 'async'; photo.sizes = cam === 'wide' ? '(min-width:900px) max(1082px,100vw - 228px),129vw' : '100vw';
    photo.srcset = (cam === 'wide' ? [1440, 2560] : [780, 1170]).map(w => `img/stadium-${cam}-${w}.webp ${w}w`).join(',');
    photo.onerror = () => { plate.hidden = true; };              // no picture: the plain night colour stays
    const rows = `top:${100 * (LIGHT[0] - y0) / tall}%;height:${100 * (LIGHT[1] - LIGHT[0]) / tall}%`;
    canvas.style.cssText = rows;
    plate.append(photo, canvas); node.replaceChildren(plate);

    let gone = false, seen = false, running = false, timer = 0, paint = null, born = 0;
    /* Without WebGL the screens show the same names, lit and still. */
    const still = () => { if (gone || plate.querySelector('.lit')) return; const im = new Image(); im.alt = ''; im.className = 'lit'; im.style.cssText = rows; im.src = `img/led-${cam}.webp`; canvas.remove(); plate.append(im); };
    const draw = () => { if (paint) paint(calm() ? -1 : (performance.now() - born) / 1000); };
    const loop = () => { if (!running) return; draw(); timer = setTimeout(() => requestAnimationFrame(loop), 28); };
    const check = () => {
      const want = paint && seen && !document.hidden && !calm() && !gone;
      if (want && !running) { running = true; loop(); } else if (!want) { running = false; clearTimeout(timer); if (!gone && !document.hidden) draw(); }
    };
    const size = () => {
      const w = Math.round(Math.min(canvas.clientWidth * Math.min(devicePixelRatio || 1, 3), 2600));
      if (!w) return;
      canvas.width = w; canvas.height = Math.round(w * (LIGHT[1] - LIGHT[0]) / (x1 - x0)); draw();
    };
    const eye = new IntersectionObserver(([e]) => { seen = e.isIntersecting; check(); }), ruler = new ResizeObserver(size);
    eye.observe(canvas); ruler.observe(canvas);
    document.addEventListener('visibilitychange', check); addEventListener('zz-motion', check);
    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); paint = null; check(); still(); });
    end = () => { gone = true; running = false; clearTimeout(timer); eye.disconnect(); ruler.disconnect(); document.removeEventListener('visibilitychange', check); removeEventListener('zz-motion', check); };

    Promise.all([ready(`img/led-${cam}.webp`), ready('img/led-name.webp')]).then(([light, name]) => {
      if (gone) return;
      const gl = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, depth: false });
      if (!gl) return still();
      const prog = gl.createProgram();
      for (const [kind, text] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, PIXEL]]) { const s = gl.createShader(kind); gl.shaderSource(s, text); gl.compileShader(s); gl.attachShader(prog, s); }
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return still();
      gl.useProgram(prog); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      const u = n => gl.getUniformLocation(prog, n), U = { box: u('box'), mode: u('mode'), time: u('time'), shift: u('shift'), dot: u('dot') };
      const picture = (im, wrap) => {
        const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im); gl.generateMipmap(gl.TEXTURE_2D);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        return t;
      };
      const lightArt = picture(light, gl.CLAMP_TO_EDGE), nameArt = picture(name, gl.REPEAT);
      const data = [], parts = [], part = (rest, points) => { parts.push({ ...rest, from: data.length / 5, count: points.length }); for (const p of points) data.push(...p); };
      const lit = (x, y) => [x, y, (x - x0) / (x1 - x0), (y - LIGHT[0]) / (LIGHT[1] - LIGHT[0]), 1];
      // led-name.webp: 64 rows, baseline at 52, capitals 40 high
      for (const [key, pace, show] of [['ring', .075, .95], ['left', -.11, 1], ['net', -.11, .34], ['right', -.11, 1]]) {
        const steps = RUNS[key], last = steps.length - 1;
        part({ mode: 0, pace, art: nameArt }, steps.flatMap(([x, foot, lean, cap, n], i) => {
          const out = key !== 'net' && ((i === 0 && x > 1) || (i === last && x < 2570)) && key === 'ring' ? 0 : show;
          return [1.25, -.28].map(v => [x + lean * v, foot - cap * v, n, (52 - 40 * v) / 64, out]);
        }));
      }
      part({ mode: 1, art: lightArt }, [[x0, RIBBON[0]], [x0, RIBBON[1]], [x1, RIBBON[0]], [x1, RIBBON[1]]].map(p => lit(...p)));
      if (cam === 'wide') BOARDS.forEach(([a, b, c, d], i) => part({ mode: 2, art: lightArt, late: 3 + i * .4 }, [a, d, b, c].map(p => lit(...p))));
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
      for (const [n, size, at] of [['at', 2, 0], ['uv', 2, 8], ['show', 1, 16]]) { const a = gl.getAttribLocation(prog, n); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, size, gl.FLOAT, false, 20, at); }
      gl.uniform4f(U.box, x0, LIGHT[0], x1, LIGHT[1]);
      born = performance.now();
      paint = time => {
        gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
        gl.uniform1f(U.dot, Math.round(3.1 * canvas.width / (x1 - x0)));
        for (const p of parts) {
          gl.bindTexture(gl.TEXTURE_2D, p.art); gl.uniform1i(U.mode, p.mode);
          gl.uniform1f(U.time, time < 0 ? -1 : time + LOOP - (p.late || 0)); gl.uniform1f(U.shift, p.pace && time > 0 ? p.pace * time % 1 : 0);
          gl.drawArrays(gl.TRIANGLE_STRIP, p.from, p.count);
        }
      };
      size(); check();
    }).catch(still);
  }
  return { box };
})();
