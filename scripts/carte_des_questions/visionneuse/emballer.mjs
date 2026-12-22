// Compresse les tableaux d'un cas (maillage : codecs meshopt ; puis deflate) en un seul JSON, que la page lit par fetch.
//   node emballer.mjs ter|lun        paquet_xxx/*.bin + fiche.json  ->  site/nav/xxx.json
import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import { fileURLToPath } from 'url';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

const ici = path.dirname(fileURLToPath(import.meta.url)),
  k = process.argv[2];
const sortie = process.env.CARTE_SORTIE || path.join(ici, '../sortie'),
  dossier = path.join(sortie, `paquet_${k}`);
const lire = nom => new Uint8Array(fs.readFileSync(path.join(dossier, nom + '.bin')));
await MeshoptEncoder.ready;
await MeshoptSimplifier.ready;
const fiche = JSON.parse(fs.readFileSync(path.join(dossier, 'fiche.json')));

// ---- tracker : sommets et triangles réordonnés (plus petits à télécharger, plus rapides à afficher)
let sommets = lire('som');
const triangles = new Uint32Array(lire('tri').buffer);
const [place, n] = MeshoptEncoder.reorderMesh(triangles, true, true);
const range = new Uint8Array(n * 20);
for (let i = 0; i < place.length; i++)
  if (place[i] !== 0xffffffff) range.set(sommets.subarray(i * 20, i * 20 + 20), place[i] * 20);
sommets = range;
fiche.flux.som.n = n;

// ---- cailloux : trois niveaux de détail par forme
if (fiche.rocs) {
  const f0 = new Uint16Array(lire('roc_f').buffer),
    v = new Int16Array(lire('roc_v').buffer),
    nv = fiche.rocs.nv;
  const listes = [[...f0]],
    table = [Array(8).fill([0, f0.length])];
  let total = f0.length;
  for (const cible of [330, 78]) {
    const niveau = [];
    for (let forme = 0; forme < 8; forme++) {
      const P = Float32Array.from(v.subarray(forme * nv * 3, (forme + 1) * nv * 3), x => x / 32767);
      const [q] = MeshoptSimplifier.simplify(new Uint32Array(f0), P, 3, cible * 3, 1.0);
      niveau.push([total, q.length]);
      listes.push([...q]);
      total += q.length;
    }
    table.push(niveau);
  }
  const tout = new Uint16Array(total);
  let p = 0;
  for (const l of listes) {
    tout.set(l, p);
    p += l.length;
  }
  fs.writeFileSync(path.join(dossier, 'roc_f2.bin'), Buffer.from(tout.buffer));
  fiche.rocs.f = table;
  fiche.flux.roc_f = { n: total, pas: 2, mode: 'b2', fic: 'roc_f2' };
}

// ---- colonnes de 16 bits : différences d'une ligne à l'autre, octets bas puis octets hauts
function colonnes(b, c) {
  const a = new Uint16Array(b.buffer, b.byteOffset, b.length / 2),
    m = a.length,
    z = new Uint8Array(b.length);
  let i = 0;
  for (let col = 0; col < c; col++) {
    let p = 0;
    for (let j = col; j < m; j += c) {
      const d = (a[j] - p) & 0xffff;
      p = a[j];
      z[i] = d & 255;
      z[i + m] = d >> 8;
      i++;
    }
  }
  return z;
}
function differences(b) {
  const z = new Uint8Array(b.length);
  let p = 0;
  for (let i = 0; i < b.length; i++) {
    z[i] = b[i] - p;
    p = b[i];
  }
  return z;
}
const CODE = {
  v: (b, f) => MeshoptEncoder.encodeVertexBuffer(b, f.n, f.pas),
  i: (b, f) => MeshoptEncoder.encodeIndexBuffer(b, f.n, 4),
  d2: b => colonnes(b, 1),
  b2: b => colonnes(b, 3),
  b8: b => colonnes(b, 8),
  o: differences,
  x: b => b,
};
for (const [nom, f] of Object.entries(fiche.flux)) {
  const brut = nom === 'som' ? sommets : nom === 'tri' ? new Uint8Array(triangles.buffer) : lire(f.fic || nom);
  const c = zlib.deflateRawSync(CODE[f.mode](brut, f), { level: 9 });
  delete f.fic;
  f.d = Buffer.from(c).toString('base64');
  console.log(nom.padEnd(8), brut.length, '->', c.length);
}
const cible = path.join(sortie, 'site/nav', k + '.json');
fs.mkdirSync(path.dirname(cible), { recursive: true });
fs.writeFileSync(cible, JSON.stringify(fiche));
console.log(k, 'json', JSON.stringify(fiche).length, 'octets');
