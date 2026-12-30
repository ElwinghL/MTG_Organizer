"use strict";

const page = document.getElementById("page");
const nav = document.getElementById("decks");
let donnees = null; // liste des decks, demandée une fois par ouverture de page
let demande = 0; // une réponse en retard ne remplace pas le deck choisi après elle

const lisible = (nom) => nom.replaceAll("_", " ");

function el(balise, texte, classe) {
  const e = document.createElement(balise);
  if (texte !== undefined) e.textContent = texte;
  if (classe) e.className = classe;
  return e;
}

function copie(id) {
  return document.getElementById(id).content.firstElementChild.cloneNode(true);
}

async function lire(adresse) {
  let r;
  try {
    r = await fetch(adresse);
  } catch {
    throw new Error("Le programme ne répond plus. Relance « mtg web », puis recharge la page.");
  }
  const d = await r.json();
  if (!r.ok) throw new Error(d.message);
  return d;
}

function adresseImage(id) {
  return `https://cards.scryfall.io/normal/front/${id[0]}/${id[1]}/${id}.jpg`;
}

function carte(c) {
  const li = copie("modele-carte");
  li.querySelector(".sans-image").textContent = c.nom;
  if (c.image) {
    const img = el("img");
    img.referrerPolicy = "no-referrer";
    img.loading = "lazy";
    img.alt = ""; // le nom est écrit juste dessous
    img.addEventListener("error", () => img.remove()); // le nom reste visible à sa place
    img.src = adresseImage(c.image);
    li.querySelector(".image").append(img);
  }
  li.querySelector(".qte").textContent = `${c.qte} ×`;
  li.querySelector(".titre").textContent = c.nom;
  li.querySelector(".impression").textContent = `${c.edition.toUpperCase()} ${c.numero}`.trim();
  li.querySelector(".commentaires").append(...c.commentaires.map((t) => el("li", t)));
  return li;
}

/** Texte avec ses **passages en gras** ; un lien [[Obsidian]] garde son nom seul. */
function gras(texte, balise) {
  const e = el(balise);
  texte.replace(/\[\[(?:[^\]|]*\|)?([^\]]*)\]\]/g, "$1").split("**").forEach((t, i) => e.append(i % 2 ? el("strong", t) : t));
  return e;
}

/** Titres, listes à tirets et paragraphes : ce que les présentations utilisent. Le reste s'affiche tel quel. */
function markdown(texte) {
  const out = [];
  let ouvert = null; // liste ou paragraphe que la ligne suivante peut prolonger
  for (const ligne of texte.split("\n")) {
    const l = ligne.trim();
    if (!l) ouvert = null;
    else if (/^#+ /.test(l)) { out.push(gras(l.replace(/^#+ /, ""), "h4")); ouvert = null; }
    else if (l.startsWith("- ")) {
      if (ouvert?.tagName !== "UL") out.push(ouvert = el("ul"));
      ouvert.append(gras(l.slice(2), "li"));
    } else if (ouvert) (ouvert.tagName === "UL" ? ouvert.lastElementChild : ouvert).append(" ", ...gras(l, "span").childNodes);
    else out.push(ouvert = gras(l, "p"));
  }
  return out;
}

const CHOIX = {
  "coeur": "Cartes du cœur, jamais retirées",
  "suggestion-bannie": "Cartes à ne plus proposer",
  "terrain-banni": "Terrains bannis",
  "terrain-exclu": "Terrains à ne pas proposer",
  "terrain-libre": "Terrains spéciaux qui peuvent être échangés",
};

const ORDRE = ["Commandant", "Créatures", "Planeswalkers", "Éphémères", "Rituels", "Artefacts", "Enchantements", "Autres", "Terrains", "Inconnues"];

function rayons(cartes) {
  const par = Map.groupBy(cartes, (c) => c.rayon);
  return ORDRE.filter((r) => par.has(r)).map((r) => {
    const s = copie("modele-rayon");
    const n = par.get(r).reduce((t, c) => t + c.qte, 0);
    s.querySelector("h3").textContent = r === "Commandant" ? r : `${r} (${n})`;
    s.querySelector("ul").append(...par.get(r).map(carte));
    return s;
  });
}

function reglages(d) {
  const lignes = [
    ["Buts", d.buts.join(", ")],
    ["Options", d.options.join(", ")],
    ["Minimums de terrains", d.planchers.map((p) => `${p.terrain} ${p.minimum}`).join(", ")],
    ...d.choix.map((c) => [CHOIX[c.sorte] ?? c.sorte, c.cartes.join(" ; ")]),
  ];
  return lignes.filter(([, v]) => v).flatMap(([t, v]) => [el("dt", t), el("dd", v)]);
}

function alertes(d) {
  const out = [];
  if (!d.liste) out.push("Ce deck a des réglages, mais aucune liste dans le dossier.");
  else if (d.total !== 100) out.push(`${d.total} cartes, commandant compris : un deck Commander en a 100.`);
  if (d.inconnues.length) out.push(`Cartes absentes de la base : ${d.inconnues.join(", ")}.`);
  if (d.ignorees.length) out.push(`Lignes de la liste non prises en compte : ${d.ignorees.join(" ; ")}.`);
  if (!donnees.images) out.push("Images absentes de la base : lance « mtg telecharger » pour les obtenir.");
  return out.map((t) => el("p", t));
}

function montrer(section, enfants) {
  section.hidden = enfants.length === 0;
  section.lastElementChild.append(...enfants);
}

function deck(d) {
  const a = copie("modele-deck");
  a.querySelector(".nom").textContent = lisible(d.nom);
  a.querySelector(".resume").textContent = d.liste ? `${d.total} cartes, commandant compris` : "Aucune liste";
  a.querySelector(".alertes").append(...alertes(d));
  montrer(a.querySelector(".presentation"), markdown(d.presentation));
  montrer(a.querySelector(".reglages"), reglages(d));
  a.querySelector(".rayons").append(...rayons(d.cartes));
  montrer(a.querySelector(".remarques"), d.remarques.map((r) => el("li", `${r.carte} : ${r.texte}`)));
  return a;
}

function menu(choisi) {
  nav.replaceChildren(...donnees.decks.map((d) => {
    const a = el("a", lisible(d.nom));
    a.href = `#${encodeURIComponent(d.nom)}`;
    if (d.nom === choisi) a.setAttribute("aria-current", "page");
    return a;
  }));
}

function accueil() {
  if (donnees.decks.length === 0) return [el("p", "Aucun deck : ajoute une liste .txt dans le dossier donné à « mtg web ».")];
  return [el("p", "Choisis un deck pour voir ses cartes, ses réglages et ses commentaires.")];
}

async function afficher() {
  const moi = ++demande;
  try {
    donnees ??= await lire("/api/decks");
    const nom = decodeURIComponent(location.hash.slice(1));
    menu(nom);
    if (nom) page.replaceChildren(el("p", "Chargement..."));
    const contenu = nom ? [deck(await lire(`/api/deck?nom=${encodeURIComponent(nom)}`))] : accueil();
    if (moi !== demande) return;
    document.title = nom ? `${lisible(nom)} - MTG Organizer` : "MTG Organizer";
    page.replaceChildren(...contenu);
    window.scrollTo(0, 0);
    if (nom) page.focus({ preventScroll: true });
  } catch (e) {
    if (moi === demande) page.replaceChildren(el("p", e.message));
  }
}

window.addEventListener("hashchange", afficher);
afficher();
