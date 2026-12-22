// Shaders de l'herbe et des cailloux
import { COMMUN, OMBRE_F, REFLET } from './nuancier.js';
const AMB = `uniform vec3 uSH[4]; vec3 amb(vec3 n) { return max(uSH[0] + uSH[1] * n.x + uSH[2] * n.y + uSH[3] * n.z, vec3(0.0)); }`;
export const HERBE_VS =
  COMMUN +
  AMB +
  REFLET +
  `
layout(location=0) in vec2 aT; layout(location=1) in vec4 i0; layout(location=2) in vec4 i1; layout(location=3) in vec3 i2; layout(location=4) in vec4 i3; layout(location=5) in vec4 i4;
uniform mat4 uVP; uniform float uPix, uT, uVent, uLarge; out vec3 vC; out float vA;
vec3 teinte(float x) { vec3 c = mix(vec3(0.040, 0.080, 0.012), vec3(0.10, 0.15, 0.028), clamp(x / 0.55, 0.0, 1.0)); c = mix(c, vec3(0.22, 0.20, 0.06), clamp((x - 0.55) / 0.27, 0.0, 1.0)); return mix(c, vec3(0.36, 0.30, 0.14), clamp((x - 0.82) / 0.18, 0.0, 1.0)); }
void main() {
  float t = aT.x, h = i0.w; vec3 Q = i1.xyz, p = i0.xyz + vec3(0.0, 0.0, h * t) + Q * t * t, T = normalize(vec3(0.0, 0.0, h) + 2.0 * Q * t);
  float f = i0.x * 1.7 + i0.y * 1.1; vec2 v = uVent * vec2(sin(uT * 1.3 + f) + 0.5 * sin(uT * 2.9 + f * 2.3 + i1.w * 6.0), 0.7 * sin(uT * 1.1 + f * 1.3 + 1.0)) * h * t * t; p.xy += v;
  float w = length(i2.xy) * pow(max(1.0 - t, 0.0), 0.7) * uLarge + 0.0003; vec3 W = vec3(i2.xy / max(length(i2.xy), 1e-6), 0.0), V = uCam - p; float D = length(V); V /= D;
  // un brin plus fin qu'un pixel est élargi et rendu plus transparent : pas de scintillement
  float vu = length(cross(W, V)), mini = 1.15 * uPix * D / max(vu, 0.25), k = max(1.0, mini / w); vA = 1.0 / k; p += W * w * k * 0.5 * aT.y;
  vec3 n = normalize(cross(W, T)); if (dot(n, V) < 0.0) n = -n;
  float s = t < 0.5 ? mix(i3.x, i3.y, clamp((t - 0.15) / 0.35, 0.0, 1.0)) : mix(i3.y, i3.z, clamp((t - 0.5) / 0.4, 0.0, 1.0)), a = t < 0.5 ? mix(i4.x, i4.y, clamp((t - 0.15) / 0.35, 0.0, 1.0)) : mix(i4.y, i4.z, clamp((t - 0.5) / 0.4, 0.0, 1.0));
  vec3 al = teinte(i1.w) * (0.35 + 0.65 * t); float nl = dot(n, uSoleil);
  vec3 L = al * uSoleilE / PI * s * (0.7 * max(nl, 0.0) + 0.3 * max(-nl, 0.0)) + al * a * (0.7 * amb(n) + 0.3 * amb(-n));
  vec3 H = normalize(V + uSoleil); float nh = max(dot(n, H), 0.0), vh = max(dot(V, H), 0.0), nv = max(dot(n, V), 0.03); L += 0.7 * uSoleilE * s * max(nl, 0.0) * ggx(nh, 0.25) * vis(max(nl, 0.02), nv, 0.25) * (0.028 + 0.972 * pow(1.0 - vh, 5.0));
  vec2 e2 = ab(0.5, nv); L += 0.7 * a * (0.028 * e2.x + e2.y) * cielL(reflect(-V, n), 0.5) * smoothstep(-0.35, 0.25, reflect(-V, n).z);
  vA *= smoothstep(0.22, 0.6, length(uCam - p)); vC = L; gl_Position = uVP * vec4(p, 1.0);
}`;
export const HERBE_FS = COMMUN + `in vec3 vC; in float vA; out vec4 o; void main() { o = vec4(affiche(vC), vA); }`;
export const ROC_VS = `layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in vec4 m0; layout(location=3) in vec4 m1; layout(location=4) in vec4 m2; uniform mat4 uVP; out vec3 vP, vN, vO; flat out float vR;
void main() { vec4 p = vec4(aP, 1.0); vP = vec3(dot(m0, p), dot(m1, p), dot(m2, p)); mat3 M = mat3(m0.x, m1.x, m2.x, m0.y, m1.y, m2.y, m0.z, m1.z, m2.z); vec3 s = vec3(dot(M[0], M[0]), dot(M[1], M[1]), dot(M[2], M[2])); vN = M * (aN / s); vO = aP; vR = fract(m0.w * 13.7 + m1.w * 7.3); gl_Position = uVP * vec4(vP, 1.0); }`;
export const ROC_FS =
  COMMUN +
  AMB +
  OMBRE_F +
  `
in vec3 vP, vN, vO; flat in float vR; out vec4 o; uniform vec3 uR0, uR1; uniform float uPix;
float h1(vec3 p) { p = fract(p * 0.3183099 + vec3(0.71, 0.113, 0.419)); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
vec4 bg(vec3 x) { vec3 i = floor(x), f = fract(x), u = f * f * (3.0 - 2.0 * f), du = 6.0 * f * (1.0 - f);      // bruit et sa pente
  float a = h1(i), b = h1(i + vec3(1, 0, 0)), c = h1(i + vec3(0, 1, 0)), d = h1(i + vec3(1, 1, 0)), e = h1(i + vec3(0, 0, 1)), g = h1(i + vec3(1, 0, 1)), j = h1(i + vec3(0, 1, 1)), k = h1(i + vec3(1, 1, 1));
  float k1 = b - a, k2 = c - a, k3 = e - a, k4 = a - b - c + d, k5 = a - c - e + j, k6 = a - b - e + g, k7 = -a + b + c - d + e - g - j + k;
  return vec4(a + k1 * u.x + k2 * u.y + k3 * u.z + k4 * u.x * u.y + k5 * u.y * u.z + k6 * u.z * u.x + k7 * u.x * u.y * u.z, du * vec3(k1 + k4 * u.y + k6 * u.z + k7 * u.y * u.z, k2 + k5 * u.z + k4 * u.x + k7 * u.z * u.x, k3 + k6 * u.x + k5 * u.y + k7 * u.x * u.y)); }
void main() {
  vec3 V = uCam - vP; float D = length(V); V /= D; vec4 b1 = bg(vO * 6.0 + vR * 40.0), b2 = bg(vO * 14.0 + vR * 17.0), b3 = bg(vO * 31.0); float n = b1.x * 0.5 + b2.x * 0.3 + b3.x * 0.2;
  vec3 N = normalize(vN), g = b1.yzw * 0.22 + b2.yzw * 0.20 + b3.yzw * 0.16; N = normalize(N - 0.55 * (g - N * dot(g, N)));
  float nl = dot(N, uSoleil), so = nl > 0.0 ? ombre(vP, N, nl) : 0.0; nl = max(nl, 0.0); vec3 al = mix(uR0, uR1, clamp(n * 0.5 + vR * 1.0 - 0.1, 0.0, 1.0));
  float nv = max(dot(N, V), 0.0), t = dot(uSoleil, V) - nl * nv, on = 1.0; if (uLun > 0.5) { if (t > 0.0) t /= max(nl, nv) + 1e-5; on = max(0.0, 0.7 * (1.0 + t)); }
  o = vec4(affiche(al * (uSoleilE / PI * nl * so * on + amb(N) * (0.55 + 0.45 * clamp(vO.z + 0.5, 0.0, 1.0)))), 1.0);
}`;
