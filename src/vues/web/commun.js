// Aides communes aux pages servies par controleurs/serveur.py : le DOM est construit avec createElement (jamais de
// HTML assemblé en texte) et les données viennent de l'API JSON, avec le jeton de /api/session.
"use strict";

let JETON = "";

// el("div", {class: "deck", "data-nom": n}, "texte", enfant...) ; null et false sont ignorés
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

const msg = t => { document.getElementById("msg").textContent = t; };

async function api(path, body) {
    const opts = { headers: { "X-Token": JETON } };
    if (body) {
        opts.method = "POST";
        opts.headers["Content-Type"] = "application/json";
        opts.body = JSON.stringify(body);
    }
    const r = await fetch(path, opts);
    if (!r.ok) throw new Error(await r.text());
    return r.json();
}

// Lit le jeton de la session et rend le reste de ses données
async function session() {
    const s = await api("/api/session");
    JETON = s.token;
    return s;
}
