// Banc d'essai : un 28BYJ-48 de 12 V, sa vis sans fin imprimée et le secteur denté lèvent un poids, AVANT d'imprimer le reste de la tête.
// Il suffit d'une carte ESP32-C3 (SuperMini), d'une puce ULN2003A (ou du petit module vendu avec le moteur) et d'une alimentation de 12 V.
//
// ATTENTION : programme PAS ENCORE ESSAYÉ sur une vraie carte. Il a été compilé pour elle (Arduino IDE : carte « ESP32C3 Dev Module »,
// USB CDC On Boot : Enabled) et ses ordres aux bobines sont ceux de moteurs_esp32c3.ino, simulés par scripts/simulation_moteurs.py.
//
// Câblage :
//   GPIO 5, 6, 7, 10 -> IN1 à IN4 de l'ULN2003A ;  fil rouge du moteur -> +12 V ;  0 V de l'alimentation, de la carte et de l'ULN2003A reliés
//
// Utilisation (README du cas terrestre, « Le banc d'essai ») :
//   bouton BOOT : départ, puis arrêt. Le voyant bleu est allumé quand le moteur tourne.
//   Le poids doit commencer par monter. S'il descend : arrêter, puis appuyer encore une fois, le moteur repart dans l'autre sens.
//   Le moteur fait 10 tours dans un sens (4 minutes), s'arrête 3 secondes, revient de 10 tours, et recommence.
//   Faire un trait au feutre sur la molette et sur le berceau : après chaque aller-retour, les deux traits doivent se retrouver
//   face à face. S'ils se décalent, le moteur a perdu des pas : le poids est trop lourd pour lui.

#include <Arduino.h>

const uint8_t  BOBINES[4] = {5, 6, 7, 10}, BOUTON = 9, VOYANT = 8;     // le voyant s'allume quand sa broche est à 0
const uint8_t  PHASES[8] = {0b0001, 0b0011, 0b0010, 0b0110, 0b0100, 0b1100, 0b1000, 0b1001};      // IN1 = bit 0
const uint32_t DEUX_BOBINES_US = 10500, UNE_BOBINE_US = 1500, MAINTIEN_MS = 30, PAUSE_MS = 3000;      // comme dans le programme final
const long     TOURS = 10, DEMI_PAS = lround(TOURS * 4075.77);        // réducteur de 63,68 : 4076 demi-pas pour un tour de l'arbre

bool     marche = false;
int      premier = -1;                 // sens du premier trajet : changé à chaque départ
bool     retour = false;
uint8_t  phase = 0;
long     fait = 0;                     // demi-pas depuis le point de départ
unsigned allers_retours = 0;

void ecrire(uint8_t v) {
  for (uint8_t i = 0; i < 4; i++) digitalWrite(BOBINES[i], (v >> i) & 1);
}

bool appui() {                         // un appui sur BOOT, vu une seule fois
  if (digitalRead(BOUTON)) return false;
  delay(30);
  if (digitalRead(BOUTON)) return false;
  while (!digitalRead(BOUTON)) delay(5);
  delay(30);
  return true;
}

// Avance jusqu'à la position voulue, au même rythme que le programme final. Renvoie faux si on a appuyé sur BOOT.
bool aller(long cible) {
  ecrire(PHASES[phase]);
  delay(10);
  uint32_t t = micros();
  while (fait != cible) {
    const int s = cible > fait ? 1 : -1;
    phase = (phase + s + 8) & 7;
    ecrire(PHASES[phase]);
    fait += s;
    const uint32_t duree = (phase & 1) ? DEUX_BOBINES_US : UNE_BOBINE_US;          // phases impaires : deux bobines
    while (micros() - t < duree) if (duree - (micros() - t) > 1200) delay(1);
    t += duree;
    if (!digitalRead(BOUTON)) { ecrire(0); return false; }
  }
  delay(MAINTIEN_MS);
  ecrire(0);
  return true;
}

void setup() {
  for (uint8_t b : BOBINES) pinMode(b, OUTPUT);
  ecrire(0);
  pinMode(BOUTON, INPUT_PULLUP);
  pinMode(VOYANT, OUTPUT);
  digitalWrite(VOYANT, HIGH);
  Serial.begin(115200);
}

void loop() {
  if (!marche) {
    if (appui()) { marche = true; premier = -premier; retour = false; fait = 0; allers_retours = 0; Serial.println("Départ"); }
    delay(5);
    return;
  }
  digitalWrite(VOYANT, LOW);
  const bool fini = aller(retour ? 0 : premier * DEMI_PAS);
  digitalWrite(VOYANT, HIGH);
  if (!fini) {
    appui();
    marche = false;
    Serial.printf("Arrêt à %.2f tour(s) du départ\n", fait / 4075.77);
    return;
  }
  if (retour) Serial.printf("%u aller(s)-retour(s) : les deux traits sont-ils face à face ?\n", ++allers_retours);
  retour = !retour;
  for (uint32_t t = millis(); millis() - t < PAUSE_MS; delay(5))
    if (!digitalRead(BOUTON)) { appui(); marche = false; Serial.println("Arrêt"); return; }
}
