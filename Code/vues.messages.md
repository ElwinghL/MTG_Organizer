---
tags: [code, module]
fichier: "src/vues/messages.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# vues.messages

`src/vues/messages.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Vue console des messages que les modèles rendent par la fonction dire(niveau, texte) que le contrôleur leur passe :
couleur de chaque niveau, seulement si la sortie est un terminal et que NO_COLOR n'est pas défini ; chemins
cliquables (lien) pour les contrôleurs.
```

## Utilisé par

- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.config|controleurs.config]]
- [[Projet/Code/controleurs.deck|controleurs.deck]]
- [[Projet/Code/controleurs.doc|controleurs.doc]]
- [[Projet/Code/controleurs.donnees|controleurs.donnees]]
- [[Projet/Code/controleurs.ecrans|controleurs.ecrans]]
- [[Projet/Code/controleurs.outils|controleurs.outils]]
- [[Projet/Code/controleurs.relance|controleurs.relance]]
- [[Projet/Code/controleurs.serveur|controleurs.serveur]]
- [[Projet/Code/controleurs.tts|controleurs.tts]]
- [[Projet/Code/controleurs.vault|controleurs.vault]]
- [[Projet/Code/controleurs.web|controleurs.web]]
- [[Projet/Code/lanceur|lanceur]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### couleur

```python
def couleur(code: str, s: str) -> str
```

Ligne : [src/vues/messages.py:33](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/messages.py#L33)

```text
Texte entouré de la séquence ANSI code (« 36 », « 31;1 »...) si la sortie le permet, sinon tel quel.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#afficher_manabase|controleurs.deck.afficher_manabase]], [[Projet/Code/controleurs.donnees#diagnostic|controleurs.donnees.diagnostic]], [[Projet/Code/vues.messages#parleur|vues.messages.parleur]]

### parleur

```python
def parleur(style: str) -> Callable[[str, str], None]
```

Ligne : [src/vues/messages.py:38](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/messages.py#L38)

```text
Fonction dire(niveau, texte) qui affiche dans le style donné (clé de STYLES) ; niveau inconnu : KeyError
(faute de frappe dans le modèle).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/vues.messages|vues.messages]] (niveau du module)

### ecrire

```python
def ecrire(texte: str = "", fin: str = "\n") -> None
```

Ligne : [src/vues/messages.py:53](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/messages.py#L53)

```text
Ligne déjà mise en forme par un contrôleur (plusieurs couleurs, progression sur place avec fin="") ;
avec dire, seule sortie console du programme.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#migrer_si_absent|controleurs.atelier.migrer_si_absent]], [[Projet/Code/controleurs.config#migrate|controleurs.config.migrate]], [[Projet/Code/controleurs.deck#commander_from_list|controleurs.deck.commander_from_list]], [[Projet/Code/controleurs.deck#afficher_manabase|controleurs.deck.afficher_manabase]], [[Projet/Code/controleurs.deck#equilibrer|controleurs.deck.equilibrer]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.deck#chaine|controleurs.deck.chaine]], [[Projet/Code/controleurs.deck#impressions|controleurs.deck.impressions]], [[Projet/Code/controleurs.doc#main|controleurs.doc.main]], [[Projet/Code/controleurs.doc#ecrire_html|controleurs.doc.ecrire_html]], [[Projet/Code/controleurs.donnees#download_bulk_file|controleurs.donnees.download_bulk_file]], [[Projet/Code/controleurs.donnees#diagnostic|controleurs.donnees.diagnostic]], [[Projet/Code/controleurs.donnees#main|controleurs.donnees.main]], [[Projet/Code/controleurs.ecrans#categories|controleurs.ecrans.categories]], [[Projet/Code/controleurs.outils#cartes_custom|controleurs.outils.cartes_custom]], [[Projet/Code/controleurs.outils#known_set_codes|controleurs.outils.known_set_codes]], [[Projet/Code/controleurs.outils#show|controleurs.outils.show]], [[Projet/Code/controleurs.outils#sets|controleurs.outils.sets]], [[Projet/Code/controleurs.outils#fiches|controleurs.outils.fiches]], [[Projet/Code/controleurs.relance#en_parallele|controleurs.relance.en_parallele]], [[Projet/Code/controleurs.relance#relance|controleurs.relance.relance]], [[Projet/Code/controleurs.relance#finir|controleurs.relance.finir]], [[Projet/Code/controleurs.relance#un_par_un|controleurs.relance.un_par_un]], [[Projet/Code/controleurs.serveur#servir|controleurs.serveur.servir]], [[Projet/Code/controleurs.tts#choose_deck|controleurs.tts.choose_deck]], [[Projet/Code/controleurs.tts#main|controleurs.tts.main]], [[Projet/Code/controleurs.vault#tts_urls|controleurs.vault.tts_urls]], [[Projet/Code/controleurs.vault#fetch_rulings|controleurs.vault.fetch_rulings]], [[Projet/Code/controleurs.vault#recopie_doc|controleurs.vault.recopie_doc]], [[Projet/Code/controleurs.vault#write_keyword_notes|controleurs.vault.write_keyword_notes]], [[Projet/Code/controleurs.vault#write_type_notes|controleurs.vault.write_type_notes]], [[Projet/Code/controleurs.vault#write_creature_type_notes|controleurs.vault.write_creature_type_notes]], [[Projet/Code/controleurs.vault#_update_obsidian_json|controleurs.vault._update_obsidian_json]], [[Projet/Code/controleurs.vault#_reset_prevu|controleurs.vault._reset_prevu]], [[Projet/Code/controleurs.vault#_decks_a_traiter|controleurs.vault._decks_a_traiter]], [[Projet/Code/controleurs.vault#_index_a_jour|controleurs.vault._index_a_jour]], [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]], [[Projet/Code/controleurs.vault#_rulings_bulk|controleurs.vault._rulings_bulk]], [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]], [[Projet/Code/controleurs.web#main|controleurs.web.main]], [[Projet/Code/lanceur#run_entry|lanceur.run_entry]], [[Projet/Code/lanceur#lancer|lanceur.lancer]], [[Projet/Code/lanceur#atelier|lanceur.atelier]], [[Projet/Code/lanceur#nouveau_deck|lanceur.nouveau_deck]], [[Projet/Code/lanceur#fiche_deck|lanceur.fiche_deck]]

### erreur

```python
def erreur(texte: str) -> None
```

Ligne : [src/vues/messages.py:59](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/messages.py#L59)

```text
Message d'arrêt ou d'échec sur la sortie d'erreur (trace d'exception, environnement absent).
```

**Utilisée par** : [[Projet/Code/controleurs.deck#unexpected_error|controleurs.deck.unexpected_error]], [[Projet/Code/controleurs.deck#log|controleurs.deck.log]], [[Projet/Code/controleurs.relance#finir|controleurs.relance.finir]], [[Projet/Code/lanceur#verifier_installation|lanceur.verifier_installation]], [[Projet/Code/lanceur#run_entry|lanceur.run_entry]]

### lien

```python
def lien(chemin: str | Path) -> str
```

Ligne : [src/vues/messages.py:64](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/vues/messages.py#L64)

```text
Chemin cliquable (lien OSC 8 vers file://) si la sortie est un terminal, sinon le texte seul :
rapports, presse-papier et sorties redirigées restent sans séquence d'échappement.
```

**Utilisée par** : [[Projet/Code/controleurs.deck#equilibrer|controleurs.deck.equilibrer]], [[Projet/Code/controleurs.deck#manabase|controleurs.deck.manabase]], [[Projet/Code/controleurs.deck#equilibrage|controleurs.deck.equilibrage]], [[Projet/Code/controleurs.deck#homogeneisation|controleurs.deck.homogeneisation]], [[Projet/Code/controleurs.vault#recopie_doc|controleurs.vault.recopie_doc]], [[Projet/Code/controleurs.vault#write_keyword_notes|controleurs.vault.write_keyword_notes]], [[Projet/Code/controleurs.vault#write_type_notes|controleurs.vault.write_type_notes]], [[Projet/Code/controleurs.vault#write_creature_type_notes|controleurs.vault.write_creature_type_notes]], [[Projet/Code/controleurs.vault#_note_deck|controleurs.vault._note_deck]], [[Projet/Code/controleurs.vault#_notes_cartes|controleurs.vault._notes_cartes]]

## Tests

- `tests/test_liens.py`
- `tests/test_messages.py`
