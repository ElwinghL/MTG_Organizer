// Essai du vrai programme là où des données se perdent : arrêt brutal, plusieurs programmes à la fois, disque plein,
// base abîmée. Tout se passe dans un dossier temporaire. Linux, Node et python3 (qui tient le verrou de la base).
// Usage, depuis blood/ : node essais/pertes.mjs <programme mtg>
import assert from "node:assert/strict";
import { execFileSync, spawn, spawnSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { gzipSync } from "node:zlib";

const ici = import.meta.dirname;
const mtg = path.resolve(process.argv[2] ?? "mtg");
const dossier = fs.mkdtempSync(path.join(os.tmpdir(), "mtg-pertes-"));
const DECK = "Essai";
const CARTE = "Carte maison d'essai";
const dors = (ms) => new Promise((r) => setTimeout(r, ms));
const lancer = (...a) => spawnSync(mtg, a, { encoding: "utf8" });
const reussir = (...a) => { const r = lancer(...a); assert.equal(r.status, 0, `${a.join(" ")}\n${r.stderr}`); return r.stdout; };
const nombre = (texte) => { const m = /: (\d+) commentaire/.exec(texte); assert(m, texte); return Number(m[1]); };
const compter = (base) => nombre(reussir("commenter", base, DECK, CARTE));
const copie = (nom) => { const f = path.join(dossier, nom, "mtg.db"); fs.mkdirSync(path.dirname(f)); fs.copyFileSync(modele, f); return f; };
const textes = (base) => fs.readdirSync(`${base}.sauvegardes`).filter((f) => /^mtg-.*\.jsonl$/.test(f)).sort().map((f) => path.join(`${base}.sauvegardes`, f));
/** Refait une base neuve avec cette sauvegarde. */
let refaites = 0;
const refaire = (sauvegarde) => { const f = path.join(dossier, `refaite-${++refaites}`, "mtg.db"); reussir("restaurer", f, sauvegarde); return f; };
/** Refusé, avec une phrase et non une panne du programme. */
const refuse = (r, phrase) => { assert.equal(r.status, 1, r.stdout + r.stderr); assert.match(r.stderr, phrase); assert.doesNotMatch(r.stderr, /blood failure/); };
const ILLISIBLE = /ne peut pas être lue ou écrite/;

const modele = path.join(dossier, "modele.db");
function preparer() {
  const cartes = path.join(dossier, "cartes.jsonl.gz");
  fs.writeFileSync(cartes, gzipSync(fs.readFileSync(path.join(ici, "../web_essai/cartes.jsonl"))));
  reussir("cartes", modele, cartes);
  fs.writeFileSync(path.join(dossier, "maison.txt"), `Nom: ${CARTE}\nType: Creature\nTexte:\nVol`);
  // le programme ne lit que l'en-tête ; 3 Mo, pour qu'un arrêt puisse tomber pendant l'écriture de l'image
  fs.writeFileSync(path.join(dossier, "maison.png"), Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), crypto.randomBytes(3 << 20)]));
  reussir("carte-maison", modele, path.join(dossier, "maison.txt"));
  reussir("regler", modele, DECK, "--nouveau");
  reussir("commenter", modele, DECK, CARTE, "premier");
}

async function arret() {
  const base = copie("arret");
  const debut = Date.now();
  reussir("commenter", base, DECK, CARTE, "mesure");
  const duree = Date.now() - debut;
  let n = compter(base);
  let coupes = 0;
  for (let i = 0; i < 80; i++) {
    // la moitié du temps, l'image est à réécrire
    if (i % 2) fs.rmSync(`${base}.sauvegardes/images`, { recursive: true, force: true });
    const p = spawn(mtg, ["commenter", base, DECK, CARTE, `n° ${i}`], { stdio: "ignore" });
    const fini = new Promise((r) => p.on("exit", r));
    await dors(duree * Math.random());
    p.kill("SIGKILL");
    const code = await fini;
    const apres = compter(base);
    assert(apres === n || apres === n + 1, `${n} commentaires, puis ${apres}`);
    assert(code !== 0 || apres === n + 1, "changement annoncé puis perdu");
    if (code !== 0) coupes++;
    n = apres;
  }
  assert(coupes >= 10, `seulement ${coupes} arrêts sont tombés pendant le travail`);
  // une saisie entière remet l'image que les arrêts ont pu empêcher d'écrire
  reussir("commenter", base, DECK, CARTE, "fin");
  const toutes = textes(base);
  for (const f of [toutes[0], toutes[toutes.length >> 1], toutes.at(-1)]) refaire(f);
  assert.equal(compter(refaire(toutes.at(-1))), n);
  console.log(`ok   arrêt brutal : ${coupes} sur 80 en plein travail, rien de perdu`);
}

async function ensemble() {
  const base = copie("ensemble");
  const n = compter(base);
  const codes = await Promise.all([1, 2, 3, 4, 5, 6].map((i) => new Promise((r) => spawn(mtg, ["commenter", base, DECK, CARTE, `p ${i}`], { stdio: ["ignore", "ignore", "inherit"] }).on("exit", r))));
  assert.deepEqual(codes, [0, 0, 0, 0, 0, 0]);
  assert.equal(compter(base), n + 6);
  assert.equal(textes(base).length, 6);
  // un programme qui garde le verrou d'écriture
  const p = spawn("python3", ["-c", "import sqlite3,sys\nb=sqlite3.connect(sys.argv[1],isolation_level=None)\nb.execute('BEGIN IMMEDIATE')\nprint('pris',flush=True)\nsys.stdin.read()", base], { stdio: ["pipe", "pipe", "inherit"] });
  await new Promise((r) => p.stdout.once("data", r));
  refuse(lancer("commenter", base, DECK, CARTE, "refusé"), /occupée par un autre programme/);
  const libre = new Promise((r) => p.on("exit", r));
  p.stdin.end();
  await libre;
  assert.equal(compter(base), n + 6);
  console.log("ok   six programmes à la fois : six changements ; base occupée : refus clair");
}

/** Plusieurs programmes écrivent dans le même dossier : chacun doit y retrouver ses fichiers ensuite. */
async function dossierPartage() {
  const base = copie("partage");
  const decks = ["A", "B", "C", "D", "E", "F"];
  for (const d of decks) {
    reussir("regler", base, d, "--nouveau");
    reussir("ajouter", base, d, CARTE);
  }
  for (let i = 0; i < 5; i++) {
    const sortie = path.join(dossier, `partage-${i}`);
    const codes = await Promise.all(decks.map((d) => new Promise((r) => spawn(mtg, ["exporter", base, sortie, "--deck", d], { stdio: ["ignore", "ignore", "inherit"] }).on("exit", r))));
    assert.deepEqual(codes, decks.map(() => 0));
    reussir("exporter", base, sortie);
  }
  console.log("ok   six programmes dans le même dossier : aucun fichier oublié du registre");
}

/** Un petit disque en mémoire, visible de ce seul essai, où il reste `libre` Ko. */
function disquePlein() {
  const isole = [["unshare", "-Urm"], ["sudo", "-n", "unshare", "-m"]].find((c) => spawnSync(c[0], [...c.slice(1), "mount", "-t", "tmpfs", "x", dossier]).status === 0);
  assert(isole, "ni « unshare -Urm » ni « sudo unshare -m » : pas de petit disque pour l'essai");
  const point = path.join(dossier, "plein");
  fs.mkdirSync(point);
  const script = `mount -t tmpfs -o size=40m x "$1" && cp "$2" "$1/mtg.db" && cd "$1" || exit 99
dd if=/dev/zero of=reste bs=1024 count="$3" 2> /dev/null
dd if=/dev/zero of=bouche bs=1024 2> /dev/null
rm reste
"$4" commenter mtg.db "$5" "$6" plein 1>&2; code=$?
rm bouche
"$4" commenter mtg.db "$5" "$6" && "$4" commenter mtg.db "$5" "$6" ensuite > /dev/null && echo "code $code"`;
  let refus = 0;
  for (const libre of [0, 4, 8, 40, 100, 1000, 3100, 3200, 8000]) {
    const r = spawnSync(isole[0], [...isole.slice(1), "sh", "-c", script, "sh", point, modele, libre, mtg, DECK, CARTE], { encoding: "utf8" });
    assert.equal(r.status, 0, `${libre} Ko libres : ${r.stderr}`);
    const code = Number(/code (\d+)/.exec(r.stdout)[1]);
    assert.equal(nombre(r.stdout), code === 0 ? 2 : 1, `${libre} Ko libres, code ${code}`);
    if (code !== 0) { refus++; refuse({ status: code, stdout: r.stdout, stderr: r.stderr }, /ne peut pas être lue ou écrite|Fichier inaccessible/); }
  }
  assert(refus >= 4 && refus < 9, `${refus} refus : l'essai ne remplit plus le disque comme prévu`);
  console.log(`ok   disque plein : ${refus} refus clairs sur 9, base intacte et utilisable une fois la place rendue`);
}

function abimee() {
  const base = copie("abimee");
  reussir("commenter", base, DECK, CARTE, "deux");
  reussir("commenter", base, DECK, CARTE, "trois");
  const taille = fs.statSync(base).size;
  for (const [quoi, abimer] of [["texte", () => fs.writeFileSync(base, "n'importe quoi\n".repeat(999))], ["coupée", () => fs.truncateSync(base, taille / 2)]]) {
    abimer();
    const avant = fs.readFileSync(base);
    refuse(lancer("voir", base, DECK), ILLISIBLE);
    refuse(lancer("commenter", base, DECK, CARTE, "x"), ILLISIBLE);
    refuse(lancer("restaurer", base, textes(base).at(-1), "--remplacer"), ILLISIBLE);
    assert(fs.readFileSync(base).equals(avant), `base ${quoi} : modifiée`);
    fs.copyFileSync(modele, base);
  }
  // la marche à suivre de README.md : tout le dossier de côté, puis la dernière sauvegarde
  const cote = path.join(dossier, "de-cote");
  fs.renameSync(path.dirname(base), cote);
  const derniere = textes(path.join(cote, "mtg.db")).at(-1);
  reussir("restaurer", base, derniere);
  assert.equal(compter(base), 2);
  // tout est revenu, images comprises : même texte, donc mêmes empreintes, et mêmes fichiers
  const refait = reussir("sauvegarder", base, path.join(dossier, "refait")).trim();
  assert(fs.readFileSync(refait).equals(fs.readFileSync(derniere)));
  execFileSync("diff", ["-r", path.join(cote, "mtg.db.sauvegardes/images"), path.join(dossier, "refait/images")]);
  assert.equal(fs.readdirSync(path.join(dossier, "refait/images")).length, 1);
  // sauvegarde qui n'est même pas du texte
  const binaire = path.join(dossier, "binaire.jsonl");
  fs.writeFileSync(binaire, crypto.randomBytes(5000));
  refuse(lancer("restaurer", base, binaire, "--remplacer"), /abîmé/);
  assert.equal(compter(base), 2);
  console.log("ok   base abîmée : refus clair, fichier laissé tel quel, base entière refaite depuis la sauvegarde");
}

try {
  preparer();
  await arret();
  await ensemble();
  await dossierPartage();
  disquePlein();
  abimee();
} finally {
  fs.rmSync(dossier, { recursive: true, force: true });
}
