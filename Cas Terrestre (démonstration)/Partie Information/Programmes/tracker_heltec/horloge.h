#pragma once
// L'heure. La carte n'a pas de pile : après chaque coupure, elle repart de zéro. Trois façons de la retrouver :
//   1. le module GNSS L76K de Heltec, sur le connecteur de la carte (il donne aussi la position) ;
//   2. le WiFi, si un réseau est réglé dans wifi_prive.h ; pendant ce temps, on peut aussi envoyer un nouveau programme ;
//   3. à la main, par l'USB : T 2026-12-22 14:05
// Sans l'heure, le tracker suit la lumière avec ses photodiodes seules.
#include <WiFi.h>
#include <ArduinoOTA.h>
#include <sys/time.h>

time_t enSecondes(int annee, int mois, int jour, int h, int m, int s) {  // date UTC -> secondes depuis 1970
  if (mois <= 2) { annee--; mois += 12; }                  // l'année commence en mars : le 29 février tombe à la fin
  const long jours = 365L * annee + annee / 4 - annee / 100 + annee / 400 + (153 * (mois - 3) + 2) / 5 + jour - 719469;
  return jours * 86400LL + h * 3600L + m * 60 + s;
}

void reglerHeure(time_t utc) {
  const struct timeval v = {utc, 0};
  settimeofday(&v, nullptr);
}

void ecrireHeure(char *texte, size_t taille) {             // heure locale
  const time_t t = time(nullptr) + FUSEAU_H * 3600;
  struct tm d;
  gmtime_r(&t, &d);
  if (heureConnue()) snprintf(texte, taille, "%02d/%02d %02d:%02d:%02d", d.tm_mday, d.tm_mon + 1, d.tm_hour, d.tm_min, d.tm_sec);
  else snprintf(texte, taille, "heure inconnue");
}

// ---------- GNSS ----------
const uint32_t GNSS_MAXI_MS = 10 * 60000UL;
bool gnssAllume = false, gnssPresent = false, gnssValide = false;
uint32_t gnssDebut = 0;

void gnssAllumer() {
  if (gnssAllume) return;
  pinMode(PIN_GNSS_ALIM, OUTPUT);
  pinMode(PIN_GNSS_REVEIL, OUTPUT);
  pinMode(PIN_GNSS_RST, OUTPUT);
  digitalWrite(PIN_GNSS_ALIM, LOW);                        // 0 = alimenté
  digitalWrite(PIN_GNSS_REVEIL, HIGH);
  digitalWrite(PIN_GNSS_RST, LOW);
  delay(120);
  digitalWrite(PIN_GNSS_RST, HIGH);
  Serial2.begin(9600, SERIAL_8N1, PIN_GNSS_RX, PIN_GNSS_TX);
  gnssAllume = true;
  gnssDebut = millis();
}

void gnssEteindre() {
  Serial2.end();
  digitalWrite(PIN_GNSS_REVEIL, LOW);
  digitalWrite(PIN_GNSS_RST, LOW);
  digitalWrite(PIN_GNSS_ALIM, HIGH);
  gnssAllume = false;
}

double nmeaDegres(const char *v, char cote) {              // "2054.0012", 'S' -> -20,90002
  const double x = atof(v);
  const int d = (int)(x / 100);
  const double r = d + (x - 100 * d) / 60;
  return cote == 'S' || cote == 'W' ? -r : r;
}

void nmeaLigne(char *l) {              // $GNRMC,heure,A,latitude,N,longitude,E,vitesse,cap,date,...*somme
  uint8_t somme = 0;
  char *p = l + 1;
  while (*p && *p != '*') somme ^= *p++;
  if (l[0] != '$' || *p != '*' || strtol(p + 1, nullptr, 16) != somme) return;            // ligne abîmée
  gnssPresent = true;
  if (strncmp(l + 3, "RMC", 3)) return;
  *p = 0;
  char *champ[10] = {};
  uint8_t n = 0;
  for (p = l; p && n < 10; n++) { champ[n] = p; p = strchr(p, ','); if (p) *p++ = 0; }
  if (n < 10 || champ[2][0] != 'A' || strlen(champ[1]) < 6 || strlen(champ[9]) != 6) return;   // pas encore de satellites
  const long h = atol(champ[1]), d = atol(champ[9]);       // hhmmss et jjmmaa
  const time_t utc = enSecondes(2000 + d % 100, d / 100 % 100, d / 10000, h / 10000, h / 100 % 100, h % 100);
  if (utc < 1767225600) return;                            // date absurde : certains modules se trompent de 1024 semaines
  reglerHeure(utc);
  latitude  = nmeaDegres(champ[3], champ[4][0]);
  longitude = nmeaDegres(champ[5], champ[6][0]);
  gnssValide = true;
  Serial.printf("GNSS : heure reçue, position %.4f %.4f\n", latitude, longitude);
  gnssEteindre();                                          // il consomme autant que la carte : éteint dès qu'il a répondu
}

void gererGnss() {
  if (!gnssAllume) return;
  static char l[100];
  static uint8_t n = 0;
  while (gnssAllume && Serial2.available()) {
    const char c = Serial2.read();
    if (c == '\n' || c == '\r') { l[n] = 0; if (n) nmeaLigne(l); n = 0; }
    else if (n < sizeof(l) - 1) l[n++] = c;
  }
  const uint32_t duree = millis() - gnssDebut;
  if (gnssAllume && (duree > GNSS_MAXI_MS || (duree > 5000 && !gnssPresent))) gnssEteindre();          // absent, ou pas de ciel
}

// ---------- WiFi : l'heure, et les mises à jour ----------
bool wifiAllume = false, wifiPret = false;
uint32_t wifiDebut = 0, wifiDuree = 0;

void wifiAllumer(uint32_t dureeMs) {
  if (!WIFI_NOM[0] || wifiAllume) return;
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_NOM, WIFI_CLE);
  wifiAllume = true;
  wifiPret = false;
  wifiDebut = millis();
  wifiDuree = dureeMs;
}

void gererWifi() {
  if (!wifiAllume) return;
  if (!wifiPret && WiFi.status() == WL_CONNECTED) {
    wifiPret = true;
    Serial.printf("WiFi : connecté, adresse %s\n", WiFi.localIP().toString().c_str());
    configTime(0, 0, "pool.ntp.org");                      // l'heure arrive toute seule quelques secondes plus tard
    if (OTA_CLE[0]) {
      ArduinoOTA.setHostname("tracker");
      ArduinoOTA.setPassword(OTA_CLE);
      ArduinoOTA.onStart([]() { Serial1.print("\nS\n"); });                // un moteur ne tourne pas pendant une mise à jour
      ArduinoOTA.onProgress([](unsigned int, unsigned int) { feedLoopWDT(); });
      ArduinoOTA.begin();
    }
  }
  if (wifiPret && OTA_CLE[0]) ArduinoOTA.handle();
  if (millis() - wifiDebut > wifiDuree) {
    if (wifiPret && OTA_CLE[0]) ArduinoOTA.end();
    WiFi.disconnect(true);
    WiFi.mode(WIFI_OFF);
    wifiAllume = wifiPret = false;
  }
}

uint32_t dernierEssai = 0;

void remettreALHeure(uint32_t wifiMs) {
  dernierEssai = millis();
  gnssAllumer();
  wifiAllumer(wifiMs);
}

void gererHorloge() {
  gererGnss();
  gererWifi();
  if (!heureConnue() && millis() - dernierEssai > 3600000UL) remettreALHeure(60000);       // toujours pas d'heure : nouvel essai toutes les heures
}
