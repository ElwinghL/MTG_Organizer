// Essai de la page dans un vrai Chrome, sur une petite base inventée. Rien à installer : Node 22 et Chrome suffisent.
// Usage, depuis blood/ : node web_essai/essai.mjs <programme mtg>   (Node 20 : ajouter --experimental-websocket)
// CHROME=<programme> choisit le navigateur.
import { execFileSync, spawn } from "node:child_process";
import fs from "node:fs";
import net from "node:net";
import os from "node:os";
import path from "node:path";
import { gzipSync } from "node:zlib";

const DELAI = 10_000; // par état attendu
const ici = import.meta.dirname;
const mtg = path.resolve(process.argv[2] ?? "mtg");
const dossier = fs.mkdtempSync(path.join(os.tmpdir(), "mtg-essai-"));
const listes = path.join(dossier, "listes");
const base = path.join(dossier, "essai.db");
const programmes = [];
const dors = (ms) => new Promise((r) => setTimeout(r, ms));
const lancer = (...a) => execFileSync(mtg, a, { stdio: ["ignore", "ignore", "inherit"] });

/** Redemande jusqu'à une réponse vraie ; sinon s'arrête en disant ce qui n'est pas venu. */
async function attendre(quoi, demande, detail = async () => "") {
  for (const fin = Date.now() + DELAI; Date.now() < fin; await dors(50)) {
    const r = await demande();
    if (r) return r;
  }
  throw new Error(`pas venu en ${DELAI / 1000} s : ${quoi}${await detail()}`);
}

function chrome() {
  const noms = process.env.CHROME ? [process.env.CHROME] : ["google-chrome", "chromium"];
  for (const nom of noms) {
    try {
      console.log("navigateur :", execFileSync(nom, ["--version"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim());
      return nom;
    } catch (e) {
      if (e.code !== "ENOENT") throw e;
    }
  }
  throw new Error(`navigateur introuvable : ${noms.join(", ")}. Le donner par CHROME=<programme>.`);
}

function portLibre() {
  return new Promise((r) => {
    const s = net.createServer().listen(0, "127.0.0.1", () => { const { port } = s.address(); s.close(() => r(port)); });
  });
}

/** De quoi proposer un deck entier : cent cartes ne tiennent pas dans cartes.jsonl, qui reste lisible. */
function reserve() {
  const modele = JSON.parse(fs.readFileSync(path.join(ici, "cartes.jsonl"), "utf8").split("\n")[1]);
  const carte = (name, type_line, oracle_text, plus = {}) => JSON.stringify({ ...modele, oracle_id: name, name, type_line, oracle_text, collector_number: name, edhrec_rank: 900, ...plus });
  const terrain = (name, lettre) => carte(name, `Basic Land — ${name}`, `({T}: Add {${lettre}}.)`, { mana_cost: "", cmc: 0, color_identity: [lettre] });
  const out = [terrain("Forest", "G"), terrain("Plains", "W")];
  for (let i = 0; i < 30; i++) {
    const cmc = 1 + i % 5;
    const cout = { cmc, mana_cost: `{${cmc - 1}}{G}` };
    out.push(carte(`Réserve ours ${i}`, "Creature — Bear", "", cout), carte(`Réserve pioche ${i}`, "Sorcery", "Draw two cards.", cout),
      carte(`Réserve coup ${i}`, "Sorcery", "Destroy target creature.", cout), carte(`Réserve caillou ${i}`, "Artifact", "{T}: Add {G}.", cout));
  }
  return out;
}

function preparer() {
  fs.cpSync(path.join(ici, "listes"), listes, { recursive: true });
  fs.writeFileSync(path.join(listes, "Latin.txt"), Buffer.from("1 Élan d'essai\n", "latin1"));
  const cartes = path.join(dossier, "cartes.jsonl.gz");
  fs.writeFileSync(cartes, gzipSync([fs.readFileSync(path.join(ici, "cartes.jsonl"), "utf8").trim(), ...reserve()].join("\n")));
  lancer("cartes", base, cartes);
  lancer("regler", base, "Essai_Ours", "--nouveau", "--commandant", "Ourse d'essai", "--but", "tribal Bear");
}

async function servir() {
  const port = await portLibre();
  const adresse = `http://127.0.0.1:${port}`;
  programmes.push(spawn(mtg, ["web", base, listes, "--port", port, "--pages", path.join(ici, "../web")], { stdio: ["ignore", "ignore", "inherit"] }));
  await attendre("réponse de « mtg web »", () => fetch(adresse).then((r) => r.ok, () => false));
  return adresse;
}

/** Chrome piloté par son protocole DevTools. */
async function ouvrir() {
  const profil = path.join(dossier, "profil");
  // la règle de noms coupe tout le réseau, adresses IP comprises, sauf ce PC
  programmes.push(spawn(chrome(), ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profil}`, "--no-first-run",
    "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1", "--window-size=1200,1400", "about:blank"], { stdio: "ignore" }));
  const fichier = path.join(profil, "DevToolsActivePort");
  const port = await attendre("démarrage de Chrome", () => fs.existsSync(fichier) && fs.readFileSync(fichier, "utf8").split("\n")[0]);
  const onglet = await attendre("onglet de Chrome", async () => (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((x) => x.type === "page"));
  const ws = new WebSocket(onglet.webSocketDebuggerUrl);
  await new Promise((r, non) => { ws.onopen = r; ws.onerror = () => non(new Error("Chrome refuse la connexion DevTools")); });

  const p = { requetes: [], soucis: [], message: "", accepter: false };
  const reponses = new Map();
  let n = 0;
  p.cdp = (method, params = {}) => new Promise((r, non) => {
    const id = ++n;
    const delai = setTimeout(() => non(new Error(`Chrome n'a pas répondu en ${DELAI / 1000} s : ${method}`)), DELAI);
    reponses.set(id, (d) => { clearTimeout(delai); d.error ? non(new Error(`${method} : ${d.error.message}`)) : r(d.result); });
    ws.send(JSON.stringify({ id, method, params }));
  });
  const evenements = {
    "Network.requestWillBeSent": (d) => p.requetes.push(d.request.url),
    "Runtime.exceptionThrown": (d) => p.soucis.push(d.exceptionDetails.exception?.description ?? d.exceptionDetails.text),
    // un refus de ces deux adresses est attendu, et Chrome l'écrit aussi dans la console
    "Log.entryAdded": ({ entry: e }) => { if (e.level === "error" && !(e.source === "network" && /\/api\/(saisie|apercu)$/.test(e.url))) p.soucis.push(`${e.text} ${e.url ?? ""}`); },
    "Page.javascriptDialogOpening": (d) => { p.message = d.message; p.cdp("Page.handleJavaScriptDialog", { accept: p.accepter }).catch((e) => p.soucis.push(e.message)); },
  };
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id) reponses.get(d.id)(d);
    else evenements[d.method]?.(d.params);
  };
  for (const x of ["Runtime", "Log", "Page", "Network"]) await p.cdp(`${x}.enable`);
  return p;
}

async function essayer(adresse, p) {
  const { frameId } = (await p.cdp("Page.getFrameTree")).frameTree.frame;
  // 192.0.2.1 : adresse réservée aux exemples ; sans le blocage, l'erreur serait un délai dépassé
  for (const dehors of ["http://exemple.org/", "http://192.0.2.1/"]) {
    const { errorText } = await p.cdp("Page.navigate", { url: dehors, frameId });
    if (errorText !== "net::ERR_NAME_NOT_RESOLVED") throw new Error(`réseau non bloqué : ${dehors} donne ${errorText}`);
  }
  const js = async (expression) => {
    const r = await p.cdp("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(`${expression}\n${r.exceptionDetails.exception?.description ?? r.exceptionDetails.text}`);
    return r.result.value;
  };
  // la page d'erreur de Chrome charge ses propres images : la quitter avant de compter
  await p.cdp("Page.navigate", { url: "about:blank" });
  await attendre("page vide", () => js(`location.href === "about:blank" && document.readyState === "complete"`));
  p.requetes.length = p.soucis.length = 0;

  const s = JSON.stringify;
  const etat = () => js(`" | message de la page : " + (etat.textContent || fenetre.querySelector(".erreur").textContent || "aucun")`);
  const voir = async (quoi, e) => { await attendre(quoi, () => js(e), etat); console.log("ok  ", quoi); };
  const trouver = (ou, texte = "") => `[...document.querySelectorAll(${s(ou)})].find((x) => x.textContent.includes(${s(texte)}))`;
  // après la réponse à evaluate : un confirm() ouvert pendant l'appel le bloquerait
  const clic = (ou, texte) => js(`{ const b = ${trouver(ou, texte)}; if (!b) throw new Error("absent"); setTimeout(() => b.click()); }`);
  const ecrire = (ou, v) => js(`document.querySelector(${s(ou)}).value = ${s(v)}`);
  const aller = (d) => js(`location.hash = ${s(d)}`);
  const present = (ou, texte) => `!!${trouver(ou, texte)}`;
  const absent = (ou, texte) => `!${trouver(ou, texte)}`;
  const confirmer = async (accepter, mots) => {
    await attendre(`confirmation avec « ${mots.join(" », « ")} »`, () => mots.every((m) => p.message.includes(m)), async () => ` | reçu : ${p.message}`);
    p.message = "";
    console.log("ok  ", accepter ? "confirmation acceptée" : "confirmation refusée");
  };

  // --- un deck
  await p.cdp("Page.navigate", { url: `${adresse}/#Essai_Ours` });
  await voir("deck affiché, 13 cartes", `document.querySelector(".resume")?.textContent.startsWith("13 cartes")`);
  await voir("rayons dans l'ordre", `[...document.querySelectorAll(".rayon h3")].map((x) => x.textContent).join() === "Commandant,Créatures (2),Rituels (1),Artefacts (1),Terrains (8)"`);
  await clic(".rayon:nth-child(2) .modifier");
  await voir("fenêtre de la carte", `fenetre.open && fenetre.querySelector("h2").textContent === "Ourson d'essai"`);
  await ecrire("#fenetre [name=texte]", "essai <b>gras</b>");
  await clic("#fenetre .commenter form button");
  await voir("commentaire affiché comme du texte", present(".rayon .commentaires li", "essai <b>gras</b>"));
  await clic("#fenetre .cases button", "cœur");
  await voir("choix pris", present("#fenetre .cases button[aria-pressed=true]", "cœur"));
  await ecrire("#fenetre [name=edition]", "zzz");
  await ecrire("#fenetre [name=numero]", "1");
  await clic("#fenetre .imposer button");
  await voir("impression inconnue : raison affichée, fenêtre ouverte", `fenetre.open && fenetre.querySelector(".erreur").textContent.includes("n'a pas d'impression")`);
  await clic("#fenetre .etiquette button");
  await voir("commentaire retiré", absent(".commentaires li"));
  await clic("#fenetre form[method=dialog] button");
  await voir("fenêtre fermée", "!fenetre.open");
  await ecrire(".option input", "nimporte");
  await clic(".option button");
  await voir("option refusée : raison affichée, saisie gardée", `etat.textContent.includes("Option refusée") && document.querySelector(".option input").value === "nimporte"`);
  await ecrire(".plancher [name=terrain]", "Bois d'essai");
  await ecrire(".plancher [name=minimum]", "3");
  await clic(".plancher button");
  await voir("minimum fixé", present(".reglages .etiquette", "bois d'essai 3"));
  await ecrire(".presentation textarea", "## Essai\n**gras** <i>brut</i>");
  await clic(".presentation form button");
  await voir("présentation mise en forme, HTML affiché comme du texte", `document.querySelector(".presentation .texte strong")?.textContent === "gras" && !document.querySelector(".presentation .texte i")`);

  await ecrire(".adresse [name=url]", "https://exemple.org/decks/a");
  await clic(".adresse button");
  await voir("lien Moxfield refusé : raison affichée", `etat.textContent.includes("Lien Moxfield attendu")`);
  await ecrire(".adresse [name=url]", "https://moxfield.com/decks/a-1");
  await clic(".adresse button");
  await voir("lien Moxfield en tête du deck", `!document.querySelector(".moxfield").hidden && document.querySelector(".moxfield a").href === "https://moxfield.com/decks/a-1"`);
  await clic(".reglages .etiquette button[aria-label*=Moxfield]");
  await voir("lien Moxfield retiré", `document.querySelector(".moxfield").hidden && ${absent(".reglages .etiquette", "Moxfield")}`);

  // --- propositions
  await aller("#Essai_Ours/propositions");
  await voir("propositions calculées", `document.querySelectorAll(".fonctions tbody tr").length > 3 && document.querySelector(".chances").textContent.includes("%")`);
  await clic(".ajouts .modifier", "");
  await clic("#fenetre .cases button", "ne plus proposer");
  await voir("carte plus proposée", `!${trouver(".ajouts .titre")} || ![...document.querySelectorAll(".ajouts .titre")].some((x) => x.textContent === fenetre.querySelector("h2").textContent)`);

  // --- tous les decks
  await aller("");
  await voir("réglages communs, et liste mal encodée nommée", `${present(".editions form button")} && !document.querySelector(".illisibles").hidden && ${present(".illisibles", "Latin")}`);
  await ecrire(".editions [name=code]", "ess");
  await clic(".editions form button");
  await voir("édition ajoutée", present(".editions .etiquette", "ESS"));
  await ecrire(".adresses [name=identite]", "gw");
  await ecrire(".adresses [name=url]", "https://exemple.org/dos.png");
  await clic(".adresses form button");
  await voir("dos de carte réglé par couleurs, dans l'ordre WUBRG", present(".adresses .etiquette", "WG, Dos de carte"));
  await ecrire(".maison textarea", "Nom: Carte maison d'essai\nType: Creature\nTexte:\nVol");
  await clic(".maison form button");
  await voir("carte maison ajoutée", present(".maison .etiquette", "Carte maison d'essai"));
  await clic(".maison .etiquette button");
  await confirmer(false, ["Carte maison d'essai", "encore citée par : Sans Reglages"]);
  await voir("carte maison gardée", present(".maison .etiquette", "Carte maison d'essai"));
  p.accepter = true;
  await clic(".maison .etiquette button");
  await confirmer(true, ["Carte maison d'essai"]);
  await voir("carte maison retirée", absent(".maison .etiquette"));

  // --- styles
  await aller("#/styles/cartes");
  await voir("critères de style", `document.querySelectorAll(".criteres details").length > 0`);
  const bordure = `[...document.querySelectorAll(".bordure .valeur")].find((x) => x.querySelector(".legende").textContent === "Sans bordure").querySelector("select")`;
  await js(`{ const x = ${bordure}; x.value = "favoriser"; x.dispatchEvent(new Event("change")); }`);
  await voir("style réglé", `${bordure}.classList.contains("propre")`);

  // --- création et suppression d'un deck
  await aller("#Sans_Reglages");
  await voir("carte absente de la base signalée", present(".alertes p", "Cartes absentes de la base : Carte maison d'essai"));
  await clic(".alertes button");
  await voir("réglages créés", present(".supprimer"));
  p.accepter = false;
  await clic(".supprimer");
  await confirmer(false, ["Sans Reglages", "sauvegarde", "liste .txt reste"]);
  await voir("deck gardé", present(".supprimer"));
  p.accepter = true;
  await clic(".supprimer");
  await confirmer(true, ["Sans Reglages"]);
  await voir("deck supprimé, liste toujours affichée", `${present(".alertes button", "Créer ses réglages")} && ${present(".rayon .titre", "Ourson d'essai")}`);

  // --- nouveau deck
  await aller("#/nouveau");
  await voir("page d'un nouveau deck", `${present(".demande button")} && ${present(".general a[aria-current]", "Nouveau deck")}`);
  await ecrire(".demande [name=commandant]", "Ourson d'essai");
  await clic(".demande button");
  await voir("commandant impossible : raison affichée, saisie gardée", `etat.textContent.includes("ne peut pas être un commandant") && document.querySelector(".demande [name=commandant]").value === "Ourson d'essai"`);
  await ecrire(".demande [name=commandant]", "Ourse d'essai");
  await ecrire(".demande [name=description]", "bidule");
  await clic(".demande button");
  await voir("aucun but compris : mots signalés, pas de deck", `${present(".compris li", "Mots sans but connu : bidule")} && ${absent(".creer")}`);
  await ecrire(".demande [name=description]", "des bears & <i>bidule</i>");
  await clic(".demande button");
  await voir("deck proposé, 100 cartes", `document.querySelector(".liste")?.value.trim().split("\\n").reduce((n, l) => n + parseInt(l), 0) === 100 && ${present(".compris li", "« bears » : type de créature Bear")}`);
  const liste = await js(`document.querySelector(".liste").value`);
  await p.cdp("Browser.grantPermissions", { origin: adresse, permissions: ["clipboardReadWrite", "clipboardSanitizedWrite"] });
  await p.cdp("Page.bringToFront");
  await clic(".copier");
  await voir("liste copiée", `etat.textContent === "Liste copiée." && navigator.clipboard.readText().then((t) => t === ${s(liste)})`);
  await ecrire(".creer [name=nom]", "Essai_Ours");
  await clic(".creer button");
  await voir("nom déjà pris : raison affichée, aperçu gardé", `etat.textContent.includes("existe déjà") && !document.querySelector(".creer").hidden`);
  await ecrire(".creer [name=nom]", "Neuf");
  await clic(".creer button");
  await voir("deck créé, liste toujours là", `!document.querySelector(".cree").hidden && document.querySelector(".creer").hidden && document.querySelector(".liste").value === ${s(liste)} && ${present("#decks a", "Neuf")}`);
  await clic(".cree a");
  await voir("nouveau deck : commandant et but enregistrés", `${present(".rayon .titre", "Ourse d'essai")} && ${present(".reglages .etiquette", "tribal Bear")}`);
  if (fs.existsSync(path.join(listes, "Neuf.txt"))) throw new Error("la page a écrit une liste");

  const dehors = p.requetes.filter((u) => new URL(u).origin !== adresse);
  if (dehors.length) throw new Error(`requêtes hors de ${adresse} : ${dehors.map((u) => u.slice(0, 200)).join(", ")}`);
  if (p.soucis.length) throw new Error(`erreurs dans la console :\n${p.soucis.join("\n")}`);
  for (const f of fs.readdirSync(path.join(ici, "listes"))) {
    if (!fs.readFileSync(path.join(ici, "listes", f)).equals(fs.readFileSync(path.join(listes, f)))) throw new Error(`liste modifiée : ${f}`);
  }
  console.log(`${p.requetes.length} requêtes, toutes vers ${adresse} ; aucune erreur de console ; listes inchangées`);
}

async function ranger() {
  await Promise.all(programmes.map((p) => new Promise((r) => { if (p.exitCode !== null || !p.pid) return r(); p.once("exit", r); p.kill(); })));
  // des processus de Chrome lui survivent un instant et écrivent encore dans le profil
  await attendre("effacement du dossier temporaire", () => {
    try {
      fs.rmSync(dossier, { recursive: true, force: true });
      return true;
    } catch (e) {
      if (e.code !== "ENOTEMPTY") throw e;
      return false;
    }
  });
}

// Ctrl+C ou limite de temps de la CI : `finally` ne passerait pas
for (const signal of ["SIGINT", "SIGTERM"]) process.once(signal, async () => { await ranger(); process.exit(1); });

if (!globalThis.WebSocket) throw new Error("Il faut Node 22, ou Node 20 avec --experimental-websocket.");
try {
  preparer();
  const adresse = await servir();
  await essayer(adresse, await ouvrir());
} catch (e) {
  console.error(`RATÉ : ${e.message}`);
  process.exitCode = 1;
} finally {
  await ranger();
}
process.exit();
