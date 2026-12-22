// Le parcours d'un visiteur : ouvrir un cas, Naviguer, tourner, zoomer, monter, clavier, revenir, lire une question.
//   node parcours.cjs [lun|ter] [dossier où ranger les captures]
const { ouvrir, bon, attendre, entrer, camera } = require('./commun.cjs');
const k = process.argv[2] === 'lun' ? 0 : 1,
  captures = process.argv[3],
  L = 640,
  H = 360;
(async () => {
  console.log(k ? 'Cas terrestre' : 'Cas lunaire');
  const { page, fermer } = await ouvrir({ largeur: L, hauteur: H });
  const photo = nom => captures && page.screenshot({ path: `${captures}/${k ? 'ter' : 'lun'}_${nom}.png` });
  await entrer(page, k);
  await photo('questions');
  await page.click('#bNav');
  await attendre(page, () => !NV || NV.etat === 'ouvert');
  bon(await page.evaluate(() => !!NV), "la scène 3D s'ouvre");
  await attendre(page, () => NV.vue.v.cadre >= 1);
  await photo('navigation');
  const x = L / 2,
    y = H * 0.55,
    c0 = await camera(page);
  await page.mouse.move(x, y);
  await page.mouse.down();
  for (let i = 1; i <= 5; i++) await page.mouse.move(x - i * 25, y + i * 6);
  await page.mouse.up();
  const c1 = await camera(page);
  bon(c1.az > c0.az + 0.3 && c1.el > c0.el, "glisser : la vue tourne et s'élève");
  await page.mouse.wheel(0, -240);
  await page.waitForTimeout(300);
  const c2 = await camera(page);
  bon(c2.d < c1.d * 0.8, "molette : on s'approche");
  await page.mouse.down({ button: 'right' });
  await page.mouse.move(x - 125, y + 120, { steps: 3 });
  await page.mouse.up({ button: 'right' });
  const c3 = await camera(page);
  bon(c3.T[2] > c2.T[2] + 0.01, 'clic droit et glisser : on monte');
  await page.keyboard.down('ArrowLeft');
  await page.waitForTimeout(500);
  await page.keyboard.up('ArrowLeft');
  bon((await camera(page)).az < c3.az - 0.02, 'flèches du clavier : la vue tourne');
  const sol = await page.evaluate(() => {
    const v = NV.vue.v;
    v.cam.but.el = -1.4;
    v.cam.borner();
    const p = v.cam.pose(v.cam.but).p;
    return p[2] - v.hauteur(p[0], p[1]);
  });
  bon(sol > 0.04, `la caméra reste au-dessus du sol (${(sol * 100).toFixed(1)} cm)`);
  await photo('de_pres');
  await page.click('#bNav');
  await attendre(page, () => !NV);
  bon(
    await page.evaluate(() => mode === 'explore' && document.querySelectorAll('#nav3d').length === 0),
    'retour aux questions, la 3D est rangée',
  );
  await page.evaluate(k => goTo(k, 0, 0), k);
  await page.waitForTimeout(400);
  bon(await page.evaluate(() => !document.getElementById('sheet').hidden), "une question s'ouvre");
  await fermer();
})();
