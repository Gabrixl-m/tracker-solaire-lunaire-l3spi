#pragma once
#include "Arduino.h"
enum { WIFI_OFF, WIFI_STA, WL_CONNECTED = 3 };
struct Adresse { std::string toString() { return "192.168.1.40"; } };
struct WiFiClass {
  void mode(int m) { if (m == WIFI_OFF) mondeWifi(0); }
  void begin(const char *, const char *) { mondeWifi(1); }
  int status() { return mondeWifi(-1) ? WL_CONNECTED : 0; }
  Adresse localIP() { return {}; }
  void disconnect(bool) {}
};
static WiFiClass WiFi;
