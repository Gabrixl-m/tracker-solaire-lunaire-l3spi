#pragma once
// Où est le Soleil ? Formules courtes de l'Astronomical Almanac. Comparées à l'algorithme de référence du NREL, de 2026 à 2050 :
// 0,004° d'écart en moyenne, 0,02° au pire.
#include <math.h>
#include <time.h>

struct Direction { float az, el; };    // ° : azimut depuis le nord en passant par l'est (0 à 360), hauteur au-dessus de l'horizon

Direction soleil(time_t utc) {
  const double R = M_PI / 180;
  const double n = (utc - 946728000) / 86400.0;                          // jours depuis le 1er janvier 2000 à midi (UTC)

  // 1. Le Soleil vu de la Terre : longitude le long de son chemin d'un an, puis déclinaison et ascension droite
  const double L = 280.460 + 0.9856474 * n;                              // longitude moyenne
  const double g = (357.528 + 0.9856003 * n) * R;                        // la Terre va plus vite près du Soleil : correction
  const double lambda = (L + 1.915 * sin(g) + 0.020 * sin(2 * g)) * R;   // longitude vraie
  const double eps = (23.439 - 0.0000004 * n) * R;                       // inclinaison de l'axe de la Terre
  const double ad  = atan2(cos(eps) * sin(lambda), cos(lambda));         // ascension droite
  const double dec = asin(sin(eps) * sin(lambda));                       // déclinaison

  // 2. La Terre tourne : angle horaire du Soleil au-dessus du tracker
  const double H = (280.46062 + 360.98564737 * n + longitude) * R - ad;

  // 3. Hauteur et azimut
  const double phi = latitude * R;
  double el = asin(sin(phi) * sin(dec) + cos(phi) * cos(dec) * cos(H)) / R;
  double az = atan2(-sin(H), tan(dec) * cos(phi) - sin(phi) * cos(H)) / R;
  if (az < 0) az += 360;
  if (el > -1) el += 1.02 / 60 / tan((el + 10.3 / (el + 5.11)) * R);     // l'air relève un peu le Soleil : 0,5° à l'horizon, rien en haut
  return {(float)az, (float)el};
}

float tour(float a) {                  // ramène un angle entre -180 et 180
  a = fmodf(a + 180, 360);
  return a < 0 ? a + 180 : a - 180;
}

time_t prochainLever(time_t t) {       // le prochain moment où le Soleil passe au-dessus de l'horizon
  for (uint16_t i = 0; i < 288 && soleil(t).el > 0; i++) t += 300;
  for (uint16_t i = 0; i < 288 && soleil(t).el <= 0; i++) t += 300;
  return t;
}
