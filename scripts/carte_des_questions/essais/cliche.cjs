// Photos de la 3D sous des angles choisis, pour les comparer aux « vues » de rendus_3d.py avec comparer.py.
//   node cliche.cjs lun|ter sortie largeur hauteur "azimut,élévation,distance,hauteur visée;..."        (degrés, mètres ; « depart » : la vue de l'image)
const { ouvrir, bon } = require('./commun.cjs');
const [, , cas, sortie, largeur, hauteur, vues] = process.argv,
  k = cas === 'lun' ? 0 : 1;
(async () => {
  const { page, fermer } = await ouvrir({ largeur: +largeur, hauteur: +hauteur });
  await page.evaluate(async k => {
    document.body.innerHTML = '<canvas id="c"></canvas>';
    await chargerNavJS();
    const c = document.getElementById('c'),
      W = innerWidth,
      H = innerHeight,
      v = (window.V = new NAV3D.Vue3D(c, { k, essai: true }));
    c.style.cssText = `position:fixed;inset:0;width:${W}px;height:${H}px`;
    window.W0 = W;
    window.H0 = H;
    await v.charger();
    v.redim(W, H, 1, boxFor(k), explorePlanet0(k));
  }, k);
  let i = 0;
  for (const vue of vues.split(';')) {
    const [az, el, d, z] = vue.split(',').map(Number);
    await page.evaluate(
      q => {
        const v = V;
        if (q) {
          v.cam.cur = { az: q.az, el: q.el, d: q.d, T: [0, 0, q.z] };
          v.cam.but = { ...v.cam.cur, T: [0, 0, q.z] };
          v.cam.dEff = q.d;
          v.cadre = 1;
        } else {
          v.cam.depart();
          v.cadre = 0;
        }
        v.rendre(12);
        v.gl.finish();
      },
      vue === 'depart' ? null : { az: (az * Math.PI) / 180, el: (el * Math.PI) / 180, d, z },
    );
    await page.screenshot({ path: `${sortie}${i++}.png` });
  }
  bon(i > 0, `${i} photo(s)`);
  await fermer();
})();
