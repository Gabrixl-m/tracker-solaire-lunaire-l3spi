// Les questions sont-elles complètes, sans doublon, et chaque thème a-t-il une pièce à montrer ?     node donnees.cjs
const fs = require('fs'),
  path = require('path'),
  vm = require('vm');
const { bon } = require('./commun.cjs');
const PAGE = path.join(__dirname, '../page'),
  bac = {};
vm.createContext(bac);
vm.runInContext(fs.readFileSync(path.join(PAGE, 'donnees.js'), 'utf8').replace('const DATA', 'var DATA'), bac);
const scenes = JSON.parse(fs.readFileSync(path.join(PAGE, 'scenes.json'), 'utf8'));
bac.DATA.forEach((cas, k) => {
  const questions = cas.cats.flatMap(theme => theme[1]),
    noms = questions.map(q => q[0]);
  bon(
    questions.every(q => q.length === 4 && q.every(t => typeof t === 'string' && t.trim())),
    `${cas.label} : ${cas.cats.length} thèmes, ${questions.length} questions complètes`,
  );
  bon(new Set(noms).size === noms.length, `${cas.label} : aucun libellé en double`);
  bon(!questions.some(q => /\s{2,}|undefined/.test(q.join(' '))), `${cas.label} : textes propres`);
  bon(
    scenes[k].fin.anchors.length === cas.cats.length,
    `${cas.label} : une pièce visée par thème (${scenes[k].fin.anchors.length})`,
  );
});
