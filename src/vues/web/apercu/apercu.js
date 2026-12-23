// Page d'aperçu des impressions : tout le contenu vient de l'API JSON de apercu_prints.py et le DOM est construit
// ici avec createElement (jamais de HTML assemblé en texte).
"use strict";

const JETONS = "__jetons__";
const REGLAGES = "__reglages__";
let S = null;           // session : {token, premier, decks, etats, origines}
let DECK = null;        // deck affiché (null en mode Jetons)
let current = null;     // tuile dont le panneau est ouvert

// el("div", {class: "tile", "data-set": "cmm"}, "texte", enfant...) ; null et false sont ignorés
function el(tag, attrs, ...enfants) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
        if (v === null || v === undefined || v === false) continue;
        if (k === "class") e.className = v;
        else if (k === "text") e.textContent = v;
        else e.setAttribute(k, v);
    }
    for (const c of enfants) {
        if (c === null || c === undefined || c === false) continue;
        e.append(c instanceof Node ? c : document.createTextNode(String(c)));
    }
    return e;
}

const msg = t => { document.getElementById("msg").textContent = t; };

async function api(path, body) {
    const opts = { headers: { "X-Token": S ? S.token : "" } };
    if (body) {
        opts.method = "POST";
        opts.headers["Content-Type"] = "application/json";
        opts.body = JSON.stringify(body);
    }
    const r = await fetch(path, opts);
    if (!r.ok) throw new Error(await r.text());
    return r.json();
}

function origine(o) {
    return el("span", { class: "o o-" + o }, S.origines[o]);
}

function image(img, nom) {
    return img ? el("img", { class: "img", loading: "lazy", src: img }) : el("div", { class: "img ph" }, nom);
}

// Tuile d'un jeton (page d'un deck et mode Jetons)
function tuileJeton(j, lbl, titre) {
    return el("div", { class: "tile", "data-key": j.key, "data-name": j.name, "data-set": j.set, "data-num": j.num,
                       title: titre },
        image(j.img, j.name), el("div", null, j.name), el("div", { class: "cap" }, j.set.toUpperCase() + " " + j.num),
        origine(j.origine), lbl && el("div", { class: "lbl" }, lbl));
}

async function pageDeck(deck) {
    const page = await api("/api/deck?deck=" + encodeURIComponent(deck));
    document.title = "Impressions : " + page.deck;
    const g = document.getElementById("grille");
    for (const sec of page.sections) {
        g.append(el("h2", { class: "sec" }, sec.titre));
        for (const c of sec.cartes) {
            const data = { "data-name": c.name, "data-set": c.set, "data-num": c.num };
            if (c.hors) {
                g.append(el("div", Object.assign({ class: "tile off", style: "cursor:default" }, data),
                    image(c.img, c.name), el("div", null, c.name), el("div", { class: "lbl" }, c.hors)));
                continue;
            }
            g.append(el("div", Object.assign({ class: "tile" }, data), image(c.img, c.name),
                el("div", null, c.qty + " " + c.name), el("div", { class: "cap" }, c.set.toUpperCase() + " " + c.num),
                origine(c.origine)));
        }
    }
    if (page.jetons.length) g.append(el("h2", { class: "sec" }, "Jetons"));
    for (const j of page.jetons) g.append(tuileJeton(j));
}

async function pageJetons() {
    const jetons = await api("/api/jetons");
    document.title = "Impressions : Jetons (tous les decks)";
    const g = document.getElementById("grille");
    g.append(el("p", { class: "intro" }, "Jetons créés par les cartes de toutes les decklists. Sans forçage, le vault ",
        "choisit pour chaque deck le set de jetons d'un set du deck. Clic sur un jeton : ", el("b", null, "Forcer"),
        " une impression pour tous les decks, ou ", el("b", null, "Laisser faire l’algo"), "."));
    for (const j of jetons) {
        const note = j.variantes ? " · " + j.variantes + " impressions selon le deck" : "";
        g.append(tuileJeton(j, j.decks.length + " deck(s)" + note, j.decks.join(", ")));
    }
}

// Niveau donné à une valeur par la famille elle-même, ou null
function niveauPropre(reglages, fam, crit, v) {
    const niveaux = (reglages[fam] || {})[crit] || {};
    return Object.keys(niveaux).find(n => niveaux[n].includes(v)) || null;
}

// Niveau qui s'applique sans réglage propre de la valeur, comme esthetique.Regles.niveau : la valeur dans les
// familles parentes (la plus proche d'abord), sinon « * » dans la famille puis ses parentes ; null : acceptée
function niveauHerite(E, fam, crit, v) {
    const chaine = [];
    for (let f = fam; f; f = E.familles[f]) chaine.push(f);
    for (const [val, familles] of [[v, chaine.slice(1)], ["*", chaine]]) {
        if (val === "*" && v === "*") continue;
        for (const f of familles) {
            const n = niveauPropre(E.reglages, f, crit, val);
            if (n) return n + " (" + (val === "*" ? "* " : "") + f + ")";
        }
    }
    return null;
}

// Écran des réglages esthétiques : une liste déroulante par valeur connue de chaque critère, par famille
function rendreReglages(E) {
    const g = document.getElementById("grille");
    const haut = g.scrollTop;
    // blocs ouverts par l'utilisateur : restent ouverts après un changement
    const ouverts = new Set([...g.querySelectorAll("details.crit[open]")].map(d => d.dataset.cle));
    g.replaceChildren(el("p", { class: "intro" }, "Réglages esthétiques (config/sets_config.json, « esthetique ») : ",
        "pour chaque valeur, son niveau dans la famille ; « — » : celui de la famille parente, sinon accepté. ",
        "Effet à la prochaine homogénéisation. Les favoris et réglages par set des familles se règlent dans le fichier."));
    for (const fam of Object.keys(E.familles)) {
        const parente = E.familles[fam];
        const bloc = el("div", { class: "fam" }, el("h2", { class: "sec" }, fam, parente && el("small", null,
            " hérite de " + parente)));
        for (const [crit, valeurs] of Object.entries(E.criteres)) {
            const propres = (E.reglages[fam] || {})[crit];
            const cle = fam + "/" + crit;
            const det = el("details", { class: "crit", "data-cle": cle, open: propres || ouverts.has(cle) ? "" : null },
                el("summary", null, crit,
                propres && el("small", null, " · " + Object.entries(propres).map(([n, v]) => n + " : " +
                    v.join(", ")).join(" ; "))));
            const vals = valeurs.includes("*") ? valeurs : ["*", ...valeurs];
            det.append(el("div", { class: "vals" }, ...vals.map(v => {
                const propre = niveauPropre(E.reglages, fam, crit, v), herite = niveauHerite(E, fam, crit, v);
                const select = el("select", { "data-fam": fam, "data-crit": crit, "data-val": v },
                    el("option", { value: "" }, "— " + (herite || "accepter")),
                    ...E.niveaux.map(n => el("option", { selected: n === propre }, n)));
                const effectif = (propre || herite || "accepter").split(" ")[0];
                return el("label", { class: "val n-" + effectif }, v === "*" ? "* (autres)" : v, select);
            })));
            bloc.append(det);
        }
        g.append(bloc);
    }
    g.scrollTop = haut;
}

async function pageReglages() {
    document.title = "Impressions : réglages esthétiques";
    const E = await api("/api/esthetique");
    rendreReglages(E);
    document.getElementById("grille").addEventListener("change", async e => {
        const s = e.target.closest("select[data-fam]");
        if (!s) return;
        try {
            E.reglages = await api("/api/esthetique", { famille: s.dataset.fam, critere: s.dataset.crit,
                valeur: s.dataset.val, niveau: s.value || null });
            msg(s.dataset.fam + " · " + s.dataset.crit + " · " + s.dataset.val + " → " + (s.value || "hérité") +
                " (enregistré ; effet à la prochaine homogénéisation)");
        } catch (err) { msg("Erreur : " + err.message); }
        rendreReglages(E);
    });
}

async function showPrints(tile) {
    document.querySelectorAll(".tile.sel").forEach(t => t.classList.remove("sel"));
    tile.classList.add("sel");
    current = tile;
    const panel = document.getElementById("panel");
    panel.style.display = "block";
    panel.replaceChildren("Chargement...");
    const jeton = Boolean(tile.dataset.key);
    try {
        const sets = await api(jeton ? "/api/token_prints?key=" + encodeURIComponent(tile.dataset.key)
            : "/api/prints?deck=" + encodeURIComponent(DECK) + "&card=" + encodeURIComponent(tile.dataset.name));
        const titre = el("h2", null, tile.dataset.name, jeton && el("button", { class: "free" }, "Laisser faire l’algo"),
            el("button", { class: "close" }, "Fermer"));
        panel.replaceChildren(titre, ...sets.map(s => {
            const etats = s.state && el("span", { class: "st" }, ...S.etats.map(([k, l]) =>
                el("button", { "data-s": k, class: k === s.state ? "act" : null }, l)));
            const h3 = el("h3", null, s.name + " ",
                el("small", null, "(" + s.code.toUpperCase() + (s.rel ? " · " + s.rel.slice(0, 4) : "") + ")"), etats);
            const row = el("div", { class: "row" }, ...s.prints.map(p => {
                const cur = s.code === tile.dataset.set && p.num === tile.dataset.num;
                return el("div", { class: "pr " + p.cls + (cur ? " cur" : "") },
                    el("a", { href: p.img.replace("/small/", "/normal/"), target: "_blank" },
                        el("img", { loading: "lazy", src: p.img })),
                    el("div", null, s.code.toUpperCase() + " " + p.num), el("div", { class: "lbl" }, p.lbl),
                    el("button", { class: "pick", "data-num": p.num }, jeton ? "Forcer" : "Choisir"));
            }));
            return el("div", { class: "set", "data-set": s.code }, h3, row);
        }));
    } catch (e) {
        panel.textContent = "Erreur : " + e.message;
    }
}

// Tuile mise à jour après un choix : nouvelle image, légende, origine « choisi »
function marquerChoisi(code, num, img) {
    current.dataset.set = code;
    current.dataset.num = num;
    current.querySelector(".img").replaceWith(image(img, current.dataset.name));
    current.querySelector(".cap").textContent = code.toUpperCase() + " " + num;
    current.querySelector(".o").replaceWith(origine("choisi"));
}

document.addEventListener("click", async e => {
    const tile = e.target.closest(".tile:not(.off)");
    if (tile) { showPrints(tile); return; }
    if (e.target.closest(".close")) { document.getElementById("panel").style.display = "none"; return; }
    const st = e.target.closest(".st button");
    if (st) {
        const code = st.closest(".set").dataset.set, state = st.dataset.s;
        try {
            await api("/api/set", { set: code, state: state });
            document.querySelectorAll('.set[data-set="' + code + '"] .st button')
                .forEach(b => b.classList.toggle("act", b.dataset.s === state));
            msg(code.toUpperCase() + " → " + state + " (enregistré ; effet à la prochaine homogénéisation)");
        } catch (err) { msg("Erreur : " + err.message); }
        return;
    }
    if (e.target.closest(".free") && current) {
        try { await api("/api/token", { key: current.dataset.key }); location.reload(); }
        catch (err) { msg("Erreur : " + err.message); }
        return;
    }
    const pick = e.target.closest(".pick");
    if (!pick || !current) return;
    const code = pick.closest(".set").dataset.set, num = pick.dataset.num;
    try {
        if (current.dataset.key) {
            const r = await api("/api/token", { key: current.dataset.key, set: code, num: num });
            marquerChoisi(code, num, r.img);
            msg(current.dataset.name + " → " + code.toUpperCase() + " " + num + " (forcé pour tous les decks)");
        } else {
            const r = await api("/api/print", { deck: DECK, card: current.dataset.name, set: code, num: num });
            marquerChoisi(code, num, r.img);
            msg(current.dataset.name + " → " + code.toUpperCase() + " " + num + " (tous les decks ; " + r.lines +
                " ligne(s) réécrite(s) dans ce deck" + (r.commandant ? " ; commandant : config/commandants.json" : "") + ")");
        }
        showPrints(current);
    } catch (err) { msg("Erreur : " + err.message); }
});

async function init() {
    try {
        S = await api("/api/session");
    } catch (e) {
        msg("Erreur : " + e.message);
        return;
    }
    const q = new URLSearchParams(location.search);
    const mode = q.get("mode");
    const jetons = mode === "jetons", reglages = mode === "reglages";
    DECK = jetons || reglages ? null : (q.get("deck") || S.premier);
    const select = document.getElementById("deck");
    select.append(...S.decks.map(d => el("option", { selected: d === DECK }, d)),
        el("option", { value: JETONS, selected: jetons }, "Jetons (tous les decks)"),
        el("option", { value: REGLAGES, selected: reglages }, "Réglages esthétiques"));
    select.addEventListener("change", e => {
        const v = e.target.value;
        location = v === JETONS ? "/?mode=jetons" : v === REGLAGES ? "/?mode=reglages" : "/?deck=" + encodeURIComponent(v);
    });
    try {
        await (jetons ? pageJetons() : reglages ? pageReglages() : pageDeck(DECK));
    } catch (e) { msg("Erreur : " + e.message); }
}

init();
