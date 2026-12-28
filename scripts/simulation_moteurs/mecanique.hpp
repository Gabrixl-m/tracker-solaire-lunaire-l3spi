// Un 28BYJ-48 et ce qu'il entraîne, calculés dans le temps (un point toutes les 50 µs) : bobines, aimant, réducteur, accouplement, tige Tr10 x 3,
// denture, tête. Unités : SI (m, kg, s, N, A, V, rad). Le frottement sec est traité exactement : une pièce qui n'est pas assez poussée reste arrêtée.
#pragma once
#include <algorithm>
#include <cmath>

constexpr double PI = 3.14159265358979323846;
constexpr double REDUCTEUR = 63.68395;                 // tours du rotor pour un tour de l'arbre
constexpr double DEMI_PAS = 2 * PI / 64;               // du rotor (rad)
#ifndef PAS_DE_TEMPS_US
#define PAS_DE_TEMPS_US 50
#endif
constexpr double DT = PAS_DE_TEMPS_US * 1e-6;

struct Moteur {
  double R = 200, L = 0.12;                            // une bobine (ohms à chaud, henrys)
  double couplage = 0.9;                               // les bobines 1 et 3 sont enroulées ensemble, 2 et 4 aussi : le flux de l'une traverse l'autre, à l'envers
  double i_nominal = 0.060;                            // courant d'une bobine sous la tension nominale, à 25 °C
  double K = 0;                                        // couple d'une bobine à ce courant, au rotor
  double detente = 0, signe_detente = 1;               // couple de l'aimant seul, moteur coupé
  double J = 4e-8;                                     // rotor
  double frottement = 0, repos = 1.4;                  // pignons et paliers, ramenés au rotor ; au repos, multiplié par « repos »
  double visqueux = 5e-7;
  double pertes = 0.33;                                // part du couple transmis perdue dans les dents (rendement 0,75)
  double jeu = 0.087;                                  // de l'arbre de sortie (5 degrés)
  double raideur = 7, amorti = 2.4e-3;                 // réducteur et accouplement, vus de la sortie
  double V = 12, chute = 0.9;                          // alimentation, ULN2003A
  double seule = 0, somme = 0, ecart = 0;              // établissement du courant pendant un point : une bobine seule, ou la paire
  void preparer() { seule = std::exp(-DT * R / L); somme = std::exp(-DT * R / (L * (1 - couplage))); ecart = std::exp(-DT * R / (L * (1 + couplage))); }
};

struct Tete {
  double J_tige = 5e-6, frottement_tige = 1.5e-3;      // tige, bagues, accouplement ; ses deux 6800
  double voile = 0, angle_voile = 0;                   // tige un peu tordue : ce frottement varie, une fois par tour, de cette part
  double graisse = 0;                                  // N·m·s/rad : la graisse freine un peu plus quand la tige tourne vite
  double mu = 0.18, repos = 1.2;                       // acier graissé sur PETG ; au repos, multiplié par « repos »
  double jeu = 0.30e-3;                                // de la denture ; négatif : elle est montée trop serrée
  double k = 4e5, c = 1200;                            // une face de dent, le berceau
  double J = 0.087, frottement = 0.05, repos_tete = 1.5;   // ce qui tourne ; ses roulements
  double oppose = 0;                                   // couple qui s'oppose au mouvement : dévers ou balourd, câbles
};

constexpr double AVANCE = 3e-3 / (2 * PI), R_TIGE = 4.25e-3, R_ROUE = 3e-3 * 132 / (2 * PI);
const double HELICE = std::hypot(R_TIGE, AVANCE), TAN_FLANC = std::tan(15 * PI / 180);
const double NORMALE = 1 / std::sqrt(1 + TAN_FLANC * TAN_FLANC + (AVANCE / R_TIGE) * (AVANCE / R_TIGE));

struct Etat {
  double i[4] = {0, 0, 0, 0};
  double th = 0, w = 0;                                // rotor
  double ph = 0, wp = 0;                               // tige
  double ps = 0, ws = 0;                               // roue et tête
  double arbre = 0, moteur = 0, poussee = 0;           // couple à l'arbre de sortie, couple électrique au rotor, force de la tige sur la roue
};

// Vitesse après frottement sec : ce qui n'a pas assez d'élan pour vaincre le frottement s'arrête.
inline double freiner(double v, double perte) { return std::fabs(v) <= perte ? 0.0 : v - std::copysign(perte, v); }

// Courants de deux bobines enroulées ensemble. u : tension que chacune reçoit ; coupée, elle ne garde du courant que par sa diode, jamais à l'envers.
inline void paire(double &a, double &b, bool ma, bool mb, double ua, double ub, const Moteur &m) {
  const double ca = ua / m.R, cb = ub / m.R;
  const auto seule = [&](double i, double cible) { return cible + (i - cible) * m.seule; };
  // une bobine coupée et sans courant se remet à conduire si le flux de l'autre l'y force (tension induite plus forte que sa diode)
  const bool xa = ma || a > 0 || -m.couplage * (ub - m.R * b) < ua, xb = mb || b > 0 || -m.couplage * (ua - m.R * a) < ub;
  if (xa && xb) {
    const double s = (ca + cb) + (a + b - ca - cb) * m.somme, d = (ca - cb) + (a - b - ca + cb) * m.ecart;
    a = (s + d) / 2; b = (s - d) / 2;
  } else { a = xa ? seule(a, ca) : 0; b = xb ? seule(b, cb) : 0; }
  if (a < 0) { a = 0; b = std::max(0.0, b); }
  if (b < 0) b = 0;
}

// Bobines, rotor, réducteur. sorties : bit k = bobine k alimentée. Renvoie le couple à l'arbre de sortie.
inline double rotor(Etat &e, const Moteur &m, unsigned sorties, double angle_sortie, double vitesse_sortie) {
  const double si = std::sin(8 * e.th), co = std::cos(8 * e.th), forme[4] = {-si, co, si, -co};     // sinus de l'angle entre l'aimant et la bobine k
  const double kt = m.K / m.i_nominal;
  double u[4], T = 0;
  for (int k = 0; k < 4; k++) u[k] = (sorties >> k & 1 ? m.V - m.chute : -0.9) - kt * forme[k] * e.w;
  paire(e.i[0], e.i[2], sorties & 1, sorties & 4, u[0], u[2], m);
  paire(e.i[1], e.i[3], sorties & 2, sorties & 8, u[1], u[3], m);
  for (int k = 0; k < 4; k++) T += kt * e.i[k] * forme[k];
  e.moteur = T;
  const double d = e.th / REDUCTEUR - angle_sortie, touche = d > m.jeu / 2 ? d - m.jeu / 2 : d < -m.jeu / 2 ? d + m.jeu / 2 : 0;
  double To = touche == 0 ? 0 : m.raideur * touche + m.amorti * (e.w / REDUCTEUR - vitesse_sortie);
  if (To * touche < 0) To = 0;                                                              // les dents poussent, elles ne tirent pas
  e.arbre = To;
  const double net = T - m.signe_detente * m.detente * 4 * si * co * (1 - 2 * si * si) - To / REDUCTEUR - m.visqueux * e.w;
  const double sec = m.frottement * (e.w == 0 ? m.repos : 1) + m.pertes * std::fabs(To) / REDUCTEUR;
  e.w = freiner(e.w + DT * net / m.J, DT * sec / m.J);
  e.th += DT * e.w;
  return To;
}

// Tige, denture, tête. exterieur : couple sur la tête (vent, dévers, câbles), positif dans le sens positif.
inline void tete(Etat &e, const Tete &t, double To, double exterieur) {
  const double x = AVANCE * e.ph - R_ROUE * e.ps, v = AVANCE * e.wp - R_ROUE * e.ws;
  const double p = x - t.jeu / 2, q = -x - t.jeu / 2;
  const double Np = p > 0 ? std::max(0.0, t.k * p + t.c * v) : 0, Nq = q > 0 ? std::max(0.0, t.k * q - t.c * v) : 0;   // les deux faces des dents
  const double mu = t.mu * (e.wp == 0 ? t.repos : 1), denture = mu * (Np + Nq) * R_TIGE * R_TIGE / HELICE;
  const double limite = t.frottement_tige * (1 + t.voile * std::sin(e.ph + t.angle_voile)) * (e.wp == 0 ? 1.3 : 1) + 1e-6 + denture;
  const double libre = e.wp + DT * (To - (Np - Nq) * AVANCE * NORMALE - t.graisse * e.wp) / t.J_tige;
  e.wp = freiner(libre, DT * limite / t.J_tige);
  const double retient = (libre - e.wp) * t.J_tige / DT * denture / limite;                  // part du frottement prise par les dents
  e.poussee = (Np - Nq) * NORMALE - retient * AVANCE / (R_TIGE * R_TIGE);
  e.ws = freiner(e.ws + DT * (R_ROUE * e.poussee + exterieur) / t.J, DT * t.frottement * (e.ws == 0 ? t.repos_tete : 1) / t.J);
  e.ph += DT * e.wp;
  e.ps += DT * e.ws;
}
