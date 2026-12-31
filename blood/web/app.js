"use strict";

const page = document.getElementById("page");
const nav = document.getElementById("decks");
const fenetre = document.getElementById("fenetre");
const etat = document.getElementById("etat");
let donnees = null; // liste des decks, relue après chaque changement
let fiche = null; // deck affiché ; null sur la page commune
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

async function lire(adresse, options) {
  let r;
  try {
    r = await fetch(adresse, options);
  } catch {
    throw new Error("Le programme ne répond plus. Relance « mtg web », puis recharge la page.");
  }
  const d = await r.json();
  if (!r.ok) throw new Error(d.message);
  return d;
}

const envoyer = (adresse, corps) => lire(adresse, {
  method: "POST",
  headers: { "Content-Type": "application/json", "X-Jeton": donnees.jeton },
  body: JSON.stringify(corps),
});

/** Envoie une modification, puis relit tout : la page montre ce que la base contient, pas ce qu'elle suppose. */
async function modifier(action, valeurs) {
  etat.textContent = "";
  const { notes } = await envoyer("/api/saisie", { [action]: valeurs });
  donnees = null;
  await afficher({ garder: true });
  etat.textContent = ["Enregistré.", ...notes].join(" ");
}

/** Lance `envoi` au clic ou à la validation ; un refus s'affiche, et la saisie reste dans le formulaire. */
function brancher(element, evenement, envoi) {
  element.addEventListener(evenement, async (e) => {
    e.preventDefault();
    const boutons = element.matches("form") ? element.querySelectorAll("button") : [element];
    for (const b of boutons) b.disabled = true; // un double clic enverrait deux fois
    const erreur = fenetre.open ? fenetre.querySelector(".erreur") : etat;
    erreur.textContent = "";
    try {
      await envoi(element.matches("form") ? Object.fromEntries(new FormData(element)) : undefined);
    } catch (x) {
      erreur.textContent = x.message;
    } finally {
      for (const b of boutons) b.disabled = false;
    }
  });
}

/** Valeur avec un bouton pour la retirer. */
function etiquette(texte, retirer, balise = "li") {
  const e = el(balise, undefined, "etiquette");
  const b = el("button", "×");
  b.type = "button";
  b.setAttribute("aria-label", `Retirer ${texte}`);
  b.title = "Retirer";
  brancher(b, "click", retirer);
  e.append(el("span", texte), b);
  return e;
}

function adresseImage(id) {
  if (id.startsWith("maison/")) return `/api/image?carte=${encodeURIComponent(id.slice(7))}`;
  return `https://cards.scryfall.io/normal/front/${id[0]}/${id[1]}/${id}.jpg`;
}

function illustrer(li, id) {
  if (!id) return;
  const img = el("img");
  img.referrerPolicy = "no-referrer";
  img.loading = "lazy";
  img.alt = ""; // le nom est écrit juste dessous
  img.addEventListener("error", () => img.remove()); // le nom reste visible à sa place
  img.src = adresseImage(id);
  li.querySelector(".image").append(img);
}

/** `ouvre` : ce que fait « Modifier ». */
function carte(c, ouvre = ouvrir) {
  const li = copie("modele-carte");
  li.querySelector(".sans-image").textContent = c.nom;
  illustrer(li, c.image);
  li.querySelector(".qte").textContent = c.qte ? `${c.qte} ×` : "";
  li.querySelector(".titre").textContent = c.nom;
  li.querySelector(".impression").textContent = `${c.edition.toUpperCase()} ${c.numero}`.trim();
  li.querySelector(".commentaires").append(...(c.commentaires ?? []).map((t) => el("li", t)));
  const b = li.querySelector(".modifier");
  b.setAttribute("aria-label", `Modifier ${c.nom}`);
  if (fiche) b.addEventListener("click", () => ouvre(c));
  else b.remove();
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

/** Propose des noms pendant la frappe. `sorte` : ce qu'on cherche, ou une fonction de la partie tapée qui rend [sorte, début, texte à garder devant].
 *  `plusieurs` : noms séparés par « ; », seul le dernier est complété. */
function completer(champ, sorte, plusieurs = false) {
  const liste = el("datalist");
  liste.id = `noms-${++completer.n}`;
  champ.after(liste);
  champ.setAttribute("list", liste.id);
  champ.autocomplete = "off";
  let attente, tour = 0;
  const proposer = async () => {
    const moi = ++tour;
    const i = plusieurs ? champ.value.lastIndexOf(";") + 1 : 0;
    const avant = i ? `${champ.value.slice(0, i)} ` : "";
    const debut = champ.value.slice(i).trim();
    const [quoi, texte, garde] = typeof sorte === "function" ? sorte(debut) : [sorte, debut, ""];
    // une erreur ici ne gêne pas la saisie : le champ reste libre, et l'envoi dira ce qui ne va pas
    const { noms } = quoi ? await lire(`/api/noms?sorte=${encodeURIComponent(quoi)}&debut=${encodeURIComponent(texte)}`).catch(() => ({ noms: [] })) : { noms: [] };
    if (moi !== tour) return;
    // le navigateur compare tout le champ à la proposition : elle reprend ce qui précède, nom français compris
    liste.replaceChildren(...noms.map((n) => new Option(n.aide ? `${avant}${garde}${n.aide}` : "", `${avant}${garde}${n.nom}`)));
  };
  champ.addEventListener("focus", proposer);
  champ.addEventListener("input", () => { clearTimeout(attente); attente = setTimeout(proposer, 150); });
}
completer.n = 0;

const CHOIX = {
  "coeur": "Cartes du cœur, jamais retirées",
  "suggestion-bannie": "Cartes à ne plus proposer",
  "terrain-banni": "Terrains bannis",
  "terrain-exclu": "Terrains à ne pas proposer",
  "terrain-libre": "Terrains spéciaux qui peuvent être échangés",
  "terrain-impose": "Terrains toujours dans le deck",
};

const ORDRE = ["Commandant", "Créatures", "Planeswalkers", "Éphémères", "Rituels", "Artefacts", "Enchantements", "Autres", "Terrains", "Inconnues"];

function rayons(cartes) {
  const par = Map.groupBy(cartes, (c) => c.rayon);
  return ORDRE.filter((r) => par.has(r)).map((r) => {
    const s = copie("modele-rayon");
    const n = par.get(r).reduce((t, c) => t + c.qte, 0);
    s.querySelector("h3").textContent = r === "Commandant" ? r : `${r} (${n})`;
    s.querySelector("ul").append(...par.get(r).map((c) => carte(c)));
    return s;
  });
}

/** « tribal Bear » : le premier mot, puis le reste. */
function couper(texte) {
  const i = texte.trim().indexOf(" ");
  return i < 0 ? [texte.trim(), ""] : [texte.trim().slice(0, i), texte.trim().slice(i + 1).trim()];
}

function rubrique(titre, etiquettes) {
  if (!etiquettes.length) return [];
  const dd = el("dd", undefined, "etiquettes");
  dd.append(...etiquettes);
  return [el("dt", titre), dd];
}

function listeChoix(choix, deck) {
  return choix.flatMap((c) => rubrique(CHOIX[c.sorte] ?? c.sorte, c.cartes.map(({ cle, nom }) => etiquette(nom, () => modifier("Choisir", { sorte: c.sorte, carte: cle, deck, retirer: true }), "span"))));
}

const but = (texte) => { const [sorte, nom] = couper(texte); return { But: { sorte, nom } }; };
const option = (texte) => { const [nom, valeur] = couper(texte); return { Option: { nom, valeur } }; };

const ADRESSES = { moxfield: "Moxfield", dos: "Dos de carte", playmat: "Playmat" };
const adresser = (deck, identite, sorte, url) => modifier("Adresser", { adresse: { deck, identite, sorte, url } });
/** Même ordre des couleurs que dans la base. */
const identite = (lettres) => (/^c$/i.test(lettres) ? "C" : [..."WUBRG"].filter((x) => lettres.toUpperCase().includes(x)).join(""));

function reglages(d, zone) {
  const regler = (reglage, retirer = false) => modifier("Regler", { deck: d.nom, nouveau: false, retirer, reglages: [reglage] });
  const retrait = (reglage) => () => regler(reglage, true);
  zone.querySelector("dl").append(
    ...rubrique("Buts", d.buts.map((b) => etiquette(b, retrait(but(b)), "span"))),
    ...rubrique("Options", d.options.map((o) => etiquette(o, retrait(option(o)), "span"))),
    ...rubrique("Minimums de terrains", d.planchers.map(({ terrain, nom, minimum }) => etiquette(`${nom} ${minimum}`, retrait({ Plancher: { terrain, minimum } }), "span"))),
    ...rubrique("Adresses", d.adresses.map((a) => a.deck
      ? etiquette(`${ADRESSES[a.sorte]} : ${a.url}`, () => adresser(d.nom, "", a.sorte, ""), "span")
      : el("span", `${ADRESSES[a.sorte]}, selon les couleurs (${a.identite}) : ${a.url}`))),
    ...listeChoix(d.choix, d.nom),
  );
  choisirDans(zone.querySelector(".adresse [name=sorte]"), ADRESSES);
  brancher(zone.querySelector(".adresse"), "submit", (v) => adresser(d.nom, "", v.sorte, v.url.trim()));
  zone.querySelector("[name=noms]").value = d.commandants.join(" ; ");
  brancher(zone.querySelector(".commandants"), "submit", (v) => regler({ Commandants: { noms: v.noms.split(";").map((n) => n.trim()).filter(Boolean) } }));
  completer(zone.querySelector("[name=noms]"), "commandant", true);
  const sorteBut = zone.querySelector(".but [name=sorte]");
  completer(zone.querySelector(".but [name=nom]"), (debut) => [sorteBut.value, debut, ""]);
  brancher(zone.querySelector(".but"), "submit", (v) => regler({ But: { sorte: v.sorte, nom: v.nom.trim() } }));
  brancher(zone.querySelector(".option"), "submit", (v) => regler(option(v.option)));
  zone.querySelector("[name=vers]").value = d.nom;
  brancher(zone.querySelector(".renommer"), "submit", async ({ vers }) => {
    // sans modifier(), qui réafficherait l'ancien nom
    await envoyer("/api/saisie", { RenommerDeck: { deck: d.nom, vers } });
    donnees = null;
    location.hash = `#${encodeURIComponent(vers.trim())}`;
  });
  brancher(zone.querySelector(".supprimer"), "click", async () => {
    if (!confirm(`Supprimer le deck ${lisible(d.nom)} ? Liste, commandant, buts, options, choix, minimums, commentaires, présentation, adresses et journal des choix seront retirés. Une sauvegarde est faite avant.`)) return;
    // sans modifier(), qui réafficherait le deck qui n'existe plus
    await envoyer("/api/saisie", { SupprimerDeck: { deck: d.nom } });
    donnees = null;
    location.hash = "";
  });
  brancher(zone.querySelector(".plancher"), "submit", (v) => regler({ Plancher: { terrain: v.terrain, minimum: Number(v.minimum) } }));
}

const SORTES_TRAIT = { type: "type", style: "style", "mot-cle": "mot-clé" };

function portrait(p) {
  const liste = (xs) => { const ul = el("ul"); ul.append(...xs.map((t) => el("li", t))); return ul; };
  const out = [el("h4", "Portrait calculé"), el("p", "Lu sur le texte des cartes : ce que ce deck joue bien plus que les autres, et par quoi il peut gagner. Le combat et les combos ne se lisent pas ainsi.", "note")];
  out.push(p.traits.length ? liste(p.traits.map((t) => `${SORTES_TRAIT[t.sorte]} ${t.nom} (${t.n}${t.chef ? ", comme le commandant" : ""}) : ${t.cartes.join(", ")}`)) : el("p", "Aucun trait ne ressort."));
  if (p.voies.length) out.push(el("h4", "Par quoi gagner"), liste(p.voies.map((v) => `${v.nom} : ${v.cartes.join(", ")}`)));
  return out;
}

/** Lit `adresse` à la première ouverture du panneau seulement, et y met ce que `montrer` en fait. */
function aOuverture(panneau, ici, adresse, montrer) {
  let lu = false;
  panneau.addEventListener("toggle", async () => {
    if (!panneau.open || lu) return;
    lu = true;
    try {
      ici.replaceChildren(...montrer(await lire(adresse)));
    } catch (e) {
      lu = false;
      ici.replaceChildren(el("p", e.message));
    }
  });
}

function presentation(d, zone) {
  if (d.liste) aOuverture(zone, zone.querySelector(".portrait"), `/api/portrait?nom=${encodeURIComponent(d.nom)}`, portrait);
  zone.querySelector(".texte").append(...markdown(d.presentation));
  zone.querySelector("textarea").value = d.presentation;
  brancher(zone.querySelector("form"), "submit", async (v) => {
    if (!v.texte.trim() && !confirm("Retirer la présentation de ce deck ?")) return;
    await modifier("Presenter", { deck: d.nom, texte: v.texte });
  });
}

/** `prendre` manque si la carte n'est ni dans la liste ni commandant : il n'y a rien à changer dans le deck. */
function tirage(c, t, prendre, imposer) {
  const li = copie("modele-tirage");
  const nom = `${t.edition.toUpperCase()} ${t.numero}`;
  li.querySelector(".sans-image").textContent = nom;
  illustrer(li, t.image);
  li.querySelector(".legende").textContent = `${nom} (${t.annee})`;
  const actuelle = t.edition === c.edition && t.numero === c.numero;
  li.querySelector(".impression").textContent = [actuelle && "impression actuelle", ...t.notes].filter(Boolean).join(", ");
  if (actuelle) li.setAttribute("aria-current", "true");
  const choix = { edition: t.edition, numero: t.numero };
  for (const [classe, action] of [[".prendre-ici", !actuelle && prendre], [".partout", imposer]]) {
    const b = li.querySelector(classe);
    b.setAttribute("aria-label", `${b.textContent} : ${nom}`);
    if (action) brancher(b, "click", () => action(choix));
    else b.remove();
  }
  return li;
}

/** Titre, lien Scryfall et formulaires neufs : les anciens garderaient l'envoi de la carte précédente. */
function preparerFenetre(c) {
  for (const f of fenetre.querySelectorAll("section form")) f.replaceWith(f.cloneNode(true));
  fenetre.querySelector("h2").textContent = c.nom;
  fenetre.querySelector(".erreur").textContent = "";
  const lien = fenetre.querySelector(".scryfall");
  lien.hidden = Boolean(c.image?.startsWith("maison/")); // Scryfall ne connaît pas les cartes maison
  lien.firstElementChild.href = c.edition && c.numero
    ? `https://scryfall.com/card/${encodeURIComponent(c.edition)}/${encodeURIComponent(c.numero)}`
    : `https://scryfall.com/search?q=${encodeURIComponent(`!"${c.nom}"`)}`;
}

/** Bouton qui montre les impressions rendues par `adresse`, chacune avec ses boutons. */
function impressions(c, adresse, prendre, imposer) {
  const tirages = fenetre.querySelector(".tirages");
  tirages.replaceWith(tirages.cloneNode(true)); // sans le bouton ni les images de la carte ouverte avant
  const [voir, combien, images] = [".voir", ".combien", ".cartes"].map((x) => fenetre.querySelector(`.tirages ${x}`));
  images.replaceChildren();
  combien.textContent = "";
  voir.hidden = false;
  fenetre.querySelector(".ne-plus").hidden = true;
  brancher(voir, "click", async () => {
    const r = await lire(adresse);
    combien.textContent = r.tirages.length ? `${r.tirages.length} impression${r.tirages.length > 1 ? "s" : ""}, la plus récente d'abord` : "Aucune impression connue de cette carte.";
    images.replaceChildren(...r.tirages.map((t) => tirage(c, t, prendre, imposer)));
    voir.hidden = true;
  });
}

/** Fenêtre d'un jeton : il n'est pas dans la liste, seule son impression se choisit. */
function ouvrirJeton(j) {
  preparerFenetre(j);
  for (const s of fenetre.querySelectorAll("section")) s.hidden = !s.matches(".tirages");
  impressions(j, `/api/jetons?oracle=${encodeURIComponent(j.oracle)}`, null, async (v) => { await modifier("ImposerJeton", { oracle: j.oracle, ...v }); fenetre.close(); });
  const nePlus = fenetre.querySelector(".ne-plus");
  nePlus.hidden = !j.impose;
  brancher(nePlus.firstElementChild, "click", async () => { await modifier("NePlusImposerJeton", { oracle: j.oracle }); fenetre.close(); });
  fenetre.showModal();
}

function jeton(j) {
  const li = carte(j, ouvrirJeton);
  if (j.force) li.querySelector(".titre").textContent += ` ${j.force}`;
  li.querySelector(".titre").title = [j.types, j.texte].filter(Boolean).join("\n");
  li.querySelector(".impression").textContent = [`${j.edition.toUpperCase()} ${j.numero}`, j.impose && "imposée", `par ${j.par.join(", ")}`].filter(Boolean).join(" ; ");
  return li;
}

/** Fenêtre d'une carte ; elle reste ouverte après un changement, avec les données relues. */
function ouvrir(c) {
  const cle = c.cle ?? c.nom.toLowerCase(); // une carte proposée porte déjà son nom complet
  const deck = fiche.nom;
  preparerFenetre(c);
  for (const s of fenetre.querySelectorAll("section")) s.hidden = false; // un jeton en cache
  const remplir = () => {
    const presente = fiche.cartes.find((x) => x.cle === cle);
    fenetre.querySelector(".commenter ul").replaceChildren(...(presente?.commentaires ?? []).map((texte) => etiquette(texte, async () => { await modifier("RetirerCommentaire", { deck, carte: cle, texte }); remplir(); })));
    fenetre.querySelector(".choisir ul").replaceChildren(...Object.entries(CHOIX).map(([sorte, titre]) => {
      const pris = fiche.choix.some((x) => x.sorte === sorte && x.cartes.some((y) => y.cle === cle));
      const li = el("li");
      const b = el("button", titre);
      b.type = "button";
      b.setAttribute("aria-pressed", pris);
      brancher(b, "click", async () => { await modifier("Choisir", { sorte, carte: cle, deck, retirer: pris }); remplir(); });
      li.append(b);
      return li;
    }));
  };
  remplir();
  const imposer = async (v) => { await modifier("Imposer", { carte: cle, ...v }); fenetre.close(); };
  let prendre;
  // un commandant peut manquer dans la liste : il y entre avec l'impression choisie
  if (c.rayon === "Commandant") prendre = async (impression) => { await modifier("Ajouter", { deck, carte: cle, nombre: 1, impression }); fenetre.close(); };
  const ligne = fenetre.querySelector(".ligne");
  ligne.hidden = !c.en_liste;
  if (c.en_liste) {
    const f = ligne.querySelector("form");
    const de = { edition: c.edition, numero: c.numero };
    f.elements.nombre.value = c.qte;
    f.elements.edition.value = c.edition;
    f.elements.numero.value = c.numero;
    const changer = async (nombre, vers) => { await modifier("Changer", { deck, carte: cle, de, nombre, vers }); fenetre.close(); };
    prendre = (vers) => changer(c.qte, vers);
    brancher(f, "submit", (v) => {
      const vers = { edition: v.edition.trim().toLowerCase(), numero: v.numero.trim() };
      // impression laissée telle quelle : elle n'est pas revérifiée
      return changer(Number(v.nombre), vers.edition === de.edition && vers.numero === de.numero ? null : vers);
    });
    const retirer = ligne.querySelector(".retirer");
    retirer.replaceWith(retirer.cloneNode(true)); // sans l'envoi de la carte ouverte avant
    brancher(ligne.querySelector(".retirer"), "click", () => changer(0, null));
  }
  const commenter = fenetre.querySelector(".commenter form");
  brancher(commenter, "submit", async (v) => { await modifier("Commenter", { deck, carte: cle, texte: v.texte }); commenter.reset(); remplir(); });
  brancher(fenetre.querySelector(".imposer form"), "submit", (v) => imposer({ edition: v.edition.trim(), numero: v.numero.trim() }));
  impressions(c, `/api/tirages?carte=${encodeURIComponent(cle)}`, prendre, imposer);
  fenetre.showModal();
}

const NIVEAUX = { favori: "Favorites", deconseille: "Déconseillées", banni: "Bannies", terrains: "Terrains de base", lairs: "Édition des lairs" };

function choisirDans(select, noms) {
  select.append(...Object.entries(noms).map(([valeur, titre]) => { const o = el("option", titre); o.value = valeur; return o; }));
}

function commun(k) {
  const a = copie("modele-commun");
  const regler = (nom, valeur, retirer) => modifier("Regler", { deck: "", nouveau: false, retirer, reglages: [{ Option: { nom, valeur } }] });
  a.querySelector(".objectifs ul").append(...k.objectifs.map((o) => {
    const texte = `${o.nom} : ${o.min} à ${o.max}`;
    return o.regle ? etiquette(texte, () => regler("objectif", o.cle, true)) : el("li", `${texte} (valeur de départ)`);
  }));
  choisirDans(a.querySelector(".objectifs [name=cle]"), Object.fromEntries(k.objectifs.map((o) => [o.cle, o.nom])));
  const objectif = a.querySelector(".objectifs form").elements;
  const montrerObjectif = () => { const o = k.objectifs.find((x) => x.cle === objectif.cle.value); objectif.min.value = o.min; objectif.max.value = o.max; };
  objectif.cle.addEventListener("change", montrerObjectif);
  montrerObjectif();
  brancher(a.querySelector(".objectifs form"), "submit", (v) => regler("objectif", `${v.cle} ${v.min}-${v.max}`, false));
  a.querySelector(".nombres ul").append(...k.nombres.map(({ nombre: n, valeur, regle }) => {
    const texte = `${n.titre} : ${valeur.toLocaleString("fr-FR")}`;
    return regle ? etiquette(texte, () => regler(n.cle, "", true)) : el("li", `${texte} (valeur de départ)`);
  }));
  const calcul = a.querySelector(".nombres form");
  choisirDans(calcul.elements.cle, Object.fromEntries(k.nombres.map(({ nombre: n }) => [n.cle, n.titre])));
  const montrerNombre = () => {
    const { nombre: n, valeur } = k.nombres.find((x) => x.nombre.cle === calcul.elements.cle.value);
    Object.assign(calcul.elements.valeur, { value: String(valeur).replace(".", ",") });
    calcul.querySelector(".note").textContent = `${n.aide} De ${n.min.toLocaleString("fr-FR")} à ${n.max.toLocaleString("fr-FR")}.`;
  };
  calcul.elements.cle.addEventListener("change", montrerNombre);
  montrerNombre();
  brancher(calcul, "submit", (v) => regler(v.cle, v.valeur, false));

  a.querySelector(".choix dl").append(...listeChoix(k.choix, ""));
  choisirDans(a.querySelector("[name=sorte]"), CHOIX);
  completer(a.querySelector(".choix [name=carte]"), "carte");
  brancher(a.querySelector(".choix form"), "submit", (v) => modifier("Choisir", { sorte: v.sorte, carte: v.carte, deck: "", retirer: false }));

  a.querySelector(".editions dl").append(...k.editions.flatMap((n) => rubrique(NIVEAUX[n.niveau] ?? n.niveau, n.codes.map((code) => etiquette(code.toUpperCase(), () => modifier("Edition", { niveau: n.niveau, code, retirer: true }), "span")))));
  choisirDans(a.querySelector("[name=niveau]"), NIVEAUX);
  brancher(a.querySelector(".editions form"), "submit", (v) => modifier("Edition", { niveau: v.niveau, code: v.code.trim(), retirer: false }));

  a.querySelector(".imposees ul").append(...k.imposees.map((i) => etiquette(`${i.carte} : ${i.edition.toUpperCase()} ${i.numero}`, () => modifier("NePlusImposer", { carte: i.carte }))),
    ...k.jetons.map((j) => etiquette(`Jeton ${j.nom} : ${j.edition.toUpperCase()} ${j.numero}`, () => modifier("NePlusImposerJeton", { oracle: j.oracle }))));
  a.querySelector(".maison ul").append(...k.maison.map((m) => etiquette(`${m.nom} (${m.types})`, async () => {
    const suite = m.decks.length ? ` Elle est encore citée par : ${m.decks.map(lisible).join(", ")}. Elle y deviendra une carte inconnue.` : "";
    if (confirm(`Retirer la carte maison ${m.nom} ?${suite}`)) await modifier("RetirerCarte", { nom: m.nom });
  })));
  a.querySelector(".adresses ul").append(...k.adresses.map((x) => etiquette(`${x.identite}, ${ADRESSES[x.sorte]} : ${x.url}`, () => adresser("", x.identite, x.sorte, ""))));
  choisirDans(a.querySelector(".adresses [name=sorte]"), { dos: ADRESSES.dos, playmat: ADRESSES.playmat });
  brancher(a.querySelector(".adresses form"), "submit", (v) => adresser("", identite(v.identite), v.sorte, v.url.trim()));
  brancher(a.querySelector(".maison form"), "submit", (v) => modifier("AjouterCarte", { texte: v.texte }));
  return a;
}

function alertes(d) {
  const out = [];
  if (!d.liste) out.push("Ce deck n'a pas encore de liste : ajoute des cartes, ou colle une liste.");
  else if (d.total !== d.attendu) out.push(`${d.total} cartes, commandant compris : un deck Commander en a ${d.attendu}.`);
  if (d.inconnues.length) out.push(`Cartes absentes de la base : ${d.inconnues.join(", ")}.`);
  out.push(...d.alertes.map((x) => `À vérifier, ${x}.`));
  if (!donnees.images) out.push("Images absentes de la base : lance « mtg telecharger » pour les obtenir.");
  return out.map((t) => el("p", t));
}

function montrer(section, enfants) {
  section.hidden = enfants.length === 0;
  section.lastElementChild.append(...enfants);
}

/** Carte qu'on peut mettre dans la liste. */
function trouvee(p, d) {
  const li = proposition(p);
  const b = el("button", "Ajouter");
  b.type = "button";
  b.setAttribute("aria-label", `Ajouter ${p.carte.nom}`);
  brancher(b, "click", () => modifier("Ajouter", { deck: d.nom, carte: p.carte.nom, nombre: 1, impression: null }));
  li.append(b);
  return li;
}

let dire = ""; // message à garder après un changement de page
let recherche = null; // refaite après un ajout, pour continuer sans la retaper

async function chercher(d, zone) {
  const r = await lire(`/api/cartes?deck=${encodeURIComponent(d.nom)}&nom=${encodeURIComponent(recherche.nom)}`);
  const ul = el("ul", undefined, "cartes");
  ul.append(...r.cartes.map((p) => trouvee(p, d)));
  zone.replaceChildren(r.cartes.length ? ul : el("p", "Aucune carte de ce nom, légale et dans les couleurs, qui ne soit déjà dans le deck."));
  if (r.autres) zone.append(el("p", `${nombre(r.autres)} autres : précise le nom.`));
}

async function copier(texte, message) {
  await navigator.clipboard.writeText(texte);
  etat.textContent = message;
}

function tabletop(d, zone) {
  zone.hidden = !d.tts.liste;
  const url = (sorte) => d.adresses.find((x) => x.sorte === sorte)?.url;
  const dos = url("dos"), playmat = url("playmat");
  for (const [nom, texte, message] of [["dos", dos, "Dos de carte copié."], ["liste", d.tts.liste, "Liste copiée."], ["playmat", playmat && `playmat ${playmat}`, "Commande du playmat copiée."]]) {
    const b = zone.querySelector(`.copier-${nom}`);
    b.hidden = !texte;
    brancher(b, "click", () => copier(texte, message));
  }
  const manque = [!dos && "dos de carte", !playmat && "playmat"].filter(Boolean);
  zone.querySelector(".manque").textContent = manque.length ? `Pas de ${manque.join(" ni de ")} : à ajouter dans Réglages, Adresse.` : "";
  zone.querySelector(".exclues").textContent = d.tts.exclues.length ? `À ajouter à la main, l'importeur ne les connaît pas : ${d.tts.exclues.join(", ")}` : "";
  zone.querySelector(".liste-tts").value = d.tts.liste;
}

const ACTIONS = { cochee: "pris", ignoree: "laissé", exclue: "exclu", bannie: "banni", coeur: "mis au cœur", retiree: "retiré", deverrouillee: "déverrouillé" };

/** Lu à l'ouverture seulement : il peut avoir des centaines de lignes. */
function journal(d, zone) {
  aOuverture(zone, zone.querySelector("div"), `/api/journal?deck=${encodeURIComponent(d.nom)}`, ({ decisions }) => {
    if (!decisions.length) return [el("p", "Aucun choix noté pour ce deck.")];
    return [...Map.groupBy(decisions, (x) => x.seance).values()].flatMap((xs) => [
        el("h4", `${xs[0].date}, ${xs[0].ecran}`),
        ...[...Map.groupBy(xs, (x) => `${x.sens === "ajout" ? "Ajout" : "Retrait"} ${ACTIONS[x.action] ?? x.action}`)].map(([quoi, ls]) => el("p", `${quoi} : ${ls.map((x) => x.carte).join(", ")}`)),
    ]);
  });
}

async function vueCartes(d) {
  const a = copie("modele-cartes");
  a.querySelector(".alertes").append(...alertes(d));
  const ajouter = a.querySelector(".ajouter");
  const trouvees = ajouter.querySelector(".trouvees");
  completer(ajouter.querySelector("[name=nom]"), "carte");
  brancher(ajouter.querySelector("form"), "submit", ({ nom }) => {
    recherche = { deck: d.nom, nom };
    return chercher(d, trouvees);
  });
  if (recherche?.deck === d.nom) {
    ajouter.querySelector("[name=nom]").value = recherche.nom;
    await chercher(d, trouvees).catch((e) => trouvees.replaceChildren(el("p", e.message)));
  } else recherche = null;
  const coller = a.querySelector(".coller");
  brancher(coller.querySelector("form"), "submit", async ({ texte }) => {
    if (d.liste && !confirm(`Remplacer toute la liste du deck ${lisible(d.nom)} ? Une sauvegarde est faite avant.`)) return;
    await modifier("ImporterListe", { deck: d.nom, texte, remplacer: d.liste });
  });
  tabletop(d, a.querySelector(".tabletop"));
  presentation(d, a.querySelector(".presentation"));
  journal(d, a.querySelector(".journal"));
  reglages(d, a.querySelector(".reglages"));
  const jetons = a.querySelector(".jetons");
  jetons.hidden = !d.jetons.length;
  jetons.querySelector("summary").textContent = `Jetons (${d.jetons.length})`;
  jetons.querySelector("ul").append(...d.jetons.map(jeton));
  a.querySelector(".rayons").append(...rayons(d.cartes));
  montrer(a.querySelector(".remarques"), d.remarques.map((r) => etiquette(`${r.carte} : ${r.texte}`, () => modifier("RetirerCommentaire", { deck: d.nom, carte: r.carte, texte: r.texte }))));
  return a;
}

const nombre = (x, chiffres = 1) => x.toLocaleString("fr", { maximumFractionDigits: chiffres });
const pourcent = (x, chiffres = 1) => `${nombre(x * 100, chiffres)} %`;

/** Carte d'avant, si elle est utile à montrer, carte d'après, et effet du changement. */
function echange(avant, apres, effet) {
  const li = copie("modele-echange");
  li.querySelector(".cartes").append(...[avant, apres].filter(Boolean).map((c) => carte(c)));
  li.querySelector(".effet").textContent = effet;
  return li;
}

function effetTerrain(e) {
  const points = nombre(e.gain * 100);
  // zéro ou une perte : l'intérêt est ailleurs, terrain banni, plus rapide ou qui sert le style du deck
  const notes = [`${e.gain >= 0.0005 ? "+" : ""}${points === "-0" ? "0" : points} point`];
  if (e.impose) notes.push(`imposé : ${e.impose} ; « ${CHOIX["terrain-exclu"]} » l'enlève de ce deck`);
  if (e.banni) notes.push("le terrain retiré est écarté par tes choix");
  if (e.plus_rapide) notes.push("arrive plus souvent dégagé");
  if (e.atout) notes.push("sert le style du deck");
  if (e.type_perdu) notes.push("attention, perd un type cherché par le deck");
  return notes.join(" ; ");
}

function avis(f) {
  if (f.ignoree) return "ignorée";
  if (f.n < f.min) return `manque ${f.min - f.n}`;
  if (f.n > f.max) return `${f.n - f.max} de trop`;
  return "bien";
}

function fonction(f) {
  const tr = el("tr");
  const nom = el("th", f.nom);
  nom.scope = "row";
  nom.title = f.cartes.join(", ");
  tr.append(nom, el("td", f.n), el("td", f.ignoree ? "" : `${f.min} à ${f.max}`), el("td", avis(f), !f.ignoree && (f.n < f.min || f.n > f.max) ? "ecart" : ""), el("td", `${pourcent(f.chance, 0)} au tour ${f.tour}`));
  return tr;
}

/** Case à cocher sous une proposition ; `retenir` range ce qu'elle représente dans l'envoi. */
function prendre(li, titre, nom, retenir) {
  const label = el("label", undefined, "prendre");
  const case_ = el("input");
  case_.type = "checkbox";
  case_.setAttribute("aria-label", `${titre} : ${nom}`);
  case_.retenir = retenir;
  label.append(case_, titre);
  li.append(label);
  return li;
}

function proposition(p) {
  const li = carte(p.carte);
  li.querySelector(".impression").textContent = [p.fonctions.join(", "), p.themes.length ? `thème : ${p.themes.join(", ")}` : "", p.delaissee ? "déjà laissée de côté pour ce deck" : ""].filter(Boolean).join(" ; ");
  return li;
}

function propositions(titre, liste, sorte) {
  if (!liste.length) return [];
  const s = copie("modele-rayon");
  s.querySelector("h3").replaceWith(el("h4", titre));
  const verbe = sorte === "ajouts" || sorte === "terrains_ajoutes" ? "Ajouter" : "Retirer";
  s.querySelector("ul").append(...liste.map((p) => prendre(proposition(p), verbe, p.carte.nom, (r) => r[sorte].push(p.carte.nom))));
  return [s];
}

/** Un exemplaire par proposition : trois Forest donnent trois cases. */
function poses(titre, vignettes, sorte) {
  return propositions(titre, vignettes.map((v) => ({ carte: v, fonctions: [], themes: [] })), sorte);
}

const pareille = (h) => h.avant.edition === h.apres.edition && h.avant.numero === h.apres.numero;

function impression(h) {
  // sans impression dans la liste (cas du commandant), l'image d'avant serait inventée
  const etat = pareille(h) ? "gardée" : h.avant.edition ? "" : "aucune impression dans la liste";
  const li = echange(pareille(h) || !h.avant.edition ? null : h.avant, h.apres, [etat, h.raison].filter(Boolean).join(" ; "));
  if (pareille(h)) return li;
  return prendre(li, "Changer l'impression", h.apres.nom, (r) => r.impressions.push({ carte: h.apres.nom, edition: h.apres.edition, numero: h.apres.numero }));
}

function vuePropositions(k) {
  const a = copie("modele-propositions");
  const t = k.terrains;
  a.querySelector(".chances").textContent = t.echanges.length
    ? `Chance d'avoir les bonnes couleurs à temps, avec un terrain par tour : ${pourcent(t.avant)} aujourd'hui, ${pourcent(t.apres)} avec ces échanges. « +1 point » sous un échange : de ${pourcent(t.avant)} à ${pourcent(Math.min(t.avant + 0.01, 1))}. À couleurs et vitesse égales, le terrain le plus joué est proposé.`
    : `Chance d'avoir les bonnes couleurs à temps, avec un terrain par tour : ${pourcent(t.avant)}. Aucun échange utile.`;
  a.querySelector(".chefs").append(...t.chefs.map((x) => el("li", `${x.nom}, au tour ${x.tour} : ${pourcent(x.avant, 0)} d'avoir ses couleurs${t.echanges.length ? `, ${pourcent(x.apres, 0)} avec ces échanges` : ""} ; ${pourcent(x.terrains, 0)} d'avoir un terrain par tour, sans compter le ramp${x.mana ? ` ; ${x.mana}` : ""}.`)));
  a.querySelector(".ecartes").hidden = !t.ecartes.length;
  a.querySelector(".ecartes ul").append(...t.ecartes.map((x) => el("li", `${x.n} ${x.raison} : ${x.noms.join(", ")}`)));
  a.querySelector(".terrains .echanges").append(...t.echanges.map((e) => prendre(echange(e.retire, e.ajoute, effetTerrain(e)), "Échanger", `${e.retire.nom} contre ${e.ajoute.nom}`, (r) => r.echanges.push({ retire: e.retire.nom, ajoute: e.ajoute.nom }))));
  a.querySelector(".nombre").textContent = t.conseilles ? `${t.n} terrains, ${t.conseilles} conseillés pour les sorts de ce deck.` : "Aucun sort : rien ne dit combien de terrains il faut.";
  a.querySelector(".manque").append(...poses("Terrains à ajouter", t.ajouts, "terrains_ajoutes"), ...poses("Terrains à retirer", t.retraits, "terrains_retires"));
  a.querySelector(".sans-place").append(...[t.remarque, ...t.sans_place].filter(Boolean).map((x) => el("li", x)));
  a.querySelector(".utiles").hidden = !t.utiles.length;
  a.querySelector(".utiles ul").append(...t.utiles.map((u) => {
    const li = carte(u.carte);
    li.querySelector(".impression").textContent = u.raison;
    return prendre(li, "Ajouter", u.carte.nom, (r) => r.terrains_ajoutes.push(u.carte.nom));
  }));
  a.querySelector(".couleurs").textContent = `Terrains par couleur : ${t.couleurs.map((c) => `${c.nom} ${c.avant === c.apres ? c.avant : `${c.avant} → ${c.apres}`}`).join(", ")}.`;

  a.querySelector("tbody").append(...k.fonctions.map(fonction));
  a.querySelector(".plan").textContent = [`${k.plan} cartes sans ces fonctions, pour le plan du deck`, ...k.themes.map((x) => `thème ${x.nom} : ${x.n} cartes`)].join(" ; ") + ".";
  a.querySelector(".autres").hidden = !k.autres.length;
  a.querySelector(".autres ul").append(...k.autres.map((x) => el("li", `${x.nom} (${x.n}) : ${x.cartes.join(", ")}`)));
  a.querySelector(".ajouts").append(
    ...k.fonctions.flatMap((f) => propositions(`Ajouts possibles : ${f.nom}`, f.ajouts, "ajouts")),
    ...k.soutiens.flatMap((s) => propositions(`Ajouts possibles : but ${s.nom} (${s.n} cartes, ${s.min} voulues)`, s.ajouts, "ajouts")),
    ...propositions("Retraits possibles : fonctions en excès", k.retraits, "retraits"),
    ...propositions("Retraits possibles : cherchent un terrain de base que le deck n'a presque pas", k.mortes, "retraits"),
    ...propositions("Pour compléter le deck, une fois les autres propositions suivies", k.complements, "ajouts"),
    ...propositions("Pour faire de la place, une fois les autres propositions suivies", k.surplus, "retraits"),
  );

  const changees = k.changements.filter((h) => !pareille(h)).length;
  a.querySelector(".bilan").textContent = `Impressions à changer : ${changees} ; à garder : ${k.gardees}. Éditions du résultat : ${k.editions.map((e) => `${e.nom.toUpperCase()} ${e.n}`).join(", ")}. ${k.motif}`;
  a.querySelector(".impressions .echanges").append(...k.changements.map(impression));
  appliquer(k, a);
  return a;
}

function retenues(a, cochees = true) {
  const r = { echanges: [], ajouts: [], retraits: [], impressions: [], terrains_ajoutes: [], terrains_retires: [] };
  for (const c of a.querySelectorAll(".prendre input")) if (c.checked === cochees) c.retenir(r);
  return r;
}

function appliquer(k, a) {
  const { nom, total } = fiche;
  const f = a.querySelector(".appliquer");
  const compter = () => {
    const r = retenues(a);
    const n = r.echanges.length + r.ajouts.length + r.retraits.length + r.impressions.length + r.terrains_ajoutes.length + r.terrains_retires.length;
    const apres = total + r.ajouts.length - r.retraits.length + r.terrains_ajoutes.length - r.terrains_retires.length;
    const terrains = k.terrains.n + r.terrains_ajoutes.length - r.terrains_retires.length;
    f.querySelector(".compte").textContent = n ? `${n} coché${n > 1 ? "s" : ""} ; le deck aura ${apres} cartes${apres === 100 ? "" : ", au lieu de 100"}, dont ${terrains} terrains.` : "Rien de coché.";
    f.querySelector("button").disabled = !n;
  };
  a.addEventListener("change", compter);
  for (const b of a.querySelectorAll(".tout")) {
    const cases = [...b.parentElement.querySelectorAll(".prendre input")];
    b.hidden = cases.length < 2;
    b.addEventListener("click", () => {
      const cocher = cases.some((c) => !c.checked);
      for (const c of cases) c.checked = cocher;
      compter();
    });
  }
  compter();
  brancher(f, "submit", async () => {
    try {
      await modifier("Appliquer", { deck: nom, empreinte: k.empreinte, retenues: retenues(a), ecartees: retenues(a, false) });
    } catch (e) {
      // la liste a pu changer ailleurs : montrer les propositions à jour avec la raison
      donnees = null;
      await afficher({ garder: true });
      throw e;
    }
  });
}

/** Une barre par valeur de mana ; les nombres sont écrits, la barre n'est qu'une aide. */
function courbe(d, zone) {
  const sorts = d.courbe.reduce((t, n) => t + n, 0);
  zone.hidden = !sorts;
  if (!sorts) return;
  zone.querySelector("figcaption").textContent = `Sorts par valeur de mana, sans le commandant ; ${nombre(d.moyenne, 2)} en moyenne`;
  const haut = Math.max(...d.courbe);
  zone.querySelector("ol").append(...d.courbe.map((n, i) => {
    const li = el("li");
    const mana = i === d.courbe.length - 1 ? `${i}+` : `${i}`;
    li.title = `${n} sort${n > 1 ? "s" : ""} à ${mana} mana`;
    li.setAttribute("aria-label", li.title);
    const colonne = el("div", undefined, "colonne");
    const barre = el("span", undefined, "barre");
    barre.style.height = `${n / haut * 5}rem`; // le reste de la colonne est pour le nombre
    colonne.append(el("span", n || ""), barre);
    li.append(colonne, el("span", mana, "mana"));
    return li;
  }));
}

function deck(d, vue) {
  const a = copie("modele-deck");
  a.querySelector(".nom").textContent = lisible(d.nom);
  a.querySelector(".resume").textContent = d.liste ? `${d.total} cartes, commandant compris${d.courbe.length ? `, dont ${d.terrains} terrains` : ""}` : "Aucune liste";
  if (d.game_changers.length) a.querySelector(".resume").textContent += ` ; ${d.game_changers.length} Game Changer${d.game_changers.length > 1 ? "s" : ""} (${d.game_changers.join(", ")}) : bracket ${d.bracket} au moins`;
  courbe(d, a.querySelector(".courbe"));
  const lien = d.adresses.find((x) => x.sorte === "moxfield");
  a.querySelector(".moxfield").hidden = !lien;
  if (lien) a.querySelector(".moxfield a").href = lien.url;
  for (const [v, suite] of [["cartes", ""], ["propositions", "/propositions"]]) {
    const vers = a.querySelector(`.vue-${v}`);
    vers.href = `#${encodeURIComponent(d.nom)}${suite}`;
    if (v === vue) vers.setAttribute("aria-current", "page");
  }
  return a;
}

async function chargerDeck(nom, vue) {
  const d = await lire(`/api/deck?nom=${encodeURIComponent(nom)}`);
  fiche = d;
  const a = deck(d, vue);
  let contenu;
  if (vue === "propositions") {
    // un refus (carte inconnue, liste absente) ne doit pas cacher le deck
    contenu = await lire(`/api/conseils?nom=${encodeURIComponent(nom)}`).then(vuePropositions, (e) => el("p", e.message));
  } else contenu = await vueCartes(d);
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

const FAMILLES = { cartes: "Sorts et créatures", artefacts: "Artefacts et enchantements", cailloux: "Artefacts à mana", terrains: "Terrains", basiques: "Terrains de base" };
const CRITERES = { bordure: "Bordure", cadre: "Cadre", effets: "Effets de cadre", promos: "Promotions", full_art: "Illustration pleine carte", textless: "Sans texte", foil_seul: "Seulement en foil", numerique: "Numérique (Arena, MTGO)", types_de_set: "Type d'édition" };
const VALEURS = {
  "*": "Toutes les autres", oui: "Oui", non: "Non",
  bordure: { black: "Noire", white: "Blanche", borderless: "Sans bordure", silver: "Argentée", gold: "Dorée", yellow: "Jaune" },
  cadre: { 1993: "1993, premières éditions", 1997: "1997, ancien", 2003: "2003, moderne", 2015: "2015, actuel", future: "Futuriste" },
  effets: { showcase: "Vitrine (showcase)", extendedart: "Illustration étendue", inverted: "Inversé", etched: "Gravé", legendary: "Légendaire", colorshifted: "Couleurs décalées" },
};
const NIVEAUX_STYLE = { favoriser: "Favorisé", accepter: "Accepté", second: "Second choix", ecarter: "Écarté", dernier: "Dernier recours", jamais: "Jamais" };

const nomValeur = (critere, v) => VALEURS[v] ?? VALEURS[critere]?.[v] ?? v;

function styles(p) {
  const a = copie("modele-styles");
  const styliser = (critere, valeur, niveau, edition = "") => modifier("Styliser", { style: { famille: p.famille, edition, critere, valeur, niveau } });
  a.querySelector(".familles").append(...Object.entries(FAMILLES).map(([f, titre]) => {
    const lien = el("a", titre);
    lien.href = `#/styles/${f}`;
    if (f === p.famille) lien.setAttribute("aria-current", "page");
    return lien;
  }));
  a.querySelector(".heritage").textContent = p.parentes.length
    ? `Sans réglage propre, « ${FAMILLES[p.famille]} » suit : ${p.parentes.map((f) => FAMILLES[f]).join(", puis ")}.`
    : "Les autres familles suivent ces réglages quand elles n'ont pas le leur.";
  a.querySelector(".criteres").append(...p.criteres.map((c) => {
    const d = copie("modele-critere");
    d.classList.add(c.critere); // pour rester ouvert après un changement
    const propres = c.valeurs.filter((v) => v.niveau).length;
    d.querySelector("summary").textContent = CRITERES[c.critere] + (propres ? ` (${propres} réglé${propres > 1 ? "s" : ""})` : "");
    d.querySelector("ul").append(...c.valeurs.map((v) => valeur(c.critere, v, p.famille, styliser)));
    return d;
  }));

  const accepte = a.querySelector(".accepte form");
  accepte.elements.niveau.value = p.favoris_acceptent_tout;
  brancher(accepte, "submit", (v) => styliser("favoris_acceptent_tout", "", v.niveau));
  a.querySelector(".favoris").textContent = p.favoris.length ? `Éditions prises d'abord pour cette famille, dans l'ordre : ${p.favoris.map((f) => (f === "*" ? "tes favorites" : f)).join(" ; ")}.` : "Éditions prises d'abord : tes favorites.";

  a.querySelector(".exceptions ul").append(...p.exceptions.map((x) => etiquette(`${x.edition.toUpperCase()} : ${CRITERES[x.critere]} ${nomValeur(x.critere, x.valeur)}, ${NIVEAUX_STYLE[x.niveau].toLowerCase()}`, () => styliser(x.critere, x.valeur, "", x.edition))));
  const f = a.querySelector(".exceptions form");
  choisirDans(f.elements.critere, CRITERES);
  choisirDans(f.elements.niveau, NIVEAUX_STYLE);
  const valeurs = () => {
    const c = p.criteres.find((x) => x.critere === f.elements.critere.value);
    f.elements.valeur.replaceChildren();
    for (const v of c.valeurs) f.elements.valeur.add(new Option(nomValeur(c.critere, v.valeur), v.valeur));
  };
  f.elements.critere.addEventListener("change", valeurs);
  valeurs();
  brancher(f, "submit", (v) => styliser(v.critere, v.valeur, v.niveau, v.edition.trim()));
  return a;
}

function valeur(critere, v, famille, styliser) {
  const li = copie("modele-valeur");
  const nom = nomValeur(critere, v.valeur);
  li.querySelector(".sans-image").textContent = nom;
  illustrer(li, v.image);
  li.querySelector(".legende").textContent = nom;
  // sans réglage propre : d'où vient celui qui s'applique
  const origine = v.niveau || !v.source ? "" : ` ; suit ${v.source === famille ? "" : `${FAMILLES[v.source]}, `}${v.generale ? "toutes les autres" : nom.toLowerCase()}`;
  li.querySelector(".impression").textContent = (v.valeur === "*" ? "valeurs sans réglage" : `${nombre(v.impressions)} impressions`) + origine;
  li.querySelector(".reglage span").textContent = CRITERES[critere];
  const s = li.querySelector("select");
  s.add(new Option(v.niveau ? "Retirer ce réglage" : `↳ ${NIVEAUX_STYLE[v.effet]}`, ""));
  choisirDans(s, NIVEAUX_STYLE);
  s.value = v.niveau;
  s.classList.toggle("propre", Boolean(v.niveau));
  s.setAttribute("aria-label", `${CRITERES[critere]}, ${nom}`);
  brancher(s, "change", async () => {
    try {
      await styliser(critere, v.valeur, s.value);
    } catch (e) {
      s.value = v.niveau; // refusé : montrer ce qui est enregistré
      throw e;
    }
  });
  return li;
}

const SORTES_BUT = { tribal: "type de créature", "mot-cle": "mot-clé", style: "style" };
const nomBut = (b) => `${SORTES_BUT[b.sorte] ?? b.sorte} ${b.nom}`;
let voeu = null; // demande et dernier aperçu : la page est refaite après « Créer ce deck », sa liste doit rester

/** Ce que la description a donné, mot par mot. */
function compris(lu) {
  const lignes = [
    ...lu.reconnus.map((r) => `« ${r.mots} » : ${nomBut(r.but)}`),
    ...lu.ambigus.map((a) => `« ${a.mots} » : pas retenu, plusieurs sens possibles (${a.buts.map(nomBut).join(" ou ")}). À préciser dans « Buts » : ${a.buts.map((b) => `${b.sorte} ${b.nom}`).join(" ou ")}.`),
  ];
  if (lu.refuses.length) lignes.push(`Écarté par ta description : ${lu.refuses.join(", ")}`);
  if (lu.ignores.length) lignes.push(`Mots sans but connu : ${lu.ignores.join(", ")}`);
  if (!lignes.length) return [];
  const ul = el("ul", undefined, "compris");
  ul.append(...lignes.map((l) => el("li", l)));
  return [ul];
}

function apercu(v) {
  const r = v.reponse;
  if (r.refus) {
    const p = el("p", r.refus, "erreur");
    p.setAttribute("role", "alert");
    return [...compris(r.lu), p];
  }
  if (!r.liste) return [...compris(r.lu), el("p", "Aucun but compris : précise la description, ou donne un but.")];
  const a = copie("modele-apercu");
  a.querySelector("h3").textContent = r.commandants.join(" ; ");
  a.querySelector(".buts").textContent = r.buts.length ? `Buts : ${r.buts.map(nomBut).join(", ")}.` : "Sans but : les cartes les plus jouées dans ces couleurs.";
  const cree = a.querySelector(".cree");
  cree.hidden = !v.nom;
  a.querySelector(".creer").hidden = Boolean(v.nom);
  const lien = cree.querySelector("a");
  lien.textContent = lisible(v.nom);
  lien.href = `#${encodeURIComponent(v.nom)}`;
  // les réglages de l'aperçu affiché, pas ceux du formulaire, qui a pu changer depuis
  brancher(a.querySelector(".creer"), "submit", async ({ nom }) => {
    v.nom = nom.trim();
    try {
      await modifier("Creer", { deck: v.nom, commandants: r.commandants, buts: r.buts, options: r.options, liste: r.liste });
    } catch (e) {
      v.nom = "";
      throw e;
    }
  });
  a.querySelector(".liste").value = r.liste;
  brancher(a.querySelector(".copier"), "click", () => copier(r.liste, "Liste copiée."));
  a.querySelector("pre").textContent = r.bilan;
  a.querySelector(".rayons").append(...rayons(r.cartes));
  return [...compris(r.lu), a];
}

function nouveau() {
  const a = copie("modele-nouveau");
  const f = a.querySelector(".demande");
  const zone = a.querySelector(".apercu");
  completer(f.elements.commandant, "commandant", true);
  completer(f.elements.cartes, "carte", true);
  completer(f.elements.buts, (debut) => {
    const [sorte, nom] = couper(debut);
    return sorte in SORTES_BUT ? [sorte, nom, `${sorte} `] : ["", "", ""];
  }, true);
  if (voeu) {
    for (const [nom, valeur] of Object.entries(voeu.demande)) f.elements[nom].value = valeur;
    zone.append(...apercu(voeu));
  }
  brancher(f, "submit", async (demande) => {
    voeu = null;
    zone.replaceChildren(el("p", "Calcul..."));
    try {
      const reponse = await envoyer("/api/apercu", demande);
      voeu = { demande, reponse, nom: "" };
    } finally {
      zone.replaceChildren(...(voeu ? apercu(voeu) : []));
    }
  });
  brancher(a.querySelector(".coller form"), "submit", async ({ deck, texte }) => {
    await modifier("ImporterListe", { deck: deck.trim(), texte, remplacer: false });
    dire = etat.textContent; // ce qui n'est pas repris doit rester lisible sur la page du deck
    location.hash = `#${encodeURIComponent(deck.trim())}`;
  });
  return a;
}

function chaine(dossier) {
  const a = copie("modele-chaine");
  a.querySelector(".dossier").textContent = dossier;
  const zone = a.querySelector(".resultat");
  const choix = a.querySelector("select");
  for (const d of donnees.decks) if (d.liste) choix.append(new Option(lisible(d.nom), d.nom));
  brancher(a.querySelector("button"), "click", async () => {
    zone.replaceChildren(el("p", "Calcul en cours, quelques secondes..."));
    try {
      const r = await envoyer("/api/chaine", { decks: choix.value ? [choix.value] : [] });
      const decks = el("ul");
      decks.append(...r.decks.map((d) => el("li", d)));
      zone.replaceChildren(...r.sautes.map((t) => el("p", `Deck sauté. ${t}`, "note")), el("p", `${r.ecrites} fichiers écrits, ${r.inchangees} inchangés, ${r.retirees} retirés.`), decks, ...r.avertissements.map((t) => el("p", t, "note")));
    } catch (e) {
      zone.replaceChildren();
      throw e;
    }
  });
  return a;
}

async function accueil() {
  const contenu = [commun(await lire("/api/commun"))];
  if (donnees.sortie && donnees.decks.length) contenu.unshift(chaine(donnees.sortie));
  if (donnees.decks.length === 0) contenu.unshift(el("p", "Aucun deck : crée-en un dans « Nouveau deck », ou lance « mtg importer-liste » sur tes fichiers .txt."));
  return contenu;
}

/** `garder` : après un changement, la page reste où elle était, panneaux ouverts compris. */
async function afficher({ garder = false } = {}) {
  const moi = ++demande;
  try {
    const decks = donnees ?? await lire("/api/decks");
    if (moi !== demande) return;
    donnees = decks;
    const [code, vue] = location.hash.slice(1).split("/");
    const nom = decodeURIComponent(code);
    menu(nom);
    if (nom && !garder) page.replaceChildren(el("p", "Chargement..."));
    if (!nom) fiche = null;
    const famille = vue === "styles" ? location.hash.split("/")[2] : null;
    for (const lien of document.querySelectorAll(".general a")) {
      const ici = !nom && (lien.hash.split("/")[1] ?? "") === (vue ?? "");
      if (ici) lien.setAttribute("aria-current", "page"); else lien.removeAttribute("aria-current");
    }
    const contenu = famille ? [styles(await lire(`/api/styles?famille=${encodeURIComponent(famille)}`))] : nom ? [await chargerDeck(nom, vue === "propositions" ? vue : "cartes")] : vue === "nouveau" ? [nouveau()] : await accueil();
    if (moi !== demande) return;
    document.title = famille ? "Styles d'impression - MTG Organizer" : vue === "nouveau" ? "Nouveau deck - MTG Organizer" : nom ? `${lisible(nom)} - MTG Organizer` : "MTG Organizer";
    const ouverts = [...page.querySelectorAll("details[open]")].map((x) => x.className);
    const y = window.scrollY;
    page.replaceChildren(...contenu);
    if (garder) {
      for (const x of page.querySelectorAll("details")) x.open = ouverts.includes(x.className);
      window.scrollTo(0, y);
      // le bouton utilisé vient d'être remplacé : sans cela, le clavier repartirait du haut
      if (!fenetre.open) page.focus({ preventScroll: true });
      return;
    }
    etat.textContent = dire;
    dire = "";
    window.scrollTo(0, 0);
    if (nom) page.focus({ preventScroll: true });
  } catch (e) {
    if (moi === demande) page.replaceChildren(el("p", e.message));
  }
}

window.addEventListener("hashchange", () => { fenetre.close(); afficher(); });
afficher();
