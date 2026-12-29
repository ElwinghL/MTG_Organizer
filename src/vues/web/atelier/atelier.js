// Atelier dans le navigateur (controleurs/web.py) : accueil (liste des decks, nouveau deck) et fiche d'un deck
// (#deck=<nom>). Chaque changement de la fiche est vérifié et enregistré par le serveur, qui renvoie la fiche.
"use strict";

let DECK = null;    // deck de la fiche ou de l'ajout affiché
let AJOUT = false;  // vue : ajout de cartes (sinon fiche)
let ACTIONS = [];   // [[touche, libellé]] des actions de la fiche (session)
let suivi = null;   // minuterie qui relit le journal de l'action en cours
let PROPOSITION = null;  // jeton de la proposition de deck généré, gardée par le serveur

// Proposition du deck généré : l'accueil laisse la place au récapitulatif jusqu'à « Créer » ou « Revenir »
function afficherProposition(p) {
    PROPOSITION = p.jeton;
    $("r-nom").textContent = p.nom;
    $("r-buts").textContent = p.buts.length ? p.buts.join(", ") : "aucun (ajoute-les dans la fiche)";
    $("r-compte").textContent = p.cartes.length + " sorts ; la chaîne pose ensuite les terrains.";
    $("r-cartes").replaceChildren(...p.cartes.map(n => el("li", null, n)));
    $("accueil").hidden = true;
    $("recap").hidden = false;
}

function fermerProposition() {
    PROPOSITION = null;
    $("recap").hidden = true;
    $("accueil").hidden = false;
}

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

// journal de la dernière action du deck : relu chaque seconde tant qu'elle tourne, puis la fiche est relue (l'action
// a pu changer la liste, le dernier passage ou les options)
function afficherJournal(j) {
    const etat = $("action-etat");
    for (const b of $("actions").children) b.disabled = Boolean(j.cmd) && !j.fini;
    $("journal").hidden = !j.cmd;
    if (!j.cmd) { etat.textContent = ""; return; }
    $("journal").textContent = j.texte;
    $("journal").scrollTop = $("journal").scrollHeight;
    etat.className = j.fini ? (j.code === 0 ? "ok" : "echec") : "";
    etat.textContent = "$ " + j.cmd + (j.fini ? (j.code === 0 ? "  ✔ terminé" : "  ✘ échec (code " + j.code + ")") : "  … en cours");
}

async function suivre() {
    clearTimeout(suivi);
    const deck = DECK;
    const j = await api("/api/journal?deck=" + encodeURIComponent(deck));
    if (deck !== DECK || AJOUT) return;  // vue changée entre-temps
    afficherJournal(j);
    if (j.cmd && !j.fini) suivi = setTimeout(() => suivre().catch(erreur), 1000);
    else if (j.fini) afficherFiche(await api("/api/fiche?deck=" + encodeURIComponent(deck)));
}

async function changer(champ, valeur) {
    const f = await api("/api/fiche", { deck: DECK, champ: champ, valeur: valeur });
    afficherFiche(f);
    info(f.message, f.ok);
    return f.ok;
}

const lienAjout = nom => "#ajout=" + encodeURIComponent(nom);

// bouton + ou − d'une carte de l'ajout
const bouton = (nom, delta) => el("button", { type: "button", "data-carte": nom, "data-delta": delta },
    delta > 0 ? "+" : "−");

function afficherAjout(p) {
    document.title = "Atelier : " + p.nom + " (ajout)";
    $("a-titre").textContent = p.nom;
    $("a-compte").textContent = p.compte + " / " + p.taille;
    $("a-courbe").textContent = "Courbe : " + p.courbe.map((n, k) => "MV " + (k === 7 ? "7+" : k) + " : " + n).join(" · ");
    $("a-gauche").tBodies[0].replaceChildren(...(p.gauche.length ? p.gauche.map(c =>
        el("tr", { class: c.au_deck ? "au-deck" : null },
            el("td", null, c.au_deck ? "✔" : ""), el("td", null, c.name),
            el("td", { class: "dim" }, c.rang ? "#" + c.rang : ""), el("td", { class: "dim" }, c.type),
            el("td", null, bouton(c.name, 1), c.au_deck ? bouton(c.name, -1) : null)))
        : [el("tr", null, el("td", { class: "dim" }, "(aucune carte)"))]));
    $("a-droite").tBodies[0].replaceChildren(...(p.droite.length ? p.droite.map(c =>
        el("tr", null, el("td", null, c.name), el("td", { class: "dim" }, c.syn.join(", ")),
            el("td", null, bouton(c.name, 1)))) : [el("tr", null, el("td", { class: "dim" }, "(aucune synergie trouvée)"))]));
}

function afficherCommentaires(r) {
    const lignes = Object.entries(r.commentaires).flatMap(([carte, textes]) => textes.map(t =>
        el("li", null, el("strong", null, carte), " : " + t + " ",
            el("button", { type: "button", "data-carte": carte, "data-texte": t, "aria-label": "Retirer" }, "×"))));
    $("c-liste").replaceChildren(...(lignes.length ? lignes : [el("li", { class: "dim" }, "(aucun commentaire)")]));
}

async function commenter(corps) {
    try {
        afficherCommentaires(await api("/api/commentaires", { deck: DECK, ...corps }));
        return true;
    } catch (e) { erreur(e); return false; }
}

// une réponse arrivée après une frappe plus récente du filtre est ignorée
let filtrage = 0;
async function chargerAjout() {
    const n = ++filtrage;
    const p = await api("/api/ajout?deck=" + encodeURIComponent(DECK) + "&filtre=" + encodeURIComponent($("a-filtre").value));
    if (n === filtrage) afficherAjout(p);
}

async function route() {
    msg("");
    clearTimeout(suivi);
    const m = location.hash.match(/^#(deck|ajout)=(.+)$/);
    DECK = m ? decodeURIComponent(m[2]) : null;
    AJOUT = m !== null && m[1] === "ajout";
    $("accueil").hidden = DECK !== null;
    $("fiche").hidden = DECK === null || AJOUT;
    $("ajout").hidden = !AJOUT;
    $("recap").hidden = true;  // quitter le récapitulatif par un lien : la proposition reste au serveur, sans effet
    try {
        if (DECK === null) {
            document.title = "Atelier";
            await accueil();
        } else if (AJOUT) {
            $("vers-fiche").href = lienDeck(DECK);
            info("Préparation de l'ajout de cartes (synergie)...", true);
            $("a-filtre").value = "";
            await chargerAjout();
            afficherCommentaires(await api("/api/commentaires?deck=" + encodeURIComponent(DECK)));
            msg("");
        } else {
            $("vers-ajout").href = lienAjout(DECK);
            afficherFiche(await api("/api/fiche?deck=" + encodeURIComponent(DECK)));
            await suivre();
        }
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
            if (f.mecanique.value.trim() || f.essentielles.value.trim()) {
                info("Génération du deck (synergie, puis complément des sorts)...", true);
                afficherProposition(await api("/api/generer", {
                    nom: f.nom.value, commandant: f.commandant.value,
                    mecanique: f.mecanique.value, essentielles: f.essentielles.value }));
                info("Relis la proposition : rien n'est écrit avant « Créer le deck ».", true);
                return;
            }
            const r = await api("/api/nouveau", { nom: f.nom.value, commandant: f.commandant.value });
            f.reset();
            location.hash = lienDeck(r.nom);
        } catch (e) { erreur(e); }
    });
    $("r-creer").addEventListener("click", async () => {
        try {
            const r = await api("/api/nouveau", { jeton: PROPOSITION });
            $("nouveau").reset();
            fermerProposition();
            location.hash = lienDeck(r.nom);
        } catch (e) { erreur(e); }
    });
    $("r-revenir").addEventListener("click", () => {
        fermerProposition();
        info("Génération annulée : rien n'a été écrit.", true);
    });
    $("a-filtre").addEventListener("input", () => chargerAjout().catch(erreur));
    $("commenter").addEventListener("submit", async ev => {
        ev.preventDefault();
        if (await commenter({ carte: $("c-carte").value, texte: $("c-texte").value })) $("c-texte").value = "";
    });
    $("c-liste").addEventListener("click", ev => {
        const b = ev.target.dataset;
        if (b.carte !== undefined) commenter({ carte: b.carte, texte: b.texte, retirer: true });
    });
    document.querySelector("#ajout .colonnes").addEventListener("click", async ev => {
        const b = ev.target.dataset;
        if (b.carte === undefined) return;
        try {
            const p = await api("/api/ajout", { deck: DECK, carte: b.carte, delta: Number(b.delta),
                                                filtre: $("a-filtre").value });
            afficherAjout(p);
            info(p.message, p.ok);
        } catch (e) { erreur(e); }
    });
    window.addEventListener("hashchange", route);
    $("actions").addEventListener("click", async ev => {
        const t = ev.target.dataset.action;
        if (t === undefined) return;
        try {
            afficherJournal(await api("/api/action", { deck: DECK, action: t, presse_papier: $("presse-papier").checked }));
            await suivre();
        } catch (e) { erreur(e); }
    });
    try {
        ACTIONS = (await session()).actions;
    } catch (e) { erreur(e); return; }
    $("actions").replaceChildren(...ACTIONS.map(([t, lab]) => el("button", { type: "button", "data-action": t }, lab)));
    await route();
}

init();
