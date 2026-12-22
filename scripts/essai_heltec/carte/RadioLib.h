#pragma once
#include "Arduino.h"
#define RADIOLIB_VERSION_MAJOR 8
#define RADIOLIB_ERR_NONE 0
enum RadioLibTCXOVoltage_t { VoltageNone, Voltage1V6, Voltage1V8 };
struct ConfigLoRa_t { uint32_t frequency, bandwidth; uint8_t spreadingFactor, codingRate, syncWord; int8_t power; uint16_t preambleLength; };
struct Module { Module(int, int, int, int) {} };
struct SX1262 {
  RadioLibTCXOVoltage_t tcxoVoltage = Voltage1V6;
  SX1262(Module *) {}
  int begin(const ConfigLoRa_t &c) { return c.frequency == 868100000 && c.spreadingFactor == 9 && tcxoVoltage == Voltage1V8 ? 0 : -1; }
  int sleep() { return 0; }
  int transmit(const uint8_t *o, size_t n) { return mondeEmettre(o, n); }
};
