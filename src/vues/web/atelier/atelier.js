// Atelier dans le navigateur (controleurs/web.py) : accueil (liste des decks, nouveau deck) et fiche d'un deck
// (#deck=<nom>). Chaque changement de la fiche est vérifié et enregistré par le serveur, qui renvoie la fiche.
"use strict";

let DECK = null;    // deck de la fiche affichée

const $ = id => document.getElementById(id);

function erreur(e) {
    msg("Erreur : " + e.message);
    $("msg").className = "erreur";
}

function info(t, ok) {
    msg(t);
    $("msg").className = ok ? "" : "erreur";
}

const lienDeck = nom => "#deck=" + encodeURIComponent(nom);

function ligne(d) {
    const passage = d.passage ? d.passage[0] + " (" + d.passage[1] + ")" : "jamais";
    return el("tr", { class: d.en_cours ? "en-cours" : null },
        el("td", null, el("a", { href: lienDeck(d.nom) }, d.nom)),
        el("td", null, d.en_cours ? "en cours" : "prêt"),
        el("td", { class: d.passage ? null : "vide" }, passage));
}

async function accueil() {
    const decks = await api("/api/decks");
    document.querySelector("#decks tbody").replaceChildren(...decks.map(ligne));
    if (!decks.length) info("Aucun deck dans decklist/ ni dans originaux/ : crée-en un ci-dessous.", true);
}

function afficherFiche(f) {
    document.title = "Atelier : " + f.nom;
    $("titre").textContent = f.nom;
    const r = f.resume;
    $("resume").textContent = r.cartes + " cartes · " + r.terrains + " terrains · MV moy. " + r.mv.toFixed(2) +
        " · dernier passage : " + (f.passage ? f.passage[0] + " (" + f.passage[1] + ")" : "jamais");
    $("f-commandant").valeur.value = f.commandant.join(" ; ");
    $("f-options").valeur.value = f.options.join(" ");
    $("buts").replaceChildren(...(f.buts.length ? f.buts.map((b, i) =>
        el("li", null, b, el("button", { type: "button", "data-i": i }, "Retirer"))) : [el("li", null, "(aucun but)")]));
}

async function changer(champ, valeur) {
    const f = await api("/api/fiche", { deck: DECK, champ: champ, valeur: valeur });
    afficherFiche(f);
    info(f.message, f.ok);
    return f.ok;
}

async function route() {
    msg("");
    const m = location.hash.match(/^#deck=(.+)$/);
    DECK = m ? decodeURIComponent(m[1]) : null;
    $("accueil").hidden = DECK !== null;
    $("fiche").hidden = DECK === null;
    try {
        if (DECK === null) {
            document.title = "Atelier";
            await accueil();
        } else afficherFiche(await api("/api/fiche?deck=" + encodeURIComponent(DECK)));
    } catch (e) { erreur(e); }
}

// formulaire de la fiche : son champ « valeur » est envoyé tel quel
function surEnvoi(id, champ, vider) {
    $(id).addEventListener("submit", async ev => {
        ev.preventDefault();
        try {
            if (await changer(champ, ev.target.valeur.value) && vider) ev.target.valeur.value = "";
        } catch (e) { erreur(e); }
    });
}

// propositions du serveur (mêmes que l'atelier du terminal) dans la datalist du champ ; une réponse arrivée après
// une frappe plus récente est ignorée
const demandes = {};
async function proposer(input) {
    const champ = input.dataset.champ, n = (demandes[champ] || 0) + 1;
    demandes[champ] = n;
    const props = await api("/api/completer?champ=" + champ + "&texte=" + encodeURIComponent(input.value));
    if (demandes[champ] !== n) return;
    input.list.replaceChildren(...props.map(p => el("option", { value: p.valeur, label: p.vu })));
}

async function init() {
    for (const input of document.querySelectorAll("input[data-champ]")) {
        input.addEventListener("input", () => proposer(input).catch(erreur));
    }
    surEnvoi("f-commandant", "commandant", false);
    surEnvoi("f-but", "but", true);
    surEnvoi("f-options", "options", false);
    $("buts").addEventListener("click", async ev => {
        const i = ev.target.dataset.i;
        if (i === undefined) return;
        try { await changer("retirer", Number(i)); } catch (e) { erreur(e); }
    });
    $("nouveau").addEventListener("submit", async ev => {
        ev.preventDefault();
        const f = ev.target;
        try {
            const r = await api("/api/nouveau", { nom: f.nom.value, commandant: f.commandant.value });
            f.reset();
            location.hash = lienDeck(r.nom);
        } catch (e) { erreur(e); }
    });
    window.addEventListener("hashchange", route);
    try {
        await session();
    } catch (e) { erreur(e); return; }
    await route();
}

init();
