#pragma once
// Le petit écran de la carte (128 x 64), avec la bibliothèque U8g2. Le boîtier est fermé la plupart du temps : il ne s'allume
// qu'au démarrage et quand on appuie sur le bouton PRG, pendant deux minutes.
#include <U8g2lib.h>

U8G2_SSD1306_128X64_NONAME_F_SW_I2C ecran(U8G2_R0, PIN_ECRAN_SCL, PIN_ECRAN_SDA, PIN_ECRAN_RST);
const uint32_t ECRAN_MS = 120000;
bool ecranAllume = false;
uint8_t page = 0;
uint32_t ecranDebut = 0;

void ecranAllumer() {
  ecranDebut = millis();
  if (ecranAllume) return;
  digitalWrite(PIN_VEXT, LOW);
  delay(20);
  ecran.begin();
  ecran.setFont(u8g2_font_6x12_tf);
  ecranAllume = true;
}

void ecranEteindre() {
  ecran.setPowerSave(1);
  digitalWrite(PIN_VEXT, HIGH);
  ecranAllume = false;
}

void ligne(uint8_t n, const char *format, ...) {           // 5 lignes de 21 caractères
  char l[48];
  va_list v;
  va_start(v, format);
  vsnprintf(l, sizeof l, format, v);
  va_end(v);
  ecran.drawUTF8(0, 11 + 12 * n, l);
}

void dessinerEcran() {
  char h[20];
  ecrireHeure(h, sizeof h);
  ecran.clearBuffer();
  ligne(0, "%s", texteAlarme[0] && page == 0 ? "ALARME (voir page 4)" : NOMS[etat]);
  switch (page) {
    case 0:
      ligne(1, "%s", h);
      ligne(2, "vise  %4.0f° %5.1f°", tour(CENTRE_AZ + viseAz), viseEl);
      ligne(3, "tête  %4.0f° %5.1f°", tour(CENTRE_AZ + teteAz()), teteEl());
      ligne(4, "écart %.2f° %s", ecartDePointage(), soleilVu ? "au capteur" : "au calcul");
      break;
    case 1:
      ligne(1, "panneau %4.1fV %4.0fmA", panneau.V, panneau.mA);
      ligne(2, "        %6.1f Wh", panneau.mWh / 1000);
      ligne(3, "tracker %4.1fV %4.0fmA", tracker.V, tracker.mA);
      ligne(4, "        %6.1f Wh", tracker.mWh / 1000);
      break;
    case 2:
      ligne(1, "HG %5.3f  HD %5.3f V", photo.volts[0], photo.volts[1]);
      ligne(2, "BG %5.3f  BD %5.3f V", photo.volts[2], photo.volts[3]);
      ligne(3, "S2 %s  aimant %s", remplie(S2_BASCULE) ? "touché" : "libre", remplie(AIMANT_VU) ? "oui" : "non");
      ligne(4, "moteurs %3.0f %3.0f mA", courantMoteur[0], courantMoteur[1]);
      break;
    default: {                                             // l'alarme en entier, coupée tous les 21 caractères
      const char *p = texteAlarme[0] ? texteAlarme : "aucune alarme";
      for (uint8_t n = 1; n < 5 && *p; n++) {
        uint8_t octets = 0, lettres = 0;
        while (p[octets] && (lettres < 21 || (p[octets] & 0xC0) == 0x80)) lettres += (p[octets++] & 0xC0) != 0x80;     // é = 2 octets
        ligne(n, "%.*s", octets, p);
        p += octets;
      }
    }
  }
  ecran.sendBuffer();
}

void gererEcran() {
  static uint32_t dessin = 0;
  if (!ecranAllume) return;
  const uint32_t t = millis();
  if (t - ecranDebut > ECRAN_MS) ecranEteindre();
  else if (t - dessin >= 1000) { dessin = t; dessinerEcran(); }
}
