#!/usr/bin/env python3
"""
Essai sur PC du programme de l'ESP32-C3 (Cas Terrestre (démonstration)/Partie Information/Programmes/moteurs_esp32c3/moteurs_esp32c3.ino), sans carte.

Le programme est compilé tel quel avec g++ et une fausse carte Arduino : l'heure est simulée, et deux rotors simulés
suivent les sorties (un rotor rejoint la position la plus proche de la phase allumée ; à 4 demi-pas d'écart, il n'a
aucun couple). On lui fait faire une journée de suivi : 300 corrections d'élévation et 300 d'azimut, des arrêts en plein
mouvement, le retour à zéro ; puis on compare son compte de demi-pas à la position des rotors.

Vérifie aussi : une seule bobine de chaque paire à la fois, sorties à 0 à l'arrêt, arrêt si le Heltec se tait, refus d'un
ordre pendant un mouvement. Et les garde-fous de course : un ordre qui sort de la course est refusé sans rien bouger, un axe dont
l'origine est inconnue ne fait qu'une course complète, et 20 000 ordres tirés au hasard ne le font jamais atteindre une butée.
Deux réglages : celui du programme (deux bobines longtemps, une seule brièvement) et le demi-pas régulier de la fiche du moteur.

Cela ne remplace pas l'essai sur la vraie carte : ni l'électronique ni la liaison série réelle ne sont testées. Le couple l'est à part, avec un vrai
modèle du moteur, de la vis sans fin et de la tête : scripts/simulation_moteurs.py.

Utilisation : python scripts/essai_programme_moteurs.py      (il faut g++ ; quelques secondes)
"""
import os
import re
import subprocess
import sys
import tempfile
import rangement as RG

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAMME = os.path.join(RG.PROGRAMMES, "moteurs_esp32c3", "moteurs_esp32c3.ino")

CARTE = r"""
#pragma once
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <deque>
#include <string>
#define OUTPUT 1
#define SERIAL_8N1 0
extern uint64_t T_US;
inline uint32_t micros() { return (uint32_t)T_US; }
inline uint32_t millis() { return (uint32_t)(T_US / 1000); }
inline void pinMode(uint8_t, int) {}
inline void enableLoopWDT() {}
void digitalWrite(uint8_t broche, int v);
struct Lien {
  std::deque<char> rx;
  std::string tx;
  void begin(unsigned long, int, int, int) {}
  int available() { return (int)rx.size(); }
  int read() { char c = rx.front(); rx.pop_front(); return (unsigned char)c; }
  void println(const char *s) { tx += s; tx += "\n"; }
  void printf(const char *f, ...) {
    char b[200]; va_list a; va_start(a, f); vsnprintf(b, sizeof b, f, a); va_end(a); tx += b;
  }
};
extern Lien Serial1;
"""

ESSAI = r"""
#include "Arduino.h"
#include <random>
#include <vector>
uint64_t T_US = 0;
Lien Serial1;
void setup();
void loop();
static uint8_t niveau[64];
static const uint8_t PH[8] = {0b0001, 0b0011, 0b0010, 0b0110, 0b0100, 0b1100, 0b1000, 0b1001};
static std::vector<std::string> rep;
static bool ok = true;

struct Rotor {
  uint8_t broches[4];
  long x = 0, interdites = 0;
  uint8_t vu = 0;
  uint64_t depuis = 0;
  uint8_t lire() const { uint8_t v = 0; for (int i = 0; i < 4; i++) v |= (niveau[broches[i]] & 1) << i; return v; }
  void suivre() {
    uint8_t v = lire();
    if (v != vu) { vu = v; depuis = T_US; }
    if (!v) return;
    int k = -1;
    for (int i = 0; i < 8; i++) if (PH[i] == v) k = i;
    if (k < 0) { interdites++; return; }
    if (T_US - depuis < 3000) return;                       // il met quelques millisecondes à rejoindre sa position
    int d = (int)(((k - x) % 8 + 8) % 8);
    if (d > 4) d -= 8;
    if (d != 4) x += d;                                     // 4 demi-pas = 180 degrés électriques : aucun couple
  }
};
static Rotor E{{0, 1, 3, 4}}, A{{5, 6, 7, 10}};
void digitalWrite(uint8_t b, int v) { niveau[b] = v; }

static void tour() {
  loop(); E.suivre(); A.suivre(); T_US += 50;
  for (size_t i; (i = Serial1.tx.find('\n')) != std::string::npos; Serial1.tx.erase(0, i + 1)) rep.push_back(Serial1.tx.substr(0, i));
}
static void attendre(int ms) { for (int k = 0; k < ms * 20; k++) tour(); }
static void envoi(const std::string &s) { for (char c : s) Serial1.rx.push_back(c); Serial1.rx.push_back('\n'); }
static long ordre(char axe, long n, long arret_us = -1) {     // rend le compte annoncé par DONE
  rep.clear();
  char b[32]; snprintf(b, sizeof b, "%c%+ld", axe, n); envoi(b);
  uint64_t t0 = T_US, vie = T_US; bool stop = false;
  while (T_US - t0 < 4000000000ULL) {
    tour();
    if (T_US - vie > 500000) { envoi("H"); vie = T_US; }
    if (arret_us >= 0 && !stop && T_US - t0 > (uint64_t)arret_us) { envoi("S"); stop = true; }
    for (auto &r : rep) if (r.rfind("DONE", 0) == 0) return atol(r.c_str() + 7);
  }
  puts("  BLOQUÉ : pas de réponse DONE"); exit(1);
}
static void verifier(const char *quoi, bool bon) { printf("  %s %s\n", bon ? "bon  " : "FAUX ", quoi); ok = ok && bon; }

int main() {
  setup();
  std::mt19937 h(3);
  long cE = 0, cA = 0;
  const int N = 300;
  for (int i = 0; i < N; i++) {                             // le matin l'élévation monte, l'après-midi elle descend
    cE += ordre('E', (i < N / 2 ? 1 : -1) * (long)(60 + h() % 25)); attendre(100);
    cA += ordre('A', 70 + h() % 40); attendre(100);
    if (i % 50 == 7) cE += ordre('E', 500, 1500000);        // arrêt demandé en plein mouvement
  }
  printf("  après %d corrections par axe : écart compte - rotor de %ld (élévation) et %ld (azimut) demi-pas\n", N, cE - E.x, cA - A.x);
  verifier("aucun demi-pas perdu dans la journée", cE == E.x && cA == A.x);
  cE += ordre('E', -cE); cA += ordre('A', -cA);
  verifier("retour à zéro : les deux rotors sont à leur départ", E.x == 0 && A.x == 0);
  verifier("jamais deux bobines opposées allumées ensemble", E.interdites + A.interdites == 0);
  verifier("sorties à 0 à l'arrêt", E.lire() == 0 && A.lire() == 0);
  rep.clear(); envoi("E+5000"); uint64_t t0 = T_US, arret = 0;
  while (T_US - t0 < 4000000) { tour(); for (auto &r : rep) if (!arret && r.rfind("DONE", 0) == 0) arret = T_US - t0; }
  verifier("le Heltec se tait : arrêt en 2 s, sorties à 0", arret > 1900000 && arret < 2100000 && E.lire() == 0);
  rep.clear(); envoi("A+100"); attendre(50); envoi("E+10"); attendre(20);
  verifier("un ordre pendant un mouvement est refusé (BUSY)", rep.size() == 2 && rep[0] == "OK" && rep[1] == "BUSY" && E.lire() == 0);

  // --- garde-fous de course ---------------------------------------------------------------------------------------
  const double DP = 132 * 4075.77 / 360;                    // demi-pas par degré
  attendre(1500);                                           // l'azimut finit le mouvement refusé plus haut
  auto demande = [](const std::string &s) { rep.clear(); envoi(s); for (int k = 0; k < 400 && rep.empty(); k++) tour(); return rep.empty() ? std::string("rien") : rep[0]; };
  auto refuse = [&](char a, double d) { char b[32]; snprintf(b, sizeof b, "%c%+ld", a, (long)(d * DP)); long x = E.x + A.x; bool r = demande(b) == "LIMIT"; attendre(30); return r && x == E.x + A.x; };
  verifier("sans origine : un ordre plus long que la course est refusé, rien ne bouge", refuse('E', 102) && refuse('E', -102) && refuse('A', 344) && refuse('A', -344));
  verifier("origines déclarées (ZE, ZA)", demande("ZE") == "OK" && demande("ZA") == "OK" && demande("P") == "POS E 0 1 A 0 1");
  verifier("élévation : 94,1° et -1,1° refusés", refuse('E', 94.1) && refuse('E', -1.1));
  verifier("azimut : 168,1° et -168,1° refusés", refuse('A', 168.1) && refuse('A', -168.1));
  ordre('E', (long)(1.0 * DP)); ordre('A', (long)(-1.0 * DP));
  verifier("après 1° de chaque côté, la limite se rapproche d'autant", refuse('E', 93.1) && refuse('A', -167.1));
  long avant = E.x, c = ordre('E', 4000, 800000);           // arrêt en plein mouvement, puis on repart
  c += ordre('E', 50);
  char att[80]; snprintf(att, sizeof att, "POS E %ld 1 A %ld 1", (long)(1.0 * DP) + c, (long)(-1.0 * DP));
  verifier("un arrêt en plein mouvement ne fausse pas la position", demande("P") == att && E.x - avant == c);
  return ok ? 0 : 1;
}
"""

# Le même programme, sans attendre les moteurs : 20 000 ordres au hasard, comptés tout de suite, contre les butées de la tête.
HASARD = r"""
#include "Arduino.h"
#include <random>
uint64_t T_US = 0;
Lien Serial1;
void digitalWrite(uint8_t, int) {}
#include "programme.cpp"
int main() {
  setup();
  std::mt19937 h(11);
  const double DP = 132 * 4075.77 / 360;
  long refus = 0, faits = 0; double eMin = 0, eMax = 0, aMin = 0, aMax = 0;
  traiter("ZE"); traiter("ZA");
  for (int i = 0; i < 20000; i++) {
    bool el = h() & 1; double amp = (h() % 4 == 0) ? 400 : 40;                   // un ordre sur quatre est absurde
    long v = (long)((((double)(h() % 20001) - 10000) / 10000.0) * amp * DP); char b[32]; snprintf(b, sizeof b, "%c%+ld", el ? 'E' : 'A', v); traiter(b);
    if (axe) { axe->position += sens * restant; restant = 0; axe = nullptr; faits++; } else refus++;
    eMin = std::min(eMin, elevation.position / DP); eMax = std::max(eMax, elevation.position / DP); aMin = std::min(aMin, azimut.position / DP); aMax = std::max(aMax, azimut.position / DP);
  }
  bool bon = eMin >= -1.01 && eMax <= 94.01 && aMin >= -168.01 && aMax <= 168.01;
  printf("  20 000 ordres au hasard : %ld exécutés, %ld refusés ; élévation de %.1f à %.1f° (butées à -4,5 et 94,5), azimut de %.1f à %.1f° (butées à -170,6 et 170,6)\n", faits, refus, eMin - 2, eMax - 2, aMin, aMax);
  printf("  %s jamais une butée touchée\n", bon ? "bon  " : "FAUX ");
  return bon ? 0 : 1;
}
"""


def regler(source, deux, une):
    """Le même programme avec d'autres durées de phase (µs) : à deux bobines, à une seule."""
    source, n = re.subn(r"DEUX_BOBINES_US = \d+, UNE_BOBINE_US = \d+;", f"DEUX_BOBINES_US = {deux}, UNE_BOBINE_US = {une};", source)
    if n != 1:
        sys.exit("durées des phases introuvables dans le programme")
    return source


def main():
    source = open(PROGRAMME, encoding="utf-8").read()
    code = 0
    with tempfile.TemporaryDirectory() as d:
        for nom, texte in (("Arduino.h", CARTE), ("essai.cpp", ESSAI), ("hasard.cpp", HASARD)):
            with open(os.path.join(d, nom), "w", encoding="utf-8") as f:
                f.write(texte)
        for durees, nom in ((None, "réglage du programme"), ((8333, 8333), "demi-pas régulier, 120 par seconde")):
            src = source if durees is None else regler(source, *durees)
            with open(os.path.join(d, "programme.cpp"), "w", encoding="utf-8") as f:
                f.write(src)
            sortie = os.path.join(d, "essai")
            subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-I", d, os.path.join(d, "programme.cpp"),
                            os.path.join(d, "essai.cpp"), "-o", sortie], check=True)
            print(nom)
            r = subprocess.run([sortie], capture_output=True, text=True)
            print(r.stdout.rstrip())
            code = code or r.returncode
        subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-I", d, os.path.join(d, "hasard.cpp"), "-o", sortie], check=True)
        r = subprocess.run([sortie], capture_output=True, text=True)
        print("garde-fous de course")
        print(r.stdout.rstrip())
        code = code or r.returncode
    print("programme : tout est bon" if code == 0 else "programme : AU MOINS UN DÉFAUT")
    sys.exit(code)


if __name__ == "__main__":
    main()
