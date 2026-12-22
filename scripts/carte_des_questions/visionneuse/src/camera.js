// Caméra : tourner autour du tracker, zoomer vers le curseur, monter, descendre. Elle reste au-dessus du sol et hors des pièces.
import { add, sub, mul, norm, cross, dot, clamp, lerp } from './gl.js';
export class Camera {
  constructor(sc) {
    // sc : { depart:{az,h,d}, vue:{az,el,d,z}, sol(x,y), dist(p), boite }
    this.sc = sc;
    this.T0 = [0, 0, sc.vue.z];
    this.but = null;
    this.cur = null;
    this.tau = 0.085;
    this.auto = false;
    this.vit = { az: 0, el: 0 };
    this.dEff = sc.depart.d;
    this.depart();
  }
  depart() {
    const d = this.sc.depart;
    this.cur = { az: d.az, el: 0, d: d.d, T: [0, 0, d.h] };
    this.but = { az: d.az, el: 0, d: d.d, T: [0, 0, d.h] };
    this.dEff = d.d;
    this.vit = { az: 0, el: 0 };
  }
  versVue() {
    const v = this.sc.vue,
      a = this.but.az;
    this.but = { az: a + Math.atan2(Math.sin(v.az - a), Math.cos(v.az - a)), el: v.el, d: v.d, T: this.T0.slice() };
    this.vit = { az: 0, el: 0 };
  }
  dir(s) {
    return [Math.cos(s.el) * Math.cos(s.az), Math.cos(s.el) * Math.sin(s.az), Math.sin(s.el)];
  }
  /** position et axes pour un état donné */
  pose(s, dEff) {
    let p = add(s.T, mul(this.dir(s), dEff ?? s.d));
    const zs = this.sc.sol(p[0], p[1]) + 0.05;
    if (p[2] < zs) p[2] = zs;
    const f = norm(sub(s.T, p)),
      r = norm(Math.abs(f[2]) > 0.9995 ? [-Math.sin(s.az), Math.cos(s.az), 0] : cross(f, [0, 0, 1])),
      u = cross(r, f);
    return { p, f, r, u };
  }
  borner() {
    const b = this.but,
      B = this.sc.boite,
      m = 0.35;
    b.d = clamp(b.d, 0.12, 9.5);
    b.T[0] = clamp(b.T[0], B[0][0] - m, B[1][0] + m);
    b.T[1] = clamp(b.T[1], B[0][1] - m, B[1][1] + m);
    b.T[2] = clamp(b.T[2], 0.02, B[1][2] + 0.25);
    const bas = Math.asin(clamp((0.05 + this.sc.sol(b.T[0], b.T[1]) - b.T[2]) / b.d, -0.99, 0.2));
    b.el = clamp(b.el, Math.max(bas - 0.02, -1.35), 1.535);
  }
  tourner(dx, dy, H) {
    const k = 3.4 / Math.max(420, H);
    this.but.az -= dx * k;
    this.but.el += dy * k;
    this.borner();
  }
  deplacer(dx, dy, f) {
    const q = this.pose(this.but),
      k = this.but.d / f;
    this.but.T = add(this.but.T, add(mul(q.r, -dx * k), mul(q.u, dy * k)));
    this.borner();
  }
  monter(dz) {
    this.but.T[2] += dz;
    this.borner();
  }
  /** premier point rencontré sur le tracker (volume de distance) ou au sol */
  viser(rayon, s = this.but) {
    const q = this.pose(s),
      d = norm(add(q.f, add(mul(q.r, rayon[0]), mul(q.u, rayon[1]))));
    let t = 0.02;
    for (let i = 0; i < 160; i++) {
      const p = add(q.p, mul(d, t)),
        e = this.sc.dist(p);
      if (e < 0.006) return { p, t, piece: true };
      if (p[2] < this.sc.sol(p[0], p[1])) return { p, t, piece: false };
      t += Math.max(e * 0.9, 0.004);
      if (t > 14) break;
    }
    return null;
  }
  zoomer(k, rayon) {
    const b = this.but,
      d = clamp(b.d * k, 0.12, 9.5),
      f = d / b.d;
    if (Math.abs(f - 1) < 1e-4) return;
    if (f < 1) {
      const v = rayon && this.viser(rayon);
      if (v && v.piece) b.T = add(v.p, mul(sub(b.T, v.p), f));
    } else {
      const u = clamp((1 - 1 / f) * 1.5) * clamp((d - 0.3) / 0.8);
      b.T = b.T.map((x, i) => lerp(x, this.T0[i], u));
    }
    b.d = d;
    this.borner();
  }
  approcher(rayon) {
    const v = this.viser(rayon);
    if (!v || !v.piece) return false;
    this.but.T = v.p.slice();
    this.but.d = clamp(this.but.d * 0.42, 0.28, 1.2);
    this.lent = 0.9;
    this.borner();
    return true;
  }
  /** avance d'un pas de temps ; renvoie vrai si quelque chose bouge encore */
  avancer(dt) {
    const b = this.but,
      c = this.cur;
    if (this.auto) b.az += dt * 0.13;
    else if (!this.tenu && Math.abs(this.vit.az) + Math.abs(this.vit.el) > 0.002) {
      b.az += this.vit.az * dt;
      b.el += this.vit.el * dt;
      const k = Math.exp(-dt * 4.2);
      this.vit.az *= k;
      this.vit.el *= k;
      this.borner();
    }
    if (this.lent > 0) this.lent -= dt;
    const k = 1 - Math.exp(-dt / (this.lent > 0 ? 0.26 : this.tau));
    let e = 0;
    for (const n of ['az', 'el', 'd']) {
      const v = (b[n] - c[n]) * k;
      c[n] += v;
      e += Math.abs(v);
    }
    for (let i = 0; i < 3; i++) {
      const v = (b.T[i] - c.T[i]) * k;
      c.T[i] += v;
      e += Math.abs(v);
    }
    // hors des pièces : on recule le long du regard jusqu'à être à 5 cm de tout
    const D = this.dir(c);
    let d = c.d;
    for (let i = 0; i < 60; i++) {
      const s = this.sc.dist(add(c.T, mul(D, d)));
      if (s >= 0.05) break;
      d += Math.max(0.05 - s, 0.004);
    }
    const q = d > this.dEff ? 1 - Math.exp(-dt / 0.05) : k,
      v = (d - this.dEff) * q;
    this.dEff += v;
    if (Math.abs(this.dEff - d) < 1e-5) this.dEff = d;
    return e + Math.abs(v) > 2e-5 || this.auto;
  }
}
