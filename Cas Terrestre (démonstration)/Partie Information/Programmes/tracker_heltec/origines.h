#pragma once
// Les origines. Un moteur pas à pas n'a pas de codeur : on ne connaît la position qu'en comptant depuis un repère sur chaque axe.
//   élévation : le fin de course S2, qui bascule quand le panneau descend à -2°
//   azimut    : l'aimant de la couronne, vu par le capteur Hall au milieu de la course
// Elles sont cherchées à la mise sous tension, puis revérifiées chaque soir : un écart veut dire que des pas ont été perdus.

bool ecartCeSoir = false;              // une origine n'était pas à sa place ce soir
uint8_t soirsDeSuite = 0;

void jugerOrigine(char axe, long ecart) {                  // ecart : demi-pas entre l'ancienne origine et la vraie
  const float d = ecart / DEMI_PAS_PAR_DEGRE;
  Serial.printf("origine %s : écart de %+.2f°\n", axe == 'E' ? "d'élévation" : "d'azimut", d);
  if (fabsf(d) < 0.5) return;
  ecartCeSoir = true;
  alarme("%s : %+.1f° d'écart à l'origine, il a perdu des pas", nomMoteur(axe), d);
}

// ---------- Élévation : descendre jusqu'à S2 ----------
bool origineElevation() {
  const bool connue = origineE;
  long ecart = 0;
  if (remplie(S2_BASCULE)) {                               // déjà dessus : remonter jusqu'à ce qu'il se libère, puis 1° de plus
    const Resultat r = bouger('E', degres(6), S2_LIBRE);
    if (r == INTERROMPU) return false;
    if (r != ARRETE) { alarme("le fin de course S2 reste basculé : fil coupé ?"); panne('E'); return false; }
    if (bouger('E', degres(1)) == INTERROMPU) return false;
  }
  // Sans origine, le C3 permet de descendre de 101° en tout : plus que la course. Avec, il refuse d'aller à plus de 1° sous elle : si S2
  // n'a pas basculé là, c'est que le compte est faux ; on redéclare l'origine sur place et on continue, degré par degré.
  for (long reste = degres(110); reste > 0;) {
    const long pas = min(posE + degres(origineE ? 1 : 100.9), degres(100.9));
    const Resultat r = bouger('E', -pas, S2_BASCULE);
    if (r == INTERROMPU) return false;
    if (r == ARRETE) {
      ecart += posE;
      if (!c3Ordre("ZE") || !lirePositions()) { c3Muet(); return false; }
      if (connue) jugerOrigine('E', ecart);
      return true;
    }
    reste -= pas;
    if (!origineE) continue;
    ecart += posE;
    if (!c3Ordre("ZE") || !lirePositions()) { c3Muet(); return false; }
  }
  alarme("fin de course S2 introuvable : moteur bloqué, ou S2 qui ne bascule plus");
  panne('E');
  return false;
}

// ---------- Azimut : passer devant l'aimant ----------
// Toutes ces fonctions rendent ARRETE quand elles ont trouvé, FAIT ou REFUSE quand elles n'ont rien vu.

// Le capteur bascule un peu avant et un peu après l'aimant : l'origine est au milieu. On le passe toujours dans le même sens,
// celui du retour du soir, pour que le jeu des dents ne fausse pas la mesure.
Resultat passerDevant(long &milieu) {
  Resultat r = bouger('A', SENS_RETOUR * degres(30), AIMANT_VU);
  if (r != ARRETE) return r;
  const long entree = posA;
  r = bouger('A', SENS_RETOUR * degres(20), AIMANT_PERDU);
  milieu = (entree + posA) / 2;
  return r;
}

Resultat reculerPuisPasser(long &milieu) {                 // la tête est devant l'aimant : en sortir par l'arrière, 3° de plus, et repasser
  Resultat r = bouger('A', -SENS_RETOUR * degres(20), AIMANT_PERDU);
  if (r != ARRETE) return r;
  r = bouger('A', -SENS_RETOUR * degres(3));
  return r == FAIT ? passerDevant(milieu) : r;
}

Resultat chercherAimant() {            // allers-retours de plus en plus larges
  const long depart = posA;
  const long prevu = origineA ? 0 : zeroC3 != INCONNU ? -zeroC3 : depart;                  // où il devrait être
  const long limite = degres(origineA ? 167.9 : 342);      // ce que le C3 accepte
  const int sens = prevu < depart ? -1 : 1;                // le premier aller passe par l'endroit prévu
  for (int amplitude : {20, 40, 80, 171}) {                // le dernier couvre toute la course, où que soit la tête
    for (int cote : {sens, -sens}) {
      const long but = (amplitude < 100 ? prevu : depart) + cote * degres(amplitude);
      const Resultat r = bouger('A', constrain(but, -limite, limite) - posA, AIMANT_VU);
      if (r == ARRETE || r == INTERROMPU) return r;
    }
  }
  return FAIT;
}

bool origineAzimut() {
  const bool connue = origineA;
  long milieu = 0;
  Resultat r = FAIT;
  if (connue) {                                            // vérification du soir : l'aimant est sur le chemin du retour vers l'est
    if (allerAz(-SENS_RETOUR * 15) == INTERROMPU) return false;
    r = remplie(AIMANT_VU) ? reculerPuisPasser(milieu) : passerDevant(milieu);
  }
  if (r == FAIT || r == REFUSE) {
    r = chercherAimant();
    if (r == ARRETE) r = reculerPuisPasser(milieu);
  }
  if (r == INTERROMPU) return false;
  if (r != ARRETE) { alarme("aimant introuvable : moteur d'azimut bloqué, capteur Hall ou aimant en cause"); panne('A'); return false; }

  if (bouger('A', milieu - posA) != FAIT) return false;    // revenir au milieu, et déclarer l'origine
  if (!c3Ordre("ZA") || !lirePositions()) { c3Muet(); return false; }
  noterPosition();
  redemarrages = 0;
  if (connue) jugerOrigine('A', milieu);
  return true;
}
