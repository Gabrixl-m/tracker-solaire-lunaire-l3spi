#pragma once
// La radio LoRa : une trame de 38 octets par minute, et les alarmes en clair. Émission seulement, avec la bibliothèque RadioLib.
// Ne jamais émettre sans antenne : l'étage de sortie peut griller.
#include <SPI.h>
#include <RadioLib.h>

SX1262 radio = new Module(8, 14, 12, 13);                  // NSS, DIO1, RST, BUSY : câblés sur la carte
bool radioPrete = false;
bool radioPermise = false;             // muette jusqu'à la première recherche des origines : l'antenne n'est peut-être pas encore vissée

// Entre le SX1262 et l'antenne, le V4 a un ampli (« FEM »), différent selon la version de la carte :
//   V4.2 : GC1109,   émission quand GPIO 46 = 1, gain de 11 dB
//   V4.3 : KCT8103L, émission quand GPIO 5 = 1,  gain de 13 dB
// GPIO 7 l'alimente et GPIO 2 le réveille. Au repos, GPIO 2 est à 1 sur le V4.3 et à 0 sur le V4.2 : on lit la version là.
const uint8_t PIN_FEM_ALIM = 7, PIN_FEM_MARCHE = 2;
bool v43 = false;

void ampli(bool marche) {
  digitalWrite(PIN_FEM_ALIM, marche);
  digitalWrite(PIN_FEM_MARCHE, marche);
  digitalWrite(v43 ? 5 : 46, marche);
  if (marche) delay(5);
}

bool radioDemarrer() {
  pinMode(PIN_FEM_ALIM, OUTPUT);
  digitalWrite(PIN_FEM_ALIM, HIGH);
  pinMode(PIN_FEM_MARCHE, INPUT);
  delay(5);
  v43 = digitalRead(PIN_FEM_MARCHE) == HIGH;
  pinMode(PIN_FEM_MARCHE, OUTPUT);
  pinMode(v43 ? 5 : 46, OUTPUT);
  ampli(true);
  const int8_t dBm = 14 - (v43 ? 13 : 11);                 // 14 dBm (25 mW) à l'antenne : le maximum permis dans cette bande
  SPI.begin(9, 11, 10, 8);                                 // SCK, MISO, MOSI, NSS
#if RADIOLIB_VERSION_MAJOR >= 8
  radio.tcxoVoltage = RadioLibTCXOVoltage_t::Voltage1V8;
  ConfigLoRa_t c;
  c.frequency = lroundf(LORA_MHZ * 10) * 100000UL;
  c.bandwidth = 125000;
  c.spreadingFactor = 9;
  c.codingRate = 5;
  c.syncWord = 0x12;
  c.power = dBm;
  c.preambleLength = 8;
  radioPrete = radio.begin(c) == RADIOLIB_ERR_NONE;
#else
  radioPrete = radio.begin(LORA_MHZ, 125.0, 9, 5, 0x12, dBm, 8, 1.8, false) == RADIOLIB_ERR_NONE;
#endif
  radio.sleep();
  ampli(false);
  return radioPrete;
}

bool emettre(const uint8_t *octets, size_t n) {            // 0,3 s pour une trame de 38 octets
  if (!radioPrete || !radioPermise) return false;
  ampli(true);
  const bool parti = radio.transmit(octets, n) == RADIOLIB_ERR_NONE;
  radio.sleep();
  ampli(false);
  return parti;
}

// ---------- La trame : 38 octets, poids faible en premier (README du cas terrestre, § 6) ----------
struct __attribute__((packed)) Trame {
  uint8_t  version;                    // 1
  uint16_t numero;
  int16_t  azConsigne, azPosition;     // 0,01° : de -180 à 180, 0 = nord, + vers l'est
  int16_t  elConsigne, elPosition;     // 0,01°
  uint16_t erreur;                     // 0,001° : écart de pointage
  int16_t  photodiodes[4];             // HG, HD, BG, BD : points de l'ADS1115
  uint8_t  etat;                       // bits : voir remplirTrame()
  uint16_t panneauV;                   // mV
  int16_t  panneauI;                   // 0,1 mA
  uint16_t trackerV;                   // mV
  int16_t  trackerI;                   // mA
  uint32_t panneauE, trackerE;         // mWh depuis la mise sous tension
};
static_assert(sizeof(Trame) == 38, "la trame doit faire 38 octets");
uint16_t numeroTrame = 0;

float ecartDePointage() {              // °, vu sur le ciel : par le capteur s'il voit le Soleil, sinon entre la consigne et la tête
  const float e = soleilVu ? photo.ecartEl : viseEl - teteEl();
  const float a = soleilVu ? photo.ecartAz : (viseAz - teteAz()) * cosf(radians(teteEl()));
  return sqrtf(e * e + a * a);
}

void remplirTrame(Trame &t) {
  t.version = 1;
  t.numero = numeroTrame;
  t.azConsigne = lroundf(tour(CENTRE_AZ + viseAz) * 100);
  t.azPosition = lroundf(tour(CENTRE_AZ + teteAz()) * 100);
  t.elConsigne = lroundf(viseEl * 100);
  t.elPosition = lroundf(teteEl() * 100);
  t.erreur = min(lroundf(ecartDePointage() * 1000), 65535L);
  memcpy(t.photodiodes, photo.brut, 8);
  t.etat = remplie(S2_BASCULE) | remplie(AIMANT_VU) << 1 | moteurEnMarche << 2 | gnssValide << 3
         | photo.petitCalibre << 4 | !panneau.present << 5 | !tracker.present << 6 | (texteAlarme[0] != 0) << 7;
  t.panneauV = lroundf(panneau.V * 1000);
  t.panneauI = constrain(lroundf(panneau.mA * 10), -32768L, 32767L);
  t.trackerV = lroundf(tracker.V * 1000);
  t.trackerI = constrain(lroundf(tracker.mA), -32768L, 32767L);
  t.panneauE = panneau.mWh > 0 ? (uint32_t)panneau.mWh : 0;
  t.trackerE = tracker.mWh > 0 ? (uint32_t)tracker.mWh : 0;
}

void surveiller() {                    // une fois par minute ; chaque défaut n'est dit qu'une fois
  static bool ditBatterie = false, ditS2 = false;
  if (tracker.V > 12.5) ditBatterie = false;
  if (tracker.present && tracker.V < 11.8 && tracker.V > 5 && !ditBatterie) {              // batterie au plomb ; le régulateur coupe tout vers 11 V
    ditBatterie = true;
    alarme("batterie faible : %.1f V", tracker.V);
  }
  const bool impossible = origineE && teteEl() > 5 && remplie(S2_BASCULE);                 // S2 ne peut pas être touché à cette hauteur
  if (impossible && !ditS2) alarme("le fin de course S2 est basculé alors que le panneau est à %.0f° : fil coupé ?", teteEl());
  ditS2 = impossible;
}

void envoyerTrame() {
  if (moteurEnMarche) { if (lirePositions()) noterPosition(); }          // un retour du soir dure 45 min : garder la position à jour
  else if (etat != SUIVI) lirePhotodiodes();
  if (!radioPrete && numeroTrame % 60 == 59) radioDemarrer();            // une panne de radio au démarrage : nouvel essai toutes les heures
  surveiller();
  Trame t;
  remplirTrame(t);
  emettre((const uint8_t *)&t, sizeof t);
  numeroTrame++;
  if (alarmesAEnvoyer > 0) {                               // en clair : se lit tel quel sur le récepteur
    emettre((const uint8_t *)texteAlarme, strlen(texteAlarme));
    alarmesAEnvoyer--;
  }
}
