#!/usr/bin/env python3
"""
Essai sur PC du programme de l'ESP32-C3 (Electronique/moteurs_esp32c3/moteurs_esp32c3.ino), sans carte.

Le programme est compilé tel quel avec g++ et une fausse carte Arduino : l'heure est simulée, et deux rotors simulés
suivent les sorties (un rotor rejoint la position la plus proche de la phase allumée ; à 4 demi-pas d'écart, il n'a
aucun couple). On lui fait faire une journée de suivi : 300 corrections d'élévation et 300 d'azimut, des arrêts en plein
mouvement, le retour à zéro ; puis on compare son compte de demi-pas à la position des rotors.

Vérifie aussi : une seule bobine de chaque paire à la fois, sorties à 0 à l'arrêt, arrêt si le Heltec se tait, refus d'un
ordre pendant un mouvement. Deux modes : demi-pas (PAS = 1) et pas entiers (PAS = 2).

Cela ne remplace pas l'essai sur la vraie carte : ni le couple, ni l'électronique, ni la liaison série réelle ne sont testés.

Utilisation : python scripts/essai_programme_moteurs.py      (il faut g++ ; quelques secondes)
"""
import os
import re
import subprocess
import sys
import tempfile

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAMME = os.path.join(RACINE, "Electronique", "moteurs_esp32c3", "moteurs_esp32c3.ino")

CARTE = r"""
#pragma once
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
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
  return ok ? 0 : 1;
}
"""


def main():
    source = open(PROGRAMME, encoding="utf-8").read()
    code = 0
    with tempfile.TemporaryDirectory() as d:
        for nom, texte in (("Arduino.h", CARTE), ("essai.cpp", ESSAI)):
            with open(os.path.join(d, nom), "w", encoding="utf-8") as f:
                f.write(texte)
        for pas, nom in ((1, "demi-pas"), (2, "pas entiers, deux bobines")):
            src, n = re.subn(r"(const uint8_t\s+PAS = )\d;", rf"\g<1>{pas};", source)
            if n != 1:
                sys.exit("constante PAS introuvable dans le programme")
            with open(os.path.join(d, "programme.cpp"), "w", encoding="utf-8") as f:
                f.write(src)
            sortie = os.path.join(d, "essai")
            subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-I", d, os.path.join(d, "programme.cpp"),
                            os.path.join(d, "essai.cpp"), "-o", sortie], check=True)
            print(f"PAS = {pas} ({nom})")
            r = subprocess.run([sortie], capture_output=True, text=True)
            print(r.stdout.rstrip())
            code = code or r.returncode
    print("programme : tout est bon" if code == 0 else "programme : AU MOINS UN DÉFAUT")
    sys.exit(code)


if __name__ == "__main__":
    main()
