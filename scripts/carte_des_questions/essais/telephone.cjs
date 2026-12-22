// Téléphone : un doigt pour tourner, pincer pour zoomer, deux doigts pour monter.     node telephone.cjs [lun|ter]
const { ouvrir, bon, attendre, entrer, camera } = require('./commun.cjs');
const k = process.argv[2] === 'lun' ? 0 : 1,
  L = 390,
  H = 780;
(async () => {
  const { page, contexte, fermer } = await ouvrir({ largeur: L, hauteur: H, telephone: true });
  const cdp = await contexte.newCDPSession(page),
    x = L / 2,
    y = H * 0.6;
  const doigts = (type, points) =>
    cdp.send('Input.dispatchTouchEvent', { type, touchPoints: points.map(([x, y], id) => ({ x, y, id })) });
  const geste = async points => {
    await doigts('touchStart', points(0));
    for (let i = 1; i <= 4; i++) await doigts('touchMove', points(i));
    await doigts('touchEnd', []);
  };
  await entrer(page, k);
  await page.tap('#bNav');
  await attendre(page, () => !NV || NV.etat === 'ouvert');
  bon(await page.evaluate(() => !!NV && NV.vue.v.petit), "la scène 3D s'ouvre, en version allégée");
  const c0 = await camera(page);
  await geste(i => [[x - i * 20, y + i * 8]]);
  const c1 = await camera(page);
  bon(c1.az > c0.az + 0.1 && c1.el > c0.el, "un doigt : la vue tourne et s'élève");
  await geste(i => [
    [x - 40 - i * 15, y],
    [x + 40 + i * 15, y],
  ]);
  const c2 = await camera(page);
  bon(c2.d < c1.d * 0.7, "pincer : on s'approche");
  await geste(i => [
    [x - 40, y + i * 20],
    [x + 40, y + i * 20],
  ]);
  bon((await camera(page)).T[2] > c2.T[2] + 0.01, 'deux doigts : on monte');
  await page.tap('#npad [data-a=ensemble]');
  bon(Math.abs((await camera(page)).d - c0.d) < 0.05, 'bouton « tout le tracker » : on revoit tout');
  await fermer();
})();
