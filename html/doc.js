// Page de la doc du projet en HTML (entrée doc --html) : les données de la page (blocs du Markdown, liste des pages)
// sont dans le <script id="donnees"> écrit par controleurs/doc.py ; le DOM est construit ici avec createElement,
// jamais de HTML assemblé en texte. La page s'ouvre aussi en file:// : aucune requête.
"use strict";

// el("a", {href: h}, "texte", enfant...) ; null et false sont ignorés (comme commun.js)
function el(tag, attrs, ...enfants) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
        if (v === null || v === undefined || v === false) continue;
        if (k === "class") e.className = v;
        else e.setAttribute(k, v);
    }
    for (const c of enfants) {
        if (c === null || c === undefined || c === false) continue;
        e.append(c instanceof Node ? c : document.createTextNode(String(c)));
    }
    return e;
}

const LIGNE = {
    texte: n => document.createTextNode(n.v),
    code: n => el("code", null, n.v),
    gras: n => el("strong", null, ...enLigne(n.contenu)),
    italique: n => el("em", null, ...enLigne(n.contenu)),
    lien: n => el("a", {href: n.href}, ...enLigne(n.contenu)),
    image: n => el("img", {src: n.src, alt: n.alt}),
};

function enLigne(contenu) {
    return contenu.map(n => {
        const f = LIGNE[n.t];
        if (!f) throw new Error(`élément en ligne inconnu : ${n.t}`);
        return f(n);
    });
}

const BLOC = {
    titre: b => el(`h${b.niveau}`, {id: b.id}, ...enLigne(b.contenu)),
    para: b => el("p", null, ...enLigne(b.contenu)),
    code: b => el("pre", null, el("code", {class: b.langue ? `langue-${b.langue}` : null}, b.texte)),
    liste: b => el(b.ordonnee ? "ol" : "ul", null, ...b.elements.map(e => el("li", null, ...blocs(e)))),
    tableau: b => el("table", null,
        el("thead", null, el("tr", null, ...b.entetes.map(c => el("th", null, ...enLigne(c))))),
        el("tbody", null, ...b.lignes.map(l => el("tr", null, ...l.map(c => el("td", null, ...enLigne(c))))))),
    callout: b => el("div", {class: `callout callout-${b.genre}`},
        b.titre.length ? el("div", {class: "callout-titre"}, ...enLigne(b.titre)) : null,
        ...blocs(b.contenu)),
};

function blocs(liste) {
    return liste.map(b => {
        const f = BLOC[b.t];
        if (!f) throw new Error(`bloc inconnu : ${b.t}`);
        return f(b);
    });
}

function navigation(d) {
    const nav = document.getElementById("pages");
    let groupe = null;
    for (const p of d.pages) {
        const g = p.href.includes("/") ? "Code" : "Projet";
        if (g !== groupe) {
            nav.append(el("div", {class: "groupe"}, g));
            groupe = g;
        }
        const courante = p.href === d.page;
        nav.append(el("a", {href: d.racine + p.href, class: courante ? "courante" : null, title: p.titre}, p.titre));
    }
}

const donnees = JSON.parse(document.getElementById("donnees").textContent);
navigation(donnees);
document.getElementById("contenu").append(...blocs(donnees.blocs));
if (location.hash) document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView();
