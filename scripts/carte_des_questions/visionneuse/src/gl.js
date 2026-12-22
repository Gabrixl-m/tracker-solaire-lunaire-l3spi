// Petits outils WebGL2 et vecteurs
export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
  sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const len = a => Math.hypot(a[0], a[1], a[2]),
  norm = a => mul(a, 1 / (len(a) || 1)),
  clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)),
  lerp = (a, b, t) => a + (b - a) * t;
export const lisse = (a, b, x) => {
  const t = clamp((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
export function mulM(a, b) {
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++)
    for (let r = 0; r < 4; r++) {
      let s = 0;
      for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k];
      o[c * 4 + r] = s;
    }
  return o;
}
/** matrice vue d'une caméra en p, d'axes droite r, haut u, avant f */
export const vueM = (p, r, u, f) =>
  new Float32Array([r[0], u[0], -f[0], 0, r[1], u[1], -f[1], 0, r[2], u[2], -f[2], 0, -dot(r, p), -dot(u, p), dot(f, p), 1]);

export function programme(gl, vs, fs, defs = '') {
  const t =
    '#version 300 es\nprecision highp float; precision highp int; precision highp sampler2D; precision highp sampler3D; precision highp sampler2DArray; precision highp sampler2DShadow;\n' +
    defs;
  const p = gl.createProgram(),
    S = [];
  for (const [ty, src] of [
    [gl.VERTEX_SHADER, vs],
    [gl.FRAGMENT_SHADER, fs],
  ]) {
    const s = gl.createShader(ty);
    gl.shaderSource(s, t + src);
    gl.compileShader(s);
    gl.attachShader(p, s);
    S.push(s);
  }
  gl.linkProgram(p);
  return {
    p,
    S,
    u: null,
    fini(gl) {
      // vérification au premier usage : la compilation se fait en parallèle d'ici là
      if (!gl.getProgramParameter(p, gl.LINK_STATUS))
        throw new Error('programme 3D : ' + S.map(s => gl.getShaderInfoLog(s) || '').join('\n') + gl.getProgramInfoLog(p));
      this.u = {};
      const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
      for (let i = 0; i < n; i++) {
        const a = gl.getActiveUniform(p, i),
          nm = a.name.replace(/\[0\]$/, '');
        this.u[nm] = { l: gl.getUniformLocation(p, a.name), t: a.type, n: a.size };
      }
      return this;
    },
  };
}
export function pose(gl, P, v) {
  // valeurs des uniformes
  for (const k in v) {
    const U = P.u[k];
    if (!U) continue;
    const x = v[k];
    switch (U.t) {
      case gl.FLOAT:
        x.length ? gl.uniform1fv(U.l, x) : gl.uniform1f(U.l, x);
        break;
      case gl.FLOAT_VEC2:
        gl.uniform2fv(U.l, x);
        break;
      case gl.FLOAT_VEC3:
        gl.uniform3fv(U.l, x);
        break;
      case gl.FLOAT_VEC4:
        gl.uniform4fv(U.l, x);
        break;
      case gl.FLOAT_MAT4:
        gl.uniformMatrix4fv(U.l, false, x);
        break;
      default:
        gl.uniform1i(U.l, x);
    }
  }
}
export function tampon(gl, cible, data) {
  const b = gl.createBuffer();
  gl.bindBuffer(cible, b);
  gl.bufferData(cible, data, gl.STATIC_DRAW);
  return b;
}
export function texture(gl, cible, o, remplir) {
  const t = gl.createTexture();
  gl.bindTexture(cible, t);
  remplir();
  gl.texParameteri(cible, gl.TEXTURE_MIN_FILTER, o.min || gl.LINEAR);
  gl.texParameteri(cible, gl.TEXTURE_MAG_FILTER, o.mag || gl.LINEAR);
  gl.texParameteri(cible, gl.TEXTURE_WRAP_S, o.s || gl.CLAMP_TO_EDGE);
  gl.texParameteri(cible, gl.TEXTURE_WRAP_T, o.t || gl.CLAMP_TO_EDGE);
  if (cible !== gl.TEXTURE_2D && cible !== gl.TEXTURE_CUBE_MAP) gl.texParameteri(cible, gl.TEXTURE_WRAP_R, gl.CLAMP_TO_EDGE);
  if (o.mips) {
    gl.generateMipmap(cible);
    gl.texParameteri(cible, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  }
  const an = o.aniso && gl.getExtension('EXT_texture_filter_anisotropic');
  if (an)
    gl.texParameterf(cible, an.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(o.aniso, gl.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
  return t;
}
