// ESP32-C3 (SuperMini) : pilote les deux 28BYJ-48 de 12 V, en demi-pas, par deux puces ULN2003A,
// sur les ordres du Heltec WiFi LoRa 32 V4 (liaison série, 115200 bauds).
//
// ATTENTION : programme PAS ENCORE ESSAYÉ sur une vraie carte. Il a été compilé et simulé sur PC, avec une fausse
// carte et deux rotors simulés (scripts/essai_programme_moteurs.py). Reste à le compiler dans l'Arduino IDE (carte
// « ESP32C3 Dev Module », USB CDC On Boot : Enabled) et à le valider moteurs débranchés, puis moteur par moteur.
//
// Câblage (voir Electronique/Schema_Electrique.pdf, folio 1) :
//   GPIO 0, 1, 3, 4   -> IN1 à IN4 de l'ULN2003A d'élévation   (moteur M1)
//   GPIO 5, 6, 7, 10  -> IN1 à IN4 de l'ULN2003A d'azimut      (moteur M2)
//   GPIO 20 (RX) <- GPIO 47 (TX) du Heltec ;  GPIO 21 (TX) -> GPIO 48 (RX) du Heltec ;  0 V commun
//   RN1 : réseau de 10 kΩ de chaque sortie vers le 0 V (bobines éteintes pendant le démarrage)
//
// Ordres reçus, en texte, terminés par un retour à la ligne :
//   "E+570"  élévation de +570 demi-pas        "A-680"  azimut de -680 demi-pas
//   "S"      arrêt immédiat                    "H"      « je suis là » (à envoyer pendant un mouvement)
//   "?"      état (répond "IDLE" ou "BUSY <axe> <restant>")
// Réponses : "OK" (ordre accepté), "BUSY" (déjà en mouvement), "DONE <axe> <demi-pas faits>" à la fin ou à l'arrêt.
// Sécurité : si le Heltec ne dit plus rien pendant SILENCE_MS en plein mouvement, tout s'arrête et les sorties
// passent à 0 (une bobine alimentée en continu chaufferait le support en PETG).
//
// Un mouvement, étape par étape : la dernière phase de CET axe est remise une période (le rotor y est déjà, il se
// recale), puis les phases avancent, puis la dernière est tenue MAINTIEN_MS avant de couper (le rotor finit son pas).

#include <Arduino.h>

const uint8_t PIN_RX = 20, PIN_TX = 21;

const uint8_t  PHASES[8] = {0b0001, 0b0011, 0b0010, 0b0110, 0b0100, 0b1100, 0b1000, 0b1001};   // IN1 = bit 0
const uint32_t PERIODE_US = 8333;      // 120 demi-pas par seconde (100 si un moteur décroche : 10000)
const uint8_t  PAS = 1;                // 1 = demi-pas. 2 = pas entier, deux bobines à la fois : même vitesse, environ
                                       // 30 % de couple en plus (mesures publiées), 1,4 W au lieu de 1,1, plus de bruit
const uint32_t MAINTIEN_MS = 30;       // dernière phase tenue avant de couper les bobines
const uint32_t SILENCE_MS = 2000;

struct Axe {
  char    nom;
  uint8_t pins[4];
  uint8_t phase;                       // propre à chaque moteur : son rotor reste là où son axe s'est arrêté
};
Axe elevation = {'E', {0, 1, 3, 4}, 0};
Axe azimut    = {'A', {5, 6, 7, 10}, 0};

Axe     *axe = nullptr;                // axe en mouvement (nullptr : rien ne bouge)
long     restant = 0, fait = 0;
int      sens = 1;
uint32_t dernierPasUs = 0, dureePasUs = 0, dernierOctetMs = 0;
char     ligne[24];
uint8_t  n = 0;

void ecrire(const Axe &a, uint8_t v) {
  for (uint8_t i = 0; i < 4; i++) digitalWrite(a.pins[i], (v >> i) & 1);
}

void toutCouper() {
  ecrire(elevation, 0);
  ecrire(azimut, 0);
}

void fin() {                           // fin normale, arrêt demandé ou silence du Heltec
  toutCouper();
  Serial1.printf("DONE %c %ld\n", axe->nom, fait);
  axe = nullptr;
  restant = 0;
}

void traiter(const char *l) {
  switch (l[0]) {
    case 'S':
      if (axe) fin(); else Serial1.println("OK");
      break;
    case 'H':
      break;                           // le simple fait d'avoir reçu un octet rafraîchit la surveillance
    case '?':
      if (axe) Serial1.printf("BUSY %c %ld\n", axe->nom, restant); else Serial1.println("IDLE");
      break;
    case 'E':
    case 'A': {
      if (axe) { Serial1.println("BUSY"); break; }
      long v = atol(l + 1);
      if (v == 0) { Serial1.println("OK"); break; }
      axe = (l[0] == 'E') ? &elevation : &azimut;
      sens = (v > 0) ? 1 : -1;
      restant = labs(v);
      fait = 0;
      ecrire(*axe, PHASES[axe->phase]);                      // recalage : le rotor est déjà sur cette phase
      dernierPasUs = micros();
      dureePasUs = PERIODE_US;
      Serial1.println("OK");
      break;
    }
    default:
      break;                           // octets inconnus (messages de démarrage du C3, parasites) : ignorés
  }
}

void setup() {
  for (uint8_t i = 0; i < 4; i++) {
    pinMode(elevation.pins[i], OUTPUT);
    pinMode(azimut.pins[i], OUTPUT);
  }
  toutCouper();
  Serial1.begin(115200, SERIAL_8N1, PIN_RX, PIN_TX);
  dernierOctetMs = millis();
  enableLoopWDT();                     // si loop() se bloque, la carte redémarre et les bobines s'éteignent
}

void loop() {
  while (Serial1.available()) {
    char c = Serial1.read();
    dernierOctetMs = millis();
    if (c == '\n' || c == '\r') {
      if (n > 0) { ligne[n] = 0; traiter(ligne); n = 0; }
    } else if (n < sizeof(ligne) - 1) {
      ligne[n++] = c;
    }
  }
  if (!axe) return;

  if (millis() - dernierOctetMs > SILENCE_MS) { fin(); return; }          // le Heltec ne répond plus

  if (micros() - dernierPasUs < dureePasUs) return;
  dernierPasUs += dureePasUs;
  if (restant == 0) { fin(); return; }                                    // la dernière phase a été tenue

  uint8_t pas = (PAS == 2 && (axe->phase & 1) && restant >= 2) ? 2 : 1;   // phases impaires : deux bobines à la fois
  axe->phase = (axe->phase + sens * pas + 8) & 7;
  ecrire(*axe, PHASES[axe->phase]);
  fait += sens * pas;
  restant -= pas;
  dureePasUs = (restant == 0) ? MAINTIEN_MS * 1000UL : PERIODE_US * pas;
}
