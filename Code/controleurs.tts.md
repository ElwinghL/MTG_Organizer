---
tags: [code, module]
fichier: "src/controleurs/tts.py"
---

> [!warning] Note générée par la CI (commit 3206c37, 2026-12-23) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# controleurs.tts

`src/controleurs/tts.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
tts.py — prépare l'import d'un deck dans Tabletop Simulator, une étape à la fois.

  1. l'URL du dos de carte est copiée dans le presse-papier ;
  2. Entrée : la liste du deck (commandant, deck, sideboard, jetons) est copiée : colle-la dans l'importeur ;
  3. Entrée : s'il y en a un, la commande « playmat URL » est copiée : colle-la dans le chat TTS.

La liste est la même que dans la section « Tabletop Simulator » de la note du deck (vues/notes.py) ;
le dos et le playmat viennent de config/tts.json (entrée du deck, sinon de son identité de couleur).

Utilisation :
    lanceur.py tts                       choisit le deck dans decklist/
    lanceur.py tts Kenrith               nom (ou début de nom) d'un deck de decklist/, ou chemin
    lanceur.py tts Kenrith --commander "Kenrith, the Returned King"
    lanceur.py tts Kenrith --no-clipboard    affiche au lieu de copier
```

## Utilise

- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.presse_papier|controleurs.presse_papier]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/esthetique|esthetique]]
- [[Projet/Code/vault_obsidian|vault_obsidian]]

## Fonctions et classes

- `choose_deck` (ligne 29)
- `steps` (ligne 41) : [(libellé, texte à copier)] : dos, liste, puis playmat s'il existe.
- `parser` (ligne 79) : Options de l'entrée « tts » (leur aide est aussi celle du menu du lanceur).
- `main` (ligne 92)

## Tests

- `tests/test_tts.py`
