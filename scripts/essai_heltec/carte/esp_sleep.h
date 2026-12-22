#pragma once
#include "Arduino.h"
static uint64_t reveilUs = 0;
inline void esp_sleep_enable_gpio_wakeup() {}
inline void esp_sleep_enable_timer_wakeup(uint64_t us) { reveilUs = us; }
inline void esp_light_sleep_start() { mondeDormir(reveilUs); }
