// Logique sans VSCodium (testée par test_liens.js) : liens [[Cartes/Nom]] des commentaires Python.
"use strict";

const LIEN = /\[\[Cartes\/([^\]|#]+)(?:\|[^\]]*)?\]\]/g;

// Liens d'une ligne, seulement après le « # » d'un commentaire (pas dans une chaîne de code).
function liensDeLigne(ligne) {
    const diese = ligne.indexOf("#");
    if (diese < 0) return [];
    const out = [];
    for (const m of ligne.matchAll(LIEN)) {
        if (m.index > diese) out.push({ debut: m.index, fin: m.index + m[0].length, nom: m[1].trim() });
    }
    return out;
}

// Texte tapé après « [[Cartes/ » dans un commentaire, ou null hors de ce contexte (complétion).
function saisieEnCours(avantCurseur) {
    const diese = avantCurseur.indexOf("#");
    const m = /\[\[Cartes\/([^\]|#]*)$/.exec(avantCurseur);
    return diese >= 0 && m && m.index > diese ? m[1] : null;
}

// Début de la note (après l'en-tête YAML, jusqu'à la première section « ## »), liens réduits à leur texte.
function extrait(note) {
    let corps = note.replace(/^---\n[\s\S]*?\n---\n/, "");
    const section = corps.search(/^## /m);
    if (section >= 0) corps = corps.slice(0, section);
    return corps.replace(/\[\[[^\]|]*\|([^\]]*)\]\]/g, "$1").replace(/\[\[([^\]]*)\]\]/g, "$1").trim();
}

module.exports = { liensDeLigne, saisieEnCours, extrait };
