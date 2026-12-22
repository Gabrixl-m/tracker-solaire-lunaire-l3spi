#pragma once
struct ArduinoOTAClass {
  void setHostname(const char *) {}
  void setPassword(const char *) {}
  void onStart(std::function<void()>) {}
  void onProgress(std::function<void(unsigned int, unsigned int)>) {}
  void begin() {}
  void handle() {}
  void end() {}
};
static ArduinoOTAClass ArduinoOTA;
