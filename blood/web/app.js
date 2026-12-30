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
  li.querySelector(".qte").textContent = c.qte ? `${c.qte} ×` : "";
  li.querySelector(".titre").textContent = c.nom;
  li.querySelector(".impression").textContent = `${c.edition.toUpperCase()} ${c.numero}`.trim();
  li.querySelector(".commentaires").append(...(c.commentaires ?? []).map((t) => el("li", t)));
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

function vueCartes(d) {
  const a = copie("modele-cartes");
  a.querySelector(".alertes").append(...alertes(d));
  montrer(a.querySelector(".presentation"), markdown(d.presentation));
  montrer(a.querySelector(".reglages"), reglages(d));
  a.querySelector(".rayons").append(...rayons(d.cartes));
  montrer(a.querySelector(".remarques"), d.remarques.map((r) => el("li", `${r.carte} : ${r.texte}`)));
  return a;
}

const nombre = (x, chiffres = 1) => x.toLocaleString("fr", { maximumFractionDigits: chiffres });
const pourcent = (x, chiffres = 1) => `${nombre(x * 100, chiffres)} %`;

/** Carte d'avant, si elle est utile à montrer, carte d'après, et effet du changement. */
function echange(avant, apres, effet) {
  const li = copie("modele-echange");
  li.querySelector(".cartes").append(...[avant, apres].filter(Boolean).map(carte));
  li.querySelector(".effet").textContent = effet;
  return li;
}

function effetTerrain(e) {
  const points = nombre(e.gain * 100);
  // zéro ou une perte : l'intérêt est ailleurs, terrain banni ou plus rapide
  const notes = [`${e.gain >= 0.0005 ? "+" : ""}${points === "-0" ? "0" : points} point`];
  if (e.banni) notes.push("le terrain retiré est banni");
  if (e.plus_rapide) notes.push("arrive plus souvent dégagé");
  if (e.type_perdu) notes.push("attention, perd un type cherché par le deck");
  return notes.join(" ; ");
}

function avis(f) {
  if (f.n < f.min) return `manque ${f.min - f.n}`;
  if (f.n > f.max) return `${f.n - f.max} de trop`;
  return "bien";
}

function fonction(f) {
  const tr = el("tr");
  const nom = el("th", f.nom);
  nom.scope = "row";
  nom.title = f.cartes.join(", ");
  tr.append(nom, el("td", f.n), el("td", `${f.min} à ${f.max}`), el("td", avis(f), f.n < f.min || f.n > f.max ? "ecart" : ""), el("td", `${pourcent(f.chance, 0)} au tour ${f.tour}`));
  return tr;
}

function proposition(p) {
  const li = carte(p.carte);
  const themes = p.themes.length ? ` ; thème : ${p.themes.join(", ")}` : "";
  li.querySelector(".impression").textContent = p.fonctions.join(", ") + themes;
  return li;
}

function propositions(titre, liste) {
  if (!liste.length) return [];
  const s = copie("modele-rayon");
  s.querySelector("h3").replaceWith(el("h4", titre));
  s.querySelector("ul").append(...liste.map(proposition));
  return [s];
}

const pareille = (h) => h.avant.edition === h.apres.edition && h.avant.numero === h.apres.numero;

function impression(h) {
  // sans impression dans la liste (cas du commandant), l'image d'avant serait inventée
  const etat = pareille(h) ? "gardée" : h.avant.edition ? "" : "aucune impression dans la liste";
  return echange(pareille(h) || !h.avant.edition ? null : h.avant, h.apres, [etat, h.raison].filter(Boolean).join(" ; "));
}

function vuePropositions(k) {
  const a = copie("modele-propositions");
  const t = k.terrains;
  a.querySelector(".chances").textContent = t.echanges.length
    ? `Chance d'avoir les bonnes couleurs à temps : ${pourcent(t.avant)} aujourd'hui, ${pourcent(t.apres)} avec ces échanges.`
    : `Chance d'avoir les bonnes couleurs à temps : ${pourcent(t.avant)}. Aucun échange utile.`;
  a.querySelector(".terrains .echanges").append(...t.echanges.map((e) => echange(e.retire, e.ajoute, effetTerrain(e))));
  a.querySelector(".couleurs").textContent = `Terrains par couleur : ${t.couleurs.map((c) => `${c.nom} ${c.avant === c.apres ? c.avant : `${c.avant} → ${c.apres}`}`).join(", ")}.`;

  a.querySelector("tbody").append(...k.fonctions.map(fonction));
  a.querySelector(".plan").textContent = [`${k.plan} cartes sans ces fonctions, pour le plan du deck`, ...k.themes.map((x) => `thème ${x.nom} : ${x.n} cartes`)].join(" ; ") + ".";
  a.querySelector(".ajouts").append(
    ...k.fonctions.flatMap((f) => propositions(`Ajouts possibles : ${f.nom}`, f.ajouts)),
    ...propositions("Retraits possibles : fonctions en excès", k.retraits),
  );

  const changees = k.changements.filter((h) => !pareille(h)).length;
  a.querySelector(".bilan").textContent = `Impressions à changer : ${changees} ; à garder : ${k.gardees}. Éditions du résultat : ${k.editions.map((e) => `${e.nom.toUpperCase()} ${e.n}`).join(", ")}.`;
  a.querySelector(".impressions .echanges").append(...k.changements.map(impression));
  return a;
}

function deck(d, vue) {
  const a = copie("modele-deck");
  a.querySelector(".nom").textContent = lisible(d.nom);
  a.querySelector(".resume").textContent = d.liste ? `${d.total} cartes, commandant compris` : "Aucune liste";
  for (const [v, suite] of [["cartes", ""], ["propositions", "/propositions"]]) {
    const lien = a.querySelector(`.vue-${v}`);
    lien.href = `#${encodeURIComponent(d.nom)}${suite}`;
    if (v === vue) lien.setAttribute("aria-current", "page");
  }
  return a;
}

async function chargerDeck(nom, vue) {
  const d = await lire(`/api/deck?nom=${encodeURIComponent(nom)}`);
  const a = deck(d, vue);
  let contenu;
  if (vue === "propositions") {
    // un refus (carte inconnue, liste absente) ne doit pas cacher le deck
    contenu = await lire(`/api/conseils?nom=${encodeURIComponent(nom)}`).then(vuePropositions, (e) => el("p", e.message));
  } else contenu = vueCartes(d);
  a.querySelector(".contenu").append(contenu);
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
    const [code, vue] = location.hash.slice(1).split("/");
    const nom = decodeURIComponent(code);
    menu(nom);
    if (nom) page.replaceChildren(el("p", "Chargement..."));
    const contenu = nom ? [await chargerDeck(nom, vue === "propositions" ? vue : "cartes")] : accueil();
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
