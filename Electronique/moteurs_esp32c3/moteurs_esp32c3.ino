// ESP32-C3 (SuperMini) : pilote les deux 28BYJ-48 de 12 V, en demi-pas, par deux puces ULN2003A,
// sur les ordres du Heltec WiFi LoRa 32 V4 (liaison série, 115200 bauds).
//
// ATTENTION : programme NON TESTÉ. Il n'a pas été compilé ni essayé sur une vraie carte : à compiler (Arduino IDE,
// carte « ESP32C3 Dev Module », USB CDC On Boot : Enabled) et à valider moteurs débranchés, puis moteur par moteur.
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

#include <Arduino.h>

const uint8_t PIN_EL[4] = {0, 1, 3, 4};
const uint8_t PIN_AZ[4] = {5, 6, 7, 10};
const uint8_t PIN_RX = 20, PIN_TX = 21;

const uint8_t  PHASES[8] = {0b0001, 0b0011, 0b0010, 0b0110, 0b0100, 0b1100, 0b1000, 0b1001};   // IN1 = bit 0
const uint32_t PERIODE_US = 8333;      // 120 phases par seconde (100 si un moteur décroche : 10000)
const uint32_t SILENCE_MS = 2000;

const uint8_t *axe = nullptr;          // sorties de l'axe en mouvement
char     nomAxe = 0;                   // 'E', 'A', ou 0 si rien ne bouge
long     restant = 0, fait = 0;
int      sens = 1;
uint8_t  phase = 0;
uint32_t dernierPasUs = 0, dernierOctetMs = 0;
char     ligne[24];
uint8_t  n = 0;

void ecrire(const uint8_t *p, uint8_t v) {
  for (uint8_t i = 0; i < 4; i++) digitalWrite(p[i], (v >> i) & 1);
}

void toutCouper() {
  ecrire(PIN_EL, 0);
  ecrire(PIN_AZ, 0);
}

void fin() {                           // fin normale, arrêt demandé ou silence du Heltec
  toutCouper();
  Serial1.printf("DONE %c %ld\n", nomAxe, fait);
  nomAxe = 0;
  axe = nullptr;
  restant = 0;
}

void traiter(const char *l) {
  switch (l[0]) {
    case 'S':
      if (nomAxe) fin(); else Serial1.println("OK");
      break;
    case 'H':
      break;                           // le simple fait d'avoir reçu un octet rafraîchit le watchdog
    case '?':
      if (nomAxe) Serial1.printf("BUSY %c %ld\n", nomAxe, restant); else Serial1.println("IDLE");
      break;
    case 'E':
    case 'A': {
      if (nomAxe) { Serial1.println("BUSY"); break; }
      long v = atol(l + 1);
      if (v == 0) { Serial1.println("OK"); break; }
      nomAxe = l[0];
      axe = (nomAxe == 'E') ? PIN_EL : PIN_AZ;
      sens = (v > 0) ? 1 : -1;
      restant = labs(v);
      fait = 0;
      dernierPasUs = micros();
      Serial1.println("OK");
      break;
    }
    default:
      break;                           // octets inconnus (messages de démarrage du C3, parasites) : ignorés
  }
}

void setup() {
  for (uint8_t i = 0; i < 4; i++) {
    pinMode(PIN_EL[i], OUTPUT);
    pinMode(PIN_AZ[i], OUTPUT);
  }
  toutCouper();
  Serial1.begin(115200, SERIAL_8N1, PIN_RX, PIN_TX);
  dernierOctetMs = millis();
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
  if (!nomAxe) return;

  if (millis() - dernierOctetMs > SILENCE_MS) { fin(); return; }          // le Heltec ne répond plus

  if (micros() - dernierPasUs >= PERIODE_US) {
    dernierPasUs += PERIODE_US;
    phase = (phase + sens + 8) & 7;
    ecrire(axe, PHASES[phase]);
    fait += sens;
    if (--restant == 0) fin();
  }
}
