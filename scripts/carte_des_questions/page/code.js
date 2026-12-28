
/* ----------------------------------------------------------------------------------------------- scène
   Images : sol et trackers rendus avec Blender Cycles à partir des maillages de la CAO (ciel transparent).
   Pour chaque cas : l'image d'accueil, NF images du mouvement de caméra (vers la vue de face) et l'image finale.
   SCN donne, pour chaque cas, la hauteur de l'horizon dans chaque image du mouvement et, dans l'image finale,
   le point de la pièce visée par chaque thème (coordonnées relatives à l'image) et le cadre du tracker. */
const SCN = /*SCN*/null;
const $ = id => document.getElementById(id);
const appEl = $('app'), sceneEl = $('scene'), hcv = $('hcv'), hctx = hcv.getContext('2d'), hgl = $('hgl');
const xseq = $('xseq'), xctx = xseq.getContext('2d'), xfin = $('xfin'), svg = $('xlines'), xui = $('xui');
const HALF = [$('hLun'), $('hTer')], FG = [$('fgLun'), $('fgTer')], FG_W = 2000, FG_H = 1800, FG_HZ = 0.75;
const CK = ['lun', 'ter'], NAMES = ['Cas lunaire', 'Cas terrestre'];
const REDUCED = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
const TA = REDUCED ? 1 : 650, TB = REDUCED ? 1 : 1250, TC = REDUCED ? 300 : 500, TT = TA + TB + TC;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const lerp = (a, b, t) => a + (b - a) * t;
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
// espaces insécables : ponctuation française et nombre + unité ne se séparent pas en fin de ligne
const nb = s => s.replace(/ ([:;?!%»›])/g, '\u00a0$1').replace(/« /g, '«\u00a0')
  .replace(/(\d) (m\/s|km\/h|m?N·m|mm|cm|kg|g|Ω|k?Wh|V|W|A|h|°C|MPa|N|min|s|€|\d{3})(?![\wÀ-ÿ])/g, '$1\u00a0$2');

let W = 0, H = 0, DPR = 1, BARH = 0, stacked = false, RECTS = [], BOX = [];
let mode = 'hero', TR = null;          // TR : transition en cours { k, d (+1 entrée, -1 sortie), u (ms), then }
let K = -1;                            // cas affiché dans l'exploration
let mx = 0, my = 0, smx = 0, smy = 0, hoverSide = -1;
const hs = [0, 0];

(function () {   // compteurs sous les paragraphes
  const cnt = DATA.map(r => ({ t: r.cats.length, q: r.cats.reduce((a, c) => a + c[1].length, 0) }));
  $('nLun').textContent = `${cnt[0].t} thèmes · ${cnt[0].q} questions`;
  $('nTer').textContent = `${cnt[1].t} thèmes · ${cnt[1].q} questions`;
})();
HALF.forEach((b, k) => {
  b.addEventListener('click', () => { if (mode === 'hero') enter(k); });
  b.addEventListener('pointerenter', () => { hoverSide = k; loadSeq(k); }); b.addEventListener('pointerleave', () => { hoverSide = -1; });
  b.addEventListener('focus', () => { hoverSide = k; }); b.addEventListener('blur', () => { hoverSide = -1; });
});
sceneEl.addEventListener('pointermove', e => { mx = e.clientX / Math.max(1, window.innerWidth) * 2 - 1; my = e.clientY / Math.max(1, window.innerHeight) * 2 - 1; });
FG.forEach(im => { const on = () => im.classList.add('on'); if (im.complete && im.naturalWidth) on(); else im.addEventListener('load', on); });

function mulberry(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const STARS = [mulberry(3), mulberry(5)].map(rnd => Array.from({ length: 240 }, () => ({ x: rnd(), y: rnd(), r: 0.3 + Math.pow(rnd(), 3) * 1.4, p: rnd() * 6.28, sp: 0.3 + rnd() * 1.4, d: 0.2 + rnd() * 0.8 })));

/* ---------- images du mouvement de caméra : chargées au survol, au clic, ou peu après l'ouverture de la page */
const SEQ = [[], []], SEQ_READY = [0, 0];
function loadSeq(k) {
  if (SEQ[k].length || !SCN[k].seq) return;
  for (let i = 0; i < SCN[k].seq.n; i++) {
    const im = new Image(); im.decoding = 'async';
    im.onload = () => { SEQ_READY[k]++; };
    im.src = `img/${CK[k]}_seq/${String(i + 1).padStart(2, '0')}.webp`; SEQ[k].push(im);
  }
}
const FIN = [new Image(), new Image()];
function loadFin(k) { if (!FIN[k].src) { FIN[k].decoding = 'async'; FIN[k].src = `img/${CK[k]}_fin.webp`; } }
setTimeout(() => { loadSeq(0); loadSeq(1); loadFin(0); loadFin(1); }, 2500);

/* ---------- planètes en WebGL : un quadrilatère par planète, la sphère est calculée pixel par pixel */
const PLANET = (function () {
  const gl = hgl.getContext('webgl', { premultipliedAlpha: true, alpha: true, antialias: false });
  if (!gl) return null;
  const vs = `attribute vec2 a; uniform vec2 uC, uRes; uniform float uR; varying vec2 vP;
    void main() { vP = a; vec2 p = uC + a * vec2(1.0, -1.0) * uR; gl_Position = vec4(p / uRes * 2.0 - 1.0, 0.0, 1.0); gl_Position.y = -gl_Position.y; }`;
  const fs = `precision highp float;
    varying vec2 vP; uniform sampler2D tA, tB, tC; uniform float uKind, uRot, uCRot, uTilt, uLat, uRpx; uniform vec3 uSun;
    const float PI = 3.14159265;
    vec3 lin(vec3 c) { return c * c * (0.31 + 0.69 * c); }
    vec3 rz(vec3 v, float a) { float c = cos(a), s = sin(a); return vec3(c * v.x - s * v.y, s * v.x + c * v.y, v.z); }
    vec3 rx(vec3 v, float a) { float c = cos(a), s = sin(a); return vec3(v.x, c * v.y - s * v.z, s * v.y + c * v.z); }
    vec3 ry(vec3 v, float a) { float c = cos(a), s = sin(a); return vec3(c * v.x + s * v.z, v.y, -s * v.x + c * v.z); }
    vec3 toP(vec3 v) { return ry(rx(rz(v, uTilt), uLat), uRot); }
    void main() {
      float r = length(vP), aa = 1.6 / uRpx;
      if (r > 1.0) discard;
      float z = sqrt(max(0.0, 1.0 - r * r));
      vec3 n = vec3(vP, z), q = toP(n), sp = toP(uSun);
      vec2 uv = vec2(atan(q.x, q.z) / (2.0 * PI) + 0.5, 0.5 - asin(clamp(q.y, -1.0, 1.0)) / PI);
      float ndl = dot(n, uSun);
      vec3 col; float vis = 1.0;
      if (uKind < 0.5) {
        vec3 day = lin(texture2D(tA, uv).rgb), night = lin(texture2D(tB, uv).rgb);
        float cl = smoothstep(0.1, 0.85, texture2D(tC, vec2(uv.x + uCRot, uv.y)).r);
        float lit = max(ndl, 0.0), term = smoothstep(-0.06, 0.22, ndl);
        float water = smoothstep(0.004, 0.03, day.b - day.r) * (1.0 - smoothstep(0.05, 0.16, day.g));
        vec3 h = normalize(uSun + vec3(0.0, 0.0, 1.0));
        float spec = pow(max(dot(n, h), 0.0), 60.0) * water * 0.9 * term;
        vec3 sunc = vec3(1.0, 0.97, 0.93);
        vec3 ground = day * (lit * 1.35 + 0.004) * sunc * (1.0 - 0.35 * cl) + spec * sunc;
        col = mix(ground, vec3(0.93, 0.95, 1.0) * (lit * 1.15 + 0.006), cl * 0.92);
        col += night * vec3(1.0, 0.75, 0.45) * 1.3 * (1.0 - term) * (1.0 - cl);
        float fres = pow(1.0 - z, 2.6);
        col = col * (1.0 - fres * 0.5) + vec3(0.26, 0.5, 1.0) * fres * smoothstep(-0.3, 0.4, ndl) * 1.15;
        col += vec3(1.0, 0.42, 0.12) * fres * 0.3 * exp(-ndl * ndl * 30.0);
      } else {
        vec3 alb = lin(texture2D(tA, uv).rgb);
        float e = 1.0 / 1024.0;
        float h0 = texture2D(tB, uv).r, hx = texture2D(tB, uv + vec2(e, 0.0)).r, hy = texture2D(tB, uv - vec2(0.0, 2.0 * e)).r;
        vec3 east = normalize(vec3(q.z, 0.0, -q.x) + vec3(1e-5)), north = cross(q, east);
        vec3 qn = normalize(q - (hx - h0) * 3.0 * east - (hy - h0) * 3.0 * north);
        vec3 vd = toP(vec3(0.0, 0.0, 1.0));
        float mu0 = mix(max(dot(q, sp), 0.0), max(dot(qn, sp), 0.0), 0.6), mu = max(dot(qn, vd), 0.0);
        vis = smoothstep(-0.04, 0.06, dot(q, sp));      // face non éclairée : on voit le ciel du crépuscule à travers
        col = alb * (2.1 * mu0 / (mu0 + mu + 1e-3) * 0.62 + 0.38 * mu0) * 1.9 * vec3(1.0, 0.95, 0.86) * vis;
      }
      col = 1.0 - exp(-col * 1.55);
      col = pow(col, vec3(1.0 / 2.2));
      float al = clamp((1.0 - r) / aa, 0.0, 1.0);
      gl_FragColor = vec4(col * al, al * vis);
    }`;
  function sh(t, src) { const s = gl.createShader(t); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; }
  let prog;
  try { prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(prog); if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog)); }
  catch (e) { console.warn('WebGL', e); return null; }
  gl.useProgram(prog);
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const la = gl.getAttribLocation(prog, 'a'); gl.enableVertexAttribArray(la); gl.vertexAttribPointer(la, 2, gl.FLOAT, false, 0, 0);
  const U = {}; ['uC', 'uRes', 'uR', 'tA', 'tB', 'tC', 'uKind', 'uRot', 'uCRot', 'uTilt', 'uLat', 'uRpx', 'uSun'].forEach(k => U[k] = gl.getUniformLocation(prog, k));
  gl.uniform1i(U.tA, 0); gl.uniform1i(U.tB, 1); gl.uniform1i(U.tC, 2);
  const tex = {}, want = { day: 'img/terre_jour.jpg', night: 'img/terre_nuit.jpg', cloud: 'img/terre_nuages.jpg', moon: 'img/lune_couleur.jpg', relief: 'img/lune_relief.jpg' };
  Object.entries(want).forEach(([k, src]) => {
    const im = new Image(); im.decoding = 'async';
    im.onload = () => {
      const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      tex[k] = t;
    };
    im.src = src;
  });
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  return {
    ready: k => k === 0 ? !!(tex.day && tex.night && tex.cloud) : !!(tex.moon && tex.relief),
    begin() { gl.viewport(0, 0, hgl.width, hgl.height); gl.disable(gl.SCISSOR_TEST); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); },
    draw(k, R, P, t) {
      const d = DPR;
      gl.enable(gl.SCISSOR_TEST);
      gl.scissor(Math.round(Math.max(0, R.x) * d), Math.round(Math.max(0, H - R.y - R.h) * d), Math.round(Math.max(0, R.w) * d), Math.round(Math.max(0, R.h) * d));
      const ts = k === 0 ? [tex.day, tex.night, tex.cloud] : [tex.moon, tex.relief, tex.relief];
      ts.forEach((tt, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, tt); });
      gl.uniform2f(U.uC, P.cx * d, P.cy * d); gl.uniform2f(U.uRes, hgl.width, hgl.height); gl.uniform1f(U.uR, P.rad * d); gl.uniform1f(U.uRpx, P.rad * d);
      gl.uniform1f(U.uKind, k);
      if (k === 0) {        // la Terre vue de la Lune : elle tourne sur elle-même, nuages un peu plus vite
        gl.uniform1f(U.uRot, -t * 0.09 + 1.2); gl.uniform1f(U.uCRot, t * 0.0016); gl.uniform1f(U.uTilt, -0.41); gl.uniform1f(U.uLat, 0.12);
        const s = [-0.62, 0.22, 0.75], l = Math.hypot(...s); gl.uniform3f(U.uSun, s[0] / l, s[1] / l, s[2] / l);
      } else {              // la Lune vue de la Terre : toujours la même face, avec sa libration
        gl.uniform1f(U.uRot, 0.12 * Math.sin(t * 0.11)); gl.uniform1f(U.uCRot, 0); gl.uniform1f(U.uTilt, 0.1 * Math.sin(t * 0.07)); gl.uniform1f(U.uLat, 0.09 * Math.sin(t * 0.083 + 1));
        const s = [0.36, 0.1, 0.93], l = Math.hypot(...s); gl.uniform3f(U.uSun, s[0] / l, s[1] / l, s[2] / l);
      }
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
  };
})();

/* ---------- mise en page */
function layHero(k, R) {      // rendu d'accueil dans une moitié : couvre la moitié, tracker au milieu (ou à 70 % si empilé)
  const fx = R.st ? 0.7 : 0.5;
  const s = Math.max(R.w / FG_W, R.h / FG_H, 2 * fx * R.w / FG_W, 2 * (1 - fx) * R.w / FG_W) * 1.012;
  const dw = FG_W * s, dh = FG_H * s, left = fx * R.w - dw / 2, top = R.h * 1.004 - dh;
  return { left, top, dw, dh, hz: top + FG_HZ * dh };
}
function boxFor(k) {          // image finale (et images du mouvement) à l'écran : couvre l'écran, bas aligné, tracker au centre
  const I = SCN[k].fin, fw = I.w, fh = I.h, bb = I.bbox;
  const cover = Math.max(W / fw, H / fh), sT = W / (0.62 * fw);     // écran étroit : on montre le tiers central de l'image, tracker compris
  const s = Math.max(W / fw, Math.min(cover, sT)), w = fw * s, h = fh * s;
  const ox = clamp(W / 2 - (bb[0] + bb[2]) / 2 * w, W - w, 0);
  return { ox, oy: H - h, w, h };
}
/* La barre de boutons passe sur deux lignes quand la fenêtre est étroite : la fiche et les thèmes commencent toujours dessous. */
const barEl = document.querySelector('.bar');
function mesurerBarre() { BARH = barEl.offsetHeight; appEl.style.setProperty('--barh', BARH + 'px'); }
function resize() {
  DPR = Math.min(window.devicePixelRatio || 1, 2);
  W = sceneEl.clientWidth; H = sceneEl.clientHeight;
  [hcv, hgl, xseq].forEach(c => { c.width = Math.round(W * DPR); c.height = Math.round(H * DPR); });
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  stacked = W < 900;
  mesurerBarre();
  const top = stacked ? BARH : 0, hh = (H - top) / 2;
  RECTS = stacked ? [{ x: 0, y: top, w: W, h: hh, st: 1 }, { x: 0, y: top + hh, w: W, h: hh, st: 1 }] : [{ x: 0, y: 0, w: W / 2, h: H }, { x: W / 2, y: 0, w: W / 2, h: H }];
  BOX = [boxFor(0), boxFor(1)];
  if (K >= 0) layoutDots(true);
  if (NV && NV.vue) NV.vue.redim();
}
window.addEventListener('resize', resize);
new ResizeObserver(() => { mesurerBarre(); if (K >= 0) layoutDots(true); }).observe(barEl);   // les boutons apparaissent en entrant dans un cas

function placeHalf(k, R, textA, LS) {
  const b = HALF[k], L = LS ? { left: LS.left - R.x, top: LS.top - R.y, dw: LS.dw, dh: LS.dh, hz: LS.top - R.y + FG_HZ * LS.dh } : layHero(k, R);
  b.style.left = R.x + 'px'; b.style.top = R.y + 'px'; b.style.width = R.w + 'px'; b.style.height = R.h + 'px';
  const im = FG[k]; im.style.width = L.dw + 'px'; im.style.height = L.dh + 'px';
  im.style.transform = `translate3d(${(L.left - smx * 4).toFixed(1)}px, ${(L.top - smy * 2).toFixed(1)}px, 0)`;
  b.querySelectorAll('.htx').forEach(e => { e.style.opacity = textA; });
  return L;
}
function heroPlanet(k, R, hz) {
  const st = !!R.st, rad = Math.min(R.w * (st ? 0.36 : 0.42), R.h * (st ? 0.42 : 0.4)) * (1 + 0.03 * hs[k]);
  return { cx: R.x + R.w * (st ? 0.36 : 0.5) + smx * 12, cy: hz - rad * 0.5 + smy * 6, rad };
}
function explorePlanet(k, B, hz) {
  const bb = SCN[k].fin.bbox, rad = Math.min(0.36 * H, 0.46 * W);
  return { cx: B.ox + (bb[0] + bb[2]) / 2 * B.w + smx * 10, cy: hz - rad * 0.42 + smy * 5, rad };
}
function explorePlanet0(k) { const a = smx, b = smy; smx = smy = 0; const P = explorePlanet(k, BOX[k], seqHz(k, 99, BOX[k])); smx = a; smy = b; return P; }
function drawSky(c, k, R, hz, t) {
  const g = c.createLinearGradient(0, R.y, 0, hz);
  if (k === 0) { g.addColorStop(0, '#010103'); g.addColorStop(1, '#05060b'); }
  else { g.addColorStop(0, '#040a1c'); g.addColorStop(0.42, '#0f2148'); g.addColorStop(0.78, '#34568a'); g.addColorStop(1, '#8094b2'); }
  c.fillStyle = g; c.fillRect(R.x, R.y, R.w, Math.max(0, hz - R.y) + 2);
  c.fillStyle = k === 0 ? '#05060b' : '#8094b2'; c.fillRect(R.x, hz, R.w, R.y + R.h - hz);
  STARS[k].forEach(s => {
    const sy = R.y + s.y * (hz - R.y); if (sy > hz - 4) return;
    let al = (0.3 + 0.6 * s.d) * (0.7 + 0.3 * Math.sin(t * s.sp + s.p));
    if (k === 1) al *= Math.max(0, 1 - (sy - R.y) / ((hz - R.y) * 0.75)) * 0.85;
    c.fillStyle = `rgba(255,255,255,${al.toFixed(3)})`; c.fillRect(R.x + s.x * R.w + smx * 8 * s.d, sy + smy * 4 * s.d, s.r, s.r);
  });
}
function drawPlanet(c, k, R, P, t) {
  c.save(); c.beginPath(); c.rect(R.x, R.y, R.w, R.h); c.clip();
  const h = c.createRadialGradient(P.cx, P.cy, P.rad * 0.96, P.cx, P.cy, P.rad * (k ? 1.18 : 1.16));
  if (k === 0) { h.addColorStop(0, 'rgba(110,165,255,.55)'); h.addColorStop(0.35, 'rgba(80,140,255,.16)'); h.addColorStop(1, 'rgba(80,140,255,0)'); }
  else { h.addColorStop(0, 'rgba(225,232,255,.22)'); h.addColorStop(1, 'rgba(225,232,255,0)'); }
  c.fillStyle = h; c.beginPath(); c.arc(P.cx, P.cy, P.rad * 1.2, 0, 6.283); c.fill();
  if (PLANET && PLANET.ready(k)) PLANET.draw(k, R, P, t);
  else { c.fillStyle = k ? '#9c9a95' : '#2c5aa0'; c.globalAlpha = PLANET ? 0.25 : 1; c.beginPath(); c.arc(P.cx, P.cy, P.rad, 0, 6.283); c.fill(); c.globalAlpha = 1; }
  c.restore();
}
const lerpR = (a, b, t) => ({ x: lerp(a.x, b.x, t), y: lerp(a.y, b.y, t), w: lerp(a.w, b.w, t), h: lerp(a.h, b.h, t), st: t < 0.5 ? a.st : b.st });
function seqHz(k, i, B) { const s = SCN[k].seq; return B.oy + (s ? s.hz_lens[Math.min(i, s.n - 1)][0] : SCN[k].fin.hz) * B.h; }

/* ---------- boucle d'affichage */
let last = performance.now();
function frame(now) {
  const dt = Math.min(64, now - last); last = now;
  if (NV && NV.vue && NV.etat !== 'charge') { NV.vue.tic(now - (NV.t || now - 16)); NV.t = now; if (NV.plein) { requestAnimationFrame(frame); return; } }     // la 3D couvre tout : inutile de dessiner dessous
  const t = REDUCED ? 30 : now / 1000;
  smx += (mx - smx) * 0.05; smy += (my - smy) * 0.05;
  hs[0] += ((hoverSide === 0 ? 1 : 0) - hs[0]) * 0.1; hs[1] += ((hoverSide === 1 ? 1 : 0) - hs[1]) * 0.1;
  const c = hctx; c.setTransform(DPR, 0, 0, DPR, 0, 0); c.fillStyle = '#04050a'; c.fillRect(0, 0, W, H);
  xctx.setTransform(DPR, 0, 0, DPR, 0, 0); xctx.clearRect(0, 0, W, H);
  if (PLANET) PLANET.begin();
  if (TR) {
    const sq = SCN[TR.k].seq;
    let nu = clamp(TR.u + TR.d * dt, 0, TT);
    // à l'entrée, on attend que les images du mouvement soient chargées avant de faire bouger la caméra (5 s au plus)
    if (TR.d > 0 && sq && SEQ_READY[TR.k] < sq.n && !TR.forced && nu > TA) { nu = Math.min(nu, TA); TR.wait = (TR.wait || 0) + dt; if (TR.wait > 5000) TR.forced = true; }
    TR.u = nu;
    if ((TR.d > 0 && TR.u >= TT) || (TR.d < 0 && TR.u <= 0)) { const done = TR; TR = null; finish(done); }
  }
  if (mode === 'hero' && !TR) {
    RECTS.forEach((R, k) => { const L = placeHalf(k, R, 1); const hz = R.y + L.hz; drawSky(c, k, R, hz, t); drawPlanet(c, k, R, heroPlanet(k, R, hz), t); });
    c.fillStyle = 'rgba(255,255,255,.14)'; if (stacked) c.fillRect(0, RECTS[1].y - 0.5, W, 1); else c.fillRect(W / 2 - 0.5, 0, 1, H);
  } else {
    const k = TR ? TR.k : K, u = TR ? TR.u : TT, o = 1 - k;
    const a = ease(clamp(u / TA)), bl = clamp((u - TA) / TB), b = ease(bl), cc = clamp((u - TA - TB) / TC);
    const FULL = { x: 0, y: 0, w: W, h: H, st: 0 }, B = BOX[k];
    // l'autre moitié glisse hors de l'écran
    if (a < 1) {
      const R0 = RECTS[o], off = stacked ? { x: 0, y: (o === 0 ? -1 : 1) * R0.h * a } : { x: (o === 0 ? -1 : 1) * R0.w * a, y: 0 };
      const R = { x: R0.x + off.x, y: R0.y + off.y, w: R0.w, h: R0.h, st: R0.st };
      const L = placeHalf(o, R, 1 - a); const hz = R.y + L.hz; drawSky(c, o, R, hz, t); drawPlanet(c, o, R, heroPlanet(o, R, hz), t);
      HALF[o].style.visibility = 'visible';
    } else HALF[o].style.visibility = 'hidden';
    const R = lerpR(RECTS[k], FULL, a);
    const sq = SCN[k].seq, n = sq ? sq.n : 1, haveSeq = !!sq && SEQ_READY[k] >= sq.n, fi = Math.round(bl * (n - 1));
    // image d'accueil : glisse de sa place dans la moitié jusqu'à la place de la 1re image du mouvement (même champ, même horizon)
    const R0 = RECTS[k], L0 = layHero(k, R0), dw1 = B.h * FG_W / FG_H;
    const LS = { left: lerp(L0.left + R0.x, B.ox + B.w / 2 - dw1 / 2, a), top: lerp(L0.top + R0.y, B.oy, a), dw: lerp(L0.dw, dw1, a), dh: lerp(L0.dh, B.h, a) };
    placeHalf(k, R, 1 - clamp(a / 0.45), LS);
    const hzH = LS.top + FG_HZ * LS.dh, hz = u < TA ? hzH : (haveSeq ? seqHz(k, fi, B) : hzH);
    drawSky(c, k, R, hz, t);
    const PH = heroPlanet(k, FULL, B.oy + FG_HZ * B.h), PX = explorePlanet(k, B, seqHz(k, n - 1, B));
    const P = u < TA ? heroPlanet(k, R, hzH) : { cx: lerp(PH.cx, PX.cx, b), cy: lerp(PH.cy, PX.cy, b), rad: lerp(PH.rad, PX.rad, b) };
    drawPlanet(c, k, R, P, t);
    // fondus : rendu d'accueil -> images du mouvement -> image finale nette
    const finA = FIN[k].complete && FIN[k].naturalWidth ? cc : 0;
    const seqA = haveSeq ? clamp((a - 0.3) / 0.6) : 0;
    FG[k].classList.add('now'); FG[k].style.opacity = haveSeq ? 1 - seqA : 1 - finA;
    const im = haveSeq ? SEQ[k][fi] : null;
    if (im && seqA > 0) { xctx.save(); xctx.beginPath(); xctx.rect(R.x, R.y, R.w, R.h); xctx.clip(); xctx.globalAlpha = seqA; xctx.drawImage(im, B.ox, B.oy, B.w, B.h); xctx.restore(); }
    xfin.style.opacity = finA;
    if (finA > 0) { if (xfin.dataset.k !== String(k)) { xfin.src = FIN[k].src; xfin.dataset.k = k; } xfin.style.width = B.w + 'px'; xfin.style.height = B.h + 'px'; xfin.style.transform = `translate3d(${B.ox}px, ${B.oy}px, 0)`; }
    $('hcred').style.opacity = 1 - a;
    drawDots(cc);
  }
  requestAnimationFrame(frame);
}

/* ---------- entrée, sortie, changement de cas */
function enter(k, then) {
  if (TR) return;
  loadSeq(k); loadFin(k);
  K = k; mode = 'trans'; buildDots(k);
  document.querySelectorAll('.htx').forEach(e => { e.style.animation = 'none'; });   // l'animation d'arrivée ne doit plus imposer son opacité
  HALF.forEach(b => b.disabled = true);
  TR = { k, d: 1, u: 0, then };
  setClean(false); $('bHide').hidden = false; $('bNav').hidden = !NAV_OK;
  $('bHome').hidden = false; $('bOther').hidden = false; $('bOther').textContent = (k ? '⇄ Cas lunaire' : '⇄ Cas terrestre');
  closeSheet();
}
function leave(then) {
  if (NV) { quitterNav(() => leave(then)); return; }
  if (TR || mode !== 'explore') return;
  closeSheet(); openTheme(-1);
  HALF.forEach(b => { b.style.visibility = 'visible'; });
  mode = 'trans'; TR = { k: K, d: -1, u: TT, then };
  $('xhint').classList.remove('on');
}
function finish(done) {
  if (done.d > 0) {
    mode = 'explore';
    HALF.forEach(b => { b.style.visibility = 'hidden'; b.tabIndex = -1; });
    $('xhint').textContent = nb((stacked ? 'Touche un thème, puis une question.' : "Choisis un thème, puis clique sur une question pour lire la réponse.") + (NAV_OK ? ' « Naviguer » : tourner autour du tracker en 3D.' : ''));
    $('xhint').classList.toggle('on', !hintSeen);
    if (done.then) done.then();
  } else {
    mode = 'hero'; K = -1; xui.innerHTML = ''; svg.innerHTML = ''; DOTS = [];
    HALF.forEach((b, i) => { b.style.visibility = 'visible'; b.disabled = false; b.tabIndex = 0; FG[i].style.opacity = ''; });
    xfin.style.opacity = 0; $('hcred').style.opacity = 1;
    $('bHome').hidden = true; $('bOther').hidden = true; $('bHide').hidden = true; $('bNav').hidden = true; setClean(false);
    if (done.then) done.then();
  }
}
function setClean(on) {
  appEl.classList.toggle('clean', on);
  const b = $('bHide'); b.setAttribute('aria-pressed', String(on));
  $('bHideT').textContent = on ? 'Afficher' : 'Masquer';
}

/* ---------- navigation 3D (nav/nav.js) : la scène des images en temps réel, au départ exactement au même cadrage */
const NAV_OK = (() => { try { const g = document.createElement('canvas').getContext('webgl2'); if (!g) return false; const x = g.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); return true; } catch (e) { return false; } })();
const NAV_PETIT = Math.min(screen.width, screen.height) < 700 || (navigator.deviceMemory || 8) < 4;      // téléphone : textures et herbe allégées
let NV = null, navJS = null;
function chargerNavJS() {
  return navJS = navJS || new Promise((ok, non) => { const s = document.createElement('script'); s.src = 'nav/nav.js'; s.onload = ok; s.onerror = () => { navJS = null; s.remove(); non(new Error('nav.js')); }; document.head.appendChild(s); });
}
async function naviguer() {
  if (mode !== 'explore' || TR || NV) return;
  const k = K, me = NV = { k, etat: 'charge', plein: false }, barre = $('nload'), pc = $('npc');
  const suivi = p => { pc.textContent = Math.round(p * 100) + ' %'; barre.style.setProperty('--p', (p * 100).toFixed(1) + '%'); };
  closeSheet(); openTheme(-1); setClean(false); $('xhint').classList.remove('on'); suivi(0); barre.hidden = false; boutonNav(); appEl.classList.add('en3d');
  const c = document.createElement('canvas'); c.id = 'nav3d'; c.tabIndex = 0; c.setAttribute('role', 'application'); c.setAttribute('aria-label', NAMES[k] + ' en 3D : flèches pour tourner, plus et moins pour zoomer, Page précédente et Page suivante pour monter et descendre, Échap pour revenir aux questions');
  $('npad').before(c); me.c = c;
  try {
    await chargerNavJS(); if (NV !== me) return;
    const vue = new NAV3D.Navigation(c, { k, base: 'nav/', img: 'img/', petit: NAV_PETIT, calme: REDUCED, tailles: { lun: 3.3e6, ter: 5.0e6 }, taille: () => ({ W, H, dpr: DPR, boite: BOX[k], astre: explorePlanet0(k), marge: document.querySelector('.bar').offsetHeight }),
      geste: () => $('xhint').classList.remove('on'), auto: on => document.querySelector('#npad [data-a=tour]').setAttribute('aria-pressed', String(on)), perdu: () => { if (NV === me) fermerNav("La carte graphique a coupé la scène 3D. Touche « Naviguer » pour la rouvrir."); } });
    me.brut = vue; await vue.charger(suivi); if (NV !== me) { vue.fermer(); return; }
    me.vue = vue; me.etat = 'ouvre'; barre.hidden = true;
  } catch (e) {
    if (NV === me) { console.warn('navigation 3D', e); fermerNav(/WebGL|programme/.test(String(e)) ? "La scène 3D ne peut pas s'ouvrir sur cet appareil." : "La scène 3D n'a pas pu se charger. Vérifie la connexion, puis touche « Naviguer » à nouveau."); }
    return;
  }
  requestAnimationFrame(() => requestAnimationFrame(() => {
    if (NV !== me) return; c.classList.add('on'); c.focus({ preventScroll: true }); $('npad').hidden = false; void $('npad').offsetWidth; $('npad').classList.add('on');
    setTimeout(() => { if (NV !== me || me.etat !== 'ouvre') return; me.etat = 'ouvert'; me.plein = true; me.vue.partir(); }, REDUCED ? 0 : 720);
    const h = $('xhint'), doigt = window.matchMedia && matchMedia('(pointer: coarse)').matches; h.textContent = doigt ? 'Un doigt pour tourner. Deux doigts pour zoomer, monter ou descendre.' : "Glisse pour tourner. Molette pour zoomer. Clic droit et glisse pour monter ou descendre. Double-clic pour t'approcher d'une pièce.";
    h.classList.add('on'); setTimeout(() => { if (NV === me) h.classList.remove('on'); }, 9000);
  }));
}
function boutonNav() { const on = !!NV, b = $('bNav'); $('bNavT').textContent = on ? 'Retour aux questions' : 'Naviguer'; b.setAttribute('aria-pressed', String(on)); $('bHide').hidden = on || K < 0; xui.inert = on; }
function fermerNav(message) {        // range tout et rend la page aux questions
  const n = NV; NV = null; if (!n) return; const avait = n.c && document.activeElement === n.c; appEl.classList.remove('en3d'); $('nload').hidden = true; const p = $('npad'); p.classList.remove('on'); p.hidden = true; p.querySelector('[data-a=tour]').setAttribute('aria-pressed', 'false'); boutonNav();
  if (n.vue || n.brut) (n.vue || n.brut).fermer(); else if (n.c) n.c.remove(); if (avait) $('bNav').focus({ preventScroll: true }); const h = $('xhint'); h.classList.remove('on'); if (message) { h.textContent = nb(message); h.classList.add('on'); setTimeout(() => h.classList.remove('on'), 7000); }
}
function quitterNav(then) {
  const n = NV; if (!n) { if (then) then(); return; } if (n.etat === 'sort') return;
  if (!n.vue) { fermerNav(); if (then) then(); return; }
  n.etat = 'sort'; $('xhint').classList.remove('on'); $('npad').classList.remove('on');
  n.vue.retour().then(() => { if (NV !== n) return; n.plein = false; requestAnimationFrame(() => { n.c.classList.remove('on'); appEl.classList.remove('en3d'); setTimeout(() => { if (NV === n) fermerNav(); if (then) then(); }, REDUCED ? 0 : 520); }); });
}
$('bNav').onclick = () => NV ? quitterNav() : naviguer();
$('npad').querySelectorAll('button').forEach(b => {
  const a = b.dataset.a, tenu = a !== 'tour' && a !== 'ensemble', go = on => { if (NV && NV.vue) NV.vue.action(a, on); };
  if (!tenu) { b.onclick = () => go(true); return; }
  b.addEventListener('pointerdown', e => { e.preventDefault(); try { b.setPointerCapture(e.pointerId); } catch (x) {} go(true); }); ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(n => b.addEventListener(n, () => go(false)));
  b.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(true); } }); b.addEventListener('keyup', () => go(false)); b.addEventListener('blur', () => go(false)); b.addEventListener('contextmenu', e => e.preventDefault());
});
const NAV_KEYS = { ArrowLeft: 'gauche', ArrowRight: 'droite', ArrowUp: 'haut', ArrowDown: 'bas', '+': 'plus', '=': 'plus', '-': 'moins', PageUp: 'monter', PageDown: 'descendre', Home: 'ensemble' };
document.addEventListener('keydown', e => { const a = NAV_KEYS[e.key]; if (!a || !NV || !NV.vue || e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|TEXTAREA)$/.test((document.activeElement || {}).tagName || '')) return; e.preventDefault(); if (!e.repeat) NV.vue.action(a, true); });
document.addEventListener('keyup', e => { const a = NAV_KEYS[e.key]; if (a && a !== 'ensemble' && NV && NV.vue) NV.vue.action(a, false); });
window.addEventListener('blur', () => { if (NV && NV.vue) NV.vue.tenu = {}; });

$('bHide').onclick = () => setClean(!appEl.classList.contains('clean'));
$('bHome').onclick = () => leave();
$('bOther').onclick = () => { const k = 1 - K; leave(() => enter(k)); };

/* ---------- points : thèmes de part et d'autre du tracker, questions sous le thème ouvert */
let DOTS = [], OPEN = -1, SEL = null, hintSeen = false, INWARD = false;
function buildDots(k) {
  xui.innerHTML = ''; svg.innerHTML = ''; DOTS = []; OPEN = -1; SEL = null;
  const cats = DATA[k].cats, an = SCN[k].fin.anchors;
  // côté : moitié des thèmes à gauche, moitié à droite, d'après la position de leur pièce ; puis triés de haut en bas
  const order = cats.map((c, i) => i).sort((i, j) => ((an[i] || [0.5])[0] - (an[j] || [0.5])[0]) || i - j);
  const nl = Math.ceil(cats.length / 2);
  order.forEach((ci, r) => {
    const side = r < nl ? -1 : 1;
    const el = document.createElement('button');
    el.className = `dot ${CK[k]}-k ${side < 0 ? 'l' : 'r'}`;
    el.innerHTML = `<span class="c"></span><span class="t">${esc(cats[ci][0])}</span>`;
    el.setAttribute('aria-expanded', 'false');
    el.onclick = () => { hintSeen = true; $('xhint').classList.remove('on'); openTheme(OPEN === ci ? -1 : ci); };
    el.addEventListener('pointerenter', () => { D.hov = true; }); el.addEventListener('pointerleave', () => { D.hov = false; });
    xui.appendChild(el);
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    line.setAttribute('fill', 'none'); svg.appendChild(line);
    const pin = document.createElementNS('http://www.w3.org/2000/svg', 'circle'); pin.setAttribute('r', 4); svg.appendChild(pin);
    const D = { type: 'cat', ci, side, el, line, pin, x: 0, y: 0, tx: 0, ty: 0, a: 0, ta: 1, init: false };
    DOTS.push(D);
  });
  DOTS.forEach(D => D.sideList = DOTS.filter(E => E.type === 'cat' && E.side === D.side).sort((p, q) => ((an[p.ci] || [0, 0.5])[1] - (an[q.ci] || [0, 0.5])[1])));
  layoutDots(true);
}
function anchorXY(k, ci) {
  const a = SCN[k].fin.anchors[ci] || [(SCN[k].fin.bbox[0] + SCN[k].fin.bbox[2]) / 2, 0.5], B = BOX[k];
  return [B.ox + a[0] * B.w, B.oy + a[1] * B.h];
}
function layoutDots(snap) {
  if (K < 0) return;
  const k = K, B = BOX[k], bb = SCN[k].fin.bbox;
  // colonnes : de part et d'autre des pièces visées (pas des pieds du trépied, très écartés)
  const cxF = (bb[0] + bb[2]) / 2, cxS = B.ox + cxF * B.w;
  const dev = Math.max(0, ...SCN[k].fin.anchors.filter(Boolean).map(a => Math.abs(a[0] - cxF))) * B.w;
  const half = Math.max(0.2 * W, dev + 0.05 * B.w), tl = cxS - half, tr = cxS + half;
  const outward = tl > 280 && W - tr > 280;          // place pour les étiquettes de chaque côté du tracker
  INWARD = !outward;
  const lw = outward ? Math.min(260, tl - 40) : Math.min(170, W * 0.42);
  xui.style.setProperty('--lw', lw + 'px');
  const y0 = BARH + 24, y1 = H - (stacked ? 64 : 70);
  [-1, 1].forEach(side => {
    const list = DOTS.filter(D => D.type === 'cat' && D.side === side);
    if (!list.length) return;
    const sorted = list[0].sideList;
    const rows = [];
    sorted.forEach(D => { rows.push({ D, h: 1 }); if (OPEN === D.ci) DOTS.filter(Q => Q.type === 'q' && Q.ci === D.ci).forEach(Q => rows.push({ D: Q, h: 0.72 })); });
    const unit = Math.min(stacked ? 54 : 62, (y1 - y0) / rows.reduce((s, r) => s + r.h, 0));
    const tot = rows.reduce((s, r) => s + r.h, 0) * unit;
    let y = clamp((y0 + y1) / 2 - tot / 2, y0, Math.max(y0, y1 - tot)) + unit * 0.5 + (INWARD && side > 0 && OPEN < 0 ? unit * 0.5 : 0);   // sur téléphone : colonnes décalées d'une demi-ligne
    const xc = outward ? (side < 0 ? tl : tr) : (side < 0 ? 18 : W - 18);
    rows.forEach(r => {
      const D = r.D, inward = !outward;
      D.el.classList.toggle('l', inward ? side > 0 : side < 0); D.el.classList.toggle('r', inward ? side < 0 : side > 0);
      D.tx = D.type === 'q' ? xc + (inward ? -side : side) * 22 : xc; D.ty = y;
      if (snap && D.init) { D.x = D.tx; D.y = D.ty; }
      y += r.h * unit;
    });
  });
}
function openTheme(ci) {
  const k = K, prevOpen = OPEN;
  DOTS = DOTS.filter(D => { if (D.type === 'q') { D.el.remove(); D.stem.remove(); return false; } return true; });
  OPEN = ci;
  if (ci >= 0) { hintSeen = true; $('xhint').classList.remove('on'); }
  DOTS.forEach(D => { if (D.type === 'cat') { D.el.classList.toggle('open', D.ci === ci); D.el.setAttribute('aria-expanded', String(D.ci === ci)); } });
  if (ci >= 0) {
    const T = DOTS.find(D => D.type === 'cat' && D.ci === ci);
    let ref = T.el;                                   // questions dans l'ordre, juste après leur thème (ordre de tabulation)
    DATA[k].cats[ci][1].forEach((leaf, li) => {
      const el = document.createElement('button');
      el.className = `dot q ${CK[k]}-k`;
      el.innerHTML = `<span class="c"></span><span class="t">${esc(leaf[0])}</span>`;
      el.title = leaf[1];
      el.onclick = () => (SEL && SEL.ci === ci && SEL.li === li) ? closeSheet() : select(ci, li);
      ref.after(el); ref = el;
      const stem = document.createElementNS('http://www.w3.org/2000/svg', 'path'); stem.setAttribute('fill', 'none'); svg.appendChild(stem);
      DOTS.push({ type: 'q', ci, li, side: T.side, el, stem, x: T.x, y: T.y, tx: T.x, ty: T.y, a: 0, ta: 1, init: true, delay: li * 35 });
    });
  }
  if (SEL && SEL.ci !== ci) closeSheet();
  layoutDots(false);
  markSel();
}
function drawDots(cc) {
  if (K < 0) return;
  const k = K, any = OPEN >= 0, col = k ? '#4fe0b5' : '#8db4ff';
  const catN = DOTS.filter(D => D.type === 'cat').length;
  DOTS.forEach((D, i) => {
    const [ax, ay] = anchorXY(k, D.ci);
    if (D.type === 'cat') {
      if (!D.init) { D.x = D.tx; D.y = D.ty; D.init = true; }
      D.x += (D.tx - D.x) * 0.2; D.y += (D.ty - D.y) * 0.2;
      const r = DOTS.indexOf(D), f = ease(clamp((cc - r * 0.035) / Math.max(0.3, 1 - 0.035 * catN)));
      const x = lerp(ax, D.x, f), y = lerp(ay, D.y, f);
      setPos(D, x, y, f);
      const dim = any && D.ci !== OPEN ? 0.32 : 1, hot = D.hov || D.ci === OPEN;
      const cx1 = x + (ax - x) * 0.5;
      D.line.setAttribute('d', `M${x.toFixed(1)},${y.toFixed(1)} C${cx1.toFixed(1)},${y.toFixed(1)} ${cx1.toFixed(1)},${ay.toFixed(1)} ${ax.toFixed(1)},${ay.toFixed(1)}`);
      D.line.setAttribute('stroke', hot ? '#ffffff' : 'rgba(255,255,255,.75)'); D.line.setAttribute('stroke-width', hot ? 1.8 : 1.1);
      D.line.style.opacity = (f * dim * (hot ? 1 : 0.8)).toFixed(3);
      D.pin.setAttribute('cx', ax.toFixed(1)); D.pin.setAttribute('cy', ay.toFixed(1));
      D.pin.setAttribute('fill', hot ? col : 'rgba(255,255,255,.9)'); D.pin.setAttribute('stroke', 'rgba(0,0,0,.5)'); D.pin.setAttribute('stroke-width', 1.2);
      D.pin.setAttribute('r', hot ? 5.5 + Math.sin(performance.now() / 260) * 1.2 : 3.6);
      D.pin.style.opacity = (f * dim).toFixed(3);
      const openSide = any ? (DOTS.find(E => E.type === 'cat' && E.ci === OPEN) || {}).side : 0;
      D.el.style.opacity = (f * (any && D.ci !== OPEN ? (INWARD && D.side !== openSide ? 0.14 : 0.55) : 1)).toFixed(3);
    } else {
      const T = DOTS.find(E => E.type === 'cat' && E.ci === D.ci);
      if (D.delay > 0) { D.delay -= 16; D.x = T.x; D.y = T.y; }
      else { D.x += (D.tx - D.x) * 0.22; D.y += (D.ty - D.y) * 0.22; D.a += (1 - D.a) * 0.2; }
      setPos(D, D.x, D.y, cc);
      D.el.style.opacity = (D.a * cc).toFixed(3);
      const tx = T.x, ty = T.y;
      D.stem.setAttribute('d', `M${tx.toFixed(1)},${ty.toFixed(1)} C${tx.toFixed(1)},${(ty + (D.y - ty) * 0.6).toFixed(1)} ${(tx + (D.x - tx) * 0.3).toFixed(1)},${D.y.toFixed(1)} ${D.x.toFixed(1)},${D.y.toFixed(1)}`);
      D.stem.setAttribute('stroke', 'rgba(255,255,255,.5)'); D.stem.setAttribute('stroke-width', 1); D.stem.style.opacity = (D.a * cc).toFixed(3);
    }
  });
}
function setPos(D, x, y, f) {
  const left = D.el.classList.contains('l');
  // le centre du rond tombe exactement sur (x, y) : le rond mesure 18 px (thème) ou 12 px (question)
  const half = D.type === 'q' ? 6 : 9;
  D.el.style.transform = `translate3d(${(left ? x + half : x - half).toFixed(1)}px, ${y.toFixed(1)}px, 0) translate(${left ? '-100%' : '0'}, -50%) scale(${(0.6 + 0.4 * f).toFixed(3)})`;
  D.el.style.transformOrigin = left ? 'right center' : 'left center';
  D.el.style.pointerEvents = f > 0.6 ? 'auto' : 'none';
}

/* ---------- fiche de réponse */
function select(ci, li) {
  const k = K, cat = DATA[k].cats[ci], leaf = cat[1][li];
  SEL = { ci, li };
  const T = DOTS.find(D => D.type === 'cat' && D.ci === ci);
  const sh = $('sheet'); sh.hidden = false;
  sh.classList.toggle('left', T && T.side > 0);
  sh.style.animation = 'none'; void sh.offsetWidth; sh.style.animation = '';
  $('crumb').innerHTML = `<i style="background:var(--${CK[k]})"></i><span>${esc(NAMES[k])} › ${esc(cat[0])}</span>`;
  $('sq').textContent = nb(leaf[1]);
  $('sa').innerHTML = leaf[2].split('\n').map(p => `<p>${esc(nb(p))}</p>`).join('');
  $('ss').textContent = 'Source : ' + leaf[3];
  const n = cat[1].length, pv = $('prevQ'), nx = $('nextQ');
  pv.disabled = li === 0; nx.disabled = li === n - 1;
  pv.textContent = li > 0 ? '‹ ' + cat[1][li - 1][0] : '‹';
  nx.textContent = li < n - 1 ? cat[1][li + 1][0] + ' ›' : '›';
  pv.onclick = () => li > 0 && select(ci, li - 1);
  nx.onclick = () => li < n - 1 && select(ci, li + 1);
  markSel();
}
function markSel() { DOTS.forEach(D => { if (D.type === 'q') D.el.classList.toggle('sel', !!SEL && D.ci === SEL.ci && D.li === SEL.li); }); }
function closeSheet() { SEL = null; $('sheet').hidden = true; markSel(); }
$('cl').onclick = closeSheet;
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  $('res').hidden = true;
  if (NV) { quitterNav(); return; }
  if (appEl.classList.contains('clean')) { setClean(false); return; }
  if (SEL) closeSheet(); else if (OPEN >= 0) openTheme(-1); else if (mode === 'explore') leave();
});

/* ---------- recherche : ouvre le bon cas, le thème et la question */
const qi = $('q'), res = $('res');
function norm(s) { return s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
const INDEX = [];
DATA.forEach((r, k) => r.cats.forEach((c, ci) => c[1].forEach((l, li) => INDEX.push({ k, ci, li, l, c, t: norm(l[0] + ' ' + l[1] + ' ' + l[2]) }))));
function goTo(k, ci, li) {
  const show = () => { setClean(false); openTheme(ci); select(ci, li); };
  if (TR) return;
  if (NV) { quitterNav(() => goTo(k, ci, li)); return; }
  if (mode === 'hero') enter(k, show);
  else if (K !== k) leave(() => enter(k, show));
  else show();
}
qi.addEventListener('input', () => {
  const terms = norm(qi.value).split(/\s+/).filter(t => t.length > 1);
  if (!terms.length) { res.hidden = true; return; }
  const m = INDEX.filter(o => terms.every(t => o.t.includes(t)));
  res.innerHTML = m.length ? m.slice(0, 8).map((o, i) => `<button class="res" data-i="${INDEX.indexOf(o)}">${esc(o.l[1])}<span>${esc(NAMES[o.k])} › ${esc(o.c[0])}</span></button>`).join('')
    : '<div class="res" style="cursor:default;color:var(--muted)">Aucune question ne correspond.</div>';
  res.hidden = false;
  res.querySelectorAll('button.res').forEach(b => b.onclick = () => { const o = INDEX[+b.dataset.i]; res.hidden = true; qi.blur(); goTo(o.k, o.ci, o.li); });
});
qi.addEventListener('keydown', e => { if (e.key === 'Enter') { const b = res.querySelector('button.res'); if (b) b.click(); } });
qi.addEventListener('blur', () => setTimeout(() => { res.hidden = true; }, 200));
qi.addEventListener('focus', () => { if (qi.value && res.innerHTML) res.hidden = false; });
$('bPres').onclick = e => { const on = !appEl.classList.contains('pres'); appEl.classList.toggle('pres', on); e.currentTarget.setAttribute('aria-pressed', on); };

resize();
requestAnimationFrame(frame);
