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
const DEMARRAGE = 60_000; // Chrome à froid : plus de 10 s vues sur la machine de la CI
const ici = import.meta.dirname;
const mtg = path.resolve(process.argv[2] ?? "mtg");
const dossier = fs.mkdtempSync(path.join(os.tmpdir(), "mtg-essai-"));
const base = path.join(dossier, "essai.db");
const programmes = [];
const dors = (ms) => new Promise((r) => setTimeout(r, ms));
const lancer = (...a) => execFileSync(mtg, a, { stdio: ["ignore", "ignore", "inherit"] });

/** Redemande jusqu'à une réponse vraie ; sinon s'arrête en disant ce qui n'est pas venu. */
async function attendre(quoi, demande, detail = async () => "", delai = DELAI) {
  for (const fin = Date.now() + delai; Date.now() < fin; await dors(50)) {
    const r = await demande();
    if (r) return r;
  }
  throw new Error(`pas venu en ${delai / 1000} s : ${quoi}${await detail()}`);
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

/** Images des jetons : leur identifiant est obligatoire, donc la page les demande, et le réseau coupé les refuse. */
const image_jeton = (u) => u.startsWith("https://cards.scryfall.io/normal/front/j/e/jeton-");

/** De quoi proposer un deck entier : cent cartes ne tiennent pas dans cartes.jsonl, qui reste lisible. */
function reserve() {
  const modele = JSON.parse(fs.readFileSync(path.join(ici, "cartes.jsonl"), "utf8").split("\n")[1]);
  const carte = (name, type_line, oracle_text, plus = {}) => JSON.stringify({ ...modele, oracle_id: name, name, type_line, oracle_text, collector_number: name, edhrec_rank: 900, ...plus });
  const terrain = (name, lettre) => carte(name, `Basic Land — ${name}`, `({T}: Add {${lettre}}.)`, { mana_cost: "", cmc: 0, color_identity: [lettre] });
  const out = [terrain("Forest", "G"), terrain("Plains", "W"),
    carte("Yavimaya, Cradle of Growth", "Legendary Land", "Each land is a Forest in addition to its other land types.", { mana_cost: "", cmc: 0, color_identity: [], produced_mana: ["G"] }),
    carte("Caverne d'essai", "Land", "As this land enters, choose a creature type.\n{T}: Add {C}.\n{T}: Add one mana of any color. Spend this mana only to cast a creature spell of the chosen type.", { mana_cost: "", cmc: 0, color_identity: [] })];
  for (let i = 0; i < 30; i++) {
    const cmc = 1 + i % 5;
    const cout = { cmc, mana_cost: `{${cmc - 1}}{G}` };
    out.push(carte(`Réserve ours ${i}`, "Creature — Bear", "", cout), carte(`Réserve pioche ${i}`, "Sorcery", "Draw two cards.", cout),
      carte(`Réserve coup ${i}`, "Sorcery", "Destroy target creature.", cout), carte(`Réserve caillou ${i}`, "Artifact", "{T}: Add {G}.", cout));
  }
  return out;
}

function preparer() {
  const cartes = path.join(dossier, "cartes.jsonl.gz");
  fs.writeFileSync(cartes, gzipSync([fs.readFileSync(path.join(ici, "cartes.jsonl"), "utf8").trim(), ...reserve()].join("\n")));
  lancer("cartes", base, cartes);
  const maison = path.join(dossier, "maison.txt");
  fs.writeFileSync(maison, "Nom: Carte maison d'essai\nType: Creature\nTexte:\nVol");
  // un pixel : l'image rangée à côté du fichier est reprise avec la carte
  fs.writeFileSync(path.join(dossier, "maison.png"), Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==", "base64"));
  lancer("carte-maison", base, maison);
  lancer("regler", base, "Essai_Ours", "--nouveau", "--commandant", "Ourse d'essai", "--but", "tribal Bear", "--option", "theme-min 60");
  lancer("importer-liste", base, path.join(ici, "listes"));
}

async function servir() {
  const port = await portLibre();
  const adresse = `http://127.0.0.1:${port}`;
  programmes.push(spawn(mtg, ["web", base, "--port", port, "--pages", path.join(ici, "../web"), "--sortie", path.join(dossier, "sortie")], { stdio: ["ignore", "ignore", "inherit"] }));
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
  const port = await attendre("démarrage de Chrome", () => fs.existsSync(fichier) && fs.readFileSync(fichier, "utf8").split("\n")[0], undefined, DEMARRAGE);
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
    // un refus de ces adresses est attendu, et Chrome l'écrit aussi dans la console
    "Log.entryAdded": ({ entry: e }) => { if (e.level === "error" && !(e.source === "network" && (/\/api\/(saisie|apercu|chaine)$/.test(e.url) || image_jeton(e.url)))) p.soucis.push(`${e.text} ${e.url ?? ""}`); },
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
  await voir("courbe de mana : une barre par valeur, nombres écrits", `[...document.querySelectorAll(".courbe li")].map((x) => x.textContent).join() === "0,1,32,13,4,5,6,7+" && document.querySelector(".courbe figcaption").textContent.endsWith("2,25 en moyenne") && document.querySelectorAll(".courbe .barre")[2].offsetHeight > 50`);
  if (process.env.CAPTURE) fs.writeFileSync(process.env.CAPTURE, Buffer.from((await p.cdp("Page.captureScreenshot")).data, "base64"));
  await clic(".jetons summary");
  await voir("jeton du deck, avec la carte qui le crée", `${present(".jetons summary", "Jetons (1)")} && ${present(".jetons .impression", "TESS 1 ; par Ourse d'essai")}`);
  await clic(".jetons .modifier");
  await voir("fenêtre d'un jeton : ses impressions seulement", `fenetre.open && fenetre.querySelector(".commenter").hidden && fenetre.querySelector(".ne-plus").hidden && document.querySelector("#fenetre .scryfall a").href === "https://scryfall.com/card/tess/1"`);
  await clic("#fenetre .voir");
  await voir("impressions du jeton", `document.querySelectorAll("#fenetre .tirages .carte").length === 2 && !document.querySelector("#fenetre .prendre-ici")`);
  await clic("#fenetre .partout");
  await voir("impression du jeton imposée", `!fenetre.open && document.querySelector(".jetons").open && ${present(".jetons .impression", "TDEU 1 ; imposée")} && document.querySelector(".liste-tts").value.includes("TDEU")`);
  await clic(".jetons .modifier");
  await clic("#fenetre .ne-plus button");
  await voir("jeton rendu au choix du programme", `!fenetre.open && ${absent(".jetons .impression", "imposée")}`);
  await js(`{ const x = document.querySelector(".commandants [name=noms]"); x.value = "Ourse d'essai ; ourse"; x.dispatchEvent(new Event("input")); }`);
  await voir("commandants proposés pendant la frappe, le premier gardé", `[...document.querySelector(".commandants [name=noms]").list.options].map((o) => o.value).join() === "Ourse d'essai ; Ourse d'essai"`);
  await js(`{ const x = document.querySelector(".but"); x.elements.sorte.value = "style"; x.elements.nom.dispatchEvent(new Event("focus")); }`);
  await voir("styles proposés avant toute frappe", `document.querySelector(".but [name=nom]").list.options.length > 30`);
  await clic(".rayon:nth-child(2) .modifier");
  await voir("fenêtre de la carte", `fenetre.open && fenetre.querySelector("h2").textContent === "Ourson d'essai"`);
  await ecrire("#fenetre [name=texte]", "essai <b>gras</b>");
  await clic("#fenetre .commenter form button");
  await voir("commentaire affiché comme du texte", present(".rayon .commentaires li", "essai <b>gras</b>"));
  await clic("#fenetre .cases button", "cœur");
  await voir("choix pris", present("#fenetre .cases button[aria-pressed=true]", "cœur"));
  await ecrire("#fenetre .imposer [name=edition]", "zzz");
  await ecrire("#fenetre .imposer [name=numero]", "1");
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
  await voir("minimum fixé", present(".reglages .etiquette", "Bois d'essai 3"));
  await ecrire(".presentation textarea", "## Essai\n**gras** <i>brut</i>");
  await clic(".presentation form button");
  await voir("présentation mise en forme, HTML affiché comme du texte", `document.querySelector(".presentation .texte strong")?.textContent === "gras" && !document.querySelector(".presentation .texte i")`);

  await clic(".presentation summary");
  await voir("portrait calculé, à l'ouverture du panneau", `${present(".portrait h4", "Portrait calculé")} && ${present(".portrait .note", "texte des cartes")} && document.querySelector(".presentation .texte strong")`);
  await ecrire(".adresse [name=url]", "https://exemple.org/decks/a");
  await clic(".adresse button");
  await voir("lien Moxfield refusé : raison affichée", `etat.textContent.includes("Lien Moxfield attendu")`);
  await ecrire(".adresse [name=url]", "https://moxfield.com/decks/a-1");
  await clic(".adresse button");
  await voir("lien Moxfield en tête du deck", `!document.querySelector(".moxfield").hidden && document.querySelector(".moxfield a").href === "https://moxfield.com/decks/a-1"`);
  await clic(".reglages .etiquette button[aria-label*=Moxfield]");
  await voir("lien Moxfield retiré", `document.querySelector(".moxfield").hidden && ${absent(".reglages .etiquette", "Moxfield")}`);

  for (const o of ["bracket 9", "sans-fonction pioche", "illustration black cat"]) {
    await ecrire(".option [name=option]", o);
    await clic(".option button");
    await voir(`option « ${o} »`, o === "bracket 9" ? `etat.textContent.includes("Option refusée")` : present(".reglages .etiquette", o));
  }

  // --- liste
  await clic(".rayon:nth-child(2) .modifier");
  await clic("#fenetre .voir");
  await voir("toutes les impressions, l'actuelle marquée et sans bouton pour la prendre", `document.querySelectorAll("#fenetre .tirages .carte").length === 2 && document.querySelectorAll("#fenetre .prendre-ici").length === 1 && document.querySelectorAll("#fenetre .partout").length === 2 && !document.querySelector("#fenetre [aria-current] .prendre-ici")`);
  const prise = await js(`document.querySelector("#fenetre .tirages .carte:has(.prendre-ici) .legende").textContent.split(" (")[0]`);
  await clic("#fenetre .prendre-ici");
  await voir("impression prise pour le deck", `!fenetre.open && document.querySelector(".rayon:nth-child(2) .impression").textContent === ${s(prise)}`);
  await clic(".rayon:first-child .modifier");
  await voir("fenêtre suivante sans les images de la carte d'avant", `fenetre.open && !document.querySelector("#fenetre .tirages .carte") && !document.querySelector("#fenetre .voir").hidden`);
  await clic("#fenetre .voir");
  await voir("impressions du commandant", `!!document.querySelector("#fenetre .tirages .carte")`);
  await js("fenetre.close()");
  await clic(".rayon:nth-child(2) .modifier");
  await voir("ligne de la carte dans la fenêtre", `!fenetre.querySelector(".ligne").hidden && fenetre.querySelector(".ligne [name=nombre]").value === "1"`);
  await ecrire("#fenetre .ligne [name=nombre]", "2");
  await clic("#fenetre .ligne form button");
  await voir("nombre changé, exemplaire en trop signalé", `!fenetre.open && ${present(".resume", "14 cartes")} && ${present(".alertes p", "2 exemplaires, 1 au plus")}`);
  await clic(".rayon:nth-child(2) .modifier");
  await voir("fenêtre de la même carte", "fenetre.open");
  await clic("#fenetre .retirer");
  await voir("carte retirée de la liste", `!fenetre.open && ${present(".resume", "12 cartes")} && ${absent(".rayon .titre", "Ourson d'essai")}`);
  await ecrire(".recherche input", "ourson");
  await clic(".recherche button");
  await voir("carte trouvée par son nom", present(".trouvees .titre", "Ourson d'essai"));
  await clic(".trouvees button[aria-label^=Ajouter]");
  await voir("carte ajoutée, recherche refaite sans elle", `${present(".resume", "13 cartes")} && ${present(".rayons .titre", "Ourson d'essai")} && document.querySelector(".recherche input").value === "ourson" && ${present(".trouvees", "Aucune carte de ce nom")}`);
  await ecrire(".recherche input", "");
  await clic(".recherche button");
  await voir("cartes qui vont au deck, sans chercher un nom", `document.querySelectorAll(".trouvees .carte").length === 30 && ${present(".trouvees p", "autres")}`);

  // --- propositions
  await aller("#Essai_Ours/propositions");
  await voir("fonction ignorée", present(".fonctions tbody tr", "ignorée"));
  await voir("propositions calculées", `document.querySelectorAll(".fonctions tbody tr").length > 3 && document.querySelector(".chances").textContent.includes("%")`);
  await voir("terrain imposé, avec la raison", present(".terrains .effet", "imposé : tout deck avec du vert"));
  await voir("commandant jouable à temps", `/Ourse d'essai, au tour \\d+ : \\d+ % d'avoir ses couleurs.*sans compter le ramp/.test(document.querySelector(".chefs").textContent)`);
  await voir("terrains écartés, avec la raison", present(".ecartes li", "Caverne d'essai"));
  await voir("terrain utile proposé avec sa raison", present(".utiles .impression", "type de créature au choix"));
  await voir("autres fonctions comptées", `!document.querySelector(".autres").hidden && document.querySelector(".autres li").textContent === "Protection (1) : Élan d'essai"`);
  await voir("but trop peu servi : des cartes qui le servent", `[...document.querySelectorAll("h4")].some((x) => /^Ajouts possibles : but Bear \\(\\d+ cartes, \\d+ voulues\\)$/.test(x.textContent) && x.parentElement.querySelector(".prendre input"))`);
  await clic(".ajouts .modifier", "");
  await clic("#fenetre .cases button", "ne plus proposer");
  await voir("carte plus proposée", `!${trouver(".ajouts .titre")} || ![...document.querySelectorAll(".ajouts .titre")].some((x) => x.textContent === fenetre.querySelector("h2").textContent)`);

  await clic("#fenetre form[method=dialog] button");
  await voir("nombre de terrains conseillé, avec de quoi l'atteindre", `/^\\d+ terrains, \\d+ conseillés/.test(document.querySelector(".nombre").textContent) && document.querySelectorAll(".manque .prendre").length > 0`);
  await voir("deck trop court : de quoi le compléter", `[...document.querySelectorAll("h4")].some((x) => x.textContent.startsWith("Pour compléter le deck") && x.parentElement.querySelector(".prendre input"))`);
  await voir("rien de coché : bouton inactif", `document.querySelector(".appliquer button").disabled && ${present(".compte", "Rien de coché")}`);
  await clic(".ajouts .prendre input");
  await voir("effet annoncé", `!document.querySelector(".appliquer button").disabled && ${present(".compte", "1 coché ; le deck aura 14 cartes, au lieu de 100, dont 8 terrains")}`);
  const ajoutee = await js(`document.querySelector(".ajouts .titre").textContent`);
  await clic(".appliquer button");
  await voir("proposition appliquée, propositions refaites", `${present(".resume", "14 cartes")} && ${present(".compte", "Rien de coché")} && ![...document.querySelectorAll(".ajouts .titre")].some((x) => x.textContent === ${s(ajoutee)})`);
  await aller("#Essai_Ours");
  await voir("retour aux cartes", present(".journal summary"));
  await clic(".journal summary");
  await voir("journal : choix pris et laissés", `${present(".journal p", `Ajout pris : ${ajoutee}`)} && ${present(".journal p", "Ajout laissé : ")}`);
  await aller("#Essai_Ours/propositions");
  await voir("retour aux propositions", present(".ajouts .prendre"));
  await clic(".ajouts .prendre input");
  // la liste change dans un autre programme, après le calcul affiché
  lancer("changer", base, "Essai_Ours", ajoutee, "--nombre", "0");
  await clic(".appliquer button");
  await voir("liste changée ailleurs : refus, propositions à jour", `etat.textContent.includes("a changé depuis ce calcul") && ${present(".resume", "13 cartes")} && ${present(".compte", "Rien de coché")}`);

  await aller("#Sans_Reglages");
  await voir("image de la carte maison, venue de la base", `[...document.querySelectorAll(".rayons img")].some((x) => { x.scrollIntoView(); return x.src.includes("/api/image?carte=") && x.naturalWidth === 1; })`);

  // --- tous les decks
  await aller("");
  await voir("réglages communs", present(".editions form button"));
  await voir("objectifs : valeurs de départ", `${present(".objectifs li", "Pioche : 10 à 12 (valeur de départ)")}`);
  await ecrire(".objectifs [name=cle]", "pioche");
  await ecrire(".objectifs [name=min]", "8");
  await ecrire(".objectifs [name=max]", "14");
  await clic(".objectifs form button");
  await voir("objectif changé pour tous les decks", present(".objectifs li.etiquette", "Pioche : 8 à 14"));
  await clic(".objectifs li.etiquette button");
  await voir("objectif retiré : valeur de départ", present(".objectifs li", "Pioche : 10 à 12 (valeur de départ)"));
  await voir("objectifs : valeurs de la fonction choisie", `document.querySelector(".objectifs [name=min]").value === "10" && document.querySelector(".objectifs [name=max]").value === "12"`);
  await js(`{ const c = document.querySelector(".nombres [name=cle]"); c.value = "gain-echange"; c.dispatchEvent(new Event("change")); }`);
  await voir("calculs : bornes et aide du réglage choisi", `document.querySelector(".nombres [name=valeur]").value === "0,05" && ${present(".nombres form .note", "De 0 à 5")} && ${present(".nombres form .note", "moins d'échanges")}`);
  await ecrire(".nombres [name=valeur]", "9");
  await clic(".nombres form button");
  await voir("calcul hors des bornes : bornes rappelées", `etat.textContent.includes("de 0 à 5") && ${absent(".nombres li.etiquette")}`);
  await ecrire(".nombres [name=valeur]", "0,25");
  await clic(".nombres form button");
  await voir("calcul réglé pour tous les decks", present(".nombres li.etiquette", "0,25"));
  await clic(".nombres li.etiquette button");
  await voir("calcul retiré : valeur de départ", `${absent(".nombres li.etiquette")} && ${present(".nombres li", "0,05 (valeur de départ)")}`);
  await clic(".chaine button");
  await voir("chaîne : le deck sans commandant est sauté et nommé, les autres faits", `${present(".chaine .resultat p", "Sans_Reglages : Commandant inconnu")} && ${present(".chaine .resultat li", "Essai_Ours : ")}`);
  lancer("regler", base, "Sans_Reglages", "--commandant", "Ourse d'essai");
  await clic(".chaine button");
  await voir("chaîne faite : fichiers et decks comptés", `${absent(".chaine .resultat p", "Deck sauté")} && ${present(".chaine .resultat p", "fichiers écrits")} && ${present(".chaine .resultat li", "Essai_Ours : ")}`);
  await js(`document.querySelector(".chaine select").value = "Essai_Ours"`);
  await clic(".chaine button");
  await voir("chaîne d'un seul deck", `document.querySelectorAll(".chaine .resultat li").length === 1 && ${present(".chaine .resultat p", "0 fichiers écrits")}`);
  if (!fs.existsSync(path.join(dossier, "sortie/Listes/Essai_Ours.txt"))) throw new Error("la chaîne n'a pas écrit la liste");
  await ecrire(".editions [name=code]", "ess");
  await clic(".editions form button");
  await voir("édition ajoutée", present(".editions .etiquette", "ESS"));
  await ecrire(".adresses [name=identite]", "gw");
  await ecrire(".adresses [name=url]", "https://exemple.org/dos.png");
  await clic(".adresses form button");
  await voir("dos de carte réglé par couleurs, dans l'ordre WUBRG", present(".adresses .etiquette", "WG, Dos de carte"));
  await ecrire(".maison textarea", "Nom: Autre maison d'essai\nType: Creature\nTexte:\nVol");
  await clic(".maison form button");
  await voir("carte maison ajoutée", present(".maison .etiquette", "Autre maison d'essai"));
  await clic(".maison .etiquette button[aria-label*='Carte maison']");
  await confirmer(false, ["Carte maison d'essai", "encore citée par : Sans Reglages"]);
  await voir("carte maison gardée", present(".maison .etiquette", "Carte maison d'essai"));
  p.accepter = true;
  await clic(".maison .etiquette button[aria-label*='Carte maison']");
  await confirmer(true, ["Carte maison d'essai"]);
  await voir("carte maison retirée", absent(".maison .etiquette", "Carte maison d'essai"));

  // --- styles
  await aller("#/styles/cartes");
  await voir("critères de style", `document.querySelectorAll(".criteres details").length > 0`);
  const bordure = `[...document.querySelectorAll(".bordure .valeur")].find((x) => x.querySelector(".legende").textContent === "Sans bordure").querySelector("select")`;
  await js(`{ const x = ${bordure}; x.value = "favoriser"; x.dispatchEvent(new Event("change")); }`);
  await voir("style réglé", `${bordure}.classList.contains("propre")`);

  // --- autre nom, puis suppression d'un deck
  await aller("#Sans_Reglages");
  await ecrire(".renommer [name=vers]", "Life's Origin");
  await clic(".renommer button");
  await voir("deck renommé, sa page ouverte", `${present("#decks a", "Life's Origin")} && ${absent("#decks a", "Sans Reglages")} && location.hash === "#Life's%20Origin" && document.querySelector(".renommer [name=vers]")?.value === "Life's Origin"`);
  await ecrire(".renommer [name=vers]", "Sans_Reglages");
  await clic(".renommer button");
  await voir("ancien nom rendu", present("#decks a", "Sans Reglages"));
  await voir("carte absente de la base signalée", present(".alertes p", "Cartes absentes de la base : Carte maison d'essai"));
  p.accepter = false;
  await clic(".supprimer");
  await confirmer(false, ["Sans Reglages", "sauvegarde", "Liste"]);
  await voir("deck gardé", present(".supprimer"));
  p.accepter = true;
  await clic(".supprimer");
  await confirmer(true, ["Sans Reglages"]);
  await voir("deck supprimé, retour à l'accueil", `${absent("#decks a", "Sans Reglages")} && ${present(".editions form button")}`);

  // --- nouveau deck
  await aller("#/nouveau");
  await voir("page d'un nouveau deck", `${present(".demande button")} && ${present(".general a[aria-current]", "Nouveau deck")}`);
  await js(`{ const x = document.querySelector(".demande [name=buts]"); x.value = "style landfall ; tribal be"; x.dispatchEvent(new Event("input")); }`);
  await voir("buts proposés pendant la frappe", `[...document.querySelector(".demande [name=buts]").list.options].some((o) => o.value === "style landfall ; tribal Bear")`);
  await ecrire(".demande [name=buts]", "");
  await ecrire(".demande [name=commandant]", "Ourson d'essai");
  await clic(".demande button");
  await voir("commandant impossible : raison affichée, saisie gardée", `${present(".apercu .erreur", "ne peut pas être un commandant")} && document.querySelector(".demande [name=commandant]").value === "Ourson d'essai"`);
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
  await voir("nouveau deck : liste, commandant et but enregistrés", `${present(".resume", "100 cartes")} && ${present(".rayon .titre", "Ourse d'essai")} && ${present(".reglages .etiquette", "tribal Bear")}`);
  await ecrire(".coller textarea", "1 Ourson d'essai\nTitre");
  await clic(".coller button");
  await confirmer(true, ["Remplacer toute la liste", "Neuf", "sauvegarde"]);
  await voir("liste remplacée, ligne non reprise nommée", `${present(".resume", "2 cartes")} && etat.textContent.includes("Non repris : Titre")`);
  await voir("impression du commandant gardée, la nouvelle liste ne l'ayant pas", `document.querySelector(".rayon:first-child .impression").textContent.startsWith("ESS ")`);
  lancer("changer", base, "Neuf", "Ourse d'essai", "--nombre", "0");
  await aller("#/nouveau");
  await voir("page d'un nouveau deck", present(".coller button", "Enregistrer ce deck"));
  await aller("#Neuf");
  await voir("commandant sans impression", `document.querySelector(".rayon:first-child .impression")?.textContent === ""`);
  await clic(".rayon:first-child .modifier");
  await clic("#fenetre .voir");
  await voir("commandant absent de la liste : impression à prendre", present("#fenetre .prendre-ici"));
  await clic("#fenetre .prendre-ici");
  await voir("commandant entré dans la liste, compté une fois", `!fenetre.open && ${present(".resume", "2 cartes")} && document.querySelector(".rayon:first-child .impression").textContent === "ESS 1"`);
  await ecrire(".commandants [name=noms]", "");
  await clic(".commandants button");
  await voir("plus de commandant : sa carte sort de la liste, et la page le dit", `etat.textContent.includes("Ourse d'essai n'est plus commandant") && ${absent(".rayon .titre", "Ourse d'essai")}`);
  await aller("#/nouveau");
  await voir("retour à la page d'un nouveau deck", present(".coller button", "Enregistrer ce deck"));
  await ecrire(".coller [name=deck]", "Colle");
  await ecrire(".coller textarea", "2 Élan d'essai\nTitre");
  await clic(".coller button");
  await voir("deck créé depuis une liste collée", `${present(".resume", "2 cartes")} && ${present(".nom", "Colle")} && etat.textContent.includes("Non repris : Titre")`);

  // --- Tabletop Simulator
  await aller("#Essai_Ours");
  await voir("liste du jeu : commandant à part, playmat manquant annoncé", `document.querySelector(".liste-tts")?.value.startsWith("Commander\\n1 Ourse d'essai") && document.querySelector(".copier-playmat").hidden && ${present(".manque", "playmat")}`);
  await ecrire(".adresse [name=sorte]", "playmat");
  await ecrire(".adresse [name=url]", "https://exemple.org/tapis.png");
  await clic(".adresse button");
  await voir("playmat enregistré", `document.querySelector(".copier-playmat")?.hidden === false`);
  await clic(".copier-playmat");
  await voir("commande du playmat copiée", `etat.textContent.includes("copiée") && navigator.clipboard.readText().then((t) => t === "playmat https://exemple.org/tapis.png")`);
  await clic(".copier-liste");
  await voir("liste du jeu copiée", `navigator.clipboard.readText().then((t) => t === document.querySelector(".liste-tts").value)`);

  const dehors = p.requetes.filter((u) => new URL(u).origin !== adresse && !image_jeton(u));
  if (dehors.length) throw new Error(`requêtes hors de ${adresse} : ${dehors.map((u) => u.slice(0, 200)).join(", ")}`);
  if (p.soucis.length) throw new Error(`erreurs dans la console :\n${p.soucis.join("\n")}`);
  console.log(`${p.requetes.length} requêtes, toutes vers ${adresse} ; aucune erreur de console`);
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
