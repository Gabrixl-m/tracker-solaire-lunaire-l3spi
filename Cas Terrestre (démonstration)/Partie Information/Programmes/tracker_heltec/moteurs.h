#pragma once
// Les mouvements. C'est l'ESP32-C3 qui fait tourner les moteurs et qui compte les demi-pas ; le Heltec lui donne des ordres
// par la liaison série et surveille. Il ne compte rien lui-même : après chaque mouvement, il demande au C3 où en sont les axes.
#include <Preferences.h>

void entretien();                      // énergie, radio, écran, commandes : dans tracker_heltec.ino
Preferences memoire;                   // ce qui doit survivre à une coupure : position, étalonnage, façon dont la base est posée

long posE = 0, posA = 0;               // demi-pas depuis l'origine de chaque axe, comptés par le C3
bool origineE = false, origineA = false;                   // le C3 connaît cette origine
bool moteurEnMarche = false;
float courantMoteur[2] = {0, 0};       // mA : dernier mouvement de chaque axe (élévation, azimut)
float reference[2] = {0, 0};           // mA par volt : le même, mesuré à la mise en route (commande M)

float teteEl() { return EL_ORIGINE + posE / DEMI_PAS_PAR_DEGRE; }        // ° : hauteur visée par le panneau
float teteAz() { return posA / DEMI_PAS_PAR_DEGRE; }                     // ° depuis l'aimant, de -168 à 168
long  degres(float d) { return lroundf(d * DEMI_PAS_PAR_DEGRE); }

// ---------- L'azimut survit à une coupure ----------
// Après une coupure, le C3 compte depuis l'endroit où il redémarre. La dernière position, notée en mémoire après chaque mouvement,
// dit où est cet endroit : le tracker ira droit vers l'aimant au lieu de le chercher pendant une heure ou deux.
const long INCONNU = 1000000;
long zeroC3 = INCONNU;                 // demi-pas de l'aimant à l'endroit où le C3 a démarré (0 dès que son origine est refaite)

void noterPosition() {
  if (origineA) zeroC3 = 0;
  if (zeroC3 != INCONNU) memoire.putLong("posA", zeroC3 + posA);
}

// ---------- La liaison avec l'ESP32-C3 : du texte, une ligne par ordre et par réponse ----------
char reponse[48];

bool c3Ligne(uint32_t delaiMs) {       // vrai quand une ligne entière est arrivée : elle est dans "reponse"
  static uint8_t n = 0;
  const uint32_t debut = millis();
  while (true) {
    while (Serial1.available()) {
      const char c = Serial1.read();
      if (c != '\n' && c != '\r') { if (n < sizeof(reponse) - 1) reponse[n++] = c; continue; }
      if (n == 0) continue;
      reponse[n] = 0;
      n = 0;
      return true;
    }
    if (millis() - debut >= delaiMs) return false;
    delay(1);
  }
}

bool c3Ordre(const char *ordre) {      // envoie un ordre et attend sa réponse. Faux : trois essais sans réponse
  for (uint8_t essai = 0; essai < 3; essai++) {
    while (c3Ligne(0)) {}                                  // oublier les vieilles lignes
    Serial1.printf("\n%s\n", ordre);                       // le premier retour à la ligne efface un parasite éventuel
    while (c3Ligne(300))
      if (!strcmp(reponse, "OK") || !strcmp(reponse, "BUSY") || !strcmp(reponse, "LIMIT") || !strncmp(reponse, "DONE", 4)) return true;
  }
  return false;
}

bool lirePositions() {                 // "P" -> "POS E <demi-pas> <origine connue> A <demi-pas> <origine connue>"
  for (uint8_t essai = 0; essai < 3; essai++) {
    Serial1.print("\nP\n");
    while (c3Ligne(300)) {
      long e, a;
      int oe, oa;
      if (sscanf(reponse, "POS E %ld %d A %ld %d", &e, &oe, &a, &oa) != 4) continue;
      if (origineA && !oa) zeroC3 = memoire.getLong("posA", INCONNU);    // il vient de redémarrer
      posE = e; posA = a; origineE = oe; origineA = oa;
      return true;
    }
  }
  return false;
}

// ---------- Un mouvement ----------
enum Resultat : uint8_t {
  FAIT,                                // tout le mouvement est fait
  ARRETE,                              // la condition d'arrêt demandée a été remplie (S2, aimant)
  INTERROMPU,                          // l'état du tracker a changé (commande, panne...) : laisser tomber et revenir à loop()
  REFUSE                               // l'ESP32-C3 refuse : l'ordre sortait de la course
};

Resultat c3Muet() {
  Serial1.print("\nS\n");                                  // au cas où il entende encore : arrêt
  moteurEnMarche = false;
  alarme("l'ESP32-C3 ne répond plus (alimentation ? fils des GPIO 47 et 48 ?)");
  panne('3');
  return INTERROMPU;
}

uint8_t redemarrages = 0;              // de l'ESP32-C3, depuis les dernières origines réussies

Resultat c3Redemarre() {
  zeroC3 = memoire.getLong("posA", INCONNU);
  alarme("l'ESP32-C3 a redémarré%s : il faut refaire les origines", ++redemarrages > 3 ? " plusieurs fois (alimentation ?)" : "");
  if (redemarrages > 3) panne('3'); else passerA(ORIGINES);
  return INTERROMPU;
}

const char *nomMoteur(char axe) { return axe == 'E' ? "moteur d'élévation" : "moteur d'azimut"; }

// Un fil coupé éteint une bobine sur quatre : le courant tombe à 75 %. Le moteur tourne encore, mais avec moins de couple.
// La référence est mesurée à la mise en route (commande M). Un moteur chaud consomme aussi un peu moins, d'où la marge.
void jugerCourant(char axe, float mA) {
  static bool dit[2] = {false, false};
  const uint8_t a = axe == 'A';
  const bool faible = mA < 0.8f * reference[a] * (tracker.V - 0.9f);     // 0,9 V de chute dans l'ULN2003A
  courantMoteur[a] = mA;
  if (faible && !dit[a]) alarme("%s : %.0f mA, une bobine coupée ?", nomMoteur(axe), mA);
  dit[a] = faible;
}

Resultat bouger(char axe, long demiPas, Condition arret = JAMAIS) {
  if (interrompre) return INTERROMPU;
  if (remplie(arret)) return ARRETE;
  if (demiPas == 0) return FAIT;
  const bool connueE = origineE, connueA = origineA;
  const long &ici = axe == 'E' ? posE : posA;              // où en est cet axe : relu dans le C3 à la fin
  const long depart = ici, but = depart + demiPas;
  delay(300);                                              // le wattmètre donne une moyenne : le mouvement ou l'émission radio d'avant y serait encore
  lireWattmetre(tracker);
  const float repos = tracker.mA;                          // courant du tracker, moteurs à l'arrêt

  char ordre[16];
  snprintf(ordre, sizeof ordre, "%c%+ld", axe, demiPas);
  if (!c3Ordre(ordre)) return c3Muet();
  if (!strcmp(reponse, "LIMIT")) return REFUSE;            // (BUSY : un premier essai était bien passé, sa réponse s'est perdue)

  // --- pendant que ça tourne ---
  Resultat r = FAIT;
  const uint32_t debut = millis();
  uint32_t question = debut, mesure = debut, sansReponse = 0, tropFaible = 0, tropFort = 0, nombre = 0;
  float somme = 0;
  moteurEnMarche = true;
  while (true) {
    entretien();
    while (moteurEnMarche && c3Ligne(0)) {
      sansReponse = 0;
      if (!strncmp(reponse, "DONE", 4) || !strcmp(reponse, "IDLE")) moteurEnMarche = false;
    }
    if (!moteurEnMarche) break;                            // fini
    if (interrompre) { r = INTERROMPU; break; }
    if (remplie(arret)) { r = ARRETE; break; }

    const uint32_t t = millis();
    if (t - question >= 1000) {                            // chaque seconde : « où en es-tu ? ». S'il n'entend rien pendant 2 s, le C3 s'arrête
      question = t;
      if (++sansReponse > 3) return c3Muet();
      Serial1.print("\n?\n");
    }
    if (tracker.present && t - debut >= 500 && t - mesure >= 200) {      // pour la même raison, rien avant 0,5 s
      mesure = t;
      const float mA = tracker.mA - repos;
      if (nombre < 50) { somme += mA; nombre++; }
      tropFaible = mA < MOTEUR_MINI_MA ? tropFaible + 1 : 0;
      tropFort   = mA > MOTEUR_MAXI_MA ? tropFort + 1 : 0;
      if (tropFaible >= 10 || tropFort >= 2) {             // 2 s sans courant, ou beaucoup trop de courant
        alarme("%s : %.0f mA, %s", nomMoteur(axe), mA, tropFort ? "court-circuit ?" : "il est débranché, ou pas de 12 V ?");
        panne(axe);
        r = INTERROMPU;
        break;
      }
    }
    delay(2);
  }

  // --- c'est fini, ou il faut s'arrêter ---
  if (moteurEnMarche && !c3Ordre("S")) return c3Muet();
  moteurEnMarche = false;
  if (!lirePositions()) return c3Muet();
  if ((connueE && !origineE) || (connueA && !origineA)) return c3Redemarre();
  const bool enRoute = depart < but ? ici > depart && ici <= but : ici < depart && ici >= but;
  if (r == FAIT && !enRoute) return c3Redemarre();         // il n'est pas sur le trajet demandé : il compte depuis zéro
  noterPosition();
  if (nombre >= 10 && r != INTERROMPU) jugerCourant(axe, somme / nombre);
  if (r == FAIT && ici != but) return bouger(axe, but - ici, arret);     // arrêté en route : le Heltec est resté muet 2 s
  return r;
}

Resultat allerEl(float el) { return bouger('E', degres(constrain(el, EL_VERTICAL, EL_PLAT) - EL_ORIGINE) - posE); }
Resultat allerAz(float az) { return bouger('A', degres(constrain(az, -COURSE_AZ, COURSE_AZ)) - posA); }     // ° depuis l'aimant
