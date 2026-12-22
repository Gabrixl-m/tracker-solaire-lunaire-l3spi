// Navigation : ouverture sur la vue de l'image, commandes, qualité adaptée à l'appareil, retour à la vue de l'image.
import { Vue3D } from './nav.js';
import { clamp, lerp, lisse } from './gl.js';
export { Vue3D };
const NIV = [
  [1, 1, 1],
  [0.82, 0.8, 1],
  [0.68, 0.6, 1],
  [0.55, 0.42, 0],
  [0.42, 0.3, 0],
]; // [netteté, densité de l'herbe, vent]

export class Navigation {
  /** o : { k, taille(): {W,H,dpr,boite,astre}, base, img, petit, calme (peu d'animations), geste() } */
  constructor(canvas, o) {
    this.c = canvas;
    this.o = o;
    this.v = new Vue3D(canvas, o);
    this.tenu = {};
    this.pt = new Map();
    this.niv = 0;
    this.dts = [];
    this.etat = 'charge';
    this.poids = 0;
  }
  async charger(suivi) {
    await this.v.charger(suivi);
    this.redim();
    this.v.cam.depart();
    this.v.rendre(this.heure());
    this.brancher();
    return this;
  }
  heure() {
    return this.o.calme ? 30 : performance.now() / 1000;
  }
  redim() {
    const t = this.o.taille();
    this.W = t.W;
    this.H = t.H;
    this.v.redim(t.W, t.H, t.dpr, t.boite, t.astre, t.marge);
  }
  /** la caméra quitte la vue de l'image et recule doucement pour montrer tout le tracker */
  partir() {
    this.etat = 'libre';
    this.v.cam.versVue();
    if (this.o.calme) {
      this.v.cam.cur = { ...this.v.cam.but, T: this.v.cam.but.T.slice() };
      this.v.cadre = 1;
    } else this.v.cam.lent = 1.5;
  }
  /** retour exact à la vue de l'image */
  retour() {
    const c = this.v.cam,
      d = this.v.F.cam,
      a = c.cur.az;
    c.auto = false;
    c.vit = { az: 0, el: 0 };
    this.tenu = {};
    if (this.o.calme) {
      c.depart();
      this.v.cadre = 0;
      this.etat = 'pose';
      return Promise.resolve();
    }
    const s0 = { ...c.cur, T: c.cur.T.slice(), d: c.dEff },
      s1 = { az: a + Math.atan2(Math.sin(d.az - a), Math.cos(d.az - a)), el: 0, d: d.d, T: [0, 0, d.h] };
    const e = Math.abs(s1.az - s0.az) + Math.abs(s0.el) + Math.abs(Math.log(s0.d / s1.d));
    return new Promise(ok => {
      this.anim = { s0, s1, u: 0, ms: clamp(500 + 420 * e, 500, 1500), c0: this.v.cadre, ok };
      this.etat = 'retour';
    });
  }
  brancher() {
    const c = this.c,
      on = (n, f, o) => c.addEventListener(n, f, o),
      pos = e => {
        const r = c.getBoundingClientRect();
        return [e.clientX - r.left, e.clientY - r.top];
      },
      geste = () => {
        this.o.geste && this.o.geste();
      },
      libre = () => this.etat === 'libre';
    on('contextmenu', e => e.preventDefault());
    on('pointerdown', e => {
      if (!libre()) return;
      try {
        c.setPointerCapture(e.pointerId);
      } catch (x) {}
      c.focus({ preventScroll: true });
      this.pt.set(e.pointerId, pos(e));
      this.pan = e.button === 1 || e.button === 2 || e.shiftKey || e.ctrlKey || e.metaKey;
      const q = this.v.cam;
      q.tenu = true;
      q.vit = { az: 0, el: 0 };
      q.lent = 0;
      this.tm = performance.now();
      this.bouge = 0;
      this.pince = null;
      if (e.button === 1) e.preventDefault();
      c.classList.add('tenu');
    });
    on('pointermove', e => {
      const p = this.pt.get(e.pointerId);
      if (!p || !libre()) return;
      const n = pos(e),
        dx = n[0] - p[0],
        dy = n[1] - p[1],
        q = this.v.cam,
        t = performance.now(),
        dt = Math.max(4, t - this.tm);
      this.pt.set(e.pointerId, n);
      this.bouge += Math.abs(dx) + Math.abs(dy);
      if (this.bouge > 4) {
        geste();
        this.stopAuto();
      }
      if (this.pt.size === 1) {
        if (this.pan) q.deplacer(dx, dy, this.v.f);
        else {
          const a = q.but.az,
            b = q.but.el;
          q.tourner(dx, dy, this.H);
          const k = 0.35;
          q.vit.az = lerp(q.vit.az, ((q.but.az - a) / dt) * 1000, k);
          q.vit.el = lerp(q.vit.el, ((q.but.el - b) / dt) * 1000, k);
        }
        this.tm = t;
      } else if (this.pt.size === 2) {
        const [a, b] = [...this.pt.values()],
          m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2],
          l = Math.hypot(a[0] - b[0], a[1] - b[1]);
        if (this.pince) {
          q.deplacer(m[0] - this.pince.m[0], m[1] - this.pince.m[1], this.v.f);
          if (l > 10) q.zoomer(this.pince.l / l, this.rayon(m));
        }
        this.pince = { m, l };
      }
    });
    const fin = e => {
      if (!this.pt.delete(e.pointerId)) return;
      const q = this.v.cam;
      this.pince = null;
      if (!this.pt.size) {
        q.tenu = false;
        c.classList.remove('tenu');
        if (this.pan || performance.now() - this.tm > 90 || this.o.calme) q.vit = { az: 0, el: 0 };
        else {
          q.vit.az = clamp(q.vit.az, -3.5, 3.5);
          q.vit.el = clamp(q.vit.el, -2, 2);
        }
        if (e.type === 'pointerup' && this.bouge < 6 && !this.pan) {
          const t = performance.now(),
            n = pos(e);
          if (this.tap && t - this.tap.t < 380 && Math.hypot(n[0] - this.tap.p[0], n[1] - this.tap.p[1]) < 28) {
            this.tap = null;
            if (q.approcher(this.rayon(n))) geste();
          } else this.tap = { t, p: n };
        }
      } else {
        this.bouge = 99;
        q.vit = { az: 0, el: 0 };
        this.pan = true;
      }
    };
    on('pointerup', fin);
    on('pointercancel', fin);
    on('lostpointercapture', fin);
    on(
      'wheel',
      e => {
        e.preventDefault();
        if (!libre()) return;
        geste();
        const u = e.deltaMode === 1 ? 32 : e.deltaMode === 2 ? 400 : 1,
          d = clamp(e.deltaY * u, -240, 240);
        this.v.cam.zoomer(Math.exp(d * (e.ctrlKey ? 0.01 : 0.0016)), this.rayon(pos(e)));
        this.v.cam.lent = 0;
      },
      { passive: false },
    );
  }
  rayon(p) {
    return [(p[0] - this.v.cx) / this.v.f, (this.v.cy - p[1]) / this.v.f];
  }
  stopAuto() {
    if (this.v.cam.auto) {
      this.v.cam.auto = false;
      this.o.auto && this.o.auto(false);
    }
  }
  /** boutons et touches : plus, moins, haut, bas, gauche, droite, monter, descendre (tenus) ; tour, ensemble (appui) */
  action(n, on = true) {
    if (this.etat !== 'libre') return;
    const q = this.v.cam;
    if (n === 'tour') {
      q.auto = !q.auto;
      q.lent = 0;
      this.o.auto && this.o.auto(q.auto);
      return;
    }
    if (n === 'ensemble') {
      this.stopAuto();
      q.versVue();
      q.lent = 1;
      return;
    }
    if (on) {
      this.tenu[n] = performance.now();
      q.lent = 0;
    } else delete this.tenu[n];
    this.o.geste && this.o.geste();
  }
  /** à appeler à chaque image */
  tic(ms) {
    const v = this.v;
    if (v.mort) return;
    const q = v.cam,
      dt = clamp(ms / 1000, 0.001, 0.1),
      H = this.tenu;
    if (this.etat === 'retour') {
      const A = this.anim;
      A.u = Math.min(1, A.u + ms / A.ms);
      const e = lisse(0, 1, A.u),
        l = (a, b) => lerp(a, b, e);
      q.cur = {
        az: l(A.s0.az, A.s1.az),
        el: l(A.s0.el, A.s1.el),
        d: Math.exp(l(Math.log(A.s0.d), Math.log(A.s1.d))),
        T: A.s0.T.map((x, i) => l(x, A.s1.T[i])),
      };
      q.but = { ...q.cur, T: q.cur.T.slice() };
      q.dEff = q.cur.d;
      v.cadre = A.c0 * (1 - A.u);
      if (A.u >= 1) {
        q.depart();
        v.cadre = 0;
        this.etat = 'pose';
        v.rendre(this.heure());
        A.ok();
        return;
      }
    } else if (this.etat === 'libre') {
      const z = (H.plus ? -1 : 0) + (H.moins ? 1 : 0),
        m = (H.monter ? 1 : 0) - (H.descendre ? 1 : 0),
        r = (H.droite ? 1 : 0) - (H.gauche ? 1 : 0),
        w = (H.haut ? 1 : 0) - (H.bas ? 1 : 0);
      if (z) q.zoomer(Math.exp(z * 1.5 * dt), null);
      if (m) q.monter(m * dt * clamp(q.but.d * 0.42, 0.1, 1.2));
      if (r || w) {
        q.but.az += r * 1.1 * dt;
        q.but.el += w * 0.8 * dt;
        q.borner();
        this.stopAuto();
      }
      q.avancer(dt);
      v.cadre = Math.min(1, v.cadre + dt / 1.4);
    }
    // qualité : on baisse d'un cran si les images arrivent trop lentement
    if (this.etat === 'libre' && !this.o.essai) {
      this.dts.push(ms);
      if (this.dts.length >= 22) {
        const s = this.dts.slice(4).sort((a, b) => a - b),
          md = s[s.length >> 1];
        this.dts = [];
        if (md > 27 && this.niv < NIV.length - 1) {
          this.niv += md > 55 && this.niv < NIV.length - 2 ? 2 : 1;
          const [d, h, w] = NIV[this.niv];
          Object.assign(v.q, { dpr: d, herbe: h * (v.petit ? 0.6 : 1), vent: w });
          v.taille();
        }
      }
    }
    v.rendre(this.heure());
  }
  fermer() {
    const x = this.v.gl.getExtension('WEBGL_lose_context');
    this.v.mort = true;
    if (x) x.loseContext();
    this.c.remove();
  }
}
