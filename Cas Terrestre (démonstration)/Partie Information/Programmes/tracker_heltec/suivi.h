#pragma once
// Le suivi du Soleil. Le calcul fait le gros du pointage ; les photodiodes corrigent, et apprennent au calcul comment la base est posée.

float viseEl = 0, viseAz = 0;          // ° : consignes (viseAz compté depuis l'aimant)
float seuil = SEUIL;
bool  modeLampe = false;               // suivre la lumière la plus forte, sans calcul (commande L)
bool  soleilVu = false;                // les photodiodes voient assez de lumière pour corriger

bool  heureConnue() { return time(nullptr) > 1767225600; }                // après le 1er janvier 2026 : elle a donc été réglée
bool  auCapteur() { return modeLampe || !heureConnue(); }                 // sans l'heure, pas de calcul : photodiodes seules
float cosHauteur() { return fmaxf(cosf(radians(teteEl())), 0.1f); }       // panneau presque à plat, un grand azimut fait un petit écart

// Azimut compté depuis l'aimant, ramené dans la course. Il reste 25° derrière que le panneau ne peut pas viser : il attend au bord.
float dansLaCourse(float azimut) { return constrain(tour(azimut - CENTRE_AZ), -COURSE_AZ, COURSE_AZ); }

// ---------- Comment la base est posée ----------
// À la main, elle est toujours un peu tournée et un peu penchée, et le calcul n'en sait rien. Chaque fois que les photodiodes voient
// le Soleil, on corrige ces cinq angles pour que le calcul tombe juste. Quand un nuage passe, il le reste.
struct Base {                          // en degrés
  float tournee;                       // base tournée autour de la verticale
  float est, nord;                     // base penchée vers l'est, vers le nord
  float zero, cote;                    // zéro d'élévation un peu faux, capteur monté un peu de côté
};
Base base = {0, 0, 0, 0, 0};

Direction vuDeLaBase(Direction s) {    // la même direction, vue par la tête
  const float az = radians(s.az), el = radians(s.el), pe = radians(base.est), pn = radians(base.nord);
  const float e = cosf(el) * sinf(az), n = cosf(el) * cosf(az), h = sinf(el);              // est, nord, haut
  const float e2 = e - pe * h, n2 = n - pn * h, h2 = h + pe * e + pn * n;                  // base penchée
  const float plat = sqrtf(e2 * e2 + n2 * n2);             // cosinus de la hauteur
  return {(float)degrees(atan2f(e2, n2)) + base.tournee + base.cote / fmaxf(plat, 0.05f), (float)degrees(atan2f(h2, plat)) + base.zero};
}

// eEl, eAz : écarts vus par le capteur. Chacun est réparti entre ses causes possibles, selon leur vraisemblance : une base
// tournée de 10° est banale, une base penchée de 10° ne l'est pas (d'où le 100 = 10 au carré).
void apprendre(Direction s, float eEl, float eAz) {
  const float se = sinf(radians(s.el)), ce = cosf(radians(s.el)), sa = sinf(radians(s.az)), ca = cosf(radians(s.az));
  const float kEl = (fabsf(eEl) > 1 ? 1 : 0.3f) * eEl / 2;                                 // petit écart : lisser, c'est peut-être du bruit
  const float kAz = (fabsf(eAz) > 1 ? 1 : 0.3f) * eAz / (1 + se * se + 100 * ce * ce);
  base.zero    = constrain(base.zero + kEl, -5, 5);
  base.cote    = constrain(base.cote + kAz, -5, 5);
  base.est     = constrain(base.est  + kEl * sa - kAz * se * ca, -10, 10);
  base.nord    = constrain(base.nord + kEl * ca + kAz * se * sa, -10, 10);
  base.tournee = constrain(base.tournee + 100 * kAz * ce, -60, 60);
}

// ---------- « Quand je bouge de 2°, le capteur voit-il 2° ? » ----------
// Rend le rapport vu / demandé : 1 = normal, 0 = rien ne bouge, -1 = capteur à l'envers. NAN : pas assez de lumière pour le dire.
// Le capteur ne mesure bien que près du centre, sur les deux axes à la fois ; et près du zénith, le Soleil tourne trop vite.
bool  assezClair() { return photo.present && photo.fort > (modeLampe ? LAMPE_MINI : SOLEIL_MINI); }
bool  mesurable() { return assezClair() && fabsf(photo.ecartEl) < 5.5 && fabsf(photo.ecartAz) < 5.5 && teteEl() < 75; }

float effet(char axe, float d) {
  lirePhotodiodes();
  const float avant = axe == 'E' ? photo.ecartEl : photo.ecartAz;
  const bool bon = mesurable();
  if (bouger(axe, degres(axe == 'E' ? d : d / cosHauteur())) != FAIT) return NAN;
  delay(300);
  lirePhotodiodes();
  const float apres = axe == 'E' ? photo.ecartEl : photo.ecartAz;
  return bon && mesurable() ? (avant - apres) / d : NAN;
}

// ---------- Une correction ----------
// Trois corrections de suite sans effet : on fait l'essai de 2°, et s'il ne donne rien non plus, on s'arrête.
void corriger(char axe, float d) {     // d : ° à tourner
  static float demande[2] = {0, 0}, obtenu[2] = {0, 0};
  const uint8_t a = axe == 'A';
  const float c = a ? cosHauteur() : 1;
  const float avant = a ? photo.ecartAz : photo.ecartEl;
  const bool jugeable = mesurable() && fabsf(d * c) < 2 && fabsf(viseAz - teteAz()) < 6;
  d = constrain(d, -20, 20);                               // un long trajet se fait par morceaux de 4 minutes : on relit le Soleil entre deux
  if ((a ? allerAz(teteAz() + d) : allerEl(teteEl() + d)) != FAIT || !jugeable) return;

  delay(300);
  lirePhotodiodes();
  const float apres = a ? photo.ecartAz : photo.ecartEl;
  if (!mesurable()) return;
  demande[a] += fabsf(d * c);
  obtenu[a]  += d > 0 ? avant - apres : apres - avant;
  if (demande[a] < 1.5) return;                            // trois corrections de 0,5° (quinze en mode vidéo)
  const bool suspect = obtenu[a] < 0.3f * demande[a];
  demande[a] = obtenu[a] = 0;
  if (!suspect) return;
  const float e = effet(axe, d > 0 ? -2 : 2);
  if (interrompre || isnan(e) || e > 0.5) return;          // fausse alerte : un nuage, une ombre
  if (e < -0.5) alarme("capteur solaire à l'envers : changer le signe de SENS_CAPTEUR_%s dans reglages.h", a ? "AZ" : "EL");
  else alarme("%s : le panneau ne suit pas, il est bloqué, ou le moteur n'entraîne plus sa vis", nomMoteur(axe));
  panne(axe);
}

// Faut-il bouger ? ecart = consigne - tête ; avance = 0,25° dans le sens où va le Soleil.
// En retard de 0,25° : on corrige de 0,5°, pour passer 0,25° devant. En avance : on laisse le Soleil arriver, sauf si c'est trop.
float correction(float ecart, float avance) {
  if (ecart * avance >= 0) return fabsf(ecart) >= fabsf(avance) ? ecart + avance : 0;
  return fabsf(ecart) >= 2 * fabsf(avance) ? ecart : 0;
}

// ---------- Suivre le Soleil : calcul et photodiodes ensemble ----------
Direction viser(time_t t) {
  const Direction v = vuDeLaBase(soleil(t));
  viseEl = constrain(v.el, EL_VERTICAL, EL_PLAT);
  viseAz = dansLaCourse(v.az);
  return v;
}

void suivreSoleil() {
  const time_t t = time(nullptr);
  const Direction s = soleil(t);
  lirePhotodiodes();
  soleilVu = assezClair() && s.el > 3;
  Direction v = viser(t);
  // On n'apprend que si la tête est arrivée à peu près où on l'a envoyée : en chemin, l'écart vu par le capteur ne veut rien dire
  if (soleilVu && fabsf(viseEl - teteEl()) < 1.5 && fabsf(viseAz - teteAz()) < min(1.5f / cosHauteur(), 6.0f)) {
    apprendre(s, teteEl() + photo.ecartEl - v.el, tour(CENTRE_AZ + teteAz() - v.az) * cosHauteur() + photo.ecartAz);
    v = viser(t);
    if (fabsf(base.tournee) >= 60 || fabsf(base.est) >= 10 || fabsf(base.nord) >= 10) {
      alarme("le capteur et le calcul ne s'accordent pas : capteur à l'envers (essai M), base mal tournée ou heure fausse ?");
      base = {0, 0, 0, 0, 0};
      panne('-');
      return;
    }
  }

  // Un axe après l'autre. En azimut, les 0,25° sont comptés sur le ciel : près du zénith, il faut tourner bien plus pour les faire
  const Direction apres = vuDeLaBase(soleil(t + 60));
  const float d = correction(viseEl - teteEl(), copysignf(seuil, apres.el - v.el));
  if (d != 0) corriger('E', d);
  const float g = correction(viseAz - teteAz(), copysignf(seuil / cosHauteur(), tour(apres.az - v.az)));
  if (g != 0) corriger('A', g);
}

// ---------- Suivre la lumière la plus forte : une lampe, ou le Soleil quand on n'a pas l'heure ----------
uint32_t derniereLumiere = 0, dernierSoleil = 0;

void suivreLumiere() {
  lirePhotodiodes();
  soleilVu = assezClair();
  viseEl = teteEl();
  viseAz = teteAz();
  if (!soleilVu) {                                         // une heure sans Soleil : à plat, c'est de là qu'on voit le plus de ciel
    if (!modeLampe && millis() - dernierSoleil > 3600000UL) allerEl(EL_PLAT);
    return;
  }
  dernierSoleil = millis();
  const float eEl = photo.ecartEl, eAz = photo.ecartAz / cosHauteur();
  viseEl = constrain(viseEl + eEl, EL_VERTICAL, EL_PLAT);
  viseAz = constrain(viseAz + eAz, -COURSE_AZ, COURSE_AZ);
  if (fabsf(viseEl - teteEl()) >= seuil) corriger('E', viseEl - teteEl());
  const float g = viseAz - teteAz();
  if (fabsf(teteAz()) > COURSE_AZ - 3 && teteAz() * eAz > 0 && fabsf(eAz) > 3)
    allerAz(teteAz() - copysignf(180, teteAz()));          // elle est derrière une butée (en décembre, le Soleil de midi y passe) : demi-tour
  else if (fabsf(g) * cosHauteur() >= seuil) corriger('A', g);
}

// ---------- Le soir : vérifier les origines, garer le panneau à plat, revenir vers l'est ----------
uint8_t etapeNuit = 0;                 // où on en est : une étape interrompue est recommencée
bool originesFraiches = false;         // elles viennent d'être faites : inutile de les vérifier ce soir

void soiree() {
  switch (etapeNuit) {
    case 0:                                                // S2 est juste sous la position du coucher du Soleil
      soleilVu = false;
      if (!alarmeDuJour) texteAlarme[0] = 0;
      ecartCeSoir = alarmeDuJour = false;
      if (!originesFraiches && !origineElevation()) return;
      break;
    case 1:
      viseEl = EL_PLAT;                                    // à plat, le vent a peu de prise
      if (allerEl(viseEl) != FAIT) return;
      break;
    case 2:                                                // l'aimant est sur le chemin du retour
      if (!originesFraiches && !origineAzimut()) return;
      soirsDeSuite = ecartCeSoir ? soirsDeSuite + 1 : 0;
      if (soirsDeSuite >= 2) { pannes = 1; panne('-'); return; }          // deux soirs de suite : arrêt définitif
      break;
    case 3: {
      viseAz = dansLaCourse(heureConnue() ? vuDeLaBase(soleil(prochainLever(time(nullptr)))).az : 90);
      if (allerAz(viseAz) != FAIT) return;
      memoire.putBytes("base", &base, sizeof base);
      pannes = 0;                                          // une journée entière sans panne
      originesFraiches = false;
      break;
    }
  }
  etapeNuit++;
}
