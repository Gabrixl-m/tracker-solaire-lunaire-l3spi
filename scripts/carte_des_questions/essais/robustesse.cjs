// Ce qui peut mal se passer : annuler pendant le chargement, fichier absent, carte graphique perdue, changer de cas...     node robustesse.cjs
const { ouvrir, bon, attendre, entrer } = require('./commun.cjs');
(async () => {
  const { page, serveur, fermer } = await ouvrir({ largeur: 420, hauteur: 260 });
  serveur.lenteur = 700;
  const range = () =>
    page.evaluate(
      () =>
        !NV &&
        document.querySelectorAll('#nav3d').length === 0 &&
        document.getElementById('nload').hidden &&
        document.getElementById('npad').hidden &&
        document.getElementById('bNavT').textContent === 'Naviguer',
    );
  const message = () => page.evaluate(() => document.getElementById('xhint').textContent);
  const naviguer = async () => {
    await page.evaluate(() => {
      naviguer();
    });
    await attendre(page, () => !NV || NV.etat === 'ouvert');
    return page.evaluate(() => !!NV);
  };
  await entrer(page, 0);
  await page.evaluate(() => {
    naviguer();
  });
  await page.waitForTimeout(250);
  await page.evaluate(() => quitterNav());
  await page.waitForTimeout(1500);
  bon(await range(), 'annulé pendant le chargement : tout est rangé');
  bon(await naviguer(), 'rouvert ensuite');
  await page.evaluate(() => document.getElementById('bOther').click());
  await attendre(page, () => mode === 'explore' && K === 1 && !NV);
  bon(await range(), 'autre cas demandé depuis la 3D');
  serveur.absent = 'ter.json';
  bon(
    !(await naviguer()) && (await range()) && /connexion/.test(await message()),
    'fichier absent : un message, et les questions restent utilisables',
  );
  serveur.absent = null;
  bon(await naviguer(), 'nouvel essai réussi');
  await page.evaluate(() => {
    NV.vue.v.gl.getExtension('WEBGL_lose_context').loseContext();
  });
  await attendre(page, () => !NV);
  bon((await range()) && /carte graphique/.test(await message()), 'carte graphique perdue : un message');
  await naviguer();
  await page.keyboard.press('Escape');
  await attendre(page, () => !NV);
  bon(await range(), 'touche Échap : retour aux questions');
  await fermer();
})();
