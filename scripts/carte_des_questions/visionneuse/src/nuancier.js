// Shaders. Repère : Z en haut, mètres. Les couleurs sont calculées en lumière linéaire, puis affichées avec la même table que Blender (AgX, contraste moyen).
export const COMMUN = `
uniform sampler3D uLut; uniform vec3 uSoleil, uSoleilE, uCam; uniform float uLun, uExpo;
const float PI = 3.14159265;
vec3 affiche(vec3 c) { vec3 x = clamp((log2(max(c, vec3(0.0)) * uExpo + 0.000175783) + 12.47393) / 16.5, 0.0, 1.0); return texture(uLut, x * (47.0 / 48.0) + 0.5 / 48.0).rgb; }
float retro(vec3 v) {           // le régolithe renvoie la lumière vers le Soleil (Oren-Nayar, comme dans Blender)
  float nl = uSoleil.z, nv = max(v.z, 0.0), t = dot(uSoleil, v) - nl * nv; if (t > 0.0) t /= max(nl, nv) + 1e-5; return max(0.0, 1.0 + t); }
`;
export const PANO = `
uniform vec4 uPanoK;       // Lune : teinte et échelle (la texture contient la lumière, sans le renvoi du régolithe)
vec3 loinAff(vec3 c, vec3 p, vec3 o) { return uLun > 0.5 ? affiche(pow(c, vec3(2.2)) * uPanoK.rgb * uPanoK.a * max(retro(normalize(o - p)), 0.12)) : c; }
uniform sampler2DArray uPano; uniform vec3 uPanoP; uniform vec2 uPanoB;      // point de vue du panorama ; latitudes basse et haute
vec4 pano(vec3 p) {
  vec3 d = p - uPanoP; float u = atan(d.x, d.y) / (2.0 * PI) + 0.5, la = atan(d.z, length(d.xy)), v = (uPanoB.y - la) / (uPanoB.y - uPanoB.x);
  float x = u * 3.0, k = min(floor(x), 2.0); vec2 q = vec2(mix(16.0 / 4096.0, 4080.0 / 4096.0, x - k), v);
  // dérivées prises sur la direction : pas de couture là où l'angle fait un tour
  vec2 h = d.xy / dot(d.xy, d.xy); vec3 dx = dFdx(p), dy = dFdy(p); float g = 3.0 * 4064.0 / 4096.0 / (2.0 * PI);
  float r = length(d), c = length(d.xy); vec3 e = vec3(-d.xy * d.z / (c * r * r), c / (r * r)); float w = -1.0 / (uPanoB.y - uPanoB.x);
  vec2 gx = vec2((dx.x * h.y - dx.y * h.x) * g, dot(dx, e) * w), gy = vec2((dy.x * h.y - dy.y * h.x) * g, dot(dy, e) * w);
  return textureGrad(uPano, vec3(q, k), gx, gy);
}`;
/* ------------------------------------------------------------------ ciel, étoiles, planète */
export const CIEL_F = `
uniform vec3 uGrad[4]; uniform vec4 uGradP;       // dégradé du ciel (couleurs affichées) selon la tangente de la hauteur
vec3 degrade(float t) { t = max(t, 0.0); vec3 c = mix(uGrad[0], uGrad[1], clamp((t - uGradP.x) / (uGradP.y - uGradP.x), 0.0, 1.0)); c = mix(c, uGrad[2], clamp((t - uGradP.y) / (uGradP.z - uGradP.y), 0.0, 1.0)); return mix(c, uGrad[3], clamp((t - uGradP.z) / (uGradP.w - uGradP.z), 0.0, 1.0)); }`;
export const PLEIN_V = `out vec2 vS; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 1.0; vS = p; gl_Position = vec4(p, 1.0, 1.0); }`;
export const CIEL_FS =
  COMMUN +
  CIEL_F +
  `
in vec2 vS; out vec4 o; uniform vec3 uDr, uHa, uAv, uPl, uPlD, uPlH, uPlS; uniform vec4 uProj; uniform float uPlT, uT, uPlOn, uPix; uniform sampler2D tA, tB, tC;
vec3 lin(vec3 c) { return c * c * (0.31 + 0.69 * c); }
vec3 rz(vec3 v, float a) { float c = cos(a), s = sin(a); return vec3(c * v.x - s * v.y, s * v.x + c * v.y, v.z); }
vec3 rx(vec3 v, float a) { float c = cos(a), s = sin(a); return vec3(v.x, c * v.y - s * v.z, s * v.y + c * v.z); }
vec3 ry(vec3 v, float a) { float c = cos(a), s = sin(a); return vec3(c * v.x + s * v.z, v.y, -s * v.x + c * v.z); }
uniform vec4 uPlA;   // rotation, nuages, inclinaison, latitude
vec3 toP(vec3 v) { return ry(rx(rz(v, uPlA.z), uPlA.w), uPlA.x); }
vec4 planete(vec2 vP) {        // le même astre que sur les images de la page
  float r = length(vP); if (r > 1.0) return vec4(0.0);
  float z = sqrt(max(0.0, 1.0 - r * r)); vec3 n = vec3(vP, z), q = toP(n), sp = toP(uPlS);
  vec2 uv = vec2(atan(q.x, q.z) / (2.0 * PI) + 0.5, 0.5 - asin(clamp(q.y, -1.0, 1.0)) / PI); float ndl = dot(n, uPlS), vis = 1.0; vec3 col;
  if (uLun > 0.5) {
    vec3 day = lin(textureLod(tA, uv, 0.0).rgb), night = lin(textureLod(tB, uv, 0.0).rgb); float cl = smoothstep(0.1, 0.85, textureLod(tC, vec2(uv.x + uPlA.y, uv.y), 0.0).r);
    float lit = max(ndl, 0.0), term = smoothstep(-0.06, 0.22, ndl), water = smoothstep(0.004, 0.03, day.b - day.r) * (1.0 - smoothstep(0.05, 0.16, day.g));
    vec3 h = normalize(uPlS + vec3(0.0, 0.0, 1.0)), sunc = vec3(1.0, 0.97, 0.93); float spec = pow(max(dot(n, h), 0.0), 60.0) * water * 0.9 * term;
    vec3 ground = day * (lit * 1.35 + 0.004) * sunc * (1.0 - 0.35 * cl) + spec * sunc;
    col = mix(ground, vec3(0.93, 0.95, 1.0) * (lit * 1.15 + 0.006), cl * 0.92); col += night * vec3(1.0, 0.75, 0.45) * 1.3 * (1.0 - term) * (1.0 - cl);
    float fres = pow(1.0 - z, 2.6); col = col * (1.0 - fres * 0.5) + vec3(0.26, 0.5, 1.0) * fres * smoothstep(-0.3, 0.4, ndl) * 1.15; col += vec3(1.0, 0.42, 0.12) * fres * 0.3 * exp(-ndl * ndl * 30.0);
  } else {
    vec3 alb = lin(textureLod(tA, uv, 0.0).rgb); float e = 1.0 / 1024.0, h0 = textureLod(tB, uv, 0.0).r, hx = textureLod(tB, uv + vec2(e, 0.0), 0.0).r, hy = textureLod(tB, uv - vec2(0.0, 2.0 * e), 0.0).r;
    vec3 east = normalize(vec3(q.z, 0.0, -q.x) + vec3(1e-5)), north = cross(q, east), qn = normalize(q - (hx - h0) * 3.0 * east - (hy - h0) * 3.0 * north), vd = toP(vec3(0.0, 0.0, 1.0));
    float mu0 = mix(max(dot(q, sp), 0.0), max(dot(qn, sp), 0.0), 0.6), mu = max(dot(qn, vd), 0.0); vis = smoothstep(-0.04, 0.06, dot(q, sp));
    col = alb * (2.1 * mu0 / (mu0 + mu + 1e-3) * 0.62 + 0.38 * mu0) * 1.9 * vec3(1.0, 0.95, 0.86) * vis;
  }
  col = pow(1.0 - exp(-col * 1.55), vec3(1.0 / 2.2)); float al = clamp((1.0 - r) / (uPix / uPlT), 0.0, 1.0); return vec4(col * al, al * vis);
}
void main() {
  vec3 d = normalize(uAv + uDr * (vS.x * uProj.x + uProj.z) + uHa * (vS.y * uProj.y + uProj.w)); float t = d.z / max(length(d.xy), 1e-4);
  vec3 c = degrade(t); if (uLun < 0.5) c *= 1.0 - 0.45 * smoothstep(0.25, 2.5, t);
  // le Soleil et son halo (dans le dos sur la vue de départ)
  float a = acos(clamp(dot(d, uSoleil), -1.0, 1.0)) * 57.29578; vec3 g;
  if (uLun > 0.5) g = vec3(1.0, 0.99, 0.97) * (1.3 * smoothstep(0.30, 0.24, a) + 0.55 * exp(-a / 0.55) + 0.16 * exp(-a / 3.0));
  else g = vec3(1.0, 0.96, 0.86) * (1.4 * smoothstep(0.34, 0.24, a) + 0.75 * exp(-a / 1.1)) + vec3(1.0, 0.80, 0.52) * 0.50 * exp(-a / 7.0) + vec3(0.95, 0.60, 0.38) * 0.34 * exp(-a / 24.0) * exp(-max(t, 0.0) * 2.2);
  c = 1.0 - (1.0 - c) * (1.0 - clamp(g, 0.0, 1.0));
  if (uPlOn > 0.5) { float w = dot(d, uPl); if (w > 0.2) { vec2 p = vec2(dot(d, uPlD), dot(d, uPlH)) / (w * uPlT); float r = length(p);
    if (r < 1.2) { vec4 h = uLun > 0.5 ? vec4(110.0, 165.0, 255.0, 0.0) / 255.0 : vec4(225.0, 232.0, 255.0, 0.0) / 255.0; float x = uLun > 0.5 ? (r - 0.96) / 0.20 : (r - 0.96) / 0.22;
      h.a = uLun > 0.5 ? (x < 0.35 ? mix(0.55, 0.16, clamp(x / 0.35, 0.0, 1.0)) : 0.16 * clamp(1.0 - (x - 0.35) / 0.65, 0.0, 1.0)) : 0.22 * clamp(1.0 - x, 0.0, 1.0);
      c = mix(c, h.rgb, h.a); vec4 P = planete(p); c = c * (1.0 - P.a) + P.rgb; } } }
  o = vec4(c, 1.0);
}`;
export const ETOILES_VS = `layout(location=0) in vec4 a; uniform mat4 uVP; uniform vec3 uCam, uPl; uniform float uPlT, uT, uTaille, uLun; out float vA;
void main() { vec3 d = a.xyz; gl_Position = uVP * vec4(uCam + d * 2000.0, 1.0); gl_Position.z = gl_Position.w * 0.99999; float m = fract(a.w * 7.13), s = fract(a.w * 91.7);
  vA = (0.25 + 0.75 * m) * (0.72 + 0.28 * sin(uT * (0.3 + 1.4 * s) + a.w * 60.0)); if (uLun < 0.5) vA *= smoothstep(0.03, 0.30, d.z) * 0.9; else vA *= smoothstep(-0.01, 0.02, d.z);
  float w = dot(d, uPl); if (w > 0.0 && length(cross(d, uPl)) < uPlT * w * 1.02) vA = 0.0; gl_PointSize = uTaille * (0.8 + 1.7 * pow(s, 5.0)); }`;
export const ETOILES_FS = `in float vA; out vec4 o; void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; float a = vA * clamp(1.6 - 1.6 * dot(p, p), 0.0, 1.0); o = vec4(vec3(a), 0.0); }`;
export const REFLET = `
uniform sampler2DArray uCielR;
vec3 cielL(vec3 R, float rug) {         // ciel de Blender pour les reflets, déjà flouté pour six rugosités
  vec2 uv = vec2(atan(R.x, R.y) / (2.0 * PI) + 0.5, 0.5 - asin(clamp(R.z, 0.02, 1.0)) / PI); float k = rug < 0.15 ? rug / 0.15 : rug < 0.3 ? 1.0 + (rug - 0.15) / 0.15 : rug < 0.5 ? 2.0 + (rug - 0.3) / 0.2 : rug < 0.75 ? 3.0 + (rug - 0.5) / 0.25 : 4.0 + (rug - 0.75) / 0.25; k = clamp(k, 0.0, 5.0); float i = floor(k);
  return mix(textureLod(uCielR, vec3(uv, i), 0.0).rgb, textureLod(uCielR, vec3(uv, min(i + 1.0, 5.0)), 0.0).rgb, k - i); }
vec2 ab(float r, float nv) { vec4 x = r * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04); float a = min(x.x * x.x, exp2(-9.28 * nv)) * x.x + x.y; return vec2(-1.04, 1.04) * a + x.zw; }
float ggx(float nh, float a) { float a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0; return a2 / (PI * d * d); }
float vis(float nl, float nv, float a) { float a2 = a * a; return 0.5 / max(1e-5, nl * sqrt(nv * nv * (1.0 - a2) + a2) + nv * sqrt(nl * nl * (1.0 - a2) + a2)); }`;
/* ------------------------------------------------------------------ sol : textures vues de dessus près du tracker, panorama au loin */
export const SOL_VS = `layout(location=0) in vec3 aP; uniform mat4 uVP; out vec3 vP; void main() { vP = aP; gl_Position = uVP * vec4(aP, 1.0); }`;
export const SOL_FS =
  COMMUN +
  PANO +
  REFLET +
  `
in vec3 vP; out vec4 o; uniform sampler2D uSolA, uSolB, uDet; uniform vec4 uSolK; uniform vec2 uRing; uniform float uPix, uGrain, uSheen, uVoile; float lumi(vec3 c) { return dot(c, vec3(0.3, 0.6, 0.1)); }      // uSolK : demi-côtés A et B, échelles de luminosité
void main() {
  float r = length(vP.xy); vec4 loin = vec4(0.0); vec3 V = uCam - vP; float D = length(V); V /= D; float k = smoothstep(uRing.x, uRing.y, r);
  if (k > 0.0) loin = pano(vP);
  vec3 c = loinAff(loin.rgb, vP, uPanoP);
  if (k < 1.0) {
    vec2 a = vP.xy / (2.0 * uSolK.x) + 0.5, b = vP.xy / (2.0 * uSolK.y) + 0.5; vec3 pr = texture(uSolB, b).rgb * uSolK.w;
    vec2 e = abs(vP.xy) / uSolK.x; float ka = smoothstep(1.0, 0.9, max(e.x, e.y)); vec3 pa = texture(uSolA, a).rgb * uSolK.z; pr = mix(pr, pa, ka);
    float fin = D * uPix * 1000.0;       // mm par pixel
    // grain : même dalle à deux échelles, sans la tourner (son ombre suit le Soleil) ; il s'efface avant de devenir plus fin qu'un pixel
    float g1 = texture(uDet, vP.xy / 0.60).r * 2.4, g2 = texture(uDet, vP.xy / 0.163 + 0.37).r * 2.4, w1 = smoothstep(3.2, 0.9, fin), w2 = smoothstep(0.75, 0.2, fin), som = lumi(pr) / max(uSolK.w * 0.35, 1e-4);
    pr *= mix(1.0, g1, uGrain * w1 * clamp(som, 0.25, 1.0)) * mix(1.0, g2, 0.55 * w2 * clamp(som, 0.25, 1.0));
    if (uLun > 0.5) pr *= retro(V); else { vec3 R = vec3(-V.xy, V.z); vec2 e2 = ab(0.85, max(V.z, 0.02)); pr += uSheen * (0.04 * e2.x + e2.y) * cielL(R, 0.8); }       // léger reflet du ciel sur la terre
    c = mix(affiche(pr), c, k);
  }
  // terre humide vue en rasant : léger voile gris, comme sur l'image de départ
  float ras = asin(clamp(V.z, 0.0, 1.0)); if (uLun < 0.5) c += (1.0 - c) * vec3(0.098, 0.066, 0.094) * uVoile * (0.42 + 0.2 * exp(-ras / 0.05)) * exp(-ras * ras / 0.10) * (0.75 + 0.25 * dot(normalize(V.xy), normalize(uSoleil.xy)));
  o = vec4(c, 1.0);
}`;
export const FOND_FS =
  COMMUN +
  PANO +
  `in vec3 vP; out vec4 o; void main() { vec4 c = pano(vP); if (c.a < 0.004) discard; o = vec4(loinAff(c.rgb / c.a, vP, uPanoP) * c.a, c.a); }`;
/* ------------------------------------------------------------------ carte d'ombre */
export const OMBRE_VS = `layout(location=0) in vec3 aP; uniform mat4 uVP; uniform vec3 uB0, uB1; void main() { gl_Position = uVP * vec4(mix(uB0, uB1, aP), 1.0); }`;
export const OMBRE_FS = `void main() {}`;
export const OMBRE_F = `
uniform sampler2DShadow uOmb; uniform sampler2D uOmbZ; uniform mat4 uOmbM; uniform vec4 uOmbK; uniform vec3 uOmbR, uOmbU;       // K : pas d'un texel, mètres par unité de profondeur, mètres par unité de largeur, décalage
const float OR = 2.39996323;
float ombre(vec3 P, vec3 N, float nl) {      // pénombre qui s'élargit avec la distance : le Soleil fait 0,53°
  vec3 s = (uOmbM * vec4(P + N * uOmbK.w * (1.0 + 3.0 * (1.0 - nl)), 1.0)).xyz; if (min(s.x, s.y) < 0.002 || max(s.x, s.y) > 0.998) return 1.0;
  vec2 pl = clamp(vec2(dot(N, uOmbR), dot(N, uOmbU)) / max(nl, 0.03), -26.0, 26.0) * uOmbK.z / uOmbK.y;
  float z = min(s.z, 0.9999), som = 0.0, n = 0.0, R = 0.005 / uOmbK.z;
  for (int i = 0; i < 10; i++) { float r = sqrt((float(i) + 0.5) / 10.0) * R, a = float(i) * OR; vec2 d = r * vec2(cos(a), sin(a)); float q = textureLod(uOmbZ, s.xy + d, 0.0).r; if (q < z + dot(pl, d) - 0.0006 / uOmbK.y) { som += q; n += 1.0; } }
  if (n < 0.5) return 1.0;
  float ray = clamp((z - som / n) * uOmbK.y * 0.0047 / uOmbK.z, 0.9 * uOmbK.x, R), v = 0.0;
  for (int i = 0; i < 16; i++) { float r = sqrt((float(i) + 0.5) / 16.0) * ray, a = float(i) * OR + 0.7; vec2 d = r * vec2(cos(a), sin(a)); v += textureLod(uOmb, vec3(s.xy + d, z + min(dot(pl, d), 0.0) - 0.0002 / uOmbK.y), 0.0); }
  return v / 16.0;
}`;
/* ------------------------------------------------------------------ tracker */
export const TRK_VS = `layout(location=0) in vec3 aP; layout(location=1) in uint aM; layout(location=2) in vec2 aN; layout(location=3) in vec4 aL; layout(location=4) in vec4 aB;
uniform mat4 uVP; uniform vec3 uB0, uB1; out vec3 vP, vN; out vec4 vL, vB; flat out int vM;
void main() { vP = mix(uB0, uB1, aP); vec3 n = vec3(aN, 1.0 - abs(aN.x) - abs(aN.y)); if (n.z < 0.0) n.xy = (1.0 - abs(n.yx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0); vN = normalize(n);
  vL = aL; vB = aB; vM = int(aM); gl_Position = uVP * vec4(vP, 1.0); }`;
export const TRK_FS =
  COMMUN +
  CIEL_F +
  OMBRE_F +
  REFLET +
  `
in vec3 vP, vN; in vec4 vL, vB; flat in int vM; out vec4 o;
uniform vec4 uM0[24], uM1[24]; uniform float uLref, uRL, uRk; uniform sampler2D uCel, uSolR; uniform vec3 uCel0, uCel1, uCel2, uLoinS; uniform vec4 uCelB; uniform int uCelM; 
float h1(vec3 p) { p = fract(p * 0.3183099 + vec3(0.71, 0.113, 0.419)); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float bruit(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(h1(i), h1(i + vec3(1, 0, 0)), f.x), mix(h1(i + vec3(0, 1, 0)), h1(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(h1(i + vec3(0, 0, 1)), h1(i + vec3(1, 0, 1)), f.x), mix(h1(i + vec3(0, 1, 1)), h1(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
vec3 solL(vec3 P, vec3 R, float rug) {  // sol reflété : le point visé, plus ou moins flou
  vec3 r = normalize(vec3(R.xy, min(R.z, -0.05 - 0.25 * rug))); float t = max(P.z, 0.02) / -r.z; vec2 q = P.xy + r.xy * t; float k = smoothstep(uRL, uRL * 0.75, max(abs(q.x), abs(q.y)));
  float lod = log2(1.0 + 2.0 * t * (0.006 + 1.7 * rug * rug) * float(textureSize(uSolR, 0).x) / (2.0 * uRL)); vec3 c = mix(uLoinS, textureLod(uSolR, clamp(q / (2.0 * uRL) + 0.5, 0.0, 1.0), lod).rgb * uRk, k); if (uLun > 0.5) c *= retro(-r); return c; }
vec3 milieu(vec3 P, vec3 R, float rug) { float k = 0.015 + 1.9 * rug * rug; return mix(solL(P, R, rug), cielL(R, rug), 0.5 + 0.5 * R.z / sqrt(R.z * R.z + k * k)); }      // part du reflet qui passe au-dessus de l'horizon
void main() {
  vec3 N = normalize(vN), V = uCam - vP; float D = length(V); V /= D; float nv = dot(N, V); if (nv < 0.02) { N = normalize(N + V * (0.02 - nv)); nv = 0.02; }
  vec4 m0 = uM0[vM], m1 = uM1[vM]; vec3 base = m0.rgb; float metal = m0.a, rug = m1.x, rub = 0.0;
  if (vM == uCelM) { vec3 q = vP - uCel0; vec2 uv = (vec2(dot(q, uCel1), dot(q, uCel2)) - uCelB.xy) / (uCelB.zw - uCelB.xy); vec4 c = texture(uCel, vec2(uv.x, 1.0 - uv.y));       // cellules : une image sur la face avant
    if (dot(N, cross(uCel1, uCel2)) > 0.5 && min(uv.x, uv.y) > 0.0 && max(uv.x, uv.y) < 1.0) { base = c.rgb; rub = c.a; } }
  else { float f = clamp(1.4 - D * 0.45, 0.0, 1.0); if (f > 0.0) { vec3 q = vP * 160.0; float n = bruit(q) * 0.6 + bruit(q * 2.6) * 0.4; rug *= 1.0 + (n - 0.5) * m1.w * f; } }
  vec3 M = vL.rgb * vL.rgb * uLref; float ao = vL.a; vec3 bn = vB.xyz; float lb = length(bn); bn = lb > 0.02 ? bn / lb : N;
  float nl = dot(N, uSoleil), so = nl > 0.0 ? ombre(vP, N, nl) : 0.0; nl = max(nl, 0.0); vec3 E = uSoleilE * so * nl * smoothstep(0.01, 0.09, nl);
  vec3 F0 = mix(mix(vec3(0.04), base, metal), vec3(0.62, 0.63, 0.65), rub), dif = base * (1.0 - metal) * 0.96, L = dif * (M + E / PI);
  float a = max(rug * rug, 0.006); vec3 H = normalize(V + uSoleil), R = reflect(-V, N); float nh = max(dot(N, H), 0.0), vh = max(dot(V, H), 0.0);
  L += E * ggx(nh, a) * vis(max(nl, 1e-3), nv, a) * (F0 + (1.0 - F0) * pow(1.0 - vh, 5.0));
  // reflets : cône dégagé (cuit) contre cône du reflet
  float av = acos(clamp(sqrt(1.0 - clamp(ao, 0.0, 0.999)), 0.0, 1.0)), as = 0.10 + 1.0 * rug, ang = acos(clamp(dot(bn, R), -1.0, 1.0)), oc = smoothstep(0.0, 1.0, clamp((av + as - ang) / (2.0 * min(av, as) + 0.02), 0.0, 1.0));
  vec2 e = ab(rug, nv); vec3 loc = M * mix(0.55, 0.8, metal);
  L += mix(loc, milieu(vP, R, rug), oc) * (F0 * e.x + e.y);
  if (m1.y > 0.0) { float ac = max(m1.z * m1.z, 0.0046), Fc = 0.04 + 0.96 * pow(1.0 - nv, 5.0); L *= 1.0 - Fc; L += Fc * mix(loc, milieu(vP, R, 0.0), smoothstep(0.0, 1.0, clamp((av + 0.30 - ang) / 0.6, 0.0, 1.0))); L += E * ggx(nh, ac) * vis(max(nl, 1e-3), nv, ac) * (0.04 + 0.96 * pow(1.0 - vh, 5.0)); }
  o = vec4(affiche(L), 1.0);
}`;
