#pragma once
// Ce que fait le tracker en ce moment, et ce qui se passe quand quelque chose ne va pas.

enum Etat : uint8_t { MISE_EN_ROUTE, ORIGINES, SUIVI, NUIT, GARE, MANUEL, ESSAI, ARRET };
const char *const NOMS[] = {"mise en route", "cherche ses origines", "suivi", "nuit", "garé à plat", "manuel", "essai des moteurs", "ARRÊT"};

Etat etat = MISE_EN_ROUTE;
bool interrompre = false;              // vrai : le mouvement en cours doit s'arrêter, l'état vient de changer

void passerA(Etat e) {
  if (e != etat) Serial.printf("--> %s\n", NOMS[e]);
  etat = e;
  interrompre = true;
}

// ---------- Alarmes : écran, console, bit 7 de la trame LoRa, et un message en clair par LoRa ----------
char texteAlarme[110] = "";            // vide : tout va bien
uint8_t alarmesAEnvoyer = 0;           // le message en clair est envoyé trois fois
bool alarmeDuJour = false;             // une journée entière sans alarme efface la précédente

void alarme(const char *format, ...) __attribute__((format(printf, 1, 2)));
void alarme(const char *format, ...) {
  va_list v;
  va_start(v, format);
  vsnprintf(texteAlarme, sizeof texteAlarme, format, v);
  va_end(v);
  alarmesAEnvoyer = 3;
  alarmeDuJour = true;
  Serial.printf("ALARME : %s\n", texteAlarme);
}

// ---------- Pannes : tout s'arrête. Il réessaie une fois, le lendemain matin ; deux jours de suite en panne : arrêt définitif ----------
uint8_t pannes = 0;                    // jours de suite avec une panne
char axeEnPanne = '-';                 // 'E', 'A', '3' : l'ESP32-C3 ne répond plus, '-' : ni l'un ni l'autre
bool originesSures = true;             // une panne de moteur a pu faire perdre des pas : refaire les origines avant de repartir

void panne(char axe) {                 // à appeler juste après alarme()
  axeEnPanne = axe;
  if (axe != '3') originesSures = false;
  pannes++;
  passerA(ARRET);
}
