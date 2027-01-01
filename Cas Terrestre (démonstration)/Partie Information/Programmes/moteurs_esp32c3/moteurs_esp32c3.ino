// ESP32-C3 (SuperMini) : pilote les deux 28BYJ-48 de 12 V, en demi-pas, par deux puces ULN2003A,
// sur les ordres du Heltec WiFi LoRa 32 V4 (liaison série, 115200 bauds).
//
// ATTENTION : programme PAS ENCORE ESSAYÉ sur une vraie carte. Il a été compilé pour elle (Arduino IDE : carte « ESP32C3 Dev
// Module », USB CDC On Boot : Enabled) et simulé sur PC : seul (scripts/essai_programme_moteurs.py), avec le programme du Heltec
// (scripts/essai_programme_heltec.py), puis avec un vrai modèle du moteur, de la vis sans fin et de la tête (scripts/simulation_moteurs.py).
// Reste à le valider moteur par moteur : commande M du programme du Heltec.
//
// Câblage (voir Partie Energie/Schema_Electrique.pdf, folio 1) :
//   GPIO 0, 1, 3, 4   -> IN1 à IN4 de l'ULN2003A d'élévation   (moteur M1)
//   GPIO 5, 6, 7, 10  -> IN1 à IN4 de l'ULN2003A d'azimut      (moteur M2)
//   GPIO 20 (RX) <- GPIO 47 (TX) du Heltec ;  GPIO 21 (TX) -> GPIO 48 (RX) du Heltec ;  0 V commun
//   RN1 : réseau de 10 kΩ de chaque sortie vers le 0 V (bobines éteintes pendant le démarrage)
//
// Ordres reçus, en texte, terminés par un retour à la ligne :
//   "E+747"  élévation de +747 demi-pas (0,5°)   "A-747"  azimut de -747 demi-pas
//   "ZE"     l'élévation est sur son origine (fin de course, -2°)      "ZA"  l'azimut est sur la sienne (aimant)
//   "S"      arrêt immédiat                      "H"      « je suis là » (pendant un mouvement ; n'importe quel ordre convient)
//   "?"      état (répond "IDLE" ou "BUSY <axe> <restant>")
//   "P"      positions (répond "POS E <demi-pas> <origine connue : 0 ou 1> A <demi-pas> <0 ou 1>")
// Réponses : "OK" (ordre accepté), "BUSY" (déjà en mouvement), "LIMIT" (hors de la course : refusé, rien ne bouge),
//   "DONE <axe> <demi-pas faits>" à la fin ou à l'arrêt.
//
// Sécurités, pour qu'aucun moteur ne force :
//   1. la course de chaque axe est écrite ici : un ordre qui en sortirait est refusé, même si le Heltec se trompe ;
//   2. tant que l'origine d'un axe n'est pas connue (après une coupure), il ne peut faire qu'une course complète en tout ;
//   3. si le Heltec ne dit plus rien pendant SILENCE_MS en plein mouvement, tout s'arrête et les sorties passent à 0
//      (une bobine alimentée en continu chaufferait le support en PETG).
//   Si tout cela échouait, les butées de la tête arrêtent le panneau et le moteur cale : il ne consomme pas plus, et
//   les pièces sont calculées pour (README du cas terrestre, § 9).
//
// Un mouvement, étape par étape : la dernière phase de CET axe est remise 10 ms (le rotor y est déjà, il se
// recale), puis les phases avancent, puis la dernière est tenue MAINTIEN_MS avant de couper (le rotor finit son pas).

#include <Arduino.h>

const uint8_t PIN_RX = 20, PIN_TX = 21;

const uint8_t  PHASES[8] = {0b0001, 0b0011, 0b0010, 0b0110, 0b0100, 0b1100, 0b1000, 0b1001};   // IN1 = bit 0
// Presque tout le temps deux bobines à la fois : le moteur tire environ 30 % plus fort qu'avec une seule (mesures publiées). Et juste
// une étape à une bobine entre deux paires : elle coupe l'élan du rotor, qui sinon rebondit, et peut alors sauter 8 demi-pas d'un coup.
// Ces deux durées sont les meilleures trouvées par scripts/simulation_moteurs.py ; 8333 et 8333 redonnent le demi-pas régulier de la fiche.
const uint32_t DEUX_BOBINES_US = 10500, UNE_BOBINE_US = 1500;      // 2 demi-pas en 12 ms : 167 demi-pas par seconde, 1,35 W
const uint32_t MAINTIEN_MS = 30;       // dernière phase tenue avant de couper les bobines
const uint32_t SILENCE_MS = 2000;

struct Axe {
  char    nom;
  uint8_t pins[4];
  long    mini, maxi;                  // course permise autour de l'origine, 1° à 2,5° avant les butées de la tête
  long    course;                      // d'une butée à l'autre, 2° de plus : tout ce qu'il peut faire sans origine
  uint8_t phase;                       // propre à chaque moteur : son rotor reste là où son axe s'est arrêté
  bool    origine;                     // la position ci-dessous compte depuis l'origine (sinon depuis l'allumage)
  long    position;
};

constexpr float DEMI_PAS_PAR_DEGRE = 132 * 4075.77f / 360;     // roues de 132 dents, moteur de 4076 demi-pas par tour : 1494,4
constexpr long degres(float d) { return (long)(d * DEMI_PAS_PAR_DEGRE); }

Axe elevation = {'E', {0, 1, 3, 4},  degres(-1),   degres(94),  degres(101), 0, false, 0};   // de -3° à 92° ; butées à -4,5° et 94,5°
Axe azimut    = {'A', {5, 6, 7, 10}, degres(-168), degres(168), degres(343), 0, false, 0};   // butées à ±170,6° de l'aimant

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

bool permis(const Axe &a, long v) {
  if (v > a.course || v < -a.course) return false;         // ordre absurde
  long cible = a.position + v;
  if (!a.origine) return cible >= -a.course && cible <= a.course;
  if (cible >= a.mini && cible <= a.maxi) return true;
  return (a.position < a.mini && v > 0 && cible <= a.maxi) || (a.position > a.maxi && v < 0 && cible >= a.mini);   // on peut toujours revenir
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
    case 'P':
      Serial1.printf("POS E %ld %d A %ld %d\n", elevation.position, elevation.origine ? 1 : 0, azimut.position, azimut.origine ? 1 : 0);
      break;
    case 'Z': {
      if (l[1] != 'E' && l[1] != 'A') break;
      if (axe) { Serial1.println("BUSY"); break; }         // s'arrêter d'abord, puis déclarer l'origine
      Axe &a = (l[1] == 'E') ? elevation : azimut;
      a.origine = true;
      a.position = 0;
      Serial1.println("OK");
      break;
    }
    case 'E':
    case 'A': {
      if (axe) { Serial1.println("BUSY"); break; }
      long v = atol(l + 1);
      if (v == 0) { Serial1.println("OK"); break; }
      Axe &a = (l[0] == 'E') ? elevation : azimut;
      if (!permis(a, v)) { Serial1.println("LIMIT"); break; }
      axe = &a;
      sens = (v > 0) ? 1 : -1;
      restant = labs(v);
      fait = 0;
      ecrire(*axe, PHASES[axe->phase]);                      // recalage : le rotor est déjà sur cette phase
      dernierPasUs = micros();
      dureePasUs = DEUX_BOBINES_US;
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

  axe->phase = (axe->phase + sens + 8) & 7;
  ecrire(*axe, PHASES[axe->phase]);
  fait += sens;
  axe->position += sens;
  restant--;
  dureePasUs = (restant == 0) ? MAINTIEN_MS * 1000UL : (axe->phase & 1) ? DEUX_BOBINES_US : UNE_BOBINE_US;      // phases impaires : deux bobines
}
