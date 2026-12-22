#pragma once
#include "Arduino.h"
struct Preferences {
  bool begin(const char *) { return true; }
  size_t putBytes(const char *c, const void *v, size_t n) { return mondeMemoire(c, const_cast<void *>(v), n, true); }
  size_t getBytes(const char *c, void *v, size_t n) { return mondeMemoire(c, v, n, false); }
  size_t putLong(const char *c, int32_t v) { return putBytes(c, &v, 4); }
  size_t putFloat(const char *c, float v) { return putBytes(c, &v, 4); }
  size_t putBool(const char *c, bool v) { return putBytes(c, &v, 1); }
  int32_t getLong(const char *c, int32_t d) { getBytes(c, &d, 4); return d; }
  float getFloat(const char *c, float d) { getBytes(c, &d, 4); return d; }
  bool getBool(const char *c, bool d) { getBytes(c, &d, 1); return d; }
};
