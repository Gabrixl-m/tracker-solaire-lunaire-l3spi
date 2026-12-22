#pragma once
// Les capteurs : fin de course S2, capteur Hall, 4 photodiodes (par l'ADS1115) et deux wattmètres INA219.
// Trois modules sur le même bus I²C, lus directement par leurs registres (tableaux des fiches techniques) : pas de bibliothèque.
#include <Wire.h>

bool i2cEcrire(uint8_t adresse, uint8_t registre, uint16_t v) {
  Wire.beginTransmission(adresse);
  Wire.write(registre);
  Wire.write((uint8_t)(v >> 8));
  Wire.write((uint8_t)v);
  return Wire.endTransmission() == 0;
}

bool i2cLire(uint8_t adresse, uint8_t registre, int16_t &v) {
  Wire.beginTransmission(adresse);
  Wire.write(registre);
  if (Wire.endTransmission() != 0) return false;           // personne à cette adresse
  if (Wire.requestFrom(adresse, (size_t)2) != 2) return false;
  const uint8_t fort = Wire.read(), faible = Wire.read();
  v = (int16_t)(fort << 8 | faible);
  return true;
}

// ---------- Les deux origines : fin de course S2 (élévation) et capteur Hall (azimut) ----------
enum Condition : uint8_t { JAMAIS, S2_BASCULE, S2_LIBRE, AIMANT_VU, AIMANT_PERDU };

bool remplie(Condition c) {            // lue trois fois de suite : un parasite des moteurs sur le fil ne compte pas
  if (c == JAMAIS) return false;
  const uint8_t broche = (c == S2_BASCULE || c == S2_LIBRE) ? PIN_FDC_EL : PIN_HALL_AZ;
  const int niveau = (c == S2_BASCULE || c == AIMANT_PERDU) ? HIGH : LOW;
  for (uint8_t i = 0; i < 3; i++) {
    if (digitalRead(broche) != niveau) return false;
    delay(1);
  }
  return true;
}

// ---------- Le capteur solaire ----------
const uint8_t ADS1115 = 0x48;
const char *const DIODES[4] = {"HG", "HD", "BG", "BD"};    // entrées A0 à A3 : haut gauche, haut droite, bas gauche, bas droite
float etalon[4] = {1, 1, 1, 1};        // corrige leurs petites différences (commande C, sous un papier calque)

struct {
  bool    present;                     // l'ADS1115 répond
  bool    petitCalibre;                // ±0,256 V (lampe) au lieu de ±4,096 V (soleil)
  int16_t brut[4];                     // points de l'ADS1115, moyenne de 8 mesures
  float   volts[4];                    // après étalonnage
  float   fort;                        // V : la plus éclairée des quatre
  float   ecartEl, ecartAz;            // ° : la lumière est plus haut (+), ou plus à droite vue de dessus (+), que là où vise le panneau
} photo;

// Un mur de la croix met 0,37 mm d'ombre par degré sur une fenêtre de 2,2 mm : à 6°, elle est toute à l'ombre et on ne sait
// plus que le sens. Entre les deux, le rapport (haut - bas) / somme donne l'écart.
float enDegres(float rapport) { return 6 * 2 * rapport / (1 + fabsf(rapport)); }

void lirePhotodiodes() {
  for (uint8_t essai = 0; essai < 2; essai++) {                          // deux fois si le calibre ne convient pas
    int32_t somme[4] = {0, 0, 0, 0};
    photo.present = true;
    for (uint8_t passe = 0; passe < 8 && photo.present; passe++) {
      for (uint8_t v = 0; v < 4; v++) {                                  // une mesure de l'entrée v, à 128 mesures par seconde
        const uint16_t calibre = photo.petitCalibre ? 7 : 1;
        int16_t x = 0;
        photo.present = photo.present && i2cEcrire(ADS1115, 1, 0x8183 | (4 + v) << 12 | calibre << 9);
        if (!photo.present) break;
        delay(10);
        photo.present = i2cLire(ADS1115, 0, x);
        somme[v] += x;
      }
    }
    if (!photo.present) { photo.fort = photo.ecartEl = photo.ecartAz = 0; return; }

    int16_t maxi = 0;
    float s = 0;
    photo.fort = 0;
    for (uint8_t v = 0; v < 4; v++) {
      photo.brut[v] = somme[v] / 8;
      maxi = max(maxi, photo.brut[v]);
      photo.volts[v] = max(photo.brut[v], (int16_t)0) * (photo.petitCalibre ? 7.8125e-6f : 125e-6f) * etalon[v];
      photo.fort = fmaxf(photo.fort, photo.volts[v]);
      s += photo.volts[v];
    }
    const float *u = photo.volts;                                        // HG, HD, BG, BD
    photo.ecartEl = s > 0 ? SENS_CAPTEUR_EL * enDegres((u[0] + u[1] - u[2] - u[3]) / s) : 0;
    photo.ecartAz = s > 0 ? SENS_CAPTEUR_AZ * enDegres((u[0] + u[2] - u[1] - u[3]) / s) : 0;

    if (photo.petitCalibre && maxi > 29490) photo.petitCalibre = false;  // plus de 90 % du petit calibre : prendre le grand
    else if (!photo.petitCalibre && maxi < 1600) photo.petitCalibre = true;   // moins de 0,2 V sur le grand : prendre le petit
    else return;
  }
}

// ---------- Les deux wattmètres INA219 ----------
struct Wattmetre {
  uint8_t adresse;
  float   shunt, k;                    // résistance du shunt (ohms), étalonnage
  bool    present;
  float   V, mA;
  double  mWh;                         // énergie depuis la mise sous tension (double : un float n'ajoute plus rien après 1 kWh)
};
Wattmetre panneau = {0x40, 0.1f, K_PANNEAU, false, 0, 0, 0};             // A4 : INA219B, ce que produit le panneau
Wattmetre tracker = {0x45, 0.01f, K_TRACKER, false, 0, 0, 0};            // A5 : SEN0291, ce que consomme tout le tracker

void lireWattmetre(Wattmetre &w) {
  int16_t us = 0, ub = 0;
  w.present = i2cLire(w.adresse, 1, us) && i2cLire(w.adresse, 2, ub);
  if (!w.present) { w.V = w.mA = 0; return; }
  w.V  = ((uint16_t)ub >> 3) * 0.004f;                                   // 4 mV par point
  w.mA = us * 0.01f / w.shunt * w.k;                                     // 10 µV par point : mV du shunt / ohms = mA
}

void reglerWattmetres() {              // 32 V, ±320 mV, moyenne de 128 mesures (68 ms) : lisse les à-coups
  i2cEcrire(panneau.adresse, 0, 0x3FFF);
  i2cEcrire(tracker.adresse, 0, 0x3FFF);
}

void mesurerEnergie() {                // toutes les 0,2 s quand le Heltec est éveillé, à chaque réveil sinon
  static uint32_t avant = 0;
  const uint32_t t = millis();
  const double heures = (t - avant) / 3.6e6;
  avant = t;
  lireWattmetre(panneau);
  lireWattmetre(tracker);
  panneau.mWh += panneau.V * panneau.mA * heures;                        // V x mA = mW
  tracker.mWh += tracker.V * tracker.mA * heures;
}
