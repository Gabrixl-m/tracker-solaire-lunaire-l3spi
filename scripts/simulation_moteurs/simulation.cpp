// Simulation dans le temps des deux axes de la tête terrestre. Voir simulation_moteurs.py, qui compile et lance ce programme.
//   ./simulation banc | lot     le moteur seul, comme dans les essais publiés et sur sa fiche technique ; un lot de moteurs au hasard
//   ./simulation cas ...        n corrections de 0,5°, chacune faite par une tête différente : toutes les incertitudes sont tirées au hasard
//   ./simulation marge ...      pour chaque tête, de combien on peut multiplier l'effort avant de perdre un pas
//   ./simulation jour ...       une journée entière par tête : toutes les corrections, puis le retour du soir
//   ./simulation ficelle ...    des têtes bien ou mal montées : la vis tourne-t-elle avec un petit poids, sans moteur ? et avec le moteur ?
//   ./simulation trace ...      une seule correction, écrite point par point
// « programme.cpp » est le vrai programme de l'ESP32-C3 (Cas Terrestre (démonstration)/Partie Information/Programmes/moteurs_esp32c3), compilé tel quel.
#include "Arduino.h"
#include "mecanique.hpp"
#include <map>
#include <random>
#include <vector>

uint64_t T_US = 0;
Lien Serial1;
static uint8_t niveau[64];
void digitalWrite(uint8_t b, int v) { niveau[b] = v; }
#include "programme.cpp"

static std::map<std::string, double> OPT;
static double opt(const char *n, double d) { auto k = OPT.find(n); return k == OPT.end() ? d : k->second; }
static long points(double secondes) { return std::lround(secondes / DT); }

struct Hasard {
  std::mt19937_64 g;
  explicit Hasard(uint64_t s) : g(s) {}
  double u(double a, double b) { return std::uniform_real_distribution<>(a, b)(g); }
  double t(double a, double b, double c) { double x = u(0, 1), k = (b - a) / (c - a); return x < k ? a + std::sqrt(x * (b - a) * (c - a)) : c - std::sqrt((1 - x) * (c - b) * (c - a)); }
  double n(double m, double s) { return std::normal_distribution<>(m, s)(g); }
};

// --------------------------------------------------------------------------------------------- le moteur
constexpr double K_MOYEN = 1.05e-3, FROTTEMENT_MOYEN = 0.15e-3, DETENTE_MOYENNE = 0.30e-3;      // calés sur les essais publiés (« banc »)

static Moteur moteur_moyen(bool cinq_volts) {
  Moteur m;
  if (cinq_volts) { m.R = 50; m.L = 0.030; m.i_nominal = 0.100; m.V = 5; }
  m.K = K_MOYEN; m.frottement = FROTTEMENT_MOYEN; m.detente = DETENTE_MOYENNE;
  return m;
}

static Moteur moteur_au_hasard(Hasard &h) {              // un 28BYJ-48 de 12 V pris dans le lot, chaud, sur batterie
  Moteur m;
  m.K = K_MOYEN * h.t(0.72, 1.0, 1.25);
  m.frottement = FROTTEMENT_MOYEN * h.t(0.5, 1.0, 1.9); m.repos = h.u(1.1, 1.8);
  m.detente = DETENTE_MOYENNE * h.u(0.3, 1.5); m.signe_detente = h.u(0, 1) < 0.5 ? 1 : -1;
  m.J = h.u(2.5e-8, 5.5e-8); m.visqueux = 5e-7 * h.u(0.3, 4);
  m.pertes = 1 / h.u(0.65, 0.82) - 1; m.jeu = h.u(2, 6) * PI / 180; m.raideur = h.u(4, 12);
  m.V = h.u(11.5, 13.8); m.chute = h.u(0.75, 1.1);
  m.R = 200 * h.u(0.93, 1.07) * (1 + 0.00393 * h.u(5, 45)); m.L = h.u(0.06, 0.15); m.couplage = h.u(0.8, 0.97);
  if (opt("large", 0)) {                                 // tout ce qu'aucune fiche ne donne, dans des fourchettes deux fois plus larges
    m.J = h.u(1.5e-8, 8e-8); m.detente = DETENTE_MOYENNE * h.u(0, 2.2); m.frottement *= h.u(0.5, 1.6); m.repos = h.u(1, 2.2); m.jeu = h.u(0.5, 9) * PI / 180;
    m.raideur = h.u(2, 25); m.amorti = h.u(0.3e-3, 5e-3); m.L = h.u(0.03, 0.25); m.couplage = h.u(0, 0.98); m.visqueux = 5e-7 * h.u(0, 8);
  }
  return m;
}
static Moteur sur_etabli(Moteur m) { m.V = 12 + m.chute; m.R = 200; return m; }      // le même, froid et sous 12 V, comme sur sa fiche

// Moteur seul, sans accélération progressive. deux, une : durées en µs des phases à deux et à une bobine (une = 0 : pas entiers).
// Vrai s'il lève la charge sans perdre un pas.
//   levier = false : poids pendu à une ficelle enroulée sur l'arbre, charge entière dès le départ (« in-traction torque » de la fiche) ;
//   levier = true : poids au bout d'un bras de 1 cm, qui part du bas et passe l'horizontale (l'essai publié).
static const uint8_t DEMI[8] = {1, 3, 2, 6, 4, 12, 8, 9};
static bool leve(Moteur m, double charge, double deux, double une, bool levier = false) {
  Etat e; m.preparer();
  const int demi_pas = levier ? 1360 : 400, avance = une > 0 ? 1 : 2;
  const double J_charge = 2e-6 + charge / 9.81 * 0.010;
  int phase = une > 0 ? 0 : 1;
  e.th = phase * DEMI_PAS;
  double sortie = e.th / REDUCTEUR - m.jeu / 2 - (levier ? 0 : charge / m.raideur), vitesse = 0;
  const double bas = sortie, depart = e.th;
  const long duree[2] = {std::lround(une * 1e-6 / DT), std::lround(deux * 1e-6 / DT)};
  auto point = [&](unsigned sorties) {
    const double To = rotor(e, m, sorties, sortie, vitesse), poids = levier ? charge * std::sin(sortie - bas) : charge;
    vitesse += DT * (To - poids) / J_charge;
    sortie += DT * vitesse;
  };
  for (int n = 0; n <= demi_pas / avance; n++) {
    for (long k = 0; k < duree[phase & 1]; k++) point(DEMI[phase & 7]);
    if (n % 20 == 19 && std::fabs(e.th / DEMI_PAS - phase) > 7) return false;              // un tour électrique de retard : il a décroché
    if (n < demi_pas / avance) phase += avance;
  }
  for (long k = 0; k < points(0.1); k++) point(DEMI[phase & 7]);
  return std::fabs((e.th - depart) / DEMI_PAS - demi_pas) < 4;
}
static double couple_maxi(const Moteur &m, double deux, double une, bool levier = false) {        // N·m, à l'arbre
  double a = 0, b = 0.10;
  if (!leve(m, 1e-4, deux, une, levier)) return 0;
  while (b - a > 3e-4) { double c = (a + b) / 2; (leve(m, c, deux, une, levier) ? a : b) = c; }
  return a;
}
static double maintien_coupe(const Moteur &m) { return (m.frottement * m.repos + m.detente) * REDUCTEUR / (1 - m.pertes); }      // pour tourner l'arbre à la main

static void banc() {
  const Moteur m5 = moteur_moyen(true), m12 = moteur_moyen(false);
  printf("essai;par_seconde;couple_mNm;couple_gcm\n");
  auto ligne = [&](const char *n, double f, double c) { printf("%s;%.0f;%.1f;%.0f\n", n, f, c * 1e3, c / 9.81e-5); };
  ligne("5 V, bras de 1 cm, demi-pas", 100, couple_maxi(m5, 1e4, 1e4, true));
  for (double f : {333., 500.}) ligne("5 V, bras de 1 cm, pas entiers", f, couple_maxi(m5, 1e6 / f, 0, true));
  double f = 100; while (f < 3000 && leve(m5, 1e-4, 1e6 / f, 1e6 / f)) f += 20;
  ligne("5 V, à vide, demi-pas : vitesse maximale de démarrage", f - 20, 0);
  ligne("moteur coupé : couple pour tourner l'arbre", 0, maintien_coupe(m5));
  ligne("12 V, poids sur ficelle, demi-pas", 120, couple_maxi(m12, 1e6 / 120, 1e6 / 120));
  ligne("12 V, poids sur ficelle, programme de l'ESP32-C3", 2e6 / (DEUX_BOBINES_US + UNE_BOBINE_US), couple_maxi(m12, DEUX_BOBINES_US, UNE_BOBINE_US));
}
static void lot() {                                      // des moteurs au hasard, sur l'établi : couple en demi-pas comme sur la fiche, puis avec le programme
  printf("fiche_mNm;programme_mNm;coupe_mNm\n");
  for (int s = (int)opt("graine", 1); s < (int)opt("graine", 1) + (int)opt("n", 100); s++) {
    Hasard h(s); const Moteur m = sur_etabli(moteur_au_hasard(h));
    printf("%.2f;%.2f;%.2f\n", couple_maxi(m, 1e6 / 120, 1e6 / 120) * 1e3, couple_maxi(m, DEUX_BOBINES_US, UNE_BOBINE_US) * 1e3, maintien_coupe(m) * 1e3);
  }
}

// --------------------------------------------------------------------------------------------- la tête complète
struct Vent {                                             // rafales : la vitesse varie autour de la valeur demandée, avec une mémoire d'une seconde
  double c = 0, x = 0;
  double couple(Hasard &h, long k) { if (k % points(0.010) == 0) x += -x * 0.01 + 0.15 * std::sqrt(2 * 0.01) * h.n(0, 1); double g = std::max(0.0, 1 + x); return c * g * g; }
};
struct Resultat { double perdu, tourne, attendu, effort_max, effort_moyen, contre; };

static void eteindre() {                                  // remet le programme de l'ESP32-C3 à zéro
  axe = nullptr; restant = fait = 0; n = 0; T_US = 1000000; dernierOctetMs = 1000; Serial1.rx.clear(); Serial1.tx.clear();
  for (Axe *a : {&elevation, &azimut}) { a->phase = 0; a->position = 0; a->origine = false; }
  toutCouper();
}

// Avant le mouvement : la charge pousse déjà contre, les dents touchent du mauvais côté, rien ne bouge. Le rotor est n'importe où dans le jeu
// du réducteur (depart=1 : au bout opposé, parce que le mouvement d'avant allait dans l'autre sens).
static Etat poser(double s, const Moteur &m, const Tete &t, const Vent &vent, Hasard &h) {
  Etat e;
  const double pousse = (t.oppose + vent.c) / R_ROUE / NORMALE, cote = opt("depart", 2) == 2 ? h.u(-1, 1) : 1 - 2 * opt("depart", 2);
  const double th = s * cote * m.jeu / 2 * REDUCTEUR, phase0 = std::round(th / DEMI_PAS / 8) * 8 * DEMI_PAS;
  e.ph = (phase0 - th) / REDUCTEUR; e.ps = AVANCE * e.ph / R_ROUE - s * (std::max(0.0, t.jeu) / 2 + pousse / t.k) / R_ROUE;
  e.th = phase0 + h.u(-0.6, 0.6) * DEMI_PAS;
  return e;
}

static Resultat bouger(Etat &e, char axe_, long demi_pas, const Moteur &m, const Tete &t, Vent &vent, Hasard &h, FILE *trace) {
  Axe &a = axe_ == 'E' ? elevation : azimut;
  const double s = demi_pas > 0 ? 1 : -1, th0 = std::round((e.th / DEMI_PAS - a.phase) / 8) * 8 + a.phase, ps0 = e.ps, ph0 = e.ph;      // th0 : la phase où le rotor s'est arrêté
  char ordre[24]; snprintf(ordre, sizeof ordre, "%c%+ld\n", axe_, demi_pas);
  Serial1.tx.clear(); for (char c : std::string(ordre)) Serial1.rx.push_back(c);
  double emax = 0, travail = 0, somme = 0;
  long k = 0, position0 = a.position;
  bool fini = false;
  for (long reste = points(0.1); reste > 0; k++) {
    if (k % points(0.5) == 0) { Serial1.rx.push_back('H'); Serial1.rx.push_back('\n'); }
    loop();
    unsigned sorties = 0; for (int j = 0; j < 4; j++) sorties |= (niveau[a.pins[j]] & 1u) << j;
    const double To = rotor(e, m, sorties, e.ph, e.wp), contre = t.oppose + vent.couple(h, k);
    tete(e, t, To, -s * contre);
    T_US += PAS_DE_TEMPS_US;
    if (!fini && Serial1.tx.find("DONE") != std::string::npos) fini = true;
    if (fini) reste--;
    emax = std::max(emax, s * To); travail += To * DT * e.wp; somme += contre;
    if (trace && k % points(0.005) == 0) fprintf(trace, "%.4f;%.4f;%ld;%.5f;%.3f;%.3f\n", k * DT, e.th / DEMI_PAS - th0, a.position - position0, (e.ps - ps0) * 180 / PI, To * 1e3, contre);
  }
  Resultat r;
  r.perdu = std::fabs(demi_pas) - s * (e.th / DEMI_PAS - th0); r.tourne = s * (e.ps - ps0) * 180 / PI; r.attendu = std::fabs(demi_pas) / (64 * REDUCTEUR * 132) * 360;
  r.effort_max = emax * 1e3; r.effort_moyen = std::fabs(e.ph - ph0) > 1e-3 ? travail / std::fabs(e.ph - ph0) * 1e3 : 0; r.contre = somme / k;
  return r;
}

static void tirer(Hasard &h, char axe_, Moteur &m, Tete &t, Vent &v) {
  const double mini = opt("tri_mNm", 0) * 1e-3;            // l'essai 1 du README : un moteur qui ne lève pas cette charge, avec le vrai programme, n'est pas monté
  do m = moteur_au_hasard(h); while (mini > 0 && !leve(sur_etabli(m), mini, DEUX_BOBINES_US, UNE_BOBINE_US));
  if (opt("achat", 1) > 1) {                               // plusieurs moteurs achetés et testés : le plus fort va à l'azimut, le deuxième à l'élévation
    std::vector<std::pair<double, Moteur>> lot;
    for (int i = 0; i < (int)opt("achat", 1); i++) { m = moteur_au_hasard(h); lot.push_back({couple_maxi(sur_etabli(m), DEUX_BOBINES_US, UNE_BOBINE_US), m}); }
    std::sort(lot.begin(), lot.end(), [](const auto &a, const auto &b) { return a.first > b.first; });
    m = lot[axe_ == 'A' ? 0 : 1].second;
  }
  const double w = opt("vent", 5), q = w * w / 100;
  t.mu = h.t(opt("mu0", 0.12), opt("mu1", 0.22), opt("mu2", 0.40)); t.repos = h.u(1.0, 1.5);
  m.jeu += h.u(2, 10) * PI / 180;                          // douille à méplats au bout de la vis, sur l'arbre du moteur
  t.frottement_vis = h.u(0.4e-3, 3.0e-3); t.voile = h.u(0, 1); t.angle_voile = h.u(0, 2 * PI);
  t.jeu = h.u(0.08e-3, 0.40e-3); t.k = h.u(2e5, 8e5); t.repos_tete = h.u(1.0, 2.0); t.graisse = h.u(0, 1e-3);
  if (axe_ == 'A') {                                       // mêmes hypothèses que verification_moteurs.py : roulements, dévers, câbles, vent
    const double masse = 6.10, bras = 0.0473;
    t.J = 0.087 * h.u(0.9, 1.2); t.frottement = h.u(0.01, 0.04) * masse / 3.2;
    t.oppose = masse * 9.81 * std::sin(h.u(0, opt("pente", 3)) * PI / 180) * bras * h.u(0.85, 1.15) + h.u(0, 0.08);
    v.c = 0.65 * q * h.u(0.5, 1.1);
  } else {
    const double masse = 1.35 * h.n(1, 0.03), y = h.n(0, 1.5e-3), z = h.n(0, 2e-3), el = h.u(5, 92) * PI / 180;
    t.J = 0.0147 * h.u(0.9, 1.2); t.frottement = h.u(0.001, 0.004);
    t.oppose = masse * 9.81 * std::fabs(y * std::sin(el) + z * std::cos(el)) + h.u(0, 0.05);
    v.c = 0.38 * q * h.u(0.7, 1.3);
  }
  if (opt("montage", 0)) {                                 // montage n'importe comment : dents parfois trop serrées, roulements parfois pincés, graisse parfois oubliée
    t.jeu = h.u(-0.15e-3, 0.40e-3); t.frottement_vis = 0.4e-3 * std::pow(100, h.u(0, 1));
    if (h.u(0, 1) < 0.5) t.mu = h.t(0.54, 0.72, 0.96);
  }
  // valeurs imposées sur la ligne de commande
  if (OPT.count("jeu")) t.jeu = OPT["jeu"] * 1e-3;
  if (OPT.count("vis_mNm")) t.frottement_vis = OPT["vis_mNm"] * 1e-3;
  if (OPT.count("V")) m.V = OPT["V"];
  m.K *= opt("force", 1); t.oppose += opt("dur", 0);       // force : moteur plus faible (< 1) ; dur : N·m de plus à la roue, qui s'opposent toujours
  m.preparer();
}
// Sans moteur ni vent : une masse pendue à une ficelle enroulée dans la gorge de la molette (Ø20). Vrai si la vis fait un tour entier.
static bool tourne_a_la_ficelle(double s, Tete t, double grammes, const Moteur &m, Hasard h) {
  Etat e = poser(s, m, t, Vent(), h);
  const double depart = e.ph, C = grammes * 1e-3 * 9.81 * 0.0105;
  t.J_vis += grammes * 1e-3 * 0.0105 * 0.0105;
  for (long k = 0; k < points(20); k++) { tete(e, t, s * C, -s * t.oppose); if (s * (e.ph - depart) > 2 * PI) return true; if (k > points(1) && s * (e.ph - depart) < 0.02) return false; }
  return false;
}
static void multiplier(Tete &t, Vent &v, double f) { t.oppose *= f; t.frottement *= f; v.c *= f; }      // tout l'effort demandé à la roue

int main(int argc, char **argv) {
  if (argc < 2) return 1;
  char ax = 'A';
  for (int i = 2; i < argc; i++) { std::string s = argv[i]; size_t k = s.find('='); if (k == std::string::npos) continue; if (s.substr(0, k) == "axe") ax = s[k + 1]; else OPT[s.substr(0, k)] = atof(s.c_str() + k + 1); }
  setup();
  const std::string quoi = argv[1];
  if (quoi == "banc") { banc(); return 0; }
  if (quoi == "lot") { lot(); return 0; }
  const long pas = 747; const int g0 = (int)opt("graine", 1), N = quoi == "trace" ? 1 : (int)opt("n", 1000);      // 747 demi-pas : 0,5°
  if (quoi == "cas") printf("tete;perdus;tourne_deg;attendu_deg;effort_max_mNm;effort_moyen_mNm;contre_Nm;frottement;moteur;jeu_mm\n");
  if (quoi == "marge") printf("tete;marge\n");
  if (quoi == "jour") printf("tete;mouvements;degres;perdus;pire\n");
  if (quoi == "ficelle") printf("tete;grammes;perdus;tourne_deg;frottement;jeu_mm;vis_mNm\n");
  if (quoi == "trace") printf("t_s;rotor;ordre;tete_deg;arbre_mNm;contre_Nm\n");
  for (int g = g0; g < g0 + N; g++) {
    Hasard h(1000003ull * g + (ax == 'A' ? 1 : 2)); Moteur m; Tete t; Vent v; tirer(h, ax, m, t, v); eteindre();
    const long s = g & 1 ? 1 : -1;
    if (quoi == "marge") {                                 // on multiplie l'effort, de plus en plus, jusqu'à ce qu'elle perde un pas
      auto tient = [&](double f) { Tete u = t; Vent w = v; Hasard d(g); multiplier(u, w, f); eteindre(); Etat e = poser(s, m, u, w, d); return std::fabs(bouger(e, ax, s * pas, m, u, w, d, nullptr).perdu) < 4; };
      double a = 0.125, b = a; while (b < 64 && tient(b)) { a = b; b *= 1.5; }
      for (int i = 0; i < 4 && b > 0.125; i++) { const double c = std::sqrt(a * b); (tient(c) ? a : b) = c; }
      printf("%d;%.2f\n", g, b > 0.125 ? a : 0.0);
      continue;
    }
    Etat e = poser(s, m, t, v, h);
    if (quoi == "jour") {                                  // le vent et le dévers poussent contre, toute la journée
      const int fois = ax == 'A' ? 330 : 180;
      double perdus = 0, pire = 0, angle = 0; int mouvements = 0;
      auto un = [&](long ordre) { const Resultat r = bouger(e, ax, ordre, m, t, v, h, nullptr); const double p = std::fabs(std::round(r.perdu / 8)) * 8; perdus += p; pire = std::max(pire, p); angle += r.attendu; mouvements++; };
      for (int i = 0; i < fois; i++) un(s * pas);
      if (ax == 'A') un(-s * pas * fois); else for (int i = 0; i < fois; i++) un(-s * pas);      // azimut : le retour du soir d'un seul trait ; élévation : l'après-midi, elle redescend
      printf("%d;%d;%.0f;%.0f;%.0f\n", g, mouvements, angle, perdus, pire); fflush(stdout);
      continue;
    }
    double grammes = 0;                                    // la plus petite masse qui fait tourner la vis, à 5 g près
    if (quoi == "ficelle") { double a = 0, b = 1280; if (!tourne_a_la_ficelle(s, t, b, m, h)) a = b; while (b - a > 5) { const double c = (a + b) / 2; (tourne_a_la_ficelle(s, t, c, m, h) ? b : a) = c; } grammes = b; }
    const Resultat r = bouger(e, ax, s * pas, m, t, v, h, quoi == "trace" ? stdout : nullptr);
    if (quoi == "ficelle") printf("%d;%.0f;%.1f;%.4f;%.3f;%.3f;%.2f\n", g, grammes, r.perdu, r.tourne / r.attendu, t.mu, t.jeu * 1e3, t.frottement_vis * 1e3);
    if (quoi == "cas") printf("%d;%.1f;%.4f;%.4f;%.2f;%.2f;%.3f;%.3f;%.3f;%.3f\n", g, r.perdu, r.tourne, r.attendu, r.effort_max, r.effort_moyen, r.contre, t.mu, m.K / K_MOYEN, t.jeu * 1e3);
  }
  return 0;
}
