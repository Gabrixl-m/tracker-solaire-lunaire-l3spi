// Le monde simulé autour des deux vrais programmes (Heltec et ESP32-C3) : le temps, le Soleil, les nuages, la tête du tracker,
// les moteurs, les capteurs, la batterie, la radio. Les deux programmes sont chargés tels quels, comme deux cartes que l'on
// allume, que l'on coupe ou qui redémarrent. Voir scripts/essai_programme_heltec.py.
#include <dlfcn.h>
#include <unistd.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <fstream>
#include <functional>
#include <map>
#include <memory>
#include <random>
#include <string>
#include <vector>

#include "carte/monde.h"

const double DEG = M_PI / 180, K = 132 * 4075.77 / 360;                 // K : demi-pas par degré
const double CADENCE = 2 / 0.012;                                        // demi-pas par seconde (programme de l'ESP32-C3)
std::mt19937 hasard(1);
double tirer(double a, double b) { return std::uniform_real_distribution<double>(a, b)(hasard); }
double bruit(double s) { return std::normal_distribution<double>(0, s)(hasard); }

// ---------------------------------------------------------------- le temps, et ce qui arrive à une heure donnée
uint64_t T = 0;                                                          // µs depuis le début de l'essai
time_t T0 = 0;                                                           // heure UTC vraie au début
double utc() { return (double)T0 + T / 1e6; }
std::multimap<uint64_t, std::function<void()>> evenements;
struct Redemarrage { bool coupure; };                                    // le Heltec s'arrête net, où qu'il en soit
bool redemarrer = false, coupure = false;

double fuseau = 4;
time_t date(int a, int m, int j, double h) {                             // heure locale
  struct tm d = {};
  d.tm_year = a - 1900; d.tm_mon = m - 1; d.tm_mday = j;
  return timegm(&d) + (time_t)llround((h - fuseau) * 3600);
}
void a(double heures, std::function<void()> f) { evenements.emplace((uint64_t)(heures * 3.6e9), f); }        // heures depuis le début

// ---------------------------------------------------------------- le vrai Soleil : formules plus précises que celles du programme (Meeus, ch. 25)
struct Vec { double e, n, h; };                                          // est, nord, haut
double produit(const Vec &p, const Vec &q) { return p.e * q.e + p.n * q.n + p.h * q.h; }
Vec vecteur(double az, double el) { return {cos(el * DEG) * sin(az * DEG), cos(el * DEG) * cos(az * DEG), sin(el * DEG)}; }
double LAT = -20.9005, LON = 55.4853;                                    // le vrai toit : pas exactement les coordonnées du programme

void vraiSoleil(double t, double &az, double &el) {
  const double jd = t / 86400 + 2440587.5, tt = jd + 69.2 / 86400, c = (tt - 2451545) / 36525;
  const double L = 280.46646 + 36000.76983 * c + 0.0003032 * c * c, M = (357.52911 + 35999.05029 * c - 0.0001537 * c * c) * DEG;
  const double C = (1.914602 - 0.004817 * c - 0.000014 * c * c) * sin(M) + (0.019993 - 0.000101 * c) * sin(2 * M) + 0.000289 * sin(3 * M);
  const double om = (125.04 - 1934.136 * c) * DEG, lam = (L + C - 0.00569 - 0.00478 * sin(om)) * DEG;
  const double eps0 = 23 + (26 + (21.448 - 46.8150 * c - 0.00059 * c * c) / 60) / 60, eps = (eps0 + 0.00256 * cos(om)) * DEG;
  const double ad = atan2(cos(eps) * sin(lam), cos(lam)), dec = asin(sin(eps) * sin(lam));
  const double cu = (jd - 2451545) / 36525;
  const double gmst = 280.46061837 + 360.98564736629 * (jd - 2451545) + 0.000387933 * cu * cu - 0.00478 * sin(om) * cos(eps);
  const double H = (gmst + LON) * DEG - ad, f = LAT * DEG;
  el = asin(sin(f) * sin(dec) + cos(f) * cos(dec) * cos(H)) / DEG;
  az = atan2(-sin(H), tan(dec) * cos(f) - sin(f) * cos(H)) / DEG;
  if (el > -1) el += 1.02 / 60 / tan((el + 10.3 / (el + 5.11)) * DEG);
}

// ---------------------------------------------------------------- la tête : deux moteurs, deux vis sans fin, deux roues, des butées
uint8_t niveau[2][64] = {};                                              // broches de sortie des deux cartes
uint8_t mode[2][64] = {};
const uint8_t PH[8] = {1, 3, 2, 6, 4, 12, 8, 9};

struct Axe {
  const char *nom;
  std::array<uint8_t, 4> broches;
  double mini, maxi;                                                     // butées mécaniques, °
  double angle = 0;                                                      // le vrai angle de la tête
  double vis = 0;                                                        // l'angle que donnerait la vis sans fin, sans jeu
  long rotor = 0;                                                        // demi-pas
  double jeu = 0.75;                                                     // °, entre la vis sans fin et la roue : les dents (0,4 mm), et la vis qui bouge de 0,4 mm en long
  bool branche = true, accouple = true, bloque = false;
  double sensMoteur = 1;                                                 // -1 : fils à l'envers
  int bobineCoupee = -1;
  long perdus = 0, contreButee = 0;                                      // demi-pas que le moteur n'a pas pu faire
  double chemin = 0;                                                     // ° parcourus
  uint8_t phases() const { uint8_t v = 0; for (int i = 0; i < 4; i++) v |= (niveau[1][broches[i]] & 1) << i; return v; }
  int bobines() const { const uint8_t v = phases(); int n = 0; for (int i = 0; i < 4; i++) n += (v >> i & 1) && i != bobineCoupee; return branche ? n : 0; }
  int tenue() const { const uint8_t v = phases(); return !v ? 0 : v & (v - 1) ? 10000 : 1400; }     // µs : deux bobines alimentées, ou une seule
  void tourner(int d) {                                                  // d demi-pas demandés par les bobines
    for (int s = d > 0 ? 1 : -1; d; d -= s) {
      const double nv = vis + s * sensMoteur / K;
      double na = angle;
      if (nv > angle + jeu / 2) na = nv - jeu / 2;
      if (nv < angle - jeu / 2) na = nv + jeu / 2;
      if (accouple && na != angle && (bloque || na < mini || na > maxi)) { contreButee++; return; }                // le moteur cale
      rotor += s;
      if (!accouple) continue;
      vis = nv;
      chemin += fabs(na - angle);
      angle = na;
    }
  }
  void suivre() {
    const uint8_t v = phases() & (bobineCoupee < 0 ? 15 : ~(1 << bobineCoupee));
    if (!v || !branche) return;
    for (int i = 0; i < 8; i++)
      if (PH[i] == v) {
        int d = (int)(((i - rotor) % 8 + 8) % 8);
        if (d > 4) d -= 8;
        if (d != 4) tourner(d);                                          // à 4 demi-pas d'écart, le rotor n'a aucun couple
      }
  }
  void perdre(long n) { vis += n * sensMoteur / K; perdus += n; tourner(0); reposer(); }              // un paquet de demi-pas perdus d'un coup
  void reposer() { if (vis > angle + jeu / 2) angle = vis - jeu / 2; if (vis < angle - jeu / 2) angle = vis + jeu / 2; }
};
Axe EL{"élévation", {0, 1, 3, 4}, -4.5, 94.5}, AZ{"azimut", {5, 6, 7, 10}, -170.6, 170.6};
double CENTRE = 0;                                                       // azimut du milieu de la course : nord

// La base est posée à la main : tournée, un peu penchée. Et le capteur solaire n'est pas exactement dans l'axe du panneau
double baseTournee = 0, penche_e = 0, penche_n = 0, capteurEl = 0, capteurAz = 0;
double aimantCentre = 0.4, aimantLarge = 3.4, aimantHyst = 0.4;
bool aimantPresent = true, s2FilCoupe = false, s2Mort = false;
double s2Bascule = -2.0;

Vec dansLaBase(const Vec &s) {                                           // la direction du Soleil, vue depuis la base (penchée puis tournée)
  Vec p = {s.e - penche_e * DEG * s.h, s.n - penche_n * DEG * s.h, s.h + penche_e * DEG * s.e + penche_n * DEG * s.n};
  const double r = baseTournee * DEG, l = sqrt(produit(p, p));
  return {(p.e * cos(r) - p.n * sin(r)) / l, (p.e * sin(r) + p.n * cos(r)) / l, p.h / l};
}
struct Vue { double el, az, devant, angle; };                            // écarts vus par le panneau (°), cosinus d'incidence, angle au Soleil
Vue vue(const Vec &soleilVrai) {
  const Vec s = dansLaBase(soleilVrai);
  const double E = EL.angle * DEG, A = (CENTRE + AZ.angle) * DEG;
  const Vec n = {cos(E) * sin(A), cos(E) * cos(A), sin(E)}, u = {-sin(E) * sin(A), -sin(E) * cos(A), cos(E)}, d = {cos(A), -sin(A), 0};
  const double c = produit(s, n);
  return {atan2(produit(s, u), c) / DEG, atan2(produit(s, d), c) / DEG, c, acos(std::clamp(c, -1.0, 1.0)) / DEG};
}

// ---------------------------------------------------------------- la lumière
std::function<double(double)> nuage = [](double) { return 0.0; };       // 0 : ciel clair, 1 : Soleil caché
bool interieur = false, calque = false, capteurInverse = false;          // une lampe à la place du Soleil ; papier calque sur le capteur ; azimut monté à l'envers
double lampeAz = 0, lampeEl = 45, lampeV = 0.06;
std::array<double, 4> sensibilite = {1, 1, 1, 1};                        // HG, HD, BG, BD
double soleilAz = 0, soleilEl = 0;
uint64_t soleilA = ~0ULL;

void majSoleil() {
  if (soleilA / 1000000 == T / 1000000 && soleilA != ~0ULL) return;
  soleilA = T;
  if (interieur) { soleilAz = lampeAz; soleilEl = lampeEl; } else vraiSoleil(utc(), soleilAz, soleilEl);
}
double direct() { majSoleil(); return interieur ? lampeV / 1.5 : soleilEl <= 0 ? 0 : 1.1 * exp(-0.13 / (sin(soleilEl * DEG) + 0.02)) * (1 - nuage(T / 3.6e9)); }     // 1 = 1000 W/m²
double diffus() { majSoleil(); return interieur ? 0.0015 : soleilEl <= -6 ? 0 : 0.10 * std::clamp((soleilEl + 6) / 20, 0.0, 1.0) * (1 + 0.6 * nuage(T / 3.6e9)); }

double photodiode(int i) {                                               // volts ; HG, HD, BG, BD
  const Vue v = vue(vecteur(soleilAz, soleilEl));
  if (calque) return 0.4 * sensibilite[i] * direct();
  const double e = v.el + capteurEl, z = (v.az + capteurAz) * (capteurInverse ? -1 : 1);
  double f = 0;
  if (v.devant > 0.5) {                                                  // jusqu'à 60° de côté
    const double ombreE = 21 * tan(fabs(e) * DEG) / 2.2, ombreA = 21 * tan(fabs(z) * DEG) / 2.2;
    f = v.devant;
    if ((e > 0) == (i >= 2)) f *= std::max(0.0, 1 - ombreE);             // lumière au-dessus : les deux du bas à l'ombre
    if ((z > 0) == (i % 2 == 1)) f *= std::max(0.0, 1 - ombreA);         // lumière à droite vue de dessus : HD et BD à l'ombre
  }
  return 1.5 * sensibilite[i] * (direct() * f + diffus() * 0.6);
}

// ---------------------------------------------------------------- l'énergie : 12 V, panneau, wattmètres INA219
double batterieV = 12.8, chargeEveil = 27, heltecSommeil = 3;            // mA sous 12 V
bool c3Alimente = true, dort = false, emission = false, courtCircuit = false;
double courantLisse = 0, sommeIna = 0, courantAvant = 0, panneauLisse = 0;
uint64_t changementA = 0;
int bobines = 0;                                                         // alimentées en ce moment, les deux moteurs ensemble
bool tourne = false;
void sortiesChangees() { bobines = EL.bobines() + AZ.bobines(); tourne = EL.phases() || AZ.phases(); }
double courantTracker() {
  return (dort ? heltecSommeil : chargeEveil) + (emission ? 40 : 0) + 8 + (c3Alimente ? 11 : 0) + bobines * (batterieV - 0.9) / 200 * 1000 * (courtCircuit ? 12 : 1);
}
double courantPanneau() { majSoleil(); const Vue v = vue(vecteur(soleilAz, soleilEl)); return interieur ? 0 : 610 * (direct() * std::max(0.0, v.devant) + diffus()); }

// ---------------------------------------------------------------- les deux cartes
struct Programme {
  std::string fichier;
  void *h = nullptr;
  void (*setup)() = nullptr, (*loop)() = nullptr;
  uint64_t depart = 0;
  void charger() {
    static int n = 0;
    const std::string copie = fichier + "." + std::to_string(getpid()) + "." + std::to_string(n++);
    { std::ifstream s(fichier, std::ios::binary); std::ofstream d(copie, std::ios::binary); d << s.rdbuf(); }
    h = dlopen(copie.c_str(), RTLD_NOW | RTLD_LOCAL);
    unlink(copie.c_str());
    if (!h) { puts(dlerror()); exit(3); }
    setup = (void (*)())dlsym(h, "_Z5setupv");
    loop = (void (*)())dlsym(h, "_Z4loopv");
    depart = T;
  }
  void arreter() { if (h) dlclose(h); h = nullptr; }
};
Programme heltec, c3;
struct Octet { uint64_t quand; char c; };
std::deque<Octet> versC3, versHeltec, versGnss, usb;                     // liaisons série, en cours de transmission
bool filC3 = true;                                                       // liaison entre les deux cartes
uint64_t phaseA = 0;                                                     // dernier changement des bobines
bool change = false;                                                     // l'ESP32-C3 vient de changer une sortie

void toutEteindre() { memset(niveau[1], 0, 64); sortiesChangees(); }
void demarrerC3() { c3.arreter(); toutEteindre(); versC3.clear(); c3.charger(); c3.setup(); sortiesChangees(); }

// ---------------------------------------------------------------- le temps passe
uint64_t chien = 0, dernierEchantillon = 0, tempsMoteur = 0, tempsSommeil = 0;
bool chienActif = false;
int redemarragesChien = 0;
uint64_t gel = 0;                                                        // le Heltec reste bloqué ce temps-là, une fois (WiFi, par exemple)
double whTracker = 0, whPanneau = 0;                                     // les vraies énergies, pour vérifier ce que mesurent les wattmètres
std::function<void()> chaque10s;
uint64_t silence = 0;

void avancer(uint64_t us) {
  const uint64_t fin = T + us;
  while (T < fin) {
    uint64_t pas = fin - T;
    if (!evenements.empty()) pas = std::min(pas, evenements.begin()->first > T ? evenements.begin()->first - T : 1);
    pas = std::min<uint64_t>(pas, 10000000 - T % 10000000);
    const double courant = courantTracker();                             // les INA219 font une moyenne sur 68,1 ms, une fois sur deux
    if (courant != courantAvant) { courantAvant = courant; changementA = T; }
    const bool constant = T - changementA > 300000;
    if (!constant) pas = std::min<uint64_t>(pas, 68100 - T % 68100);
    if (c3.h && c3Alimente) {
      const uint64_t tenue = EL.tenue() + AZ.tenue();                    // rien à voir avant : la phase en cours est tenue au moins ce temps
      if (tourne) pas = std::min<uint64_t>(pas, T - phaseA < tenue ? phaseA + tenue - T : 100);
      if (!versC3.empty()) pas = std::min<uint64_t>(pas, versC3.front().quand > T ? versC3.front().quand - T : 50);
    }
    T += pas;
    if (tourne) tempsMoteur += pas;
    if (constant) { courantLisse = courant; sommeIna = courant * (T % 68100); }
    else {
      sommeIna += courant * pas;
      if (T % 68100 == 0) { if (T / 68100 % 2) courantLisse = sommeIna / 68100; sommeIna = 0; }
    }
    whTracker += courantTracker() * batterieV * pas / 3.6e12;
    whPanneau += panneauLisse * (batterieV + 0.3) * pas / 3.6e12;
    if (c3.h && c3Alimente && (tourne || !versC3.empty())) {
      change = false;
      c3.loop();
      if (change) { phaseA = T; EL.suivre(); AZ.suivre(); sortiesChangees(); }
    }
    if (T % 10000000 == 0) { panneauLisse = courantPanneau(); if (chaque10s) chaque10s(); }
    while (!evenements.empty() && evenements.begin()->first <= T) {
      auto f = evenements.begin()->second;
      evenements.erase(evenements.begin());
      f();
    }
  }
}

// ---------------------------------------------------------------- ce que voient les programmes
bool adsPresent = true, ina40 = true, ina45 = true, usbBranche = false, bouton = false, gnssPresent = false, wifiRegle = false, radioOk = true, carteV43 = false;
double horloge = 0, derive = 0.002;                                      // horloge du Heltec : écart à l'heure vraie ; dérive quand il dort
bool horlogeRegleeUneFois = false;
uint64_t gnssAllumeA = 0, wifiA = 0;
bool gnssOn = false, wifiOn = false;
std::map<std::string, std::string> memoire;                              // la mémoire permanente (NVS)
std::string journal, ecranVu;                                            // console USB du Heltec
std::vector<std::pair<double, std::string>> lignes;                      // la même, ligne par ligne, avec l'heure de l'essai
bool bavard = getenv("BAVARD") != nullptr;
int parasites = 0;

uint64_t avance[2] = {0, 0};                                             // pour essayer le moment où les compteurs de temps repassent par zéro
uint64_t mondeMicros(int c) { return T - (c ? c3 : heltec).depart + avance[c]; }

void mondeAttendre(int c, uint64_t us) {
  if (c == 1) { fprintf(stderr, "l'ESP32-C3 ne doit jamais attendre\n"); exit(4); }
  const uint64_t g = gel;
  gel = 0;
  avancer(us + g);
  if (redemarrer) { redemarrer = false; throw Redemarrage{coupure}; }
  if (chienActif && T - chien > 5000000) { redemarragesChien++; chienActif = false; throw Redemarrage{false}; }
}
void mondeDormir(uint64_t us) {
  dort = true;
  uint64_t reste = us;
  while (reste && !bouton && !redemarrer) { const uint64_t p = std::min<uint64_t>(reste, 1000000); avancer(p); reste -= p; tempsSommeil += p; }
  horloge += derive * (us - reste) / 1e6;
  dort = false;
  chien = T;
  mondeAttendre(0, 500);
}
void mondeChien(int c, bool activer) { if (c) return; if (activer) chienActif = true; chien = T; }
void mondeMode(int c, int b, int m) { mode[c][b] = m; }
void mondeEcrire(int c, int b, int v) {
  if (c && niveau[c][b] != v) change = true;
  niveau[c][b] = v;
  if (c) return;
  if (b == 34 && gnssOn != !v) { gnssOn = !v; gnssAllumeA = T; versGnss.clear(); }
}
int mondeLire(int c, int b) {
  if (c) return 0;
  int v = 1;
  if (b == 44) {                                                         // S2, contact fermé tant que la butée n'est pas atteinte
    static bool touche = false;
    touche = EL.angle < s2Bascule + (touche ? 0.3 : 0);
    v = s2FilCoupe || (touche && !s2Mort);
  } else if (b == 6) {
    static bool vu = false;
    vu = aimantPresent && fabs(AZ.angle - aimantCentre) < aimantLarge + (vu ? aimantHyst : 0);
    v = !vu;
  } else if (b == 0) return !bouton;
  else if (b == 2) return mode[0][2] == 3 ? niveau[0][2] : carteV43;
  else return niveau[0][b];
  if (tourne && tirer(0, 1) < 0.0005) { parasites++; v = !v; }           // parasite des moteurs sur le long fil
  return v;
}
bool mondeUsb() { return usbBranche; }
time_t mondeHeure() { return horlogeRegleeUneFois ? (time_t)floor(utc() + horloge) : (time_t)((T - heltec.depart) / 1000000); }
void mondeRegler(time_t t) { horlogeRegleeUneFois = true; horloge = (double)t - utc(); }
bool mondeWifi(int d) {
  if (d == 1) { wifiOn = true; wifiA = T; }
  if (d == 0) wifiOn = false;
  return wifiOn && wifiRegle && T - wifiA > 4000000;
}
void mondeNtp() { evenements.emplace(T + 2500000, [] { if (wifiOn && wifiRegle) mondeRegler((time_t)llround(utc())); }); }

// --- liaisons série
void transmettre(std::deque<Octet> &l, const char *s, size_t n, double usParOctet) {
  uint64_t t = l.empty() ? T : std::max(T, l.back().quand);
  for (size_t i = 0; i < n; i++) l.push_back({t += (uint64_t)usParOctet, s[i]});
}
void taper(const std::string &commande) { transmettre(usb, (commande + "\n").c_str(), commande.size() + 1, 5); }
void nmea(const std::string &corps) {
  uint8_t x = 0;
  for (char ch : corps) x ^= ch;
  char b[120];
  const int n = snprintf(b, sizeof b, "$%s*%02X\r\n", corps.c_str(), x);
  transmettre(versGnss, b, n, 1042);
}
void satellites() {                                                      // le L76K : une position après 40 s de ciel
  static uint64_t derniere = 0;
  if (!gnssPresent || !gnssOn || T - gnssAllumeA < 1000000 || T - derniere < 1000000) return;
  derniere = T;
  nmea("GPTXT,01,01,02,ANTENNA OK");
  const time_t t = (time_t)llround(utc());
  struct tm d;
  gmtime_r(&t, &d);
  char b[120];
  if (T - gnssAllumeA < 40000000) snprintf(b, sizeof b, "GNRMC,%02d%02d%02d.000,V,,,,,,,,,,N,V", d.tm_hour, d.tm_min, d.tm_sec);
  else {
    auto dm = [](double v) { v = fabs(v); return floor(v) * 100 + (v - floor(v)) * 60; };
    snprintf(b, sizeof b, "GNRMC,%02d%02d%02d.000,A,%09.4f,%c,%010.4f,%c,0.12,0.00,%02d%02d%02d,,,A,V", d.tm_hour, d.tm_min, d.tm_sec, dm(LAT),
             LAT < 0 ? 'S' : 'N', dm(LON), LON < 0 ? 'W' : 'E', d.tm_mday, d.tm_mon + 1, d.tm_year % 100);
  }
  nmea(b);
}
void mondeEnvoyer(int c, int port, const char *s, size_t n) {
  if (c == 1) { if (filC3) transmettre(versHeltec, s, n, 86.8); return; }
  if (port == 1) {
    static const bool trace = getenv("TRACE") != nullptr;                // TRACE=1 : montrer les ordres donnés à l'ESP32-C3
    if (trace && s[1] != '?' && s[1] != 'P') printf("      %8.3f h  az %7.2f el %6.2f  ordre %.*s\n", T / 3.6e9, AZ.angle, EL.angle, (int)n - 2, s + 1);
    if (filC3 && c3.h && c3Alimente) transmettre(versC3, s, n, 86.8);
    return;
  }
  if (port != 0) return;
  for (size_t i = 0; i < n; i++) {
    if (bavard && (journal.empty() || journal.back() == '\n')) { const time_t t = (time_t)(utc() + fuseau * 3600); struct tm d; gmtime_r(&t, &d); printf("      %02d %02d:%02d:%02d  ", d.tm_mday, d.tm_hour, d.tm_min, d.tm_sec); }
    if (bavard) putchar(s[i]);
    if (journal.empty() || journal.back() == '\n') lignes.push_back({T / 3.6e9, ""});
    journal += s[i];
    lignes.back().second += s[i];
  }
}
int mondeRecu(int c, int port, bool prendre) {
  if (c == 0 && port == 2) satellites();
  auto &l = c == 1 ? versC3 : port == 1 ? versHeltec : port == 2 ? versGnss : usb;
  if (l.empty() || l.front().quand > T) return prendre ? -1 : 0;
  if (!prendre) return 1;
  const char ch = l.front().c;
  l.pop_front();
  return (unsigned char)ch;
}

// --- bus I²C : un ADS1115 et deux INA219, par leurs registres
uint8_t pointeur[128] = {};
uint16_t adsReglage = 0;
uint64_t adsPrete = 0;
int16_t adsValeur = 0;
bool repond(uint8_t ad) { return (ad == 0x48 && adsPresent) || (ad == 0x40 && ina40) || (ad == 0x45 && ina45); }
bool mondeI2cEcrire(uint8_t ad, const uint8_t *o, size_t n) {
  mondeAttendre(0, 90 * (n + 1));
  if (!repond(ad)) return false;
  pointeur[ad] = o[0];
  if (ad == 0x48 && n == 3 && o[0] == 1) { adsReglage = o[1] << 8 | o[2]; adsPrete = T + 8600; }
  return true;
}
bool mondeI2cLire(uint8_t ad, uint8_t *o, size_t n) {
  mondeAttendre(0, 90 * (n + 1));
  if (!repond(ad)) return false;
  int32_t v = 0;
  if (ad == 0x48) {
    if (T >= adsPrete) {                                                 // sinon, l'ancienne valeur : la mesure n'est pas finie
      const int voie = (adsReglage >> 12 & 7) - 4, g = adsReglage >> 9 & 7;
      const double lsb = g == 1 ? 125e-6 : g >= 5 ? 7.8125e-6 : 62.5e-6;
      adsValeur = (int16_t)std::clamp(photodiode(voie) / lsb + bruit(1.5), -32768.0, 32767.0);
    }
    v = adsValeur;
  } else {
    const bool a5 = ad == 0x45;
    if (pointeur[ad] == 1) v = (int32_t)lround((a5 ? courantLisse * 0.01 : panneauLisse * 0.1) / 0.01 + bruit(0.4) + (a5 ? 2 : -1));       // points de 10 µV, zéro un peu faux
    if (pointeur[ad] == 2) v = (int32_t)lround((a5 ? batterieV : batterieV + 0.3) / 0.004) << 3 | 2;
    if (pointeur[ad] == 0) v = 0x3FFF;
  }
  o[0] = v >> 8; o[1] = v;
  return true;
}

// --- radio, écran, mémoire
struct Message { double quand; std::string octets; };
std::vector<Message> recus;                                              // ce qu'entend un récepteur
double antenne = 0;                                                      // secondes d'émission
int sansAmpli = 0;
int mondeEmettre(const uint8_t *o, size_t n) {
  const double sym = 512 / 125000.0, duree = (12.25 + 8 + std::max(0.0, ceil((8.0 * n - 36 + 44) / 36)) * 5) * sym;
  if (!niveau[0][7] || !niveau[0][2] || !niveau[0][carteV43 ? 5 : 46]) sansAmpli++;
  emission = true;
  mondeAttendre(0, (uint64_t)(duree * 1e6));
  emission = false;
  antenne += duree;
  if (radioOk) recus.push_back({T / 3.6e9, std::string((const char *)o, n)});
  return radioOk ? 0 : -5;
}
void mondeEcran(const char *l) { ecranVu = l; }
size_t mondeMemoire(const char *cle, void *v, size_t n, bool ecrire) {
  if (ecrire) { memoire[cle] = std::string((const char *)v, n); return n; }
  const auto i = memoire.find(cle);
  if (i == memoire.end()) return 0;
  memcpy(v, i->second.data(), std::min(n, i->second.size()));
  return i->second.size();
}

// ---------------------------------------------------------------- faire tourner le Heltec jusqu'à une heure donnée
int demarrages = 0;
void allumerHeltec() {
  heltec.arreter();
  memset(niveau[0], 0, 64); memset(mode[0], 0, 64);
  chienActif = wifiOn = gnssOn = emission = dort = false;
  versHeltec.clear();
  heltec.charger();
  demarrages++;
  heltec.setup();
}
void vivre(double heures) {                                              // jusqu'à cette heure de l'essai
  const uint64_t fin = (uint64_t)(heures * 3.6e9);
  static bool allume = false;
  while (T < fin) {
    try {
      if (!allume) { allume = true; allumerHeltec(); }
      while (T < fin) { heltec.loop(); avancer(20); }
    } catch (Redemarrage &r) {
      allume = false;
      if (r.coupure) {                                                   // plus de 12 V : les deux cartes s'éteignent, l'heure est perdue
        c3.arreter(); toutEteindre(); versC3.clear(); versHeltec.clear();
        heltec.arreter();
        horlogeRegleeUneFois = false;
        avancer(30000000);
        demarrerC3();
      }
    }
  }
}

// ---------------------------------------------------------------- vérifications
bool toutBon = true;
void verifier(bool bon, const char *format, ...) __attribute__((format(printf, 2, 3)));
void verifier(bool bon, const char *format, ...) {
  printf("  %s ", bon ? "bon  " : "FAUX ");
  va_list v;
  va_start(v, format);
  vprintf(format, v);
  va_end(v);
  puts("");
  toutBon = toutBon && bon;
}
bool dit(const std::string &s) { return journal.find(s) != std::string::npos; }
double quandDit(const std::string &s, double depuis = 0) { for (auto &l : lignes) if (l.first >= depuis && l.second.find(s) != std::string::npos) return l.first; return NAN; }
int combien(const std::string &s) { int n = 0; for (size_t i = 0; (i = journal.find(s, i)) != std::string::npos; i++) n++; return n; }
template <typename V> V variable(const char *nom) {                      // une variable globale du programme du Heltec
  void *p = dlsym(heltec.h, nom);
  if (!p) { printf("variable %s introuvable\n", nom); exit(3); }
  return *(V *)p;
}
enum { MISE_EN_ROUTE, ORIGINES, SUIVI, NUIT, GARE, MANUEL, ESSAI, ARRET };
int etat() { return variable<uint8_t>("etat"); }
