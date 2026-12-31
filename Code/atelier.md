---
tags: [code, module]
fichier: "src/atelier.py"
---

> [!warning] Note générée par la CI (commit 4319bfe, 2026-12-31) : réécrite en entier à chaque recopie dans le vault, ne pas la modifier à la main.

# atelier

`src/atelier.py`

Voir aussi : [[Projet/Couverture|couverture des tests]], [[Projet/Qualite|qualité du code]]

```text
Atelier : logique de l'accueil et de la fiche de deck, sans prompt_toolkit (vue : vues/atelier.py ; contrôleur :
controleurs/atelier.py, qui lit et écrit les fichiers). Les écrans ne font qu'afficher ces sessions et leur passer
les touches.
```

## Utilise

- [[Projet/Code/equilibrage|equilibrage]]
- [[Projet/Code/fiche|fiche]]
- [[Projet/Code/manabase|manabase]]
- [[Projet/Code/regles_speciales|regles_speciales]]
- [[Projet/Code/styles|styles]]
- [[Projet/Code/synergie|synergie]]

## Utilisé par

- [[Projet/Code/controleurs.atelier|controleurs.atelier]]
- [[Projet/Code/controleurs.web|controleurs.web]]
- [[Projet/Code/generation|generation]]
- [[Projet/Code/lanceur|lanceur]]
- [[Projet/Code/vues.atelier|vues.atelier]]

_« Utilisée par » : références directes dans le projet (appels, fonctions passées en valeur). Une méthode appelée sur un autre objet que self n'est pas suivie._

## Fonctions

### resume

```python
def resume(entries, find)
```

Ligne : [src/atelier.py:35](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L35)

```text
{"cartes", "terrains", "mvs"} d'une liste (entrées de mb.parse_lines) : MV des sorts trouvés dans l'index.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#resume|controleurs.atelier.resume]]

### mv_moyenne

```python
def mv_moyenne(mvs)
```

Ligne : [src/atelier.py:50](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L50)

```text
Valeur de mana moyenne des sorts, 0 pour une liste vide.
```

**Utilisée par** : [[Projet/Code/controleurs.web#page_fiche|controleurs.web.page_fiche]], [[Projet/Code/lanceur#infos_deck|lanceur.infos_deck]]

### but_texte

```python
def but_texte(b)
```

Ligne : [src/atelier.py:55](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L55)

```text
« style mutate « Mutation » », « tribal Bear ».
```

**Utilisée par** : [[Projet/Code/controleurs.web#page_fiche|controleurs.web.page_fiche]], [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]], [[Projet/Code/vues.atelier#generation|vues.atelier.generation]], [[Projet/Code/lanceur#infos_deck|lanceur.infos_deck]]

### but_depuis_texte

```python
def but_depuis_texte(texte)
```

Ligne : [src/atelier.py:62](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L62)

```text
But tapé dans la fiche (« tribal Elf », « style flash » ; « landfall » devient « style landfall ») ; ValueError
si la sorte est inconnue.
```

**Utilisée par** : [[Projet/Code/atelier#FicheSession.ajouter_but|atelier.FicheSession.ajouter_but]]

### completions_but

```python
def completions_but(texte, ctypes, keywords)
```

Ligne : [src/atelier.py:74](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L74)

```text
[(texte inséré, libellé)] pour le champ des buts : la sorte, puis le nom (type de créature, mot-clé ou style
avec son libellé).
```

**Utilisée par** : [[Projet/Code/controleurs.web#completer|controleurs.web.completer]], [[Projet/Code/vues.atelier#_completer_buts|vues.atelier._completer_buts]]

### commander_completions

```python
def commander_completions(text, cards)
```

Ligne : [src/atelier.py:101](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L101)

```text
[(texte inséré, texte affiché)] après --commander « text » ; cards : {nom : carte} des commandants possibles.
Un Background n'est proposé qu'en second ; « A ; » seulement après un A qui permet un second commandant, puis
les seuls seconds permis avec A (décision de l'utilisateur). Les mots tapés (sans accents) cherchent aussi le nom
français ; le texte inséré reste le nom anglais, celui de l'index, des fiches et de config/decks.json.
```

**Utilisée par** : [[Projet/Code/controleurs.web#completer|controleurs.web.completer]], [[Projet/Code/vues.atelier#_completer_commandants|vues.atelier._completer_commandants]], [[Projet/Code/lanceur#completions_outil|lanceur.completions_outil]]

### option_values

```python
def option_values(before, lists)
```

Ligne : [src/atelier.py:145](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L145)

```text
(texte à remplacer, [(texte inséré, valeur affichée)]) quand le curseur suit une option à valeurs
(--tribal, --type...) de `lists` ; None sinon. Option ordonnée : « "instant>sorcery> », les valeurs déjà
choisies ne sont plus proposées ; Espace termine la liste (fin_de_liste).
```

**Utilisée par** : [[Projet/Code/atelier#completions_options|atelier.completions_options]], [[Projet/Code/lanceur#completions_outil|lanceur.completions_outil]]

### fin_de_liste

```python
def fin_de_liste(before)
```

Ligne : [src/atelier.py:160](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L160)

```text
Espace après une liste ordonnée en cours (« --type "instant>sorcery> ») : le texte qui la termine
(« --type "instant>sorcery" »), sans > final, guillemet fermé ; None ailleurs (Espace normal).
```

**Utilisée par** : [[Projet/Code/vues.atelier#espace|vues.atelier.espace]]

### options_du_parseur

```python
def options_du_parseur(ap, prefixe="", sauf=())
```

Ligne : [src/atelier.py:175](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L175)

```text
(option, argument, description, répétable) de chaque option visible. Une sous-commande sans sous-commandes
devient une ligne (« favori ajouter », « CODE... [--position N] ») ; les autres sont parcourues.
```

**Utilisée par** : [[Projet/Code/atelier#options_des_parseurs|atelier.options_des_parseurs]]

### options_des_parseurs

```python
def options_des_parseurs(parseurs, sauf=())
```

Ligne : [src/atelier.py:203](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L203)

```text
options_du_parseur de chaque parseur à la suite, chaque option une seule fois (la première vue).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#aides|controleurs.atelier.aides]], [[Projet/Code/lanceur#options|lanceur.options]]

### valeurs_des_options

```python
def valeurs_des_options(ctypes, keywords)
```

Ligne : [src/atelier.py:214](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L214)

```text
{option : valeurs proposées} pour l'autocomplétion des options (outils et fiche de deck).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#aides|controleurs.atelier.aides]], [[Projet/Code/lanceur#run_menu|lanceur.run_menu]]

### completions_options

```python
def completions_options(avant, options, valeurs)
```

Ligne : [src/atelier.py:224](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L224)

```text
(longueur du texte remplacé, [(texte inséré, affiché, description ou None)]) pour le champ des options ;
avant : texte avant le curseur ; options : [(option, argument, description, répétable)] ; valeurs :
valeurs_des_options. Après une option à valeurs, ses valeurs ; sinon les options (une non répétable déjà
tapée n'est plus proposée).
```

**Utilisée par** : [[Projet/Code/controleurs.web#completer|controleurs.web.completer]], [[Projet/Code/vues.atelier#_completer_options|vues.atelier._completer_options]]

### aides_cartes

```python
def aides_cartes(oracle)
```

Ligne : [src/atelier.py:244](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L244)

```text
({nom : carte} des commandants possibles et des Backgrounds, types de créature, codes de set, mots-clés
Scryfall) tirés de l'index, pour l'autocomplétion.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#load_card_data|controleurs.atelier.load_card_data]], [[Projet/Code/controleurs.web#main|controleurs.web.main]]

### pour_parseur

```python
def pour_parseur(argv, ap)
```

Ligne : [src/atelier.py:261](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L261)

```text
Les options de argv que le parseur ap connaît, avec leurs valeurs : la fiche porte celles de la chaîne,
l'équilibrage ou TTS seuls refuseraient celles de la manabase (--gate...).
```

**Utilisée par** : [[Projet/Code/atelier#commande|atelier.commande]], [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]], [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]]

### liste_a_valider

```python
def liste_a_valider(base, propositions)
```

Ligne : [src/atelier.py:268](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L268)

```text
Liste que valide la touche v (homogénéisation) : la proposition de rapports/ la plus récente (manabase ou
équilibrage lancés seuls) si elle est plus récente que base, sinon base. base : (chemin, date) de la liste du
deck (decklist/, sinon originaux/) ; propositions : [(chemin, date)] des propositions qui existent.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#chemin|controleurs.atelier.chemin]]

### commande

```python
def commande(action, nom, fiche, chemin, ap, *, interactif=True)
```

Ligne : [src/atelier.py:276](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L276)

```text
[entrée, liste, options...] lancée pour la touche action de la fiche du deck nom ; chemin : liste lue ;
ap : parseur de l'entrée ; interactif=False : sans les écrans à cocher (atelier du navigateur, sans terminal).
```

**Utilisée par** : [[Projet/Code/controleurs.web#commande_action|controleurs.web.commande_action]], [[Projet/Code/lanceur#fiche_deck|lanceur.fiche_deck]]

### nouveau_deck

```python
def nouveau_deck(nom, commandant, existants, find)
```

Ligne : [src/atelier.py:329](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L329)

```text
(nom, fiche) d'un deck à créer ; ValueError si le nom n'est pas un nom de fichier simple, s'il est déjà pris
(decklist/ ou originaux/, sans casse) ou si le commandant est refusé (fiche.valider).
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/lanceur#nouveau_deck|lanceur.nouveau_deck]]

### changer_quantite

```python
def changer_quantite(lignes, nom, delta, commandants=())
```

Ligne : [src/atelier.py:400](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L400)

```text
Lignes de la liste avec delta exemplaire(s) de nom (nom Scryfall) : la ligne existante change de quantité
(son set et son numéro restent), disparaît à 0 ; une carte absente est ajoutée après la dernière carte de la
liste principale qui n'est pas un commandant (avant SIDEBOARD:, hors du bloc du commandant que
manabase.commander_in_list lit en fin de liste). Les autres lignes, vides comprises, ne bougent pas.
```

**Utilisée par** : [[Projet/Code/atelier#AjoutSession.changer|atelier.AjoutSession.changer]], [[Projet/Code/generation#lignes|generation.lignes]]

### contexte_synergie

```python
def contexte_synergie(opts, cmds, oracle, prefs, stem)
```

Ligne : [src/atelier.py:430](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L430)

```text
Ce que l'ajout de cartes garde d'une carte ajoutée à l'autre pour la synergie (equilibrage.suggest_synergy) :
opts : options de l'équilibrage (equilibrage.parser) tirées de la fiche ; prefs : choix de cartes (bannis).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#generer|controleurs.atelier.generer]], [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]]

### synergie

```python
def synergie(ctx, cartes)
```

Ligne : [src/atelier.py:451](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L451)

```text
Suggestions par synergie pour le deck cartes ([(quantité, carte)]) : equilibrage.suggest_synergy.
```

**Utilisée par** : [[Projet/Code/atelier#AjoutSession.__init__|atelier.AjoutSession.__init__]], [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]], [[Projet/Code/generation#coeur|generation.coeur]]

### jouables

```python
def jouables(oracle, identity)
```

Ligne : [src/atelier.py:469](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L469)

```text
Cartes légales dans l'identité, une fois chacune, triées par rang EDHREC (sans rang : à la fin, par nom).
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]]

## Classes

### AccueilSession

```python
class AccueilSession
```

Ligne : [src/atelier.py:296](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L296)

```text
Liste des decks, puis « Nouveau deck » et « Outils » ; decks : [{"nom", "en_cours"}] triés par le contrôleur.
```

**Utilisée par** : [[Projet/Code/vues.atelier#_decks_accueil|vues.atelier._decks_accueil]], [[Projet/Code/vues.atelier#_resume_accueil|vues.atelier._resume_accueil]], [[Projet/Code/vues.atelier#accueil|vues.atelier.accueil]], [[Projet/Code/lanceur#atelier|lanceur.atelier]]

#### AccueilSession.__init__

```python
def __init__(self, decks, choisi=None) -> None
```

Ligne : [src/atelier.py:301](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L301)

```text
choisi : deck sous le curseur au départ (le premier s'il n'est pas dans la liste).
```

_Aucune utilisation relevée dans le projet._

#### AccueilSession.taille

```python
def taille(self)
```

Ligne : [src/atelier.py:307](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L307)

```text
Nombre de lignes : les decks, puis « Nouveau deck » et « Outils ».
```

**Utilisée par** : [[Projet/Code/atelier#AccueilSession.bouger|atelier.AccueilSession.bouger]]

#### AccueilSession.bouger

```python
def bouger(self, pas)
```

Ligne : [src/atelier.py:311](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L311)

```text
Déplace le curseur de pas lignes, en bouclant.
```

_Aucune utilisation relevée dans le projet._

#### AccueilSession.aller

```python
def aller(self, quoi)
```

Ligne : [src/atelier.py:315](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L315)

```text
Met le curseur sur « nouveau » ou « outils ».
```

_Aucune utilisation relevée dans le projet._

#### AccueilSession.choix

```python
def choix(self)
```

Ligne : [src/atelier.py:319](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L319)

```text
("deck", nom), ("nouveau", None) ou ("outils", None).
```

_Aucune utilisation relevée dans le projet._

### FicheSession

```python
class FicheSession
```

Ligne : [src/atelier.py:344](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L344)

```text
Fiche d'un deck en cours d'édition. Chaque changement est validé (fiche.valider) puis enregistré par
enregistrer(fiche) ; refusé, la fiche reste telle quelle et message dit pourquoi.
```

**Utilisée par** : [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/vues.atelier#_actions_fiche|vues.atelier._actions_fiche]], [[Projet/Code/vues.atelier#fiche|vues.atelier.fiche]], [[Projet/Code/lanceur#fiche_deck|lanceur.fiche_deck]]

#### FicheSession.__init__

```python
def __init__(self, nom, fiche, find, enregistrer) -> None
```

Ligne : [src/atelier.py:348](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L348)

```text
find(nom) -> carte ou None ; enregistrer(fiche) écrit la fiche validée.
```

_Aucune utilisation relevée dans le projet._

#### FicheSession._changer

```python
def _changer(self, **k)
```

Ligne : [src/atelier.py:354](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L354)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/atelier#FicheSession.commandant|atelier.FicheSession.commandant]], [[Projet/Code/atelier#FicheSession.ajouter_but|atelier.FicheSession.ajouter_but]], [[Projet/Code/atelier#FicheSession.retirer_but|atelier.FicheSession.retirer_but]], [[Projet/Code/atelier#FicheSession.options|atelier.FicheSession.options]]

#### FicheSession.commandant

```python
def commandant(self, texte)
```

Ligne : [src/atelier.py:365](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L365)

```text
Remplace les commandants par ceux de texte (noms séparés par « ; ») ; False si la fiche est refusée.
```

_Aucune utilisation relevée dans le projet._

#### FicheSession.ajouter_but

```python
def ajouter_but(self, texte)
```

Ligne : [src/atelier.py:372](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L372)

```text
Ajoute le but tapé (« tribal Elf », « style flash ») ; False s'il est inconnu, déjà présent ou refusé.
```

_Aucune utilisation relevée dans le projet._

#### FicheSession.retirer_but

```python
def retirer_but(self, i)
```

Ligne : [src/atelier.py:384](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L384)

```text
Retire le but numéro i ; False si i est hors de la liste ou si la fiche est refusée.
```

_Aucune utilisation relevée dans le projet._

#### FicheSession.options

```python
def options(self, texte)
```

Ligne : [src/atelier.py:390](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L390)

```text
Remplace les options par texte, découpé comme une ligne de commande ; False si les guillemets sont mal fermés ou la fiche refusée.
```

_Aucune utilisation relevée dans le projet._

### AjoutSession

```python
class AjoutSession
```

Ligne : [src/atelier.py:485](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L485)

```text
Ajout de cartes : à gauche les cartes jouables (rang EDHREC, filtre par nom, ✔ celles du deck), à droite la
synergie avec le deck, recalculée après chaque ajout ou retrait. lignes : la liste du deck ; find(nom) -> carte ;
synergie(cartes) -> [{"name", "syn", ...}] ; enregistrer(lignes) après chaque changement.
```

**Utilisée par** : [[Projet/Code/controleurs.atelier#ajout|controleurs.atelier.ajout]], [[Projet/Code/controleurs.web#page_ajout|controleurs.web.page_ajout]], [[Projet/Code/controleurs.web#make_server|controleurs.web.make_server]], [[Projet/Code/vues.atelier#_tete_ajout|vues.atelier._tete_ajout]], [[Projet/Code/vues.atelier#_cartes_ajout|vues.atelier._cartes_ajout]], [[Projet/Code/vues.atelier#_synergies_ajout|vues.atelier._synergies_ajout]], [[Projet/Code/vues.atelier#_bas_ajout|vues.atelier._bas_ajout]], [[Projet/Code/vues.atelier#ajout|vues.atelier.ajout]]

#### AjoutSession.__init__

```python
def __init__(self, nom, lignes, candidats, find, synergie, taille, enregistrer, commandants=()) -> None
```

Ligne : [src/atelier.py:490](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L490)

```text
candidats : cartes jouables triées par rang EDHREC ; taille : nombre de cartes visé ; commandants : leurs noms.
```

_Aucune utilisation relevée dans le projet._

#### AjoutSession._maj

```python
def _maj(self)
```

Ligne : [src/atelier.py:499](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L499)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/atelier#AjoutSession.__init__|atelier.AjoutSession.__init__]], [[Projet/Code/atelier#AjoutSession.relire|atelier.AjoutSession.relire]], [[Projet/Code/atelier#AjoutSession.changer|atelier.AjoutSession.changer]]

#### AjoutSession.compte

```python
def compte(self)
```

Ligne : [src/atelier.py:507](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L507)

```text
Nombre de cartes de la liste.
```

_Aucune utilisation relevée dans le projet._

#### AjoutSession.mvs

```python
def mvs(self)
```

Ligne : [src/atelier.py:511](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L511)

```text
Valeurs de mana des sorts de la liste, une par exemplaire.
```

_Aucune utilisation relevée dans le projet._

#### AjoutSession.gauche

```python
def gauche(self)
```

Ligne : [src/atelier.py:515](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L515)

```text
Cartes jouables dont le nom contient le filtre, au plus MONTRES.
```

**Utilisée par** : [[Projet/Code/atelier#AjoutSession.liste|atelier.AjoutSession.liste]]

#### AjoutSession.liste

```python
def liste(self)
```

Ligne : [src/atelier.py:520](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L520)

```text
Liste du côté actif (gauche : jouables filtrées ; droite : synergie).
```

**Utilisée par** : [[Projet/Code/atelier#AjoutSession.bouger|atelier.AjoutSession.bouger]], [[Projet/Code/atelier#AjoutSession.choisie|atelier.AjoutSession.choisie]]

#### AjoutSession.taper

```python
def taper(self, texte)
```

Ligne : [src/atelier.py:524](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L524)

```text
Change le filtre par nom de la liste de gauche et remonte son curseur.
```

_Aucune utilisation relevée dans le projet._

#### AjoutSession.bouger

```python
def bouger(self, pas)
```

Ligne : [src/atelier.py:529](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L529)

```text
Déplace le curseur du côté actif de pas lignes, sans sortir de la liste.
```

_Aucune utilisation relevée dans le projet._

#### AjoutSession.changer_de_liste

```python
def changer_de_liste(self)
```

Ligne : [src/atelier.py:534](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L534)

```text
Passe d'une liste à l'autre.
```

_Aucune utilisation relevée dans le projet._

#### AjoutSession.choisie

```python
def choisie(self)
```

Ligne : [src/atelier.py:538](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L538)

```text
Nom de la carte sous le curseur, ou None (liste vide).
```

**Utilisée par** : [[Projet/Code/atelier#AjoutSession._changer|atelier.AjoutSession._changer]]

#### AjoutSession.relire

```python
def relire(self, lignes)
```

Ligne : [src/atelier.py:546](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L546)

```text
La liste a changé hors de cette session (autre écran, chaîne) : repart de lignes.
```

_Aucune utilisation relevée dans le projet._

#### AjoutSession._changer

```python
def _changer(self, delta)
```

Ligne : [src/atelier.py:551](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L551)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/atelier#AjoutSession.ajouter|atelier.AjoutSession.ajouter]], [[Projet/Code/atelier#AjoutSession.retirer|atelier.AjoutSession.retirer]]

#### AjoutSession.changer

```python
def changer(self, nom, delta)
```

Ligne : [src/atelier.py:555](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L555)

```text
delta exemplaire(s) de la carte nom (+1 ajout, -1 retrait) ; refusé (False, message) : un second
exemplaire hors basiques, le retrait d'une carte absente. ValueError si nom n'est ni une carte jouable du
deck (identité, légalité : candidats) ni une carte de la liste : la page web envoie un nom, pas un curseur.
```

**Utilisée par** : [[Projet/Code/atelier#AjoutSession._changer|atelier.AjoutSession._changer]]

#### AjoutSession.ajouter

```python
def ajouter(self)
```

Ligne : [src/atelier.py:575](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L575)

```text
Ajoute un exemplaire de la carte sous le curseur (voir changer).
```

_Aucune utilisation relevée dans le projet._

#### AjoutSession.retirer

```python
def retirer(self)
```

Ligne : [src/atelier.py:579](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L579)

```text
Retire un exemplaire de la carte sous le curseur (voir changer).
```

_Aucune utilisation relevée dans le projet._

## Tests

- `tests/test_atelier.py`
- `tests/test_fiche.py`
- `tests/test_impressions.py`
- `tests/test_lanceur_dossiers.py`
- `tests/test_ordre.py`
- `tests/test_web.py`

## Fonctions internes

### _sans_accents

```python
def _sans_accents(t)
```

Ligne : [src/atelier.py:91](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L91)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/atelier#_en_francais|atelier._en_francais]], [[Projet/Code/atelier#commander_completions|atelier.commander_completions]]

### _en_francais

```python
def _en_francais(words, n, c)
```

Ligne : [src/atelier.py:95](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L95)

```text
True si les mots tapés désignent la carte par son nom français (c["nom_fr"]) et pas par son nom anglais.
```

**Utilisée par** : [[Projet/Code/atelier#commander_completions|atelier.commander_completions]]

### _arg

```python
def _arg(a)
```

Ligne : [src/atelier.py:167](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L167)

```text
Argument d'une option tel que l'affiche l'aide : « N », « [PRIX] », « NOM... ».
```

**Utilisée par** : [[Projet/Code/atelier#options_du_parseur|atelier.options_du_parseur]]

### _meme_nom

```python
def _meme_nom(a, b)
```

Ligne : [src/atelier.py:425](https://github.com/ElwinghL/MTG_Organizer/blob/4319bfe2313c7e5260a35ad886752e0a1a9f7508/src/atelier.py#L425)

_Pas de docstring._

**Utilisée par** : [[Projet/Code/atelier#changer_quantite|atelier.changer_quantite]]
