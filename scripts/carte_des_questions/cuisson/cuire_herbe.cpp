// Soleil et ciel reçus par chaque brin d'herbe, à trois hauteurs (ombre des autres brins, du tracker, du sol).
//   cuire_herbe entree.bin sortie.bin
#include <embree4/rtcore.h>
#include <tbb/parallel_for.h>
#include <cmath>
#include <cstdio>
#include <vector>
#include <array>
using namespace std;
static void rd(void* p, size_t s, size_t n, FILE* f) {
  if (fread(p, s, n, f) != n) {
    fprintf(stderr, "lecture\n");
    exit(1);
  }
}
int main(int ac, char** av) {
  FILE* f = fopen(av[1], "rb");
  int h[8];
  rd(h, 4, 8, f);
  int nTy = h[0], nI = h[1], nB = h[2], nTV = h[3], nTF = h[4], nHV = h[5], nHF = h[6];
  float sun[3];
  rd(sun, 4, 3, f);
  RTCDevice dev = rtcNewDevice(nullptr);
  RTCScene top = rtcNewScene(dev);
  vector<RTCScene> ty(nTy);
  auto tri = [&](RTCScene s, const vector<float>& V, const vector<int>& F) {
    RTCGeometry g = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE);
    float* vb = (float*)rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, 12, V.size() / 3);
    copy(V.begin(), V.end(), vb);
    unsigned* ib = (unsigned*)rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, F.size() / 3);
    copy(F.begin(), F.end(), ib);
    rtcCommitGeometry(g);
    rtcAttachGeometry(s, g);
    rtcReleaseGeometry(g);
  };
  for (int i = 0; i < nTy; i++) {
    int n[2];
    rd(n, 4, 2, f);
    vector<float> V(n[0] * 3);
    vector<int> F(n[1] * 3);
    rd(V.data(), 4, V.size(), f);
    rd(F.data(), 4, F.size(), f);
    ty[i] = rtcNewScene(dev);
    tri(ty[i], V, F);
    rtcCommitScene(ty[i]);
  }
  vector<int> it(nI);
  vector<float> im(nI * 12);
  rd(it.data(), 4, nI, f);
  rd(im.data(), 4, nI * 12, f);
  for (int i = 0; i < nI; i++) {
    RTCGeometry g = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_INSTANCE);
    rtcSetGeometryInstancedScene(g, ty[it[i]]);
    rtcSetGeometryTimeStepCount(g, 1);
    rtcSetGeometryTransform(g, 0, RTC_FORMAT_FLOAT3X4_ROW_MAJOR, &im[i * 12]);
    rtcCommitGeometry(g);
    rtcAttachGeometry(top, g);
    rtcReleaseGeometry(g);
  }
  {
    vector<float> V(nTV * 3);
    vector<int> F(nTF * 3);
    rd(V.data(), 4, V.size(), f);
    rd(F.data(), 4, F.size(), f);
    tri(top, V, F);
  }
  {
    vector<float> V(nHV * 3);
    vector<int> F(nHF * 3);
    rd(V.data(), 4, V.size(), f);
    rd(F.data(), 4, F.size(), f);
    tri(top, V, F);
  }
  rtcCommitScene(top);
  struct Br {
    float b[3], u[3], q[3];
  };
  vector<Br> B(nB);
  rd(B.data(), sizeof(Br), nB, f);
  fclose(f);
  vector<array<unsigned char, 6>> o(nB);
  auto occ = [&](const float* p, float x, float y, float z) {
    RTCRay r;
    r.org_x = p[0];
    r.org_y = p[1];
    r.org_z = p[2];
    r.dir_x = x;
    r.dir_y = y;
    r.dir_z = z;
    r.tnear = 0.0025f;
    r.tfar = 60;
    r.mask = -1;
    r.flags = 0;
    r.time = 0;
    rtcOccluded1(top, &r);
    return r.tfar < 0;
  };
  tbb::parallel_for(0, nB, [&](int i) {
    const float C[3] = {0.18f, 0.5f, 0.88f};
    for (int k = 0; k < 3; k++) {
      int s = 0, a = 0;
      const int NS = 10, NA = 20;
      for (int j = 0; j < NS; j++) {
        float t = C[k] + ((j + 0.5f) / NS - 0.5f) * 0.26f, p[3];
        for (int c = 0; c < 3; c++) p[c] = B[i].b[c] + B[i].u[c] * t + B[i].q[c] * t * t;
        s += !occ(p, sun[0], sun[1], sun[2]);
      }
      for (int j = 0; j < NA; j++) {
        float t = C[k] + ((j % 5 + 0.5f) / 5 - 0.5f) * 0.26f, p[3];
        for (int c = 0; c < 3; c++) p[c] = B[i].b[c] + B[i].u[c] * t + B[i].q[c] * t * t;
        float z = (j + 0.5f) / NA, r = sqrtf(1 - z * z), an = j * 2.39996f + i * 0.7f;
        a += !occ(p, r * cosf(an), r * sinf(an), z);
      }
      o[i][k] = lroundf(s * 15.f / NS);
      o[i][3 + k] = lroundf(a * 15.f / NA);
    }
  });
  f = fopen(av[2], "wb");
  fwrite(o.data(), 6, nB, f);
  fclose(f);
  fprintf(stderr, "%d brins\n", nB);
}
