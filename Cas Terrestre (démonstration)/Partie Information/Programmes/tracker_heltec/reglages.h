#pragma once
// Les réglages : tout ce qu'on peut avoir à changer est dans ce fichier.

// ---------- Le lieu : sert à calculer la position du Soleil (le GNSS, s'il est branché, donne le sien) ----------
double latitude  = -20.90;             // degrés, négatif au sud de l'équateur : campus du Moufia, Saint-Denis de La Réunion
double longitude =  55.48;             // degrés, positif à l'est de Greenwich
const int FUSEAU_H = 4;                // heure locale = heure UTC + 4

// ---------- La tête ----------
const float DEMI_PAS_PAR_DEGRE = 132 * 4075.77f / 360;     // 1494,4 : le même nombre que dans l'ESP32-C3
const float EL_ORIGINE = -2;           // ° : hauteur visée par le panneau quand le fin de course S2 bascule
const float CENTRE_AZ  = 0;            // ° : azimut visé quand le capteur Hall est devant l'aimant. 0 = nord (aimant au sud) ;
                                       //     dans l'hémisphère nord, mettre 180 et l'aimant au nord
const float EL_VERTICAL = 0, EL_PLAT = 90;                 // ° : les deux bouts du suivi en élévation
const float COURSE_AZ = 167.5;         // ° de chaque côté de l'aimant (l'ESP32-C3 refuse au-delà de 168)
const int   SENS_RETOUR = CENTRE_AZ == 0 ? 1 : -1;         // sens du retour du soir, de l'ouest vers l'est, en passant par l'aimant

// ---------- Le suivi ----------
const uint32_t PERIODE_MS = 10000;     // le Soleil et les photodiodes sont relus toutes les 10 s
const float SEUIL = 0.25;              // ° : écart qui déclenche une correction ; le panneau passe alors 0,25° en avance
const float SEUIL_VIDEO = 0.05;        // ° : le même en mode vidéo (petits pas, mouvement continu en accéléré)
const float EL_AUBE = -4;              // ° : hauteur du Soleil à laquelle la journée commence (17 min avant le lever)

// ---------- Le capteur solaire ----------
const int   SENS_CAPTEUR_EL = 1;       // mettre -1 si la commande M dit que le capteur est à l'envers sur cet axe
const int   SENS_CAPTEUR_AZ = 1;
const float SOLEIL_MINI = 0.35;        // V sur la photodiode la plus éclairée : en dessous, nuage, on suit le calcul (plein soleil : 1,5 V)
const float LAMPE_MINI  = 0.010;       // V : le même quand on suit une lampe

// ---------- Les wattmètres : courant du multimètre / courant affiché (README du cas terrestre, § 6, « Étalonnage ») ----------
const float K_PANNEAU = 1.0, K_TRACKER = 1.0;

// ---------- Les moteurs, vus par le wattmètre du tracker (A5) ----------
const float BOBINES = 1.875;           // bobines alimentées, en moyenne, pendant un mouvement : 2 pendant 10,5 ms, 1 pendant 1,5 ms (ESP32-C3)
const float MOTEUR_MINI_MA = 15;       // mA de plus que ça pendant un mouvement, sinon : moteur débranché (110 mA attendus). Bas exprès : si le WiFi ou
                                       // l'écran s'éteint pendant le mouvement, le courant du tracker baisse d'autant, et le moteur aurait l'air débranché
const float MOTEUR_MAXI_MA = 250;      // et pas plus que ça, sinon : court-circuit

// ---------- La radio ----------
const float    LORA_MHZ = 868.1;       // bande 868,0 - 868,6 MHz : 25 mW et 1 % du temps au plus
const uint32_t TRAME_MS = 60000;       // une trame par minute

// ---------- Le WiFi (facultatif) : l'heure par internet, et les mises à jour sans ouvrir le boîtier ----------
// Ce dépôt est public : ne jamais écrire de mot de passe ici. Créer plutôt un fichier wifi_prive.h dans ce dossier (git ne
// le publie pas), avec ces trois lignes :
//   #define WIFI_NOM "nom du réseau"
//   #define WIFI_CLE "mot de passe du réseau"
//   #define OTA_CLE  "mot de passe demandé par l'Arduino IDE pour envoyer un programme par le WiFi"
#if __has_include("wifi_prive.h")
#include "wifi_prive.h"
#endif
#ifndef WIFI_NOM
#define WIFI_NOM ""                    // vide : le WiFi reste toujours éteint
#define WIFI_CLE ""
#define OTA_CLE ""
#endif
const uint32_t WIFI_OUVERT_MS = 10 * 60000UL;              // après la mise sous tension (ou la commande W), pour une mise à jour

// ---------- Les broches (schéma électrique, folio 2) ----------
const uint8_t PIN_SDA = 3, PIN_SCL = 4;                    // I²C : ADS1115, INA219B, SEN0291
const uint8_t PIN_FDC_EL = 44;                             // fin de course S2 : 1 = butée basse, ou fil coupé
const uint8_t PIN_HALL_AZ = 6;                             // capteur Hall : 0 = devant l'aimant
const uint8_t PIN_C3_TX = 47, PIN_C3_RX = 48;              // liaison série avec l'ESP32-C3
const uint8_t PIN_BOUTON = 0;                              // bouton PRG de la carte : 0 = appuyé
const uint8_t PIN_VEXT = 36;                               // alimentation de l'écran : 0 = allumée
const uint8_t PIN_ECRAN_SDA = 17, PIN_ECRAN_SCL = 18, PIN_ECRAN_RST = 21;
const uint8_t PIN_GNSS_ALIM = 34, PIN_GNSS_TX = 38, PIN_GNSS_RX = 39, PIN_GNSS_REVEIL = 40, PIN_GNSS_RST = 42;
