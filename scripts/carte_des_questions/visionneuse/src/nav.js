// Navigation 3D de la carte des questions : la scène des images, en temps réel (WebGL 2).
import { inflateSync } from 'fflate';
import { MeshoptDecoder } from '../node_modules/meshoptimizer/meshopt_decoder_reference.js';
import { add, sub, mul, norm, cross, dot, len, clamp, lerp, lisse, mulM, vueM, programme, pose, tampon, texture } from './gl.js';
import * as N from './nuancier.js';
import * as H from './nature.js';
import { Camera } from './camera.js';

const b64 = s => {
  const t = atob(s),
    a = new Uint8Array(t.length);
  for (let i = 0; i < t.length; i++) a[i] = t.charCodeAt(i);
  return a;
};
function deplier(f) {
  // un tableau de la fiche -> octets
  const z = inflateSync(b64(f.d));
  f.d = null;
  if (f.mode === 'v') {
    const o = new Uint8Array(f.n * f.pas);
    MeshoptDecoder.decodeVertexBuffer(o, f.n, f.pas, z);
    return o;
  }
  if (f.mode === 'i') {
    const o = new Uint8Array(f.n * 4);
    MeshoptDecoder.decodeIndexBuffer(o, f.n, 4, z);
    return o;
  }
  if (f.mode === 'o') {
    let p = 0;
    for (let i = 0; i < z.length; i++) {
      p = (p + z[i]) & 255;
      z[i] = p;
    }
    return z;
  }
  if (f.mode === 'd2') {
    const m = z.length / 2,
      o = new Int16Array(m);
    let p = 0;
    for (let i = 0; i < m; i++) {
      p = (p + (z[i] | (z[i + m] << 8))) & 0xffff;
      o[i] = p;
    }
    return o;
  }
  if (f.mode === 'b2' || f.mode === 'b8') {
    const c = f.mode === 'b8' ? 8 : 3,
      m = z.length / 2,
      o = new Int16Array(m);
    let i = 0;
    for (let k = 0; k < c; k++) {
      let p = 0;
      for (let j = k; j < m; j += c) {
        p = (p + (z[i] | (z[i + m] << 8))) & 0xffff;
        o[j] = p;
        i++;
      }
    }
    return o;
  }
  return z;
}
async function lireJSON(url, suivi) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(url + ' : ' + r.status);
  if (!r.body || !r.body.getReader) {
    const t = await r.text();
    suivi(t.length);
    return JSON.parse(t);
  }
  const l = r.body.getReader(),
    D = new TextDecoder(),
    m = [];
  for (;;) {
    const { done, value } = await l.read();
    if (done) break;
    suivi(value.length);
    m.push(D.decode(value, { stream: true }));
  }
  return JSON.parse(m.join(''));
}
const image = url =>
  new Promise((ok, non) => {
    const i = new Image();
    i.decoding = 'async';
    i.onload = () => (i.decode ? i.decode().catch(() => {}) : Promise.resolve()).then(() => ok(i));
    i.onerror = () => non(new Error('image ' + url));
    i.src = url;
  });
function hasard(a) {
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const hex = s => [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16) / 255);
const POIDS = { json: 1, solA: 0.35, solB: 0.35, pano: 0.6, det: 0.03, cel: 0.05 };

export class Vue3D {
  constructor(canvas, o) {
    this.c = canvas;
    this.o = o;
    this.k = o.k;
    this.LUN = o.k === 0;
    this.base = o.base || 'nav/';
    const gl = (this.gl = canvas.getContext('webgl2', {
      antialias: o.antialias !== false,
      alpha: false,
      depth: true,
      stencil: false,
      powerPreference: 'high-performance',
      preserveDrawingBuffer: !!o.essai,
    }));
    if (!gl) throw new Error('WebGL 2 absent');
    this.petit = !!o.petit;
    this.msaa = gl.getContextAttributes().antialias;
    this.t0 = performance.now();
    this.q = { dpr: 1, herbe: o.petit ? 0.6 : 1, vent: 1 };
    this.temps = [];
    canvas.addEventListener('webglcontextlost', e => {
      e.preventDefault();
      this.mort = true;
      o.perdu && o.perdu();
    });
  }
  async charger(suivi) {
    const gl = this.gl,
      k = this.LUN ? 'lun' : 'ter',
      T = (this.o.tailles || {})[k] || 4.6e6,
      faits = { json: 0 };
    const tot = Object.values(POIDS).reduce((a, b) => a + b, 0);
    const dit = () => suivi && suivi(clamp((Object.entries(faits).reduce((s, [n, v]) => s + POIDS[n] * v, 0) / tot) * 0.92));
    let lu = 0;
    const img = (n, f) =>
      image(this.base + f).then(i => {
        faits[n] = (faits[n] || 0) + (n === 'pano' ? 1 / 3 : 1);
        dit();
        return i;
      });
    // programmes d'abord : leur compilation avance pendant le téléchargement
    const P = (this.P = {
      trk: programme(gl, N.TRK_VS, N.TRK_FS),
      sol: programme(gl, N.SOL_VS, N.SOL_FS),
      fond: programme(gl, N.SOL_VS, N.FOND_FS),
      ciel: programme(gl, N.PLEIN_V, N.CIEL_FS),
      eto: programme(gl, N.ETOILES_VS, N.ETOILES_FS),
      omb: programme(gl, N.OMBRE_VS, N.OMBRE_FS),
      roc: programme(gl, H.ROC_VS, H.ROC_FS),
    });
    if (!this.LUN) P.hb = programme(gl, H.HERBE_VS, H.HERBE_FS);
    const [F, solA, solB, p0, p1, p2, det, cel, ...astres] = await Promise.all([
      lireJSON(`${this.base}${k}.json`, n => {
        lu += n;
        faits.json = Math.min(1, lu / T);
        dit();
      }),
      img('solA', `${k}_solA.webp`),
      img('solB', `${k}_solB.webp`),
      img('pano', `${k}_pano_0.webp`),
      img('pano', `${k}_pano_1.webp`),
      img('pano', `${k}_pano_2.webp`),
      img('det', `${k}_grain.webp`),
      img('cel', 'cellules.webp'),
      ...(this.LUN ? ['terre_jour', 'terre_nuit', 'terre_nuages'] : ['lune_couleur', 'lune_relief']).map(n =>
        image(`${this.o.img || 'img/'}${n}.jpg`),
      ),
    ]);
    this.F = F;
    const pause = () => new Promise(r => setTimeout(r, 0));
    await pause();
    const fx = F.flux,
      D = (this.D = {});
    for (const n of ['som', 'tri', 'dist', 'hp', 'hl', 'lut', 'roc_v', 'roc_f', 'roc_i', 'cielr', 'hb_l', 'hb_t', 'hb_i', 'hb_d'])
      if (fx[n]) {
        D[n] = deplier(fx[n]);
        await pause();
      }
    suivi && suivi(0.95);
    this.relief();
    this.geometrie();
    await pause();
    this.textures({ solA, solB, p: [p0, p1, p2], det, cel, astres });
    await pause();
    for (const n in P) P[n].fini(gl);
    this.lumiere();
    suivi && suivi(1);
    const c = F.cam,
      B = F.boite;
    this.cam = new Camera({
      depart: { az: c.az, h: c.h, d: c.d },
      vue: this.o.vue || { az: c.az + 0.12, el: 0.095, d: Math.max(c.d * 1.35, B[1][2] * 2.35), z: B[1][2] * 0.52 },
      sol: (x, y) => this.hauteur(x, y),
      dist: p => this.distance(p),
      boite: B,
    });
    this.cadre = 0;
    this.cadreBut = 0;
    return this;
  }
  /* ---------- relief et volume de distance */
  relief() {
    const F = this.F,
      D = this.D,
      n = F.hp.n,
      L = F.hp.L,
      hp = D.hp,
      R = F.hl.r.map(Math.log),
      nr = R.length,
      nt = F.hl.n,
      hl = D.hl;
    this.hauteur = (x, y) => {
      const r = Math.hypot(x, y);
      let a = 0,
        b = 0;
      if (r < 12) {
        const u = clamp(((x / L + 1) / 2) * n - 0.5, 0, n - 1.001),
          v = clamp(((y / L + 1) / 2) * n - 0.5, 0, n - 1.001),
          i = u | 0,
          j = v | 0,
          fu = u - i,
          fv = v - j,
          q = j * n + i;
        a = ((hp[q] * (1 - fu) + hp[q + 1] * fu) * (1 - fv) + (hp[q + n] * (1 - fu) + hp[q + n + 1] * fu) * fv) / 20000;
        if (r < 9) return a;
      }
      const l = Math.log(Math.max(r, 8));
      let i = Math.min(nr - 2, Math.max(0, Math.floor(((l - R[0]) / (R[nr - 1] - R[0])) * (nr - 1))));
      const f = clamp((l - R[i]) / (R[i + 1] - R[i]));
      let t = (Math.atan2(y, x) / (2 * Math.PI)) * nt;
      if (t < 0) t += nt;
      const j = Math.floor(t) % nt,
        g = t - Math.floor(t),
        j2 = (j + 1) % nt;
      b =
        ((hl[i * nt + j] * (1 - g) + hl[i * nt + j2] * g) * (1 - f) +
          (hl[(i + 1) * nt + j] * (1 - g) + hl[(i + 1) * nt + j2] * g) * f) /
        500;
      return r < 12 ? lerp(a, b, lisse(9, 12, r)) : b;
    };
    const G = F.dist,
      v = D.dist,
      [nx, ny, nz] = G.dim;
    this.distance = p => {
      const q = [0, 1, 2].map(i => (p[i] - G.o[i]) / G.h),
        c = [clamp(q[0], 0, nx - 1.001), clamp(q[1], 0, ny - 1.001), clamp(q[2], 0, nz - 1.001)],
        d = Math.hypot(q[0] - c[0], q[1] - c[1], q[2] - c[2]) * G.h;
      if (d > 0.001) return d + 0.165;
      const i = c[0] | 0,
        j = c[1] | 0,
        k = c[2] | 0,
        x = c[0] - i,
        y = c[1] - j,
        z = c[2] - k,
        a = (k * ny + j) * nx + i,
        b = a + nx,
        e = a + nx * ny,
        g = e + nx;
      return (
        (((v[a] * (1 - x) + v[a + 1] * x) * (1 - y) + (v[b] * (1 - x) + v[b + 1] * x) * y) * (1 - z) +
          ((v[e] * (1 - x) + v[e + 1] * x) * (1 - y) + (v[g] * (1 - x) + v[g + 1] * x) * y) * z) /
        1000
      );
    };
  }
  /* ---------- tampons */
  geometrie() {
    const gl = this.gl,
      F = this.F,
      D = this.D,
      A = gl.ARRAY_BUFFER,
      G = (this.G = {});
    const vao = f => {
        const v = gl.createVertexArray();
        gl.bindVertexArray(v);
        f();
        gl.bindVertexArray(null);
        return v;
      },
      att = (l, n, t, nm, pas, dec, div) => {
        gl.enableVertexAttribArray(l);
        gl.vertexAttribPointer(l, n, t, nm, pas, dec);
        if (div) gl.vertexAttribDivisor(l, div);
      };
    G.trk = vao(() => {
      tampon(gl, A, D.som);
      att(0, 4, gl.UNSIGNED_SHORT, true, 20, 0);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribIPointer(1, 1, gl.UNSIGNED_SHORT, 20, 6);
      att(2, 2, gl.SHORT, true, 20, 8);
      att(3, 4, gl.UNSIGNED_BYTE, true, 20, 12);
      att(4, 4, gl.BYTE, true, 20, 16);
      tampon(gl, gl.ELEMENT_ARRAY_BUFFER, D.tri);
    });
    G.nTri = F.flux.tri.n;
    D.som = D.tri = null;
    // sol : anneaux de plus en plus larges
    const R = [0.001];
    for (let r = 0.12; r < 1500; r *= r < 7 ? 1.045 : 1.09) R.push(r);
    R.push(1500);
    const nt = this.petit ? 160 : 288,
      V = new Float32Array(R.length * (nt + 1) * 3),
      I = [];
    let q = 0;
    R.forEach((r, i) => {
      for (let j = 0; j <= nt; j++) {
        const a = (j / nt) * 2 * Math.PI,
          x = r * Math.cos(a),
          y = r * Math.sin(a);
        V[q++] = x;
        V[q++] = y;
        V[q++] = this.hauteur(x, y);
        if (i && j < nt) {
          const b = i * (nt + 1) + j,
            c = b - nt - 1;
          I.push(c, b, b + 1, c, b + 1, c + 1);
        }
      }
    });
    G.sol = vao(() => {
      tampon(gl, A, V);
      att(0, 3, gl.FLOAT, false, 0, 0);
      tampon(gl, gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(I));
    });
    G.nSol = I.length;
    const W = [];
    for (let j = 0; j <= 96; j++) {
      const a = (j / 96) * 2 * Math.PI;
      for (const z of [-90, 380]) W.push(1500 * Math.cos(a), 1500 * Math.sin(a), z);
    }
    G.fond = vao(() => {
      tampon(gl, A, new Float32Array(W));
      att(0, 3, gl.FLOAT, false, 0, 0);
    });
    G.nFond = W.length / 3;
    const h = hasard(9),
      E = [];
    for (let i = 0; i < (this.petit ? 1100 : 2000); i++) {
      const z = h() * 1.02 - 0.02,
        a = h() * 6.2832,
        r = Math.sqrt(1 - z * z);
      E.push(r * Math.cos(a), r * Math.sin(a), z, h() * 9 + 1);
    }
    G.eto = vao(() => {
      tampon(gl, A, new Float32Array(E));
      att(0, 4, gl.FLOAT, false, 0, 0);
    });
    G.nEto = E.length / 4;
    G.vide = gl.createVertexArray();
    if (F.rocs) this.cailloux(vao, att);
    if (F.herbe) this.herbe(vao, att);
  }
  matrices(I, n, L, s) {
    // poses compactes -> 12 nombres par objet
    const o = new Float32Array(n * 12),
      u = 1 / 32767;
    for (let i = 0; i < n; i++) {
      const a = i * 8,
        x = I[a] * u * L,
        y = I[a + 1] * u * L,
        z = I[a + 2] * u * 4,
        rx = I[a + 3] * u * Math.PI,
        ry = I[a + 4] * u * Math.PI,
        rz = I[a + 5] * u * Math.PI,
        e = I[a + 6] * u * s,
        f = I[a + 7] * u * s;
      const cx = Math.cos(rx),
        sx = Math.sin(rx),
        cy = Math.cos(ry),
        sy = Math.sin(ry),
        cz = Math.cos(rz),
        sz = Math.sin(rz);
      o.set(
        [
          cy * cz * e,
          (sx * sy * cz - cx * sz) * e,
          (cx * sy * cz + sx * sz) * f,
          x,
          cy * sz * e,
          (sx * sy * sz + cx * cz) * e,
          (cx * sy * sz - sx * cz) * f,
          y,
          -sy * e,
          sx * cy * e,
          cx * cy * f,
          z,
        ],
        i * 12,
      );
    }
    return o;
  }
  cailloux(vao, att) {
    const gl = this.gl,
      A = gl.ARRAY_BUFFER,
      R = this.F.rocs,
      D = this.D,
      nv = R.nv,
      v = D.roc_v,
      f = new Uint16Array(D.roc_f.buffer),
      P = new Float32Array(8 * nv * 3),
      Nn = new Float32Array(8 * nv * 3);
    for (let i = 0; i < P.length; i++) P[i] = (v[i] / 32767) * R.vm;
    for (let k = 0; k < 8; k++) {
      const [d, n] = R.f[0][k],
        b = k * nv;
      for (let i = d; i < d + n; i += 3) {
        const [a, c, e] = [f[i] + b, f[i + 1] + b, f[i + 2] + b],
          g = j => [P[3 * j], P[3 * j + 1], P[3 * j + 2]],
          m = cross(sub(g(c), g(a)), sub(g(e), g(a)));
        for (const j of [a, c, e]) for (let t = 0; t < 3; t++) Nn[3 * j + t] += m[t];
      }
    }
    for (let i = 0; i < Nn.length; i += 3) {
      const l = Math.hypot(Nn[i], Nn[i + 1], Nn[i + 2]) || 1;
      Nn[i] /= l;
      Nn[i + 1] /= l;
      Nn[i + 2] /= l;
    }
    const bp = tampon(gl, A, P),
      bn = tampon(gl, A, Nn),
      bi = tampon(gl, A, this.matrices(D.roc_i, R.n, R.L, R.s)),
      M = this.matrices(D.roc_i, R.n, R.L, R.s);
    const be = gl.createBuffer();
    this.G.roc = R.lots.map(([niv, t, i, n]) => {
      const [d, m] = R.f[niv][t];
      return {
        n,
        m,
        d: d * 2,
        v: vao(() => {
          gl.bindBuffer(A, bp);
          att(0, 3, gl.FLOAT, false, 0, t * nv * 12);
          gl.bindBuffer(A, bn);
          att(1, 3, gl.FLOAT, false, 0, t * nv * 12);
          gl.bindBuffer(A, bi);
          for (let j = 0; j < 3; j++) att(2 + j, 4, gl.FLOAT, false, 48, i * 48 + j * 16, 1);
          gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, be);
        }),
      };
    });
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, be);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, f, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, null);
  }
  herbe(vao, att) {
    const gl = this.gl,
      A = gl.ARRAY_BUFFER,
      R = this.F.herbe,
      D = this.D,
      M = this.matrices(D.hb_i, D.hb_t.length, R.L, R.s),
      d = new Float32Array(D.hb_d.buffer, D.hb_d.byteOffset, D.hb_d.length / 4),
      n = R.n,
      X = new Float32Array(n * 11),
      Lu = new Uint8Array(n * 8),
      l = D.hb_l,
      h = hasard(77);
    let q = 0;
    for (let t = 0; t < D.hb_t.length; t++) {
      const y = D.hb_t[t],
        m = t * 12,
        al = h();
      for (let i = R.deb[y]; i < R.deb[y + 1]; i++, q++) {
        const a = i * 9,
          bx = d[a],
          by = d[a + 1],
          U = d[a + 2],
          Q0 = d[a + 3],
          Q1 = d[a + 4],
          Q2 = d[a + 5],
          w0 = d[a + 6],
          w1 = d[a + 7],
          o = q * 11,
          L = (r, x, y, z) => M[m + r * 4] * x + M[m + r * 4 + 1] * y + M[m + r * 4 + 2] * z;
        X[o] = L(0, bx, by, 0) + M[m + 3];
        X[o + 1] = L(1, bx, by, 0) + M[m + 7];
        X[o + 2] = L(2, bx, by, 0) + M[m + 11];
        X[o + 3] = L(2, 0, 0, U);
        X[o + 4] = L(0, Q0, Q1, Q2 + U);
        X[o + 5] = L(1, Q0, Q1, Q2 + U);
        X[o + 6] = L(2, Q0, Q1, Q2);
        X[o + 7] = d[a + 8] * 0.6 + al * 0.4;
        X[o + 8] = L(0, w0, w1, 0);
        X[o + 9] = L(1, w0, w1, 0);
        const a0 = l[q],
          a1 = l[q + n],
          a2 = l[q + 2 * n],
          e = q * 8;
        Lu[e] = (a0 & 15) * 17;
        Lu[e + 1] = (a0 >> 4) * 17;
        Lu[e + 2] = (a1 & 15) * 17;
        Lu[e + 4] = (a1 >> 4) * 17;
        Lu[e + 5] = (a2 & 15) * 17;
        Lu[e + 6] = (a2 >> 4) * 17;
      }
    }
    const bx = tampon(gl, A, X),
      bl = tampon(gl, A, Lu);
    D.hb_l = D.hb_i = null;
    const bande = K => {
        const o = [];
        for (let i = 0; i <= K; i++) {
          const t = K === 1 ? i * 0.97 : i / K;
          o.push(t, -1, t, 1);
        }
        return tampon(gl, A, new Float32Array(o));
      },
      B = [5, 3, 2].map(K => [bande(K), 2 * K + 2]);
    this.G.hb = {
      B,
      lots: R.lots.map(([i, n, x, y, z, r]) => ({
        n,
        c: [x, y, z],
        r,
        v: B.map(([b]) =>
          vao(() => {
            gl.bindBuffer(A, b);
            att(0, 2, gl.FLOAT, false, 0, 0);
            gl.bindBuffer(A, bx);
            att(1, 4, gl.FLOAT, false, 44, i * 44, 1);
            att(2, 4, gl.FLOAT, false, 44, i * 44 + 16, 1);
            att(3, 3, gl.FLOAT, false, 44, i * 44 + 32, 1);
            gl.bindBuffer(A, bl);
            att(4, 4, gl.UNSIGNED_BYTE, true, 8, i * 8, 1);
            att(5, 4, gl.UNSIGNED_BYTE, true, 8, i * 8 + 4, 1);
          }),
        ),
      })),
    };
  }
  /* ---------- textures */
  textures({ solA, solB, p, det, cel, astres }) {
    const gl = this.gl,
      T = (this.T = {}),
      max = Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE), this.petit ? 2048 : 8192),
      D2 = gl.TEXTURE_2D;
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    const reduit = (i, w, h) => {
        const c = document.createElement('canvas');
        c.width = w;
        c.height = h;
        const x = c.getContext('2d');
        x.imageSmoothingQuality = 'high';
        x.drawImage(i, 0, 0, w, h);
        return c;
      },
      borne = i => {
        const w = i.naturalWidth,
          h = i.naturalHeight,
          f = Math.min(1, max / Math.max(w, h));
        return f < 1 ? reduit(i, Math.round(w * f), Math.round(h * f)) : i;
      };
    const im = (i, srgb, o) =>
      texture(gl, D2, o, () => gl.texImage2D(D2, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, borne(i)));
    T.solA = im(solA, true, { mips: 1, aniso: 8 });
    T.solB = im(solB, true, { mips: 1, aniso: 8 });
    T.cel = im(cel, true, { mips: 1, aniso: 16 });
    T.det = im(det, false, { mips: 1, aniso: 4, s: gl.REPEAT, t: gl.REPEAT });
    const f = this.petit ? 0.5 : 1,
      w = p[0].naturalWidth * f,
      h = p[0].naturalHeight * f;
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    T.pano = texture(gl, gl.TEXTURE_2D_ARRAY, { mips: 1, aniso: 4 }, () => {
      gl.texImage3D(gl.TEXTURE_2D_ARRAY, 0, gl.RGBA8, w, h, 3, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      p.forEach((i, k) =>
        gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, k, w, h, 1, gl.RGBA, gl.UNSIGNED_BYTE, f < 1 ? reduit(i, w, h) : i),
      );
    });
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    T.astres = astres.map(i => im(i, false, { s: gl.REPEAT }));
    const l = this.D.lut,
      n = 48 ** 3,
      L = new Uint8Array(n * 4);
    for (let i = 0; i < n; i++) {
      L[4 * i] = l[i];
      L[4 * i + 1] = l[i + n];
      L[4 * i + 2] = l[i + 2 * n];
      L[4 * i + 3] = 255;
    }
    this.lut = l;
    T.cielr = texture(gl, gl.TEXTURE_2D_ARRAY, { s: gl.REPEAT }, () => {
      const c = this.F.cielr,
        z = this.D.cielr;
      gl.texImage3D(
        gl.TEXTURE_2D_ARRAY,
        0,
        gl.RGBA16F,
        c.l,
        c.h,
        6,
        0,
        gl.RGBA,
        gl.HALF_FLOAT,
        new Uint16Array(z.buffer, z.byteOffset, z.length / 2),
      );
    });
    T.lut = texture(gl, gl.TEXTURE_3D, {}, () =>
      gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGBA8, 48, 48, 48, 0, gl.RGBA, gl.UNSIGNED_BYTE, L),
    );
  }
  /* ---------- lumière : ciel, astre, carte d'ombre */
  lumiere() {
    const gl = this.gl,
      F = this.F,
      g = this.LUN ? ['#05060b', '#040509', '#020306', '#010103'] : ['#8094b2', '#34568a', '#0f2148', '#040a1c'];
    this.grad = g.flatMap(hex);
    const B = F.boite,
      C = mul(add(B[0], B[1]), 0.5),
      R = len(sub(B[1], B[0])) / 2 + 0.01,
      s = F.soleil,
      n = this.petit ? 2048 : 4096,
      r = norm(cross([0, 0, 1], s)),
      u = cross(s, r),
      p = add(C, mul(s, R));
    const V = vueM(p, r, u, mul(s, -1)),
      O = new Float32Array([1 / R, 0, 0, 0, 0, 1 / R, 0, 0, 0, 0, -1 / R, 0, 0, 0, -1, 1]),
      VP = mulM(O, V),
      bi = new Float32Array([0.5, 0, 0, 0, 0, 0.5, 0, 0, 0, 0, 0.5, 0, 0.5, 0.5, 0.5, 1]);
    this.ombM = mulM(bi, VP);
    this.ombK = [1 / n, 2 * R, 2 * R, 0.00045];
    this.ombR = r;
    this.ombU = u;
    const t = (this.T.omb = texture(gl, gl.TEXTURE_2D, { min: gl.NEAREST, mag: gl.NEAREST }, () =>
        gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, n, n),
      )),
      fb = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0);
    gl.drawBuffers([gl.NONE]);
    gl.viewport(0, 0, n, n);
    gl.enable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.CULL_FACE);
    gl.useProgram(this.P.omb.p);
    pose(gl, this.P.omb, { uVP: VP, uB0: B[0], uB1: B[1] });
    gl.enable(gl.POLYGON_OFFSET_FILL);
    gl.polygonOffset(1.2, 2);
    gl.bindVertexArray(this.G.trk);
    gl.drawElements(gl.TRIANGLES, this.G.nTri, gl.UNSIGNED_INT, 0);
    gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    const S = (this.smpO = gl.createSampler());
    for (const [a, b] of [
      [gl.TEXTURE_MIN_FILTER, gl.LINEAR],
      [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
      [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
      [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
      [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE],
      [gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL],
    ])
      gl.samplerParameteri(S, a, b);
  }
  /** cadre : place de l'image fixe à l'écran, pour partir exactement de la même vue */
  redim(W, H, dpr, boite, astre, marge = 0) {
    const F = this.F,
      c = F.cam;
    this.W = W;
    this.H = H;
    this.dprMax = dpr;
    this.f = (c.lens / 36) * boite.w;
    this.cx0 = boite.ox + boite.w / 2;
    this.cy0 = boite.oy + c.hz * boite.h;
    this.gradP = [0, 0.22, 0.58, 1].map(x => x * Math.max(0.12, this.cy0 / this.f));
    this.taille();
    const q = this.cam.pose({ az: c.az, el: 0, d: c.d, T: [0, 0, c.h] });
    this.pl = norm(add(q.f, add(mul(q.r, (astre.cx - this.cx0) / this.f), mul(q.u, (this.cy0 - astre.cy) / this.f))));
    this.plD = norm(cross(this.pl, [0, 0, 1]));
    this.plH = cross(this.plD, this.pl);
    this.plT = astre.rad / this.f;
    this.sale = true;
    // vue d'ensemble : assez loin pour voir tout le tracker sous la barre du haut
    const B = F.boite,
      v = this.cam.sc.vue,
      bas = H - 14,
      cyv = (H + marge) / 2;
    this.marge = marge;
    v.z = this.cam.T0[2] = B[1][2] * 0.5;
    for (v.d = 1.2; v.d < 8; v.d *= 1.02) {
      const q = this.cam.pose({ az: v.az, el: v.el, d: v.d, T: this.cam.T0 });
      let ok = true;
      for (let i = 0; i < 8 && ok; i++) {
        const p = sub([B[i & 1][0], B[(i >> 1) & 1][1], B[i >> 2][2]], q.p),
          z = dot(p, q.f),
          x = W / 2 + (this.f * dot(p, q.r)) / z,
          y = cyv - (this.f * dot(p, q.u)) / z;
        ok = z > 0.1 && x > 8 && x < W - 8 && y > marge + 4 && y < bas;
      }
      if (ok) break;
    }
  }
  taille() {
    const lim = this.petit ? 1.7e6 : 4.3e6,
      d = Math.min(this.dprMax, Math.max(0.75, Math.sqrt(lim / (this.W * this.H)))) * this.q.dpr,
      w = Math.round(this.W * d),
      h = Math.round(this.H * d);
    if (this.c.width !== w || this.c.height !== h) {
      this.c.width = w;
      this.c.height = h;
    }
    this.d = d;
    this.sale = true;
  }
  /** sur la Lune, le sol vu à contre-jour est jusqu'à vingt fois plus sombre : la pose s'allonge, comme sur un appareil photo */
  expo(q) {
    if (!this.LUN) return 1;
    const s = this.F.soleil,
      v = [-q.f[0], -q.f[1], Math.max(0.05, -q.f[2])],
      nl = s[2],
      nv = v[2];
    let t = dot(s, v) - nl * nv;
    if (t > 0) t /= Math.max(nl, nv);
    const e = clamp(Math.pow(0.75 / Math.max(0.05, 1 + t), 0.75), 1, 4.2);
    this.ex = this.ex === undefined ? e : this.ex + (e - this.ex) * (this.o.essai ? 1 : 0.08);
    return this.ex;
  }
  /* ---------- une image */
  rendre(t) {
    const gl = this.gl,
      F = this.F,
      P = this.P,
      G = this.G,
      T = this.T,
      W = this.W,
      Hh = this.H,
      cam = this.cam,
      q = cam.pose(cam.cur, cam.dEff),
      u = lisse(0, 1, this.cadre),
      cx = lerp(this.cx0, W / 2, u),
      cy = lerp(this.cy0, (Hh + (this.marge || 0)) * 0.5, u),
      f = this.f,
      pr = clamp(this.distance(q.p) * 0.4, 0.006, 0.25),
      lo = 3200;
    this.q0 = q;
    this.cx = cx;
    this.cy = cy;
    const Pm = new Float32Array([
        (2 * f) / W,
        0,
        0,
        0,
        0,
        (2 * f) / Hh,
        0,
        0,
        -((2 * cx) / W - 1),
        -(1 - (2 * cy) / Hh),
        (lo + pr) / (pr - lo),
        -1,
        0,
        0,
        (2 * lo * pr) / (pr - lo),
        0,
      ]),
      VP = mulM(Pm, vueM(q.p, q.r, q.u, q.f)),
      pix = 1 / (f * this.d);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, this.c.width, this.c.height);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.depthMask(true);
    gl.disable(gl.BLEND);
    gl.disable(gl.CULL_FACE);
    gl.clearColor(0, 0, 0, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const unites = [
      [T.lut, gl.TEXTURE_3D],
      [T.solA],
      [T.solB],
      [T.det],
      [T.pano, gl.TEXTURE_2D_ARRAY],
      [T.cel],
      [T.omb],
      [T.omb],
      [T.astres[0]],
      [T.astres[1]],
      [T.astres[2] || T.astres[1]],
      [T.cielr, gl.TEXTURE_2D_ARRAY],
    ];
    unites.forEach(([x, c], i) => {
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(c || gl.TEXTURE_2D, x);
      gl.bindSampler(i, i === 6 ? this.smpO : null);
    });
    const com = {
      uVP: VP,
      uLut: 0,
      uSoleil: F.soleil,
      uSoleilE: F.soleilE,
      uCam: q.p,
      uLun: this.LUN ? 1 : 0,
      uPix: pix,
      uGrad: this.grad,
      uGradP: this.gradP,
      uOmb: 6,
      uOmbZ: 7,
      uOmbM: this.ombM,
      uOmbK: this.ombK,
      uOmbR: this.ombR,
      uOmbU: this.ombU,
      uPanoK: this.LUN ? [...F.pano_c, F.pano_k] : [1, 1, 1, 1],
      uExpo: this.expo(q),
      uPano: 4,
      uPanoP: F.pano.p,
      uPanoB: F.pano.b,
      uSolA: 1,
      uSolB: 2,
      uDet: 3,
      uSolK: [F.solA.L, F.solB.L, F.solA.k, F.solB.k],
      uRing: F.anneau,
      uGrain: this.LUN ? 0.8 : 0.55,
      uSheen: 1.2,
      uVoile: 1.45,
      uCielR: 11,
      uSH: this.sh || (this.sh = F.sh.flat()),
      uT: t,
      uPl: this.pl,
      uPlT: this.plT,
    };
    const va = (p, x) => {
      gl.useProgram(p.p);
      pose(gl, p, com);
      if (x) pose(gl, p, x);
    };
    const M = F.mats;
    this.m0 = this.m0 || M.flatMap(m => [...m.base, m.metal]);
    this.m1 = this.m1 || M.flatMap(m => [m.rug, m.coat[0], m.coat[1], m.nom === 'lamine' ? 0 : 0.26]);
    va(P.trk, {
      uB0: F.boite[0],
      uB1: F.boite[1],
      uM0: this.m0,
      uM1: this.m1,
      uLref: F.lref,
      uCel: 5,
      uSolR: 2,
      uRL: F.solB.L,
      uRk: F.solB.k * (F.solB.teinte || 1),
      uLoinS: F.solmoy,
      uCel0: F.cel.o,
      uCel1: F.cel.e1,
      uCel2: F.cel.e2,
      uCelB: F.cel.cadre,
      uCelM: M.findIndex(m => m.nom === 'lamine'),
    });
    gl.bindVertexArray(G.trk);
    gl.drawElements(gl.TRIANGLES, G.nTri, gl.UNSIGNED_INT, 0);
    if (G.roc) {
      va(P.roc, { uR0: F.rocs.c[0], uR1: F.rocs.c[1] });
      for (const r of G.roc) {
        gl.bindVertexArray(r.v);
        gl.drawElementsInstanced(gl.TRIANGLES, r.m, gl.UNSIGNED_SHORT, r.d, r.n);
      }
    }
    let nb = 0;
    if (G.hb) {
      va(P.hb, { uVent: this.q.vent ? 0.045 : 0, uLarge: 1 / Math.sqrt(this.q.herbe) });
      if (this.msaa) gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE);
      const kx = Math.hypot(1, W / 2 / f + Math.abs(W / 2 - cx) / f),
        ky = Math.hypot(1, Hh / 2 / f + Math.abs(Hh / 2 - cy) / f),
        tx = (W / 2 + Math.abs(W / 2 - cx)) / f,
        ty = (Hh / 2 + Math.abs(Hh / 2 - cy)) / f;
      const L = G.hb.lots
        .map(l => {
          const v = sub(l.c, q.p),
            z = dot(v, q.f);
          return {
            l,
            z,
            d: len(v) - l.r,
            ok:
              z > -l.r &&
              Math.abs(dot(v, q.r)) < Math.max(z, 0) * tx + l.r * kx &&
              Math.abs(dot(v, q.u)) < Math.max(z, 0) * ty + l.r * ky,
          };
        })
        .filter(x => x.ok)
        .sort((a, b) => a.z - b.z);
      for (const { l, d } of L) {
        const n = d < 1.6 ? 0 : d < 4.5 ? 1 : 2;
        gl.bindVertexArray(l.v[n]);
        const m = Math.ceil(l.n * this.q.herbe);
        nb += m;
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, G.hb.B[n][1], m);
      }
      if (this.msaa) gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);
    }
    va(P.sol);
    gl.bindVertexArray(G.sol);
    gl.drawElements(gl.TRIANGLES, G.nSol, gl.UNSIGNED_INT, 0);
    const an = this.LUN
      ? { uPlA: [-t * 0.09 + 1.2, t * 0.0016, -0.41, 0.12], uPlS: norm([-0.62, 0.22, 0.75]) }
      : {
          uPlA: [0.12 * Math.sin(t * 0.11), 0, 0.1 * Math.sin(t * 0.07), 0.09 * Math.sin(t * 0.083 + 1)],
          uPlS: norm([0.36, 0.1, 0.93]),
        };
    va(P.ciel, {
      uDr: q.r,
      uHa: q.u,
      uAv: q.f,
      uPlD: this.plD,
      uPlH: this.plH,
      uPlOn: 1,
      tA: 8,
      tB: 9,
      tC: 10,
      uProj: [W / 2 / f, Hh / 2 / f, (W / 2 - cx) / f, (cy - Hh / 2) / f],
      ...an,
    });
    gl.depthMask(false);
    gl.bindVertexArray(G.vide);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    va(P.eto, { uTaille: 2.1 * this.d });
    gl.bindVertexArray(G.eto);
    gl.drawArrays(gl.POINTS, 0, G.nEto);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    va(P.fond);
    gl.bindVertexArray(G.fond);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, G.nFond);
    gl.depthMask(true);
    gl.disable(gl.BLEND);
    gl.bindVertexArray(null);
    this.brins = nb;
  }
}
