// Cuit la lumière indirecte sur le tracker (ciel + sol + rebonds entre pièces), avec affinage du maillage là où elle varie.
//   cuire entree.bin sortie.bin [tolérance] [rayons] [passes d'affinage] [plus petite arête, en m]
// Le Soleil direct n'est pas cuit : la page le calcule en temps réel, avec une carte d'ombre.
#include <embree4/rtcore.h>
#include <tbb/parallel_for.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <unordered_map>
#include <vector>
using namespace std;
struct V3 {
  float x, y, z;
};
static V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V3 operator*(V3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static V3 operator*(V3 a, V3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static float len(V3 a) { return sqrtf(dot(a, a)); }
static V3 norm(V3 a) {
  float l = len(a);
  return l > 1e-20f ? a * (1 / l) : V3{0, 0, 1};
}
const float PI = 3.14159265f;

struct Mesh {
  vector<V3> P, N;
  vector<array<int, 3>> F;
  vector<int> part;
};
static Mesh M;
static vector<array<float, 4>> props;
static vector<V3> env, solr;
static int eW, eH, gN, hN;
static float gL, hL;
static vector<float> haut;
static V3 sun, sunE;
static int ON;  // ON : réflexion de type Oren-Nayar pour le régolithe
static RTCScene sc;

static V3 ciel(V3 d) {
  float u = 0.5f + atan2f(d.x, d.y) / (2 * PI), v = 0.5f - asinf(max(-1.f, min(1.f, d.z))) / PI;
  int i = min(eH - 1, max(0, int(v * eH))), j = min(eW - 1, max(0, int(u * eW)));
  return env[i * eW + j];
}
static V3 sol(V3 p, V3 d) {
  float x = max(-gL * 0.98f, min(gL * 0.98f, p.x)), y = max(-gL * 0.98f, min(gL * 0.98f, p.y));
  float fx = (x + gL) / (2 * gL) * gN - 0.5f, fy = (y + gL) / (2 * gL) * gN - 0.5f;
  int i = max(0, min(gN - 2, int(fx))), j = max(0, min(gN - 2, int(fy)));
  fx -= i;
  fy -= j;
  V3 c = (solr[j * gN + i] * (1 - fx) + solr[j * gN + i + 1] * fx) * (1 - fy) +
         (solr[(j + 1) * gN + i] * (1 - fx) + solr[(j + 1) * gN + i + 1] * fx) * fy;
  if (ON) {
    float nl = sun.z, nv = max(0.f, -d.z), t = -dot(sun, d) - nl * nv;
    if (t > 0) t /= max(nl, nv) + 1e-6f;
    c = c * max(0.f, 1 + t);
  }
  return c;
}
struct Hit {
  float t;
  int geom, prim;
  V3 ng;
};
static bool tir(V3 o, V3 d, float tn, float tf, Hit& h) {
  RTCRayHit r;
  r.ray.org_x = o.x;
  r.ray.org_y = o.y;
  r.ray.org_z = o.z;
  r.ray.dir_x = d.x;
  r.ray.dir_y = d.y;
  r.ray.dir_z = d.z;
  r.ray.tnear = tn;
  r.ray.tfar = tf;
  r.ray.mask = -1;
  r.ray.flags = 0;
  r.ray.time = 0;
  r.hit.geomID = RTC_INVALID_GEOMETRY_ID;
  r.hit.instID[0] = RTC_INVALID_GEOMETRY_ID;
  rtcIntersect1(sc, &r);
  if (r.hit.geomID == RTC_INVALID_GEOMETRY_ID) return false;
  h.t = r.ray.tfar;
  h.geom = r.hit.geomID;
  h.prim = r.hit.primID;
  h.ng = norm({r.hit.Ng_x, r.hit.Ng_y, r.hit.Ng_z});
  return true;
}
static bool cache(V3 o, V3 d) {
  RTCRay r;
  r.org_x = o.x;
  r.org_y = o.y;
  r.org_z = o.z;
  r.dir_x = d.x;
  r.dir_y = d.y;
  r.dir_z = d.z;
  r.tnear = 1e-5f;
  r.tfar = 30;
  r.mask = -1;
  r.flags = 0;
  r.time = 0;
  rtcOccluded1(sc, &r);
  return r.tfar < 0;
}
static void base(
    V3 n, V3& a,
    V3& b) {  // même normale -> même repère, et il tourne sans saut autour d'un tube vertical (pas de bruit d'un point à l'autre)
  a = fabsf(n.z) < 0.97f ? norm(cross({0, 0, 1}, n)) : norm(cross({0, 1, 0}, n));
  b = cross(n, a);
}
static float vdc(uint32_t i) {
  i = (i << 16) | (i >> 16);
  i = ((i & 0x55555555u) << 1) | ((i & 0xAAAAAAAAu) >> 1);
  i = ((i & 0x33333333u) << 2) | ((i & 0xCCCCCCCCu) >> 2);
  i = ((i & 0x0F0F0F0Fu) << 4) | ((i & 0xF0F0F0F0u) >> 4);
  i = ((i & 0x00FF00FFu) << 8) | ((i & 0xFF00FF00u) >> 8);
  return i * 2.3283064365386963e-10f;
}
static V3 cosdir(V3 n, float u, float v) {
  V3 a, b;
  base(n, a, b);
  float r = sqrtf(u), p = 2 * PI * v;
  return norm(a * (r * cosf(p)) + b * (r * sinf(p)) + n * sqrtf(max(0.f, 1 - u)));
}

struct Lum {
  V3 L;
  V3 bent;
  float ao;
};
static V3 radiance(V3 o, V3 d, int prof, uint32_t g, bool* trk) {
  Hit h;
  if (!tir(o, d, prof ? 1e-5f : 0.f, 1e9f, h)) {
    if (trk) *trk = false;
    return ciel(d);
  }
  V3 p = o + d * h.t;
  if (h.geom == 1) {
    if (trk) *trk = false;
    return sol(p, d);
  }
  if (trk) *trk = true;
  if (dot(h.ng, d) > 0) return {0, 0, 0};  // vu de l'intérieur d'une pièce
  auto& q = props[M.part[h.prim]];
  V3 alb{q[0], q[1], q[2]};
  V3 po = p + h.ng * 2e-5f;
  float c = dot(h.ng, sun);
  V3 L{0, 0, 0};
  if (c > 0 && !cache(po, sun)) L = L + alb * sunE * (c / PI);
  if (prof < 2) {
    float u = fmodf(vdc(g * 7 + 3 + prof * 31) + 0.37f, 1.f), v = fmodf(g * 0.61803399f + 0.21f * prof, 1.f);
    L = L + alb * radiance(po, cosdir(h.ng, u, v), prof + 1, g * 13 + 5, nullptr);
  }
  return L;
}
static int NR = 256;
static Lum eclaire(V3 p, V3 n) {
  Lum r{{0, 0, 0}, {0, 0, 0}, 0};
  V3 o = p + n * 5e-5f;
  for (int i = 0; i < NR; i++) {
    V3 d = cosdir(n, (i + 0.5f) / NR, vdc(i));
    bool t;
    V3 L = radiance(o, d, 0, i, &t);
    r.L = r.L + L;
    if (!t) {
      r.ao += 1;
      r.bent = r.bent + d;
    }
  }
  r.L = r.L * (1.f / NR);
  r.ao /= NR;
  r.bent = r.bent * (1.f / NR);
  return r;
}
static void rd(void* p, size_t s, size_t n, FILE* f) {
  if (fread(p, s, n, f) != n) {
    fprintf(stderr, "lecture\n");
    exit(1);
  }
}

int main(int ac, char** av) {
  auto t0 = chrono::steady_clock::now();
  auto T = [&] { return chrono::duration<double>(chrono::steady_clock::now() - t0).count(); };
  float tol = ac > 3 ? atof(av[3]) : 0.035f;
  if (ac > 4) NR = atoi(av[4]);
  int passes = ac > 5 ? atoi(av[5]) : 4;
  float LMIN = ac > 6 ? atof(av[6]) : 0.0012f;
  FILE* f = fopen(av[1], "rb");
  int nV, nF, nP;
  int hd[8];
  rd(hd, 4, 8, f);
  nV = hd[0];
  nF = hd[1];
  nP = hd[2];
  eW = hd[3];
  eH = hd[4];
  gN = hd[5];
  hN = hd[6];
  ON = hd[7];
  float fl[9];
  rd(fl, 4, 9, f);
  sun = norm({fl[0], fl[1], fl[2]});
  sunE = {fl[3], fl[4], fl[5]};
  gL = fl[6];
  hL = fl[7];
  float ref = fl[8];
  M.P.resize(nV);
  M.N.resize(nV);
  M.F.resize(nF);
  M.part.resize(nF);
  props.resize(nP);
  env.resize(eW * eH);
  solr.resize(gN * gN);
  haut.resize(hN * hN);
  rd(M.P.data(), 12, nV, f);
  rd(M.N.data(), 12, nV, f);
  rd(M.F.data(), 12, nF, f);
  rd(M.part.data(), 4, nF, f);
  rd(props.data(), 16, nP, f);
  rd(env.data(), 12, eW * eH, f);
  rd(solr.data(), 12, gN * gN, f);
  rd(haut.data(), 4, hN * hN, f);
  fclose(f);
  RTCDevice dev = rtcNewDevice(nullptr);
  sc = rtcNewScene(dev);
  rtcSetSceneBuildQuality(sc, RTC_BUILD_QUALITY_HIGH);
  rtcSetSceneFlags(sc, RTC_SCENE_FLAG_ROBUST);
  auto ajoute = [&](const V3* P, int n, const array<int, 3>* F, int m) {
    RTCGeometry g = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE);
    float* vb = (float*)rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, 12, n);
    for (int i = 0; i < n; i++) {
      vb[3 * i] = P[i].x;
      vb[3 * i + 1] = P[i].y;
      vb[3 * i + 2] = P[i].z;
    }
    unsigned* ib = (unsigned*)rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, m);
    for (int i = 0; i < m; i++)
      for (int k = 0; k < 3; k++) ib[3 * i + k] = F[i][k];
    rtcCommitGeometry(g);
    rtcAttachGeometry(sc, g);
    rtcReleaseGeometry(g);
  };
  {
    auto F2 = M.F;
    for (int i = 0; i < nF; i++)
      if (props[M.part[i]][3] > 1.5f) F2[i] = {0, 0, 0};
    ajoute(M.P.data(), nV, F2.data(), nF);
  }  // les cellules (0,15 mm) ne font pas d'ombre au stratifié
  {  // sol : grille de hauteurs, prolongée très loin à plat
    vector<V3> P;
    vector<array<int, 3>> G;
    auto X = [&](int i) { return i == 0 ? -400.f : i == hN - 1 ? 400.f : ((i + 0.5f) / hN * 2 - 1) * hL; };
    for (int j = 0; j < hN; j++)
      for (int i = 0; i < hN; i++) P.push_back({X(i), X(j), haut[j * hN + i]});
    for (int j = 0; j + 1 < hN; j++)
      for (int i = 0; i + 1 < hN; i++) {
        int a = j * hN + i;
        G.push_back({a, a + 1, a + hN + 1});
        G.push_back({a, a + hN + 1, a + hN});
      }
    ajoute(P.data(), P.size(), G.data(), G.size());
  }
  rtcCommitScene(sc);
  fprintf(stderr, "scène %.1f s\n", T());

  // triangles que rien ne peut montrer de l'extérieur : aucun rayon ne s'en échappe
  vector<char> vu(nF, 0);
  tbb::parallel_for(0, nF, [&](int i) {
    V3 a = M.P[M.F[i][0]], b = M.P[M.F[i][1]], c = M.P[M.F[i][2]], n = norm(M.N[M.F[i][0]] + M.N[M.F[i][1]] + M.N[M.F[i][2]]);
    for (int k = 0; k < 700 && !vu[i]; k++) {
      float u = vdc(k * 3 + 1), v = vdc(k * 5 + 2);
      if (u + v > 1) {
        u = 1 - u;
        v = 1 - v;
      }
      u = 0.03f + 0.91f * u;
      v = 0.03f + 0.91f * v;
      if (u + v > 0.97f) continue;
      V3 p = a * (1 - u - v) + b * u + c * v;
      Hit h;
      V3 d = cosdir(n, vdc(k), fmodf(k * 0.61803399f, 1.f));
      if (!tir(p + n * 3e-5f, d, 0, 1e9f, h) || h.geom == 1) vu[i] = 1;
    }
  });
  {
    vector<char> sv(nV, 0);
    for (int i = 0; i < nF; i++)
      if (vu[i])
        for (int k = 0; k < 3; k++) sv[M.F[i][k]] = 1;
    for (int i = 0; i < nF; i++)
      if (!vu[i] && (sv[M.F[i][0]] || sv[M.F[i][1]] || sv[M.F[i][2]])) vu[i] = 1;
  }  // et leurs voisins, dont un coin peut se voir
  // maillage à éclairer (l'original reste dans la scène Embree)
  vector<V3> P, N;
  vector<array<int, 3>> F;
  vector<int> part;
  {
    vector<int> mp(nV, -1);
    for (int i = 0; i < nF; i++)
      if (vu[i]) {
        array<int, 3> t;
        for (int k = 0; k < 3; k++) {
          int v = M.F[i][k];
          if (mp[v] < 0) {
            mp[v] = P.size();
            P.push_back(M.P[v]);
            N.push_back(M.N[v]);
          }
          t[k] = mp[v];
        }
        F.push_back(t);
        part.push_back(M.part[i]);
      }
  }
  fprintf(stderr, "visibles : %zu triangles sur %d, %zu sommets, %.1f s\n", F.size(), nF, P.size(), T());

  vector<Lum> E(P.size());
  vector<V3> rentre(P.size(), V3{0, 0, 0});
  auto calc_rentre = [&](size_t i0) {  // petit recul vers l'intérieur de la face, pour les sommets posés dans un angle
    vector<V3> s(P.size(), V3{0, 0, 0});
    vector<float> w(P.size(), 0);
    for (auto& t : F) {
      V3 c = (P[t[0]] + P[t[1]] + P[t[2]]) * (1 / 3.f);
      for (int k = 0; k < 3; k++) {
        V3 q = c - P[t[k]];
        float l = len(q);
        if (l > 1e-9f) {
          s[t[k]] = s[t[k]] + q * (1 / l);
          w[t[k]] += 1;
        }
      }
    }
    rentre.resize(P.size());
    for (size_t i = i0; i < P.size(); i++) {
      V3 q = s[i] * (1 / max(1.f, w[i]));
      float l = len(q);
      rentre[i] = l > 0.15f ? q * (2.5e-4f / l) : V3{0, 0, 0};
    }
  };
  calc_rentre(0);
  tbb::parallel_for(size_t(0), P.size(), [&](size_t i) { E[i] = eclaire(P[i] + rentre[i], N[i]); });
  fprintf(stderr, "éclairage de départ %.1f s\n", T());
  auto enc = [&](const Lum& l) {
    return V3{sqrtf(max(0.f, l.L.x) / ref), sqrtf(max(0.f, l.L.y) / ref), sqrtf(max(0.f, l.L.z) / ref)};
  };
  for (int it = 0; it < passes; it++) {
    // identité géométrique des sommets (deux faces voisines ont leurs propres sommets, au même endroit)
    vector<int> gid(P.size());
    {
      unordered_map<uint64_t, vector<int>> H;
      H.reserve(P.size() * 2);
      const float s = 3e-5f;
      auto key = [](int64_t a, int64_t b, int64_t c) { return uint64_t(a * 73856093ll ^ b * 19349663ll ^ c * 83492791ll); };
      for (size_t i = 0; i < P.size(); i++) {
        int64_t a = floor(P[i].x / s), b = floor(P[i].y / s), c = floor(P[i].z / s);
        int g = -1;
        for (int d = 0; d < 27 && g < 0; d++) {
          auto z = H.find(key(a + d % 3 - 1, b + d / 3 % 3 - 1, c + d / 9 - 1));
          if (z != H.end())
            for (int j : z->second)
              if (len(P[j] - P[i]) < 1.2e-5f) {
                g = gid[j];
                break;
              }
        }
        if (g < 0) g = i;
        gid[i] = g;
        H[key(a, b, c)].push_back(i);
      }
    }
    struct Ar {
      int a, b;
    };
    vector<Ar> A;
    unordered_map<uint64_t, int> ia;
    ia.reserve(F.size() * 2);
    vector<array<int, 3>> FE(F.size());
    for (size_t i = 0; i < F.size(); i++)
      for (int k = 0; k < 3; k++) {
        int a = F[i][k], b = F[i][(k + 1) % 3];
        uint64_t q = (uint64_t(min(a, b)) << 32) | uint32_t(max(a, b));
        auto z = ia.emplace(q, (int)A.size());
        if (z.second) A.push_back({min(a, b), max(a, b)});
        FE[i][k] = z.first->second;
      }
    vector<Lum> EM(A.size());
    vector<char> cut(A.size(), 0), fait(A.size(), 0);
    tbb::parallel_for(size_t(0), A.size(), [&](size_t i) {
      V3 a = P[A[i].a], b = P[A[i].b];
      float L = len(a - b);
      if (L < 2 * LMIN) return;
      V3 ea = enc(E[A[i].a]), eb = enc(E[A[i].b]);
      if (it > 0 && fabsf(ea.y - eb.y) < 0.15f * tol && L < 0.006f) return;
      EM[i] = eclaire((a + b) * 0.5f + (rentre[A[i].a] + rentre[A[i].b]) * 0.5f, norm(N[A[i].a] + N[A[i].b]));
      fait[i] = 1;
      V3 em = enc(EM[i]), m = (ea + eb) * 0.5f;
      float e = max(fabsf(em.x - m.x), max(fabsf(em.y - m.y), fabsf(em.z - m.z)));
      float ea_ = fabsf(EM[i].ao - 0.5f * (E[A[i].a].ao + E[A[i].b].ao)) * 0.5f;
      if (max(e, ea_) > tol) cut[i] = 1;
    });
    unordered_map<uint64_t, char> gc;
    auto gk = [&](int i) {
      int a = gid[A[i].a], b = gid[A[i].b];
      return (uint64_t(min(a, b)) << 32) | uint32_t(max(a, b));
    };
    for (size_t i = 0; i < A.size(); i++)
      if (cut[i]) gc[gk(i)] = 1;
    int nc = 0;
    vector<int> mid(A.size(), -1);
    for (size_t i = 0; i < A.size(); i++)
      if (gc.count(gk(i))) {
        mid[i] = P.size();
        nc++;
        P.push_back((P[A[i].a] + P[A[i].b]) * 0.5f);
        N.push_back(norm(N[A[i].a] + N[A[i].b]));
        E.push_back(EM[i]);
        fait.push_back(0);
        if (!fait[i]) {
          E.back().ao = -1;
        }
      }
    vector<array<int, 3>> F2;
    vector<int> p2;
    for (size_t i = 0; i < F.size(); i++) {
      int a = F[i][0], b = F[i][1], c = F[i][2], m0 = mid[FE[i][0]], m1 = mid[FE[i][1]], m2 = mid[FE[i][2]];
      int k = (m0 >= 0) + (m1 >= 0) + (m2 >= 0);
      auto add = [&](int x, int y, int z) {
        F2.push_back({x, y, z});
        p2.push_back(part[i]);
      };
      if (!k) {
        add(a, b, c);
        continue;
      }
      if (k == 3) {
        add(a, m0, m2);
        add(m0, b, m1);
        add(m2, m1, c);
        add(m0, m1, m2);
        continue;
      }
      while ((k == 1 && m0 < 0) || (k == 2 && m2 >= 0)) {
        int t = a;
        a = b;
        b = c;
        c = t;
        t = m0;
        m0 = m1;
        m1 = m2;
        m2 = t;
      }
      if (k == 1) {
        add(a, m0, c);
        add(m0, b, c);
      } else {
        add(m0, b, m1);
        if (len(P[a] - P[m1]) < len(P[m0] - P[c])) {
          add(a, m0, m1);
          add(a, m1, c);
        } else {
          add(a, m0, c);
          add(m0, m1, c);
        }
      }
    }
    size_t n0 = rentre.size();
    F.swap(F2);
    part.swap(p2);
    calc_rentre(n0);
    tbb::parallel_for(n0, P.size(), [&](size_t i) {
      if (E[i].ao < 0) E[i] = eclaire(P[i] + rentre[i], N[i]);
    });
    fprintf(stderr, "passe %d : %d arêtes coupées -> %zu triangles, %zu sommets, %.1f s\n", it, nc, F.size(), P.size(), T());
    if (nc < 200) break;
  }
  FILE* o = fopen(av[2], "wb");
  int h2[2] = {(int)P.size(), (int)F.size()};
  fwrite(h2, 4, 2, o);
  fwrite(P.data(), 12, P.size(), o);
  fwrite(N.data(), 12, N.size(), o);
  fwrite(F.data(), 12, F.size(), o);
  fwrite(part.data(), 4, part.size(), o);
  vector<float> q;
  for (auto& e : E) {
    q.insert(q.end(), {e.L.x, e.L.y, e.L.z, e.bent.x, e.bent.y, e.bent.z, e.ao});
  }
  fwrite(q.data(), 4, q.size(), o);
  fclose(o);
  fprintf(stderr, "fini %.1f s\n", T());
}
