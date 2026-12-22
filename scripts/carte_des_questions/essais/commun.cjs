// Petit serveur local et Chromium, pour essayer la page comme un visiteur. Il faut Playwright (npm install -g playwright).
const http = require('http'),
  fs = require('fs'),
  path = require('path');
const { execSync } = require('child_process');
const SITE = path.join(process.env.CARTE_SORTIE || path.join(__dirname, '../sortie'), 'site');
const TYPES = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.json': 'application/json',
  '.webp': 'image/webp',
  '.jpg': 'image/jpeg',
};

function playwright() {
  try {
    return require('playwright');
  } catch (e) {
    return require(path.join(execSync('npm root -g').toString().trim(), 'playwright'));
  }
}

/** Sert sortie/site. serveur.absent = 'ter.json' fait comme si ce fichier manquait ; serveur.lenteur ralentit les .json (ms). */
function servir() {
  const serveur = http.createServer((demande, reponse) => {
    const f = path.join(SITE, decodeURIComponent(demande.url.split('?')[0]));
    if (!f.startsWith(SITE) || (serveur.absent && f.endsWith(serveur.absent))) {
      reponse.writeHead(404);
      return reponse.end();
    }
    fs.readFile(f, (erreur, octets) => {
      if (erreur) {
        reponse.writeHead(404);
        return reponse.end();
      }
      setTimeout(
        () => {
          reponse.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' });
          reponse.end(octets);
        },
        f.endsWith('.json') ? serveur.lenteur || 0 : 0,
      );
    });
  });
  return new Promise(ok => serveur.listen(0, '127.0.0.1', () => ok(serveur)));
}

/** Ouvre une page. Sans carte graphique, Chromium calcule la 3D sur le processeur : lent, mais les images sont justes. */
async function ouvrir({ largeur = 640, hauteur = 360, telephone = false, adresse = 'test.html' } = {}) {
  const serveur = await servir(),
    erreurs = [];
  const navigateur = await playwright().chromium.launch({
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  const taille = { width: largeur, height: hauteur };
  const contexte = await navigateur.newContext({ viewport: taille, screen: taille, hasTouch: telephone, isMobile: telephone });
  const page = await contexte.newPage();
  page.on('pageerror', e => {
    erreurs.push(String(e));
    console.log('[erreur]', String(e.stack || e).slice(0, 400));
  });
  await page.route(/fonts\.(googleapis|gstatic)/, r => r.abort());
  await page.goto(`http://127.0.0.1:${serveur.address().port}/${adresse}`);
  await page.waitForTimeout(400);
  const fermer = async () => {
    bon(erreurs.length === 0, 'aucune erreur dans la page');
    await navigateur.close();
    serveur.close();
  };
  return { page, contexte, serveur, erreurs, fermer };
}

function bon(condition, texte) {
  console.log((condition ? '  bon     ' : '  ERREUR  ') + texte);
  if (!condition) process.exitCode = 1;
}

const attendre = (page, f, arg) => page.waitForFunction(f, arg, { timeout: 90000 });
/** Entre dans un cas (0 : lunaire, 1 : terrestre), puis attend les thèmes. */
async function entrer(page, k) {
  await page.evaluate(k => enter(k), k);
  await attendre(page, () => mode === 'explore');
}
/** État voulu de la caméra pendant la navigation. */
const camera = page =>
  page.evaluate(() => {
    const c = NV.vue.v.cam.but;
    return { az: c.az, el: c.el, d: c.d, T: c.T.slice() };
  });

module.exports = { ouvrir, servir, bon, attendre, entrer, camera, SITE };
