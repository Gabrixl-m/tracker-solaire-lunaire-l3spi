#pragma once
#include "Arduino.h"
struct TwoWire {
  uint8_t adresse = 0, tampon[8] = {}, n = 0, lu = 0;
  bool begin(int, int) { return true; }
  void beginTransmission(uint8_t a) { adresse = a; n = 0; }
  size_t write(uint8_t v) { tampon[n++] = v; return 1; }
  uint8_t endTransmission() { return mondeI2cEcrire(adresse, tampon, n) ? 0 : 2; }
  size_t requestFrom(uint8_t a, size_t k) { lu = 0; return mondeI2cLire(a, tampon, k) ? k : 0; }
  int read() { return tampon[lu++]; }
};
static TwoWire Wire;
