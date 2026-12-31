// Les essais : des journées, des pannes, des coupures. Un essai par lancement : ./essai <nom> [graine] [fichier CSV]
#include "monde.cpp"

// ---------------------------------------------------------------- suivi d'un essai
std::ofstream csv;
struct { double energie = 0, ideale = 0; std::vector<double> ecarts, vus; } bilan;
void releve() {                                                          // toutes les 10 s
  majSoleil();
  const Vue v = vue(vecteur(soleilAz, soleilEl));
  if (csv.is_open()) csv << utc() << ',' << soleilAz << ',' << soleilEl << ',' << CENTRE + AZ.angle + baseTournee << ',' << EL.angle << ',' << v.angle << ',' << (EL.phases() ? 1 : AZ.phases() ? 2 : 0) << ',' << (heltec.h ? etat() : -1) << ',' << nuage(T / 3.6e9) << ',' << v.el + capteurEl << ',' << v.az + capteurAz << '\n';
  if (soleilEl < 5 || interieur) return;
  const double d = direct();
  bilan.ideale += d;
  bilan.energie += d * std::max(0.0, v.devant);
  bilan.ecarts.push_back(v.angle);                                       // angle entre le panneau et le Soleil
  bilan.vus.push_back(hypot(v.el + capteurEl, v.az + capteurAz));        // le même, par rapport à l'axe du capteur : ce que le programme peut corriger
}
double centile(std::vector<double> e, double p) { if (e.empty()) return NAN; std::sort(e.begin(), e.end()); return e[std::min(e.size() - 1, (size_t)(p * e.size()))]; }
double rendement() { return bilan.energie / bilan.ideale; }
void remettreBilan() { bilan.ecarts.clear(); bilan.vus.clear(); bilan.energie = bilan.ideale = 0; tempsMoteur = tempsSommeil = 0; antenne = 0; EL.chemin = AZ.chemin = 0; }
double ecartVrai() { majSoleil(); return vue(vecteur(soleilAz, soleilEl)).angle; }

void poserTete(double el, double az) { EL.angle = EL.vis = el; AZ.angle = AZ.vis = az; EL.rotor = AZ.rotor = 0; }
void baseImparfaite() {                                                  // posée à la main, avec une boussole et l'œil
  baseTournee = tirer(-12, 12); penche_e = tirer(-1.5, 1.5); penche_n = tirer(-1.5, 1.5);
  capteurEl = tirer(-0.4, 0.4); capteurAz = tirer(-0.4, 0.4);
  for (auto &s : sensibilite) s = tirer(0.9, 1.1);
}
void enMemoire(const char *cle, const void *v, size_t n) { mondeMemoire(cle, const_cast<void *>(v), n, true); }
void dejaInstalle() {                                                    // la mise en route a été faite un jour (commandes M puis O)
  const uint8_t oui = 1;
  const float ref[2] = {9.375f, 9.375f};                                 // mA par volt : 1,875 bobine de 200 ohms
  float etalon[4];                                                       // étalonnage au papier calque, à 1 % près
  for (int i = 0; i < 4; i++) etalon[i] = tirer(0.99, 1.01) / sensibilite[i];
  enMemoire("etalon", etalon, 16);
  enMemoire("installe", &oui, 1);
  enMemoire("reference", ref, 8);
}
void positionEnMemoire(double az) { const int32_t p = lround((az - aimantCentre) * K); enMemoire("posA", &p, 4); }
void commencer(time_t t0, double el, double az) {
  T0 = t0;
  poserTete(el, az);
  chaque10s = releve;
  demarrerC3();
}
void nuagesAuHasard(unsigned graine) {                                   // des passages de 2 à 40 minutes, entre des éclaircies
  auto passages = std::make_shared<std::vector<std::array<double, 3>>>();
  std::mt19937 h(graine);
  auto u = [&](double x, double y) { return std::uniform_real_distribution<double>(x, y)(h); };
  for (double t = 0; t < 80;) { const double d = u(0.03, 0.7); passages->push_back({t, t + d, u(0.5, 1)}); t += d + u(0.02, 0.6); }
  nuage = [passages](double t) { for (auto &p : *passages) if (t >= p[0] && t < p[1]) return p[2]; return 0.0; };
}
double origineAz() { return AZ.angle - variable<long>("posA") / K; }      // vrai angle de l'origine du programme
double origineEl() { return EL.angle - variable<long>("posE") / K; }
bool origines() { return variable<bool>("origineE") && variable<bool>("origineA"); }
bool originesJustes() { return origines() && fabs(origineEl() - s2Bascule) < EL.jeu + 0.13 && fabs(origineAz() - aimantCentre) < AZ.jeu + 0.33; }     // au jeu des dents près
const char *ETATS[] = {"MISE_EN_ROUTE", "ORIGINES", "SUIVI", "NUIT", "GARE", "MANUEL", "ESSAI", "ARRET"};

#pragma pack(push, 1)
struct Trame { uint8_t version; uint16_t numero; int16_t azC, azP, elC, elP; uint16_t erreur; int16_t photo[4]; uint8_t etat; uint16_t vp; int16_t ip; uint16_t vt; int16_t it; uint32_t ep, et; };
#pragma pack(pop)
bool estTrame(const Message &m) { return m.octets.size() == 38 && m.octets[0] == 1; }
std::vector<Trame> trames() { std::vector<Trame> v; for (auto &m : recus) if (estTrame(m)) { Trame t; memcpy(&t, m.octets.data(), 38); v.push_back(t); } return v; }
int alarmesRecues(const std::string &s) { int n = 0; for (auto &m : recus) n += !estTrame(m) && m.octets.find(s) != std::string::npos; return n; }
void tempsQuand(const std::string &s, double pas, double fin, double &quand) {           // avance jusqu'à ce que la console dise s
  const double debut = T / 3.6e9;
  while (!(quandDit(s, debut) >= 0) && T / 3.6e9 < fin) vivre(T / 3.6e9 + pas);
  quand = quandDit(s, debut);
}

// ---------------------------------------------------------------- une journée et demie : la mise sous tension, le jour, la nuit, le lendemain matin
void journee(int m, int j, double el, double az, bool nuages) {
  baseImparfaite();
  if (nuages) nuagesAuHasard(hasard());
  dejaInstalle();
  positionEnMemoire(az + tirer(-1, 1));
  gnssPresent = true;
  commencer(date(2026, m, j, 4.0), el, az);                              // mise sous tension à 4 h du matin
  vivre(3.5);
  if (LAT > 0) vivre(5);                                                 // le jour se lève plus tard
  verifier(etat() == SUIVI && originesJustes(), "le matin, origines faites et justes (élévation %+.2f°, azimut %+.2f°), en %s", origineEl() - s2Bascule, origineAz() - aimantCentre, ETATS[etat()]);
  remettreBilan();
  vivre(15.5);                                                           // 19 h 30
  printf("       écart au Soleil : %.2f° la moitié du temps, moins de %.2f° 95 %% du temps, %.1f° au pire\n", centile(bilan.ecarts, 0.5), centile(bilan.ecarts, 0.95), centile(bilan.ecarts, 1));
  printf("       énergie captée : %.2f %% d'un pointage parfait ; moteurs %.0f min ; Heltec endormi %.0f %% du temps\n", 100 * rendement(), tempsMoteur / 60e6, tempsSommeil / 432e6);
  verifier(rendement() > 0.995, "au moins 99,5 %% de l'énergie d'un pointage parfait");
  if (!nuages) verifier(centile(bilan.vus, 0.88) < 0.4, "écart sous %.2f° pendant 88 %% de la journée, par rapport à l'axe du capteur", centile(bilan.vus, 0.88));
  const auto b = variable<std::array<float, 5>>("base");
  printf("       base tournée de %+.1f°, penchée de %+.1f° vers l'est et %+.1f° vers le nord ; il a appris %+.1f°, %+.1f° et %+.1f°\n", -baseTournee, penche_e, penche_n, b[0], b[1], b[2]);
  vivre(29.0);                                                           // 9 h le lendemain
  verifier(dit("--> nuit") && etat() == SUIVI && dit("origine d'élévation : écart") && dit("origine d'azimut : écart"), "le soir, il a revérifié ses origines ; le lendemain matin, il est reparti");
  if (!nuages) verifier(ecartVrai() < 1, "à 9 h, il vise à %.2f° du Soleil", ecartVrai());
  verifier(!dit("ALARME") && EL.contreButee + AZ.contreButee == 0, "aucune fausse alarme, aucune butée touchée, %d parasites ignorés", parasites);
  verifier(demarrages == 1 && sansAmpli == 0, "aucun redémarrage ; radio jamais utilisée sans son ampli");
  const auto t = trames();
  bool suite = true;
  for (size_t i = 1; i < t.size(); i++) suite = suite && t[i].numero == (uint16_t)(t[i - 1].numero + 1);
  const bool justes = fabs(t.back().elP / 100.0 - EL.angle) < 0.8 && t.back().vt == 12800 && t.back().ep > 1000 && !(t.back().etat & 0xE0);
  verifier(suite && justes && t.size() > 1600, "%zu trames reçues, numéros à la suite, valeurs justes", t.size());
  verifier(fabs(t.back().et / 1000.0 / whTracker - 1) < 0.1 && fabs(t.back().ep / 1000.0 / whPanneau - 1) < 0.03,
           "énergies mesurées, avec un wattmètre dont le zéro est faux de 2 mA : %.1f Wh consommés (vrai : %.1f), %.1f Wh produits (vrai : %.1f)", t.back().et / 1000.0, whTracker, t.back().ep / 1000.0, whPanneau);
  verifier(antenne / (25.5 * 3600) < 0.01, "la radio émet %.2f %% du temps (1 %% permis)", 100 * antenne / (25.5 * 3600));
}

// ---------------------------------------------------------------- mises sous tension n'importe où
void depart(int cas) {                                                   // cas : 0 position en mémoire, 1 rien en mémoire, 2 mémoire fausse
  baseImparfaite();
  dejaInstalle();
  const double el = tirer(-4.4, 94.4), az = tirer(-170, 170);
  if (cas == 0) positionEnMemoire(az + tirer(-1, 1));
  if (cas == 2) positionEnMemoire(tirer(-170, 170));
  gnssPresent = true;
  commencer(date(2026, 9, 10, 9.0), el, az);
  double quand;
  tempsQuand("--> suivi", 0.02, 9, quand);
  verifier(originesJustes(), "tête à %.0f° de l'aimant, panneau à %.0f°, %s : origines faites en %.0f min (élévation %+.2f°, azimut %+.2f°)", az, el,
           cas == 0 ? "position en mémoire" : cas == 1 ? "rien en mémoire" : "mémoire fausse", quand * 60, origineEl() - s2Bascule, origineAz() - aimantCentre);
  if (cas == 0) verifier(AZ.contreButee + EL.contreButee == 0 && quand < 1.6, "aucune butée touchée");
  verifier(!dit("ALARME"), "aucune alarme");
}

// ---------------------------------------------------------------- une panne au milieu d'une journée de septembre
void beauJour() {                                                        // le tracker suit le Soleil depuis le matin
  baseImparfaite();
  dejaInstalle();
  positionEnMemoire(100);
  gnssPresent = true;
  commencer(date(2026, 9, 10, 5.0), 90, 100);
  vivre(4.9);
  verifier(etat() == SUIVI && ecartVrai() < 1 && !dit("ALARME"), "à 9 h 54, tout va bien : il vise à %.2f° du Soleil", ecartVrai());
}
void constat(const char *texte, double pasPlusTard, double delai) {      // l'alarme attendue est arrivée, et par radio
  double quand;
  const double debut = T / 3.6e9;
  tempsQuand(texte, 0.01, debut + pasPlusTard, quand);
  verifier(quand == quand, "alarme « %s » au bout de %.0f min", texte, (quand - debut) * 60);
  vivre(T / 3.6e9 + 0.07);
  verifier(quand - debut < delai && alarmesRecues(texte) >= 1 && trames().back().etat & 0x80, "reçue par radio (%d fois), bit 7 levé", alarmesRecues(texte));
}
void deuxiemeEssai(const char *texte) {                                  // il réessaie le lendemain matin, puis s'arrête pour de bon
  verifier(etat() == ARRET, "il s'est arrêté");
  vivre(29);
  verifier(combien(texte) == 2 && etat() == ARRET, "il a réessayé une fois le lendemain matin, sans succès : arrêt définitif");
  const double c = EL.chemin + AZ.chemin;
  vivre(55);
  verifier(EL.chemin + AZ.chemin == c && combien(texte) == 2, "le jour d'après, il ne bouge plus");
}

int main(int argc, char **argv) {
  setvbuf(stdout, nullptr, _IOLBF, 0);
  const std::string essai = argc > 1 ? argv[1] : "", moi = argv[0], dossier = moi.substr(0, moi.rfind('/'));
  const unsigned graine = argc > 2 ? atoi(argv[2]) : 1;
  heltec.fichier = dossier + "/heltec.so";
  c3.fichier = dossier + "/c3.so";
  if (argc > 3) { csv.open(argv[3]); csv.precision(12); }
  hasard.seed(graine);

  if (essai == "juin")          journee(6, 21, 90, 60, false);
  else if (essai == "mars")     journee(3, 21, 45, -90, false);
  else if (essai == "novembre") journee(11, 26, 90, 110, false);
  else if (essai == "decembre") journee(12, 21, 20, -20, false);
  else if (essai == "nuages")   journee(9, 10, 90, 80, true);
  else if (essai == "annee")    { const int n = graine % 24; journee(n / 2 + 1, n % 2 ? 22 : 7, tirer(-2, 90), tirer(-165, 165), graine % 3 == 0); }      // toute l'année, au hasard
  else if (essai == "depart")   depart(graine % 3);

  else if (essai == "moteur_debranche") {
    beauJour();
    EL.branche = false;
    constat("moteur d'élévation : ", 1, 0.2);
    verifier(dit("il est débranché"), "la cause est la bonne");
    deuxiemeEssai("il est débranché");
  } else if (essai == "azimut_debranche") {
    beauJour();
    AZ.branche = false;
    constat("moteur d'azimut : ", 1, 0.2);
    vivre(T / 3.6e9 + 0.6);
    verifier(etat() == ARRET && EL.angle > 89, "il a mis le panneau à plat (%.0f°) avant d'attendre", EL.angle);
    AZ.branche = true;                                                   // réparé dans la nuit
    vivre(29.0);
    verifier(etat() == SUIVI && ecartVrai() < 1.2, "réparé pendant la nuit : le lendemain, il repart tout seul (%.2f° du Soleil)", ecartVrai());
  } else if (essai == "court_circuit") {
    beauJour();
    courtCircuit = true;                                                 // deux fils d'un moteur se touchent
    constat("court-circuit ?", 1, 0.2);
    verifier(!EL.phases() && !AZ.phases() && etat() == ARRET, "moteurs coupés");
  } else if (essai == "bobine_coupee") {
    beauJour();
    AZ.bobineCoupee = 2;
    constat("une bobine coupée ?", 1, 0.3);
    vivre(6);
    verifier(etat() == ARRET && dit("moteur d'azimut : le panneau ne suit pas"), "avec trois bobines, le moteur vibre sans avancer : il le voit et s'arrête");
  } else if (essai == "panneau_bloque") {
    beauJour();
    AZ.bloque = true;
    constat("moteur d'azimut : le panneau ne suit pas", 2, 0.7);
    deuxiemeEssai("ALARME");
  } else if (essai == "vis_lachee") {
    beauJour();
    EL.accouple = false;
    constat("moteur d'élévation : le panneau ne suit pas", 2, 0.7);
  } else if (essai == "capteur_envers") {                                // l'axe d'azimut du capteur monté à l'envers
    sensibilite = {1, 1, 1, 1};
    baseImparfaite();
    dejaInstalle(); positionEnMemoire(100); gnssPresent = true;
    commencer(date(2026, 9, 10, 5.0), 90, 100);
    capteurInverse = true;
    double quand;
    tempsQuand("capteur", 0.02, 12, quand);
    verifier(quand < 4, "capteur monté à l'envers : alarme à %.0f h %02.0f", floor(5 + quand), fmod(quand * 60, 60));
  } else if (essai == "pas_perdus") {
    beauJour();
    a(8.0, [] { AZ.perdre(1200); });                                     // 0,8° d'un coup, vers 13 h
    vivre(9.5);
    verifier(ecartVrai() < 1 && !dit("ALARME"), "0,8° perdus : les photodiodes rattrapent (%.2f° du Soleil)", ecartVrai());
    vivre(17);
    verifier(dit("moteur d'azimut : -0.8° d'écart à l'origine") || dit("moteur d'azimut : +0.8° d'écart à l'origine"), "le soir, il voit l'écart à l'origine et prévient");
    a(31.0, [] { AZ.perdre(-1500); });
    vivre(29);
    verifier(etat() == SUIVI && originesJustes(), "le lendemain, il suit, origines remises");
    vivre(44);
    verifier(etat() == ARRET && EL.angle > 89, "deuxième soir de suite : arrêt, panneau à plat");
    const double c = EL.chemin + AZ.chemin;
    vivre(60);
    verifier(EL.chemin + AZ.chemin == c, "il attend qu'on vienne");
  } else if (essai == "liaison_coupee") {
    beauJour();
    filC3 = false;
    constat("l'ESP32-C3 ne répond plus", 1, 0.2);
    filC3 = true;
    vivre(T / 3.6e9 + 0.2);
    verifier(etat() == SUIVI && ecartVrai() < 1, "le fil est rebranché : il reprend (%.2f° du Soleil)", ecartVrai());
  } else if (essai == "c3_redemarre") {
    beauJour();
    a(5.0, [] { demarrerC3(); });
    double quand;
    tempsQuand("a redémarré", 0.01, 6, quand);
    verifier(quand < 5.2, "l'ESP32-C3 a redémarré : vu en %.0f min", (quand - 5) * 60);
    vivre(8);
    verifier(etat() == SUIVI && originesJustes() && ecartVrai() < 1 && AZ.contreButee + EL.contreButee == 0, "origines refaites, sans toucher de butée : il vise à %.2f° du Soleil", ecartVrai());
  } else if (essai == "heltec_bloque") {                                 // muet 2,5 s en plein retour du soir : le C3 s'arrête, et ensuite ?
    beauJour();
    static bool enRoute = false;
    a(13.5, [] { enRoute = EL.phases() || AZ.phases(); gel = 2500000; });
    a(13.7, [] { gel = 2500000; });
    vivre(28);
    verifier(enRoute && !dit("ALARME") && demarrages == 1, "muet 2,5 s en plein mouvement : l'ESP32-C3 s'arrête, puis le mouvement est repris");
    verifier(etat() == SUIVI && ecartVrai() < 1 && AZ.contreButee + EL.contreButee == 0, "le lendemain, il suit (%.2f° du Soleil)", ecartVrai());
    a(28.5, [] { gel = 6000000; });
    vivre(29);
    verifier(demarrages == 2 && etat() == SUIVI && ecartVrai() < 1, "bloqué 6 s : le chien de garde le redémarre, et il reprend le suivi");
  } else if (essai == "heltec_redemarre") {                              // en plein retour du soir
    beauJour();
    static bool enRoute = false;
    a(13.6, [] { enRoute = AZ.phases(); redemarrer = true; coupure = false; });
    vivre(13.7);
    verifier(enRoute && demarrages == 2 && origines(), "redémarrage du Heltec en plein mouvement : les origines sont gardées");
    vivre(28);
    verifier(etat() == SUIVI && ecartVrai() < 1 && !dit("ALARME") && AZ.contreButee + EL.contreButee == 0, "le lendemain, il suit (%.2f° du Soleil)", ecartVrai());
  } else if (essai == "coupure") {                                       // plus de 12 V, en plein retour du soir
    beauJour();
    static bool enRoute = false, perdues = false;
    a(13.6, [] { enRoute = AZ.phases(); redemarrer = coupure = true; });
    a(13.65, [] { perdues = !origines(); });
    vivre(13.7);
    verifier(enRoute && demarrages == 2 && perdues, "coupure du 12 V en plein mouvement : les origines sont perdues");
    vivre(28);
    verifier(etat() == SUIVI && originesJustes() && ecartVrai() < 1 && !dit("ALARME") && AZ.contreButee + EL.contreButee == 0, "retrouvées dans la nuit ; le lendemain, il suit (%.2f° du Soleil)", ecartVrai());
  } else if (essai == "s2_coupe") {
    beauJour();
    s2FilCoupe = true;
    constat("le fin de course S2 est basculé alors que", 0.5, 0.05);
    verifier(etat() == SUIVI, "il continue à suivre jusqu'au soir");
    double quand;
    tempsQuand("reste basculé : fil coupé ?", 0.02, 16, quand);
    vivre(quand + 0.1);
    verifier(quand < 14 && etat() == ARRET && EL.contreButee == 0, "le soir, sans origine sûre, il s'arrête ; aucune butée touchée");
  } else if (essai == "s2_mort") {                                       // le contact ne bascule plus jamais
    beauJour();
    s2Mort = true;
    double quand;
    tempsQuand("fin de course S2 introuvable", 0.05, 24, quand);
    verifier(quand == quand && etat() == ARRET, "S2 ne bascule plus : alarme à %.0f h, %.0f min contre la butée basse", floor(5 + quand), EL.contreButee / CADENCE / 60);
  } else if (essai == "aimant_absent") {
    beauJour();
    aimantPresent = false;
    double quand;
    tempsQuand("aimant introuvable", 0.05, 24, quand);
    verifier(quand == quand && etat() == ARRET && EL.angle > 89, "aimant décollé : alarme à %.0f h %02.0f, panneau à plat", floor(fmod(5 + quand, 24)), fmod(quand * 60, 60));
  } else if (essai == "couvert") {                                       // grand soleil le matin, plus un rayon à partir de 11 h
    nuage = [](double t) { return t < 6 ? 0.0 : 1.0; };
    beauJour();
    vivre(6.2);
    remettreBilan();
    vivre(13);
    verifier(centile(bilan.ecarts, 0.95) < 3, "ciel couvert à partir de 11 h : le calcul reste juste à %.2f° près (95 %% du temps) jusqu'au soir", centile(bilan.ecarts, 0.95));
  } else if (essai == "boussole") {                                      // base tournée de 25° : on a oublié que la boussole montre 19° à côté du nord
    baseImparfaite();
    baseTournee = 25;
    dejaInstalle(); positionEnMemoire(80); gnssPresent = true;
    commencer(date(2026, graine % 2 ? 7 : 12, 10, 4.0), 90, 80);
    vivre(4);
    remettreBilan();
    vivre(16);
    const float appris = variable<std::array<float, 5>>("base")[0];
    verifier(rendement() > 0.995 && fabs(appris + 25) < 3 && !dit("ALARME"), "base tournée de 25° : il l'a compris tout seul (%.0f°), %.2f %% d'un pointage parfait", appris, 100 * rendement());
  } else if (essai == "sans_heure") {                                    // ni GNSS ni WiFi : photodiodes seules
    baseImparfaite();
    dejaInstalle(); positionEnMemoire(80);
    commencer(date(2026, graine % 2 ? 9 : 12, 21, 5.0), 90, 80);
    vivre(4);
    remettreBilan();
    vivre(12.5);
    printf("       %s : énergie captée de 9 h à 17 h 30 : %.1f %% d'un pointage parfait\n", graine % 2 ? "21 septembre" : "21 décembre", 100 * rendement());
    verifier(rendement() > (graine % 2 ? 0.99 : 0.95), "sans l'heure, il suit le Soleil avec ses photodiodes seules");
    vivre(16);
    verifier(etat() == NUIT && EL.angle > 89, "la nuit, il se gare à plat");
    vivre(28.5);
    remettreBilan();
    vivre(31);
    verifier(etat() == SUIVI && rendement() > 0.97, "le lendemain, il retrouve le Soleil (%.1f %% de 9 h 30 à midi)", 100 * rendement());
    verifier(!dit("ALARME"), "aucune alarme");
  } else if (essai == "sans_capteur") {                                  // ADS1115 absent : calcul seul
    adsPresent = false;
    baseImparfaite();
    dejaInstalle(); positionEnMemoire(80); gnssPresent = true;
    commencer(date(2026, 9, 10, 5.0), 90, 80);
    vivre(4);
    remettreBilan();
    vivre(12.5);
    verifier(dit("capteur solaire absent") && combien("ALARME") == 1, "ADS1115 absent : signalé une fois");
    verifier(rendement() > 0.97 && etat() == SUIVI, "suivi au calcul seul : %.1f %% (base tournée de %.0f°, que rien ne corrige)", 100 * rendement(), baseTournee);
  } else if (essai == "sans_wattmetres") {
    ina40 = ina45 = false;
    baseImparfaite();
    dejaInstalle(); positionEnMemoire(80); gnssPresent = true;
    commencer(date(2026, 9, 10, 5.0), 90, 80);
    vivre(4);
    remettreBilan();
    vivre(12.5);
    verifier(rendement() > 0.995 && (trames().back().etat & 0x60) == 0x60 && !dit("ALARME"), "sans wattmètres : il suit (%.2f %%), et la trame le dit (bits 5 et 6)", 100 * rendement());
  } else if (essai == "batterie") {
    beauJour();
    batterieV = 11.7;
    constat("batterie faible", 0.5, 0.1);
    vivre(9);
    verifier(etat() == SUIVI && combien("batterie faible") == 1, "il le dit une fois, et continue à suivre");
  } else if (essai == "wifi") {                                          // pas de GNSS : l'heure vient d'internet
    heltec.fichier = dossier + "/heltec_wifi.so";                        // compilé avec un fichier wifi_prive.h
    wifiRegle = true;
    baseImparfaite();
    dejaInstalle(); positionEnMemoire(80);
    commencer(date(2026, 9, 10, 5.0), 90, 80);
    vivre(4);
    remettreBilan();
    vivre(12.5);
    verifier(dit("WiFi : connecté") && !wifiOn && rendement() > 0.995, "l'heure par le WiFi, éteint ensuite ; %.2f %% de l'énergie", 100 * rendement());
  } else if (essai == "heure_fausse") {                                  // réglée à la main, 6 minutes de retard
    usbBranche = true;
    baseImparfaite();
    dejaInstalle(); positionEnMemoire(80);
    commencer(date(2026, 9, 10, 5.0), 90, 80);
    a(0.05, [] { taper("T 2026-9-10 4:57"); });
    a(0.1, [] { usbBranche = false; });
    vivre(4);
    remettreBilan();
    vivre(12.5);
    verifier(rendement() > 0.995 && dit("10/09 04:57:0"), "6 min de retard à l'horloge : les photodiodes compensent (%.2f %%)", 100 * rendement());
  } else if (essai == "lampe") {                                         // la démonstration, en intérieur
    interieur = true; lampeAz = 25; lampeEl = 40; usbBranche = true;
    dejaInstalle(); positionEnMemoire(3);
    capteurEl = capteurAz = 0.3;
    commencer(date(2026, 11, 10, 14.0), 45, 3);
    a(0.01, [] { taper("L"); });
    vivre(1.2);
    verifier(etat() == SUIVI && ecartVrai() < 0.9, "il vise la lampe à %.2f° près", ecartVrai());
    lampeAz = 10; lampeEl = 48;
    const double t1 = T / 3.6e9;
    static double arrivee = NAN;
    chaque10s = [] { releve(); if (std::isnan(arrivee) && ecartVrai() < 0.9) arrivee = T / 3.6e9; };
    vivre(t1 + 0.4);
    verifier(ecartVrai() < 0.9, "on déplace la lampe de 13° : il la rejoint en %.0f min", (arrivee - t1) * 60);
    const double c = EL.chemin + AZ.chemin;
    vivre(T / 3.6e9 + 1);
    verifier(EL.chemin + AZ.chemin - c < 1, "lampe fixe : il ne tremble pas (%.2f° en une heure)", EL.chemin + AZ.chemin - c);
    verifier(!dit("ALARME"), "aucune alarme");
  } else if (essai == "mise_en_route") {                                 // carte neuve : il attend M puis O
    usbBranche = true;
    baseImparfaite();
    commencer(date(2026, 9, 10, 9.0), 45, 30);
    vivre(0.3);
    verifier(etat() == MISE_EN_ROUTE && EL.chemin + AZ.chemin == 0 && dit("Première mise en route"), "carte neuve : il ne bouge pas, il attend M");
    taper("M");
    vivre(0.5);
    verifier(antenne == 0, "avant O, la radio n'émet pas : l'antenne n'est peut-être pas vissée");
    verifier(dit("ohms par bobine") && fabs(EL.angle - 45) < EL.jeu + 0.13 && fabs(AZ.angle - 30) < AZ.jeu + 0.13 && EL.chemin > 5.5 - 2 * EL.jeu && AZ.chemin > 5.5 - 2 * AZ.jeu, "M : chaque axe a fait 3° puis est revenu");
    taper("T 2026-09-10 9:30:00");
    taper("O");
    double quand;
    tempsQuand("--> suivi", 0.05, 5, quand);
    verifier(quand == quand && originesJustes() && !dit("ALARME"), "O : origines trouvées en %.0f min, puis suivi", (quand - 0.5) * 60);
    static bool cherche = false;
    a(quand + 0.2, [] { redemarrer = coupure = true; });
    a(quand + 0.3, [] { cherche = etat() == ORIGINES; });
    vivre(quand + 0.4);
    verifier(cherche, "à la mise sous tension suivante, il fait tout seul");
  } else if (essai == "compteurs") {                                     // millis() repasse par zéro au bout de 49,7 jours, micros() au bout de 71 min
    avance[0] = 4294967296000ULL - (uint64_t)(5.2 * 3.6e9);
    avance[1] = 4294967296000ULL - (uint64_t)(5.3 * 3.6e9);
    beauJour();
    remettreBilan();
    vivre(9);
    verifier(etat() == SUIVI && rendement() > 0.995 && !dit("ALARME") && demarrages == 1, "49,7 jours sans coupure : les compteurs repassent par zéro, le suivi continue (%.2f %%)", 100 * rendement());
    vivre(28);
    verifier(etat() == SUIVI && ecartVrai() < 1 && !dit("ALARME"), "et le lendemain aussi (%.2f° du Soleil)", ecartVrai());
  } else if (essai == "coupures") {                                      // batterie à plat : plusieurs coupures pendant la recherche des origines
    baseImparfaite();
    dejaInstalle(); positionEnMemoire(-120); gnssPresent = true;
    commencer(date(2026, 9, 10, 8.0), 60, -120);
    for (double h : {0.1, 0.25, 0.45}) a(h, [] { redemarrer = coupure = true; });
    double quand;
    tempsQuand("--> suivi", 0.02, 9, quand);
    verifier(demarrages == 4 && originesJustes() && quand < 1.6 && AZ.contreButee == 0, "trois coupures pendant la recherche des origines : trouvées quand même, au bout de %.0f min", quand * 60);
  } else if (essai == "recherche_interrompue") {                         // S pendant la descente, puis O
    usbBranche = true;
    dejaInstalle(); positionEnMemoire(2); gnssPresent = true;
    commencer(date(2026, 9, 10, 8.0), 80, 2);
    a(0.4, [] { taper("S"); }); a(0.5, [] { taper("O"); }); a(0.6, [] { taper("S"); }); a(0.7, [] { taper("R"); });
    vivre(1.2);
    double quand;
    tempsQuand("--> suivi", 0.02, 9, quand);
    verifier(originesJustes() && !dit("ALARME"), "recherche interrompue deux fois puis reprise : origines justes, aucune fausse alarme");
  } else if (essai == "manuel_la_nuit") {                                // réglages à la main en pleine nuit, suivi repris le lendemain
    usbBranche = true;
    beauJour();
    vivre(17); taper("E 30"); usbBranche = false; vivre(28); taper("R"); vivre(33);
    verifier(etat() == SUIVI && ecartVrai() < 1, "manuel pendant la nuit, repris le lendemain : il suit (%.2f°)", ecartVrai());
    vivre(41);
    verifier(etat() == NUIT && EL.angle > 89 && combien("origine d'azimut : écart") == 2, "et le soir, il refait bien sa soirée : à plat, origines revérifiées");
  } else if (essai == "dix_jours") {                                     // des nuages au hasard, et personne pour s'en occuper
    baseImparfaite();
    nuagesAuHasard(graine);
    dejaInstalle(); positionEnMemoire(70); gnssPresent = true;
    commencer(date(2026, graine % 12 + 1, 5, 4.0), 90, 70);
    vivre(4);
    remettreBilan();
    vivre(10 * 24 + 5);
    verifier(rendement() > 0.995 && !dit("ALARME") && demarrages == 1, "dix jours sans personne : %.2f %% de l'énergie d'un pointage parfait, aucune alarme", 100 * rendement());
    verifier(combien("origine d'azimut : écart") == 10 && etat() == SUIVI && originesJustes(), "origines revérifiées dix soirs de suite, et toujours justes");
    verifier(EL.contreButee + AZ.contreButee == 0, "moteurs : %.1f h par jour ; aucune butée touchée", tempsMoteur / 3.6e9 / 10);
  } else if (essai == "chaos") {                                         // une trentaine d'incidents au hasard en 40 heures, puis le calme
    beauJour();
    for (double h = 5; h < 45; h += tirer(0.05, 2.5))
      switch (hasard() % 9) {
        case 0: a(h, [] { demarrerC3(); }); break;
        case 1: a(h, [] { redemarrer = true; coupure = false; }); break;
        case 2: a(h, [] { redemarrer = coupure = true; }); break;
        case 3: a(h, [] { gel = 2500000; }); break;
        case 4: a(h, [] { gel = 6000000; }); break;
        case 5: a(h, [] { filC3 = false; }); a(h + tirer(0.001, 0.1), [] { filC3 = true; }); break;
        case 6: a(h, [] { bouton = true; }); a(h + tirer(0.0001, 0.001), [] { bouton = false; }); break;
        default: {
          const char *c[] = {"S", "R", "G", "O", "L", "V", "?", "M", "E 12", "E 88", "A 160", "A -160", "A 0", "D", "C", "W", "zzz", "T 2026-13-45 99:99"};
          const std::string x = c[hasard() % 18];
          a(h, [x] { taper(x); });
        }
      }
    vivre(45.5);
    if (variable<bool>("modeLampe")) taper("L");
    if (variable<float>("seuil") < 0.2) taper("V");
    { const time_t t = (time_t)utc() + 4 * 3600; char b[40]; strftime(b, sizeof b, "T %Y-%m-%d %H:%M:%S", gmtime(&t)); taper(b); }
    taper("R");
    vivre(73);                                                           // 6 h le surlendemain ; puis une matinée
    vivre(78);
    verifier(etat() == SUIVI && originesJustes() && ecartVrai() < 1.2, "après le chaos, il suit de nouveau, origines justes (%.2f° du Soleil), en %s", ecartVrai(), ETATS[etat()]);
    verifier(EL.angle > -4.5 && EL.angle < 94.5 && fabs(AZ.angle) < 170.6, "%d démarrages ; %.0f s en tout contre une butée", demarrages, (EL.contreButee + AZ.contreButee) / CADENCE);
  } else if (essai == "essai_moteurs") {                                 // M sur un tracker en service : au soleil, puis garé à plat
    usbBranche = true;
    beauJour();
    taper("M"); vivre(5.1);
    verifier(etat() == MANUEL && combien("sens bon") == 2, "M au soleil : les deux axes tournent, le capteur est dans le bon sens");
    taper("R"); vivre(5.5);
    capteurInverse = true;
    taper("M"); vivre(5.6);
    verifier(dit("SENS_CAPTEUR_AZ") && !dit("SENS_CAPTEUR_EL"), "M, capteur monté à l'envers en azimut : il dit quel réglage changer");
    taper("G"); vivre(6.5); taper("M"); vivre(6.6);
    verifier(dit("S'ABAISSER") && EL.angle > 88 && EL.contreButee == 0 && combien("ohms par bobine") == 6, "M, panneau à plat : il s'abaisse au lieu de forcer vers le haut");
  } else if (essai == "reprise") {                                       // panne, garage, puis reprise par le bouton : des pas ont pu être perdus
    beauJour();
    AZ.bloque = true;
    vivre(6);
    AZ.bloque = false;
    const bool arrete = etat() == ARRET;
    a(6.1, [] { bouton = true; }); a(6.101, [] { bouton = false; });     // garé
    a(6.5, [] { bouton = true; }); a(6.501, [] { bouton = false; });     // repris
    vivre(9);
    verifier(arrete && combien("--> cherche ses origines") == 2 && etat() == SUIVI && originesJustes() && ecartVrai() < 1, "après une panne, il refait ses origines avant de repartir (%.2f° du Soleil)", ecartVrai());
  } else if (essai == "garage") {                                        // garé pour un coup de vent, puis coupure du 12 V
    usbBranche = true;
    beauJour();
    taper("G"); vivre(6);
    static double c = 0;
    a(6.1, [] { c = EL.chemin + AZ.chemin; redemarrer = coupure = true; });
    vivre(9);
    verifier(etat() == GARE && EL.angle > 89 && EL.chemin + AZ.chemin == c, "garé à plat : une coupure de courant ne le fait pas repartir");
    taper("R"); vivre(12);
    verifier(etat() == SUIVI && originesJustes() && ecartVrai() < 1, "R : il refait ses origines et reprend le suivi");
  } else if (essai == "commandes") {
    usbBranche = true;
    beauJour();
    const double h = T / 3.6e9;
    taper("?"); vivre(h + 0.01);
    verifier(dit("Tête     azimut") && dit("Alarme   aucune") && dit("Base     tournée"), "? : il dit où il en est");
    taper("E 45.5"); taper("A -30"); vivre(h + 1.5);
    verifier(etat() == MANUEL && fabs(EL.angle - 45.5) < EL.jeu + 0.23 && fabs(AZ.angle + 30) < AZ.jeu + 0.73, "E 45.5 et A -30 : il y va (%.1f°, %.1f°) et y reste", EL.angle, AZ.angle);
    taper("E 200"); vivre(h + 2.2);
    verifier(EL.angle > 89 && EL.angle < 90.6 && EL.contreButee == 0, "E 200 : il s'arrête à plat (%.1f°)", EL.angle);
    static double z = NAN;
    taper("A 40");
    a(h + 2.25, [] { taper("S"); });
    a(h + 2.2505, [] { z = AZ.angle; });
    vivre(h + 2.5);
    verifier(AZ.angle == z && z < 35, "S : arrêt en plein mouvement, à %.0f°", z);
    taper("R"); vivre(h + 4);
    verifier(etat() == SUIVI && ecartVrai() < 1, "R : il reprend le suivi (%.2f° du Soleil)", ecartVrai());
    taper("G"); vivre(h + 5);
    verifier(etat() == GARE && EL.angle > 89, "G : garé à plat");
    a(h + 5.01, [] { bouton = true; }); a(h + 5.011, [] { bouton = false; }); vivre(h + 6);
    verifier(etat() == SUIVI && ecartVrai() < 1, "bouton PRG appuyé 3 s : il reprend");
    taper("n'importe quoi"); taper("T hier"); taper("E"); vivre(h + 6.1);
    verifier(etat() == SUIVI && dit("Exemple : T"), "commandes absurdes : ignorées");
    taper("V"); vivre(h + 6.2); remettreBilan(); vivre(h + 7.2);
    verifier(centile(bilan.vus, 0.9) < 0.15, "V : petits pas, écart sous %.2f° 90 %% du temps", centile(bilan.vus, 0.9));
    verifier(!dit("ALARME") && AZ.contreButee + EL.contreButee == 0, "aucune alarme, aucune butée touchée");
  } else if (essai == "etalonnage") {
    usbBranche = true;
    beauJour();
    sensibilite = {1.12, 0.9, 1.05, 0.95};
    calque = true;
    taper("C"); vivre(T / 3.6e9 + 0.01);
    calque = false;
    const auto k = variable<std::array<float, 4>>("etalon");
    double pire = 0;
    for (int i = 0; i < 4; i++) pire = std::max(pire, fabs(k[i] * sensibilite[i] * 4 / (sensibilite[0] + sensibilite[1] + sensibilite[2] + sensibilite[3]) - 1));
    verifier(dit("Étalonné") && pire < 0.01, "C, sous un papier calque : photodiodes égales à %.1f %% près", 100 * pire);
  } else if (essai == "nord") {                                          // réglages d'une ville de l'hémisphère nord, aimant au nord
    heltec.fichier = dossier + "/heltec_nord.so";                        // compilé avec latitude 43,6, CENTRE_AZ 180
    LAT = 43.6005; LON = 1.4445; CENTRE = 180; fuseau = 1;
    journee(graine % 2 ? 6 : 1, 21, 30, 40, false);
  } else { printf("essai inconnu : %s\n", essai.c_str()); return 2; }

  if (!toutBon) printf("--- fin de la console du Heltec ---\n%s\n", journal.substr(journal.size() > 3000 ? journal.size() - 3000 : 0).c_str());
  return toutBon ? 0 : 1;
}
