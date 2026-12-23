// Page d'accueil de l'atelier : la liste des decks vient de /api/decks (controleurs/web.py).
"use strict";

function ligne(d) {
    const passage = d.passage ? d.passage[0] + " (" + d.passage[1] + ")" : "jamais";
    return el("tr", { class: d.en_cours ? "en-cours" : null, "data-nom": d.nom },
        el("td", null, d.nom),
        el("td", null, d.en_cours ? "en cours" : "prêt"),
        el("td", { class: d.passage ? null : "vide" }, passage));
}

async function init() {
    try {
        await session();
        const decks = await api("/api/decks");
        document.querySelector("#decks tbody").append(...decks.map(ligne));
        if (!decks.length) msg("Aucun deck dans decklist/ ni dans originaux/.");
    } catch (e) { msg("Erreur : " + e.message); }
}

init();
