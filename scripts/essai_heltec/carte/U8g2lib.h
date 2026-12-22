#pragma once
#include "Arduino.h"
#define U8G2_R0 0
#define u8g2_font_6x12_tf 0
struct U8G2_SSD1306_128X64_NONAME_F_SW_I2C {
  std::string lignes;
  U8G2_SSD1306_128X64_NONAME_F_SW_I2C(int, int, int, int) {}
  void begin() {}
  void setFont(int) {}
  void setPowerSave(int) {}
  void clearBuffer() { lignes.clear(); }
  void drawUTF8(int, int, const char *l) { lignes += l; lignes += "\n"; }
  void sendBuffer() { delay(90); mondeEcran(lignes.c_str()); }
};
