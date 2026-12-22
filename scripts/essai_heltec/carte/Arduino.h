#pragma once
// Fausse carte : ce que les deux programmes demandent à la vraie, branché sur le monde simulé (monde.cpp).
// CARTE vaut 0 pour le Heltec, 1 pour l'ESP32-C3 : chacune a son horloge, ses broches et ses liaisons série.
#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <functional>
#include <string>
#include <sys/time.h>
#include "monde.h"

#define ARDUINO_USB_CDC_ON_BOOT 1
enum { LOW, HIGH };
enum { INPUT = 1, OUTPUT = 3, INPUT_PULLUP = 5 };
#define SERIAL_8N1 0x800001c
#define constrain(x, a, b) ((x) < (a) ? (a) : ((x) > (b) ? (b) : (x)))
#define radians(d) ((d) * 0.017453292519943295)
#define degrees(r) ((r) * 57.29577951308232)
using std::isnan;
using std::max;
using std::min;

inline uint32_t micros() { return (uint32_t)mondeMicros(CARTE); }
inline uint32_t millis() { return (uint32_t)(mondeMicros(CARTE) / 1000); }
inline void delay(uint32_t ms) { mondeAttendre(CARTE, ms * 1000ULL); }
inline void pinMode(uint8_t b, int mode) { mondeMode(CARTE, b, mode); }
inline void digitalWrite(uint8_t b, int v) { mondeEcrire(CARTE, b, v); }
inline int  digitalRead(uint8_t b) { return mondeLire(CARTE, b); }
inline void enableLoopWDT() { mondeChien(CARTE, true); }
inline void feedLoopWDT() { mondeChien(CARTE, false); }
inline bool setCpuFrequencyMhz(uint32_t) { return true; }
#define time(p) mondeHeure()
#define settimeofday(v, z) mondeRegler((v)->tv_sec)
#define SET_LOOP_TASK_STACK_SIZE(n)  static_assert(n > 0)
#define configTime(a, b, serveur) mondeNtp()

struct Texte {                         // print et printf, communs à toutes les liaisons
  int port;
  explicit Texte(int p) : port(p) {}
  void print(const char *s) { mondeEnvoyer(CARTE, port, s, strlen(s)); }
  void println(const char *s) { print(s); print("\r\n"); }
  void printf(const char *f, ...) __attribute__((format(printf, 2, 3))) {
    char b[600];
    va_list v;
    va_start(v, f);
    vsnprintf(b, sizeof b, f, v);
    va_end(v);
    print(b);
  }
  int available() { return mondeRecu(CARTE, port, false); }
  int read() { return mondeRecu(CARTE, port, true); }
};
struct HardwareSerial : Texte {
  using Texte::Texte;
  void begin(unsigned long, int, int, int) {}
  void end() {}
};
struct HWCDC : Texte {                 // l'USB du Heltec
  using Texte::Texte;
  void begin(unsigned long) {}
  void setTxBufferSize(int) {}
  void setTxTimeoutMs(int) {}
  static bool isPlugged() { return mondeUsb(); }
};
static HWCDC Serial(0);
static HardwareSerial Serial1(1), Serial2(2);
