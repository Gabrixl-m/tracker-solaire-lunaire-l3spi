// Heltec WiFi LoRa 32 V4 : le cerveau du tracker solaire (cas terrestre).
//
// Il sait où est le Soleil (calcul et 4 photodiodes), donne ses ordres à l'ESP32-C3, qui fait tourner les deux 28BYJ-48 de 12 V,
// cherche les origines et les revérifie chaque soir, surveille les pannes, mesure l'énergie produite et consommée, et envoie une
// trame LoRa par minute.
//
// ATTENTION : programme PAS ENCORE ESSAYÉ sur la vraie carte. Il a été compilé pour elle, et essayé sur PC avec le programme de
// l'ESP32-C3, une tête, un Soleil et des pannes simulés (scripts/essai_programme_heltec.py).
//
// Avant d'envoyer ce programme (Arduino IDE) :
//   * carte « Heltec WiFi LoRa 32(V4) » (cœur « esp32 » d'Espressif, 3.3 ou plus), USB CDC On Boot : « Enabled » ;
//   * bibliothèques RadioLib et U8g2 ;
//   * visser l'antenne. Sans elle, la radio peut griller ;
//   * relire reglages.h : le lieu, et le WiFi si on s'en sert.
//
// Première mise en route, moniteur série à 115200 (une lettre, puis Entrée) :
//   M : essaie chaque moteur sur 3°. Le panneau doit d'abord SE RELEVER, puis la tête tourner VERS LA DROITE, vue de dessus. Si un axe
//       part à l'envers, inverser l'ordre de ses 4 broches dans le programme de l'ESP32-C3. À refaire au soleil ou sous une lampe : il
//       dit alors si le capteur est dans le bon sens.
//   O : cherche les origines, puis suit le Soleil. Ensuite, il fait tout seul, à chaque mise sous tension.
// Toutes les commandes : taper ? pour l'état, A pour l'aide.
//
// Bouton PRG : un appui allume l'écran, puis change de page. Appuyé 2 s : gare le panneau à plat, ou reprend le suivi.

#include <Arduino.h>
#include <driver/gpio.h>
#include <esp_sleep.h>
#include "reglages.h"
#include "soleil.h"
#include "etats.h"
#include "capteurs.h"
#include "moteurs.h"
#include "origines.h"
#include "suivi.h"
#include "horloge.h"
#include "radio_lora.h"
#include "ecran.h"

#if !ARDUINO_USB_CDC_ON_BOOT
#error "Arduino IDE, menu Outils : mettre « USB CDC On Boot » sur « Enabled ». Sinon, la liaison série prend le GPIO 44 du fin de course."
#endif

SET_LOOP_TASK_STACK_SIZE(16 * 1024);  // de la marge pour les textes et la radio
float butEl = NAN, butAz = NAN;        // commandes E et A
uint32_t derniereCommande = 0;

// ---------- Les commandes, par l'USB ----------
void aide() {
  Serial.print("?      l'état du tracker\n"
               "M      essai des moteurs et du sens du capteur\n"
               "O      chercher les origines, puis suivre le Soleil\n"
               "R      reprendre le suivi (après G, E, A, S ou une panne)\n"
               "G      garer le panneau à plat (vent, transport)\n"
               "S      s'arrêter là\n"
               "E 45   viser à 45° de hauteur       A -30   viser à l'azimut -30° (0 = nord, + vers l'est)\n"
               "T 2026-12-22 14:05   régler l'heure locale\n"
               "L      suivre une lampe avec les photodiodes seules (démonstration)      V   petits pas, pour une vidéo\n"
               "C      étalonner les photodiodes, sous un papier calque\n"
               "D      oublier comment la base est posée (après avoir déplacé le trépied)\n"
               "W      allumer le WiFi 10 minutes, pour une mise à jour\n");
}

void afficherEtat() {
  char h[20];
  ecrireHeure(h, sizeof h);
  Serial.printf("\n=== %s · %s%s ===\n", h, NOMS[etat], auCapteur() ? " (photodiodes seules)" : "");
  if (heureConnue()) {
    const Direction s = soleil(time(nullptr));
    Serial.printf("Soleil   azimut %.1f°, hauteur %.1f°\n", tour(s.az), s.el);
    Serial.printf("Base     tournée de %+.1f°, penchée de %.1f° vers l'est et %.1f° vers le nord, zéro d'élévation %+.1f° (appris au Soleil)\n",
                  base.tournee, base.est, base.nord, base.zero);
  }
  Serial.printf("Tête     azimut %.1f°, hauteur %.1f° ; origines : azimut %s, élévation %s ; S2 %s, aimant %s\n", tour(CENTRE_AZ + teteAz()),
                teteEl(), origineA ? "connue" : "INCONNUE", origineE ? "connue" : "INCONNUE", remplie(S2_BASCULE) ? "touché" : "libre", remplie(AIMANT_VU) ? "vu" : "non");
  if (photo.present) Serial.printf("Capteur  HG %.3f  HD %.3f  BG %.3f  BD %.3f V ; écart hauteur %+.2f°, azimut %+.2f°\n", photo.volts[0], photo.volts[1],
                                   photo.volts[2], photo.volts[3], photo.ecartEl, photo.ecartAz);
  else Serial.print("Capteur  ABSENT (ADS1115)\n");
  Serial.printf("Panneau  %.2f V, %.0f mA ; %.1f Wh produits%s\n", panneau.V, panneau.mA, panneau.mWh / 1000, panneau.present ? "" : "  (A4 ABSENT)");
  Serial.printf("Tracker  %.2f V, %.0f mA ; %.1f Wh consommés%s ; moteurs : élévation %.0f mA, azimut %.0f mA\n", tracker.V, tracker.mA, tracker.mWh / 1000,
                tracker.present ? "" : "  (A5 ABSENT)", courantMoteur[0], courantMoteur[1]);
  Serial.printf("Radio    %s, %u trames ; GNSS %s\n", radioPrete ? (v43 ? "prête (V4.3)" : "prête (V4.2)") : "EN PANNE", numeroTrame, gnssPresent ? "présent" : "absent");
  Serial.printf("Alarme   %s\n", texteAlarme[0] ? texteAlarme : "aucune");
}

void garer(bool oui) {                 // noté en mémoire : garé pour le vent, il le reste après une coupure
  memoire.putBool("gare", oui);
  if (oui) passerA(GARE);
}

void reprendre() {
  garer(false);
  pannes = 0;
  texteAlarme[0] = 0;
  modeLampe = false;
  passerA(origineE && origineA && originesSures ? SUIVI : ORIGINES);
}

void executer(char *l) {
  derniereCommande = millis();
  const float v = atof(l + 1);
  const bool nombre = l[1] != 0;
  switch (toupper(l[0])) {
    case '?': afficherEtat(); break;
    case 'M': passerA(ESSAI); break;
    case 'O': garer(false); pannes = 0; texteAlarme[0] = 0; passerA(ORIGINES); break;
    case 'R': reprendre(); break;
    case 'G': garer(true); break;
    case 'S': butEl = butAz = NAN; passerA(MANUEL); break;
    case 'E': case 'A':
      if (!nombre) { aide(); break; }
      if (!origineE || !origineA) { Serial.print("Origines inconnues : taper d'abord O\n"); break; }
      if (toupper(l[0]) == 'E') butEl = v; else butAz = v;
      passerA(MANUEL);
      break;
    case 'T': {
      int a, mo, j, h, mi, s = 0;
      const int lus = sscanf(l + 1, "%d-%d-%d %d:%d:%d", &a, &mo, &j, &h, &mi, &s);
      if (lus < 5 || a < 2026 || mo < 1 || mo > 12 || j < 1 || j > 31 || h < 0 || h > 23 || mi < 0 || mi > 59) { Serial.print("Exemple : T 2026-12-22 14:05\n"); break; }
      reglerHeure(enSecondes(a, mo, j, h, mi, s) - FUSEAU_H * 3600L);
      afficherEtat();
      break;
    }
    case 'L': modeLampe = !modeLampe; Serial.printf("Mode lampe : %s\n", modeLampe ? "oui" : "non"); passerA(origineE && origineA ? SUIVI : ORIGINES); break;
    case 'V': seuil = seuil == SEUIL ? SEUIL_VIDEO : SEUIL; Serial.printf("Correction dès %.2f° d'écart\n", seuil); break;
    case 'C': {
      const float avant[4] = {etalon[0], etalon[1], etalon[2], etalon[3]};
      for (float &k : etalon) k = 1;
      lirePhotodiodes();
      const float moyenne = (photo.volts[0] + photo.volts[1] + photo.volts[2] + photo.volts[3]) / 4;
      bool bon = moyenne > 0.03;
      for (float x : photo.volts) bon = bon && x > 0.7f * moyenne && x < 1.3f * moyenne;
      for (uint8_t i = 0; i < 4; i++) etalon[i] = bon ? moyenne / photo.volts[i] : avant[i];
      if (bon) memoire.putBytes("etalon", etalon, sizeof etalon);
      Serial.printf("%s : HG %.3f  HD %.3f  BG %.3f  BD %.3f\n", bon ? "Étalonné" : "REFUSÉ, lumière trop faible ou trop inégale (papier calque ?)", etalon[0], etalon[1], etalon[2], etalon[3]);
      break;
    }
    case 'D': base = {0, 0, 0, 0, 0}; memoire.putBytes("base", &base, sizeof base); Serial.print("Oublié : il réapprendra au prochain Soleil\n"); break;
    case 'W': wifiAllumer(WIFI_OUVERT_MS); Serial.print(WIFI_NOM[0] ? "WiFi allumé pour 10 minutes\n" : "Aucun réseau réglé : voir reglages.h\n"); break;
    default: aide();
  }
}

void lireConsole() {
  static char l[40];
  static uint8_t n = 0;
  while (Serial.available()) {
    const char c = Serial.read();
    if (c != '\n' && c != '\r') { if (n < sizeof(l) - 1) l[n++] = c; continue; }
    l[n] = 0;
    if (n) executer(l);
    n = 0;
  }
}

void lireBouton() {
  static uint32_t appui = 0;           // 0 : relâché
  static bool long2s = false;
  const uint32_t t = millis();
  if (digitalRead(PIN_BOUTON) == LOW) {
    if (!appui) { appui = t | 1; long2s = false; }
    if (long2s || t - appui < 2000) return;
    long2s = true;
    ecranAllumer();
    if (etat == GARE) reprendre(); else garer(true);
  } else if (appui) {
    if (!long2s && t - appui > 30) { if (ecranAllume) page = (page + 1) % 4; ecranAllumer(); }
    appui = 0;
  }
}

// ---------- Ce qui se fait tout le temps, même pendant un mouvement (mais qui n'en commence jamais un) ----------
void entretien() {
  static uint32_t energie = 0, trame = 0;
  feedLoopWDT();                       // s'il n'est plus appelé pendant 5 s, la carte redémarre (et le C3 arrête le moteur en 2 s)
  const uint32_t t = millis();
  if (t - energie >= 200) { energie = t; mesurerEnergie(); }
  lireConsole();
  lireBouton();
  gererHorloge();
  gererEcran();
  if (t - trame >= TRAME_MS) { trame = t; envoyerTrame(); }
}

// ---------- Attendre : en sommeil léger dès que possible, c'est le plus gros gain d'énergie du tracker ----------
bool peutDormir() {
  return !ecranAllume && !wifiAllume && !gnssAllume && digitalRead(PIN_BOUTON) == HIGH && millis() - derniereCommande > 60000
      && !HWCDC::isPlugged();          // l'ordinateur perdrait la liaison USB
}

void attendre(uint32_t ms) {
  const uint32_t debut = millis();
  while (!interrompre) {
    entretien();
    const uint32_t passe = millis() - debut;
    if (passe >= ms) return;
    if (peutDormir()) {                // réveil par la minuterie ou par le bouton PRG
      esp_sleep_enable_timer_wakeup((ms - passe) * 1000ULL);
      esp_light_sleep_start();
    } else delay(min(ms - passe, (uint32_t)20));
  }
}

// ---------- Jour ou nuit ? ----------
bool ilFaitJour() {
  if (modeLampe) return true;
  if (heureConnue()) {
    const time_t t = time(nullptr);
    const float h = soleil(t).el;
    return h > 0 || (h > EL_AUBE && soleil(t + 60).el > h);                // un peu avant le lever, pour avoir le temps de se redresser
  }
  lirePhotodiodes();                   // sans l'heure : il fait nuit après une demi-heure sans lumière
  if (photo.fort > LAMPE_MINI) derniereLumiere = millis();
  return millis() - derniereLumiere < 30 * 60000UL;
}

// ---------- M : essai des moteurs ----------
void essai() {
  for (char axe : {'E', 'A'}) {
    const uint8_t a = axe == 'A';
    const float d = a ? (origineA && teteAz() > 150 ? -3 : 3) : (origineE && teteEl() > 85 ? -3 : 3);                 // loin du bout de la course
    Serial.printf(a ? "\nAzimut : la tête doit tourner de 3° vers la %s, vue de dessus, puis revenir\n" : "\nÉlévation : le panneau doit %s de 3°, puis revenir\n",
                  a ? (d > 0 ? "DROITE" : "GAUCHE") : (d > 0 ? "SE RELEVER" : "S'ABAISSER"));
    courantMoteur[a] = reference[a] = 0;
    const float e = effet(axe, d);
    if (interrompre) return;
    if (tracker.present && courantMoteur[a] > MOTEUR_MINI_MA) {
      reference[a] = courantMoteur[a] / (tracker.V - 0.9f);
      Serial.printf("  courant : %.0f mA, soit %.0f ohms par bobine (200 attendus)\n", courantMoteur[a], 1000 * BOBINES / reference[a]);
    }
    if (isnan(e)) Serial.print("  capteur : pas assez de lumière, ou pas en face. À refaire face au Soleil (devant une lampe : commande L d'abord)\n");
    else if (e < -0.5) Serial.printf("  capteur : À L'ENVERS, changer le signe de SENS_CAPTEUR_%s dans reglages.h\n", a ? "AZ" : "EL");
    else Serial.printf("  capteur : %s (il a vu %.1f° pour 3°)\n", e > 0.5 ? "sens bon" : "le panneau n'a presque pas bougé !", 3 * e);
    if (bouger(axe, -degres(a ? d / cosHauteur() : d)) == INTERROMPU) return;
  }
  memoire.putBytes("reference", reference, sizeof reference);
  Serial.print("\nSi les deux axes tournent dans le bon sens, taper O pour chercher les origines (ou R pour reprendre le suivi)\n");
}

// ---------- Démarrage ----------
void setup() {
  setCpuFrequencyMhz(80);              // bien assez, et la carte consomme moins qu'à 240
  pinMode(PIN_BOUTON, INPUT_PULLUP);
  pinMode(PIN_FDC_EL, INPUT_PULLUP);   // en plus de R6 : fil coupé = butée atteinte, même si la résistance manque
  pinMode(PIN_HALL_AZ, INPUT_PULLUP);
  pinMode(PIN_VEXT, OUTPUT);
  digitalWrite(PIN_VEXT, HIGH);
  Serial.setTxBufferSize(2048);
  Serial.setTxTimeoutMs(10);           // sans ordinateur, ne pas attendre
  Serial.begin(115200);
  Serial1.begin(115200, SERIAL_8N1, PIN_C3_RX, PIN_C3_TX);
  Wire.begin(PIN_SDA, PIN_SCL);
  reglerWattmetres();
  gpio_wakeup_enable((gpio_num_t)PIN_BOUTON, GPIO_INTR_LOW_LEVEL);
  esp_sleep_enable_gpio_wakeup();
  ecranAllumer();

  memoire.begin("tracker");
  memoire.getBytes("base", &base, sizeof base);
  memoire.getBytes("etalon", etalon, sizeof etalon);
  memoire.getBytes("reference", reference, sizeof reference);

  radioPermise = memoire.getBool("installe", false);
  radioDemarrer();
  remettreALHeure(WIFI_OUVERT_MS);
  lirePhotodiodes();
  if (!photo.present) alarme("capteur solaire absent (ADS1115) : suivi au calcul seul");
  enableLoopWDT();

  zeroC3 = memoire.getLong("posA", INCONNU);
  c3Ordre("S");                        // si seul le Heltec a redémarré, un moteur peut être en train de tourner
  if (!lirePositions()) c3Muet();
  else if (memoire.getBool("gare", false)) passerA(GARE);
  else if (origineE && origineA) { originesFraiches = true; passerA(SUIVI); }              // l'ESP32-C3 n'a pas été coupé : il sait encore où il en est
  else if (memoire.getBool("installe", false)) passerA(ORIGINES);
  else Serial.print("\nPremière mise en route : taper M pour essayer les moteurs, puis O pour chercher les origines.\n"
                    "Visser l'antenne avant O : à partir de là, la radio émet.\n\n");
}

void loop() {
  interrompre = false;
  entretien();
  if (interrompre) return;
  switch (etat) {
    case MISE_EN_ROUTE:
      attendre(1000);
      break;

    case ORIGINES:                     // l'azimut d'abord : le panneau reste à plat s'il l'était
      radioPermise = true;
      if (!origineAzimut() || !origineElevation()) break;
      memoire.putBool("installe", true);
      originesFraiches = originesSures = true;
      dernierSoleil = millis() - 3600000UL;
      passerA(SUIVI);
      break;

    case SUIVI:
      if (!ilFaitJour()) { etapeNuit = 0; passerA(NUIT); break; }
      if (auCapteur()) suivreLumiere(); else suivreSoleil();
      if (fabsf(viseEl - teteEl()) < 1 && fabsf(viseAz - teteAz()) * cosHauteur() < 1) attendre(PERIODE_MS);     // sinon, il reste du chemin
      break;

    case NUIT:
      if (etapeNuit < 4) {
        soiree();
        if (etapeNuit == 4) remettreALHeure(60000);        // une fois par nuit : l'horloge dérive de quelques minutes par jour quand la carte dort
      } else if (ilFaitJour()) {
        dernierSoleil = millis();
        if (!heureConnue()) allerEl(30);                   // à plat, les photodiodes ne verraient pas le Soleil du matin
        passerA(SUIVI);
      } else attendre(PERIODE_MS);
      break;

    case GARE:
      if (origineE) { viseEl = EL_PLAT; viseAz = teteAz(); soleilVu = false; allerEl(viseEl); }
      attendre(PERIODE_MS);
      break;

    case MANUEL:
      soleilVu = false;
      if (!isnan(butEl)) { viseEl = constrain(butEl, EL_VERTICAL, EL_PLAT); butEl = NAN; allerEl(viseEl); }
      else if (!isnan(butAz)) { viseAz = dansLaCourse(butAz); butAz = NAN; allerAz(viseAz); }
      else attendre(1000);
      break;

    case ESSAI:
      essai();
      if (etat == ESSAI) passerA(origineE && origineA ? MANUEL : MISE_EN_ROUTE);
      break;

    case ARRET: {
      static bool nuitPassee = false;
      if (axeEnPanne == '3') {                             // rien de mécanique : reprendre dès que l'ESP32-C3 répond
        attendre(60000);
        if (interrompre || !lirePositions()) break;
        pannes--;
        passerA(origineE && origineA && originesSures ? SUIVI : ORIGINES);
        break;
      }
      if (axeEnPanne != 'E' && origineE && teteEl() < EL_PLAT - 1) allerEl(EL_PLAT);        // l'élévation marche encore : à plat, à l'abri du vent
      if (!ilFaitJour()) nuitPassee = true;
      else if (nuitPassee && pannes < 2) { nuitPassee = false; passerA(ORIGINES); break; }  // le lendemain matin, un deuxième essai
      attendre(PERIODE_MS);
      break;
    }
  }
}
