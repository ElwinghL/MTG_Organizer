// node --test outils/vscode-liens-vault/test_liens.js (lancé aussi par tests/test_extension_vault.py)
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const { liensDeLigne, saisieEnCours, extrait } = require("./liens.js");

test("liens des commentaires seulement", () => {
    const l = "    # [[Cartes/Smothering Tithe]] ; [[Cartes/Apple of Eden, Isu Relic|Apple]] : pioche d'un autre";
    assert.deepStrictEqual(liensDeLigne(l).map(x => x.nom), ["Smothering Tithe", "Apple of Eden, Isu Relic"]);
    assert.strictEqual(l.slice(liensDeLigne(l)[0].debut, liensDeLigne(l)[0].fin), "[[Cartes/Smothering Tithe]]");
    assert.deepStrictEqual(liensDeLigne('x = "[[Cartes/Sol Ring]]"'), []);
    assert.deepStrictEqual(liensDeLigne('x = "[[Cartes/Sol Ring]]"  # rien'), []);
});

test("saisie après [[Cartes/ dans un commentaire", () => {
    assert.strictEqual(saisieEnCours("# [[Cartes/Smoth"), "Smoth");
    assert.strictEqual(saisieEnCours("# [[Cartes/"), "");
    assert.strictEqual(saisieEnCours("# [[Cartes/Sol Ring]] et "), null);
    assert.strictEqual(saisieEnCours('s = "[[Cartes/Sol'), null);
});

test("extrait de note", () => {
    const note = "---\ncarte: \"X\"\n---\n\n# X\n\n*Enchantment* · [[Types/Enchantements|Enchantements]]\n\n" +
        "Texte [[Mots-cles/Treasure]].\n\n## Rulings\n\n- r";
    assert.strictEqual(extrait(note), "# X\n\n*Enchantment* · Enchantements\n\nTexte Mots-cles/Treasure.");
});
