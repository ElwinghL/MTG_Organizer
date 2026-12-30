"""Homogénéise les extensions (sets) d'une decklist Magic en utilisant le
"Bulk Data" de Scryfall : un unique fichier JSONL compressé en gzip
contenant TOUTES les impressions de TOUTES les cartes. Un seul
téléchargement, puis tout le calcul (recherche des impressions, set-cover)
se fait en local, sans aucune autre requête API -> plus aucun risque de
rate-limit (HTTP 429).

Depuis le 20 juillet 2026, Scryfall ne distribue plus ses bulk data qu'au
format JSONL gzippé (via le champ 'jsonl_download_uri'), le script est
adapté en conséquence : décompression + parsing en streaming, ligne par
ligne, sans jamais charger tout le fichier en mémoire d'un coup.

Principe (set-cover glouton) :
  1. Télécharge (une fois, puis cache sur disque) le fichier "default_cards"
     de Scryfall : une entrée par impression de chaque carte existante.
  2. Indexe localement, par nom de carte, toutes les impressions disponibles.
  3. Sépare pour chaque carte : impressions "autorisées" (hors sets déconseillés)
     et impressions "de repli" (sets déconseillés, utilisées SEULEMENT si
     aucune impression autorisée n'existe pour cette carte).
  4. Set-cover glouton sur les sets autorisés : à chaque étape, choisit le
     set qui couvre le plus de cartes encore non couvertes, jusqu'à épuisement.
  5. Pour les cartes restées non couvertes : second set-cover glouton, mais
     cette fois sur leurs impressions "de repli" uniquement (donc le moins
     de sets bannis possible, et seulement quand il n'y a pas le choix).

USAGE
-----
    lanceur.py homogeneise deck_filtre.txt

Fichiers écrits par controleurs/deck.py à partir de ce que rend homogenise() :
    - rapports/deck_filtre.sets_choisis.txt: sets retenus (autorisés + repli), et
      combien de cartes chacun couvre
    - rapports/deck_filtre.rapport.txt      : détail carte par carte
    - rapports/deck_filtre.homogeneisation.json : mêmes données en JSON (lu par le vault)
    - decklist/<même nom que l'entrée> : decklist mise à jour, prête pour Moxfield

Le fichier bulk (~400-600 Mo, ~100k+ cartes) est mis en cache dans
./scryfall_default_cards.json après le premier téléchargement — les lancements
suivants sont donc quasi instantanés (pas de retéléchargement, sauf --refresh).

Aucune dépendance externe (urllib + json suffisent).
"""

import argparse
import difflib
import re
from collections import Counter
from typing import NamedTuple

import esthetique as es
import sets_config
from scryfall_bulk import LINE_RE


class Reglages(NamedTuple):
    """Réglages de l'utilisateur (config/sets_config.json), construits par reglages(cfg)."""

    banned: frozenset  # sets déconseillés (« interdits ») : dernier recours
    hard_banned: frozenset  # sets bannis : dernier recours absolu
    preferred: tuple  # favoris, le premier gagne ; passent avant le set-cover
    # impressions IMPOSÉES (nom Scryfall en minuscules -> (set, numéro)) : les « impressions » de la config (page
    # d'aperçu). Le numéro peut être None : l'impression non foil la plus simple du set est alors prise.
    forced_prints: dict
    # set imposé pour les TERRAINS : ses terrains de base sont obligatoires (si le set en propose), et les terrains
    # non-basiques y sont pris en priorité absolue quand une impression existe (avant même STA/SOA)
    land_set: str
    lair_set: str | None  # les Lairs (trilands à rebond) : DMR si possible
    regles: es.Regles  # réglages esthétiques (esthetique.py)


def reglages(cfg):
    """Réglages d'une config (sets_config.normalise). Construits à chaque homogénéisation et à chaque requête de
    l'aperçu, jamais gardés dans le module : le lanceur et la relance enchaînent les entrées dans un seul processus
    (un set passé en favori par l'entrée « sets » vaut pour la chaîne lancée ensuite), et l'aperçu sert des requêtes
    en parallèle."""
    return Reglages(
        frozenset(cfg["interdits"]),
        frozenset(cfg["bannis"]),
        tuple(cfg["favoris"]),
        {k: tuple(v) for k, v in cfg.get("impressions", {}).items()},
        cfg["terrains"],
        cfg.get("lairs"),
        es.Regles(cfg.get("esthetique", sets_config.DEFAULTS["esthetique"])),
    )


# ---------------------------------------------------------------------------
# Table de correspondance manuelle pour les cartes renommées (Scryfall
# renomme parfois rétroactivement une carte : errata, changement pour
# raisons de sensibilité, nom Un-set, etc.), ce qui casse la recherche par
# nom exact. Complète cette table toi-même quand le script te signale une
# carte introuvable avec une suggestion proche : {"ancien nom": "nouveau nom"}.
# ---------------------------------------------------------------------------
RENAME_MAP = {
    # "Ancien nom exact dans ta decklist": "Nom actuel sur Scryfall",
    # [[Cartes/Yavimaya, Cradle of Growth]] ; [[Cartes/Bojuka Bog]] ; [[Cartes/Urborg, Tomb of Yawgmoth]] : noms alternatifs LTC (Fangorn Forest, Barrow-Downs, The Dead Marshes)
    "Fangorn Forest": "Yavimaya, Cradle of Growth",  # noms alternatifs (flavor names LTC)
    "Barrow-Downs": "Bojuka Bog",
    "The Dead Marshes": "Urborg, Tomb of Yawgmoth",
}


def is_foil_only(card):
    """Vrai si l'impression n'existe qu'en foil (finishes Scryfall sans « nonfoil »)."""
    finishes = card.get("finishes", []) or []
    return bool(finishes) and "nonfoil" not in finishes


def classement(p, fam, rg):
    """(rang, faveur, raison) d'une impression : rang du pool (0 retenue, 1 second choix, 2 set banni, 3 dernier
    recours, 4 tout dernier recours, 5 jamais), faveur pour départager, raison du rang. Ajoute aux réglages
    esthétiques les listes de sets (rg : Reglages) : un favori global accepte tout sauf « dernier » et « jamais »
    (si la famille le veut), un set déconseillé passe en second choix (sauf s'il est favori de la famille), un set
    banni après."""
    rang, faveur, raison = rg.regles.niveau(p, fam)
    s = p["set"]
    if s in rg.preferred and rg.regles.favoris_acceptent_tout(fam) and rang < es.RANG["dernier"]:
        rang, raison = 0, None
    elif s in rg.banned and s not in rg.regles.favoris(fam) and rang < 1:
        rang, raison = 1, "set déconseillé"
    if s in rg.hard_banned and rang < es.BANNI:
        rang, raison = es.BANNI, "set banni"
    return rang, faveur, raison


SKIP_NAMES = {"island", "plains", "swamp", "mountain", "forest", "wastes"}


class Vue(NamedTuple):
    """Ce que build_index tire de l'index partagé pour une homogénéisation, selon les réglages."""

    primary: dict  # {carte: {set: numéro}} des impressions retenues
    fallback: dict  # {carte: {set: numéro}} de repli, lu seulement si primary n'a rien pour la carte
    oracle: dict  # index partagé (controleurs/donnees.py, get_shared_index)
    # alias -> nom Oracle actuel : noms alternatifs que Scryfall conserve, flavor_name (versions Universes Beyond,
    # « Universes Within ») et printed_name anglais différent du nom Oracle
    aliases: dict
    land_names: set  # noms (minuscules) de tous les terrains
    lair_names: set  # noms (minuscules) des terrains de type Lair
    famille: dict  # nom (minuscules, face avant comprise) -> famille esthétique (esthetique.famille)
    faveur: dict  # (nom, set) -> faveur de l'impression retenue dans ce set (départage du set-cover)
    style_pick: dict  # (nom, set) -> numéro de l'impression imposée (config) ou de style (favori conditionnel)
    forced_basics: dict  # nom de basique (minuscules) -> impressions du set imposé
    never_skipped: set  # cartes qui n'existent que sous des impressions « jamais » utilisées : écrites sans set
    motif_ok: dict  # --illustration : {carte: {set: numéro}} des impressions motif du pool primary
    motif_rejected: dict  # --illustration : {carte: [(set, numéro, raison)]} des impressions motif écartées


# ---------------------------------------------------------------------------
# Indexation locale : nom de carte -> {set_code: collector_number}
# ---------------------------------------------------------------------------


def motif_reason(rang, raison):
    """Raison d'écarter une impression au motif de --illustration, ou None si elle est retenue (rang 0)."""
    if rang == 0:
        return None
    if raison in ("set banni", "set déconseillé"):
        return raison
    return f"hors critères ({raison})"


def merge_fallback(pools):
    """Pool de repli : le second choix (pools[1]), puis les rangs suivants (set banni, dernier recours, tout dernier
    recours) pour une carte sans aucune impression d'un rang meilleur. Rend [(noms du rang, gardés)] pour le
    message de build_index ; complète pools[1]."""
    primary, fallback = pools[0], pools[1]
    gardes = []
    for pool in pools[2:]:
        n_kept = 0
        for k, prs in pool.items():
            if not primary.get(k) and not fallback.get(k):
                fallback[k] = prs
                n_kept += 1
        gardes.append((len(pool), n_kept))
    return gardes


def build_index(oracle, alias, rg, motif=None, *, dire):
    """Vue 'impressions' de l'index partagé (le bulk n'est parsé qu'une fois,
    par scryfall_bulk.py, pour tous les scripts). Ici on applique seulement
    NOS réglages (rg : Reglages ; sets bannis, set préféré, réglages esthétiques) : instantané.

    Rend une Vue. Pour chaque carte : deux pools de {set_code: collector_number}.
      "primary"  : impressions retenues (rang 0 de classement) ;
      "fallback" : les autres, du meilleur rang au pire -> utilisé SEULEMENT si "primary" est vide pour cette
                   carte (rang « jamais » : aucun pool).
    motif : {(set, numéro)} de --illustration ; remplit motif_ok (impressions motif retenues par les
    mêmes critères que primary) et motif_rejected (les autres, avec la raison).
    oracle, alias : index partagé (controleurs/donnees.py, get_shared_index) ; dire(niveau, texte) : messages."""
    vue = Vue({}, {}, oracle, dict(alias), set(), set(), {}, {}, {}, {}, set(), {}, {})
    motif = motif or set()
    # pools par rang de classement : 0 primary, 1 second choix, 2 set banni, 3 dernier recours, 4 tout dernier
    pools = [{} for _ in range(5)]

    def add(rang, name, set_code, num, faveur):
        d = pools[rang].setdefault(name.lower(), {})
        if set_code not in d or (rang == 0 and faveur > vue.faveur.get((name.lower(), set_code), 0)):
            d[set_code] = num
            if rang == 0:
                vue.faveur[(name.lower(), set_code)] = faveur

    n_prints = n_fallback = 0
    for key, info in oracle.items():
        name = info["name"]
        front_type = info["type"]
        is_land = "Land" in front_type
        if is_land:
            vue.land_names.add(key)
        front = name.split(" // ")[0].strip() if " // " in name else None
        fam = es.famille(front_type, produit_du_mana=bool(info.get("produced")))
        names = [name.lower()] + ([front.lower()] if front else [])
        for n_ in names:
            vue.famille[n_] = fam
        forced_ok = is_land and "Basic" in front_type and "Snow" not in front_type
        if is_land and re.search(r"\bLair\b", front_type.split("—", 1)[1] if "—" in front_type else ""):
            vue.lair_names.add(key)
        for p in info["prints"]:
            set_code = p["set"]
            fp = rg.forced_prints.get(key)
            exact = bool(fp and fp[0] == set_code and (fp[1] is None or fp[1] == p["num"]))
            style = key not in rg.forced_prints and rg.regles.style(p, fam)
            # impression imposée (config), Lair dans son set, style imposé : passent avant tout (sets bannis
            # compris), sauf foil seul et numérique
            impose = (
                ((key in vue.lair_names and set_code == rg.lair_set) or exact or style)
                and not is_foil_only(p)
                and not p.get("digital")
            )
            rang, faveur, raison = (0, 0, None) if impose else classement(p, fam, rg)
            if rang == es.RANG["jamais"]:
                vue.never_skipped.add(key)
                if (set_code, p["num"]) in motif:
                    for n_ in names:
                        vue.motif_rejected.setdefault(n_, []).append((set_code, p["num"], f"jamais utilisé ({raison})"))
                continue
            n_prints += 1
            if forced_ok and set_code == rg.land_set:
                vue.forced_basics.setdefault(key, []).append(
                    {
                        "num": p["num"],
                        "coherent": rang == 0,
                        "foil": is_foil_only(p),
                        "plain": not (p["textless"] or p["frame_effects"]),
                    }
                )
            if (exact and fp[1] is not None) or style:
                vue.style_pick.setdefault((key, set_code), p["num"])
            if rang:
                n_fallback += 1
            if (set_code, p["num"]) in motif:
                why = motif_reason(rang, raison)
                for n_ in names:
                    if why:
                        vue.motif_rejected.setdefault(n_, []).append((set_code, p["num"], why))
                    else:
                        vue.motif_ok.setdefault(n_, {}).setdefault(set_code, p["num"])
            for n_ in [name] + ([front] if front else []):
                add(rang, n_, set_code, p["num"], faveur)

    # Impressions imposées / de style : écrasent le choix par défaut du set
    for (k_, s_), n_ in vue.style_pick.items():
        pools[0].setdefault(k_, {})[s_] = n_
    gardes = merge_fallback(pools)
    vue.primary.update(pools[0])
    vue.fallback.update(pools[1])
    dire(
        "muted",
        "Sets bannis, dernier recours, tout dernier recours : "
        + " ; ".join(f"{n} noms, {k} sans autre option" for n, k in gardes)
        + ".",
    )
    dire(
        "muted",
        f"Vue construite : {n_prints} impressions anglaises, "
        f"{n_fallback} hors du pool principal (réglages esthétiques ou sets déconseillés / bannis), "
        f"{len(vue.primary)} noms distincts en primary.\n",
    )
    return vue


def pick_forced_basic(name, forced_basics):
    """Numéro de collection de l'impression de basique du set imposé (forced_basics : Vue.forced_basics)
    (la plus 'normale' : cohérente, sans full art, numéro le plus bas)."""
    prints = forced_basics.get(name.lower())
    if not prints:
        return None

    def num_key(p):
        m = re.match(r"\d+", p["num"])
        return int(m.group()) if m else 10**9

    best = sorted(prints, key=lambda p: (p["foil"], not p["coherent"], not p["plain"], num_key(p)))
    return best[0]["num"]


def current_print_ok(key, set_code, num, rg, oracle):
    """Impression du deck déjà dans le set choisi : gardée si elle est retenue par les réglages de build_index
    (une autre illustration du set, choisie exprès). Changée si elle ne l'est pas, si elle est inconnue, ou si une
    impression précise est imposée (rg.forced_prints, page d'aperçu). oracle : index partagé."""
    s = set_code.lower()
    fp = rg.forced_prints.get(key)
    if fp and fp[0] == s and fp[1] is not None:
        return fp[1] == str(num)
    info = oracle.get(key, {})
    p = next((p for p in info.get("prints", ()) if p["set"] == s and p["num"] == str(num)), None)
    if p is None:
        return False
    fam = es.famille(info["type"], produit_du_mana=bool(info.get("produced")))
    return rg.regles.style(p, fam) or classement(p, fam, rg)[0] == 0


def lookup_prints(index, card_name, aliases):
    """Renvoie {set_code: collector_number} pour une carte de la decklist,
    en gérant le format 'A / B' (slash simple) utilisé dans nos fichiers
    alors que Scryfall utilise 'A // B' (double slash), et en vérifiant
    d'abord la table RENAME_MAP pour les cartes renommées, puis les noms alternatifs (aliases : Vue.aliases)."""
    candidates = [RENAME_MAP.get(card_name, card_name), card_name]
    if " / " in card_name and " // " not in card_name:
        candidates.append(card_name.replace(" / ", " // "))
        candidates.append(card_name.split(" / ")[0].strip())
    elif " // " in card_name:
        candidates.append(card_name.split(" // ")[0].strip())

    for name in candidates:
        hit = index.get(name.lower())
        if hit:
            return hit
    # Pas trouvé : le nom de la decklist est peut-être un ancien nom / un nom
    # alternatif connu de Scryfall (flavor_name, printed_name).
    for name in candidates:
        real = aliases.get(name.lower())
        if real:
            hit = index.get(real)
            if hit:
                return hit
    return {}


def oracle_key(card_name, aliases):
    """Clé des tables par carte (forced_prints, land_names...) : nom Scryfall en minuscules,
    après RENAME_MAP et les noms alternatifs (aliases : Vue.aliases ; Barrow-Downs -> bojuka bog)."""
    k = RENAME_MAP.get(card_name, card_name).lower().replace(" / ", " // ")
    return aliases.get(k, k)


def resolve_alias(card_name, aliases):
    """Renvoie le nom Oracle actuel si card_name est un alias connu (aliases : Vue.aliases), sinon None."""
    for name in (card_name, card_name.replace(" / ", " // ")):
        real = aliases.get(name.lower())
        if real:
            return real.title()
    return None


def suggest_similar_names(index_keys, card_name, n=3, cutoff=0.72):
    """Suggère des noms proches dans l'index quand une carte est introuvable
    (utile quand une carte a été renommée par Wizards/Scryfall : errata,
    changement de nom pour sensibilité, cartes Un-set, etc.)."""
    matches = difflib.get_close_matches(card_name.lower(), index_keys, n=n, cutoff=cutoff)
    return [m.title() for m in matches]


# ---------------------------------------------------------------------------
# Parsing decklist + set-cover glouton (identique aux versions précédentes)
# ---------------------------------------------------------------------------


def _strip_markers(raw):
    """Retire les marqueurs Moxfield de fin de ligne (*F* foil, *E* etched...)."""
    return re.sub(r"(?:\s+\*[A-Za-z]+\*)+\s*$", "", raw)


def merge_duplicate_lines(lines):
    """Fusionne les lignes du deck principal qui désignent la même impression (même texte après
    la quantité, set compris) : quantités additionnées, à la place de la première. Les lignes
    sans set (cartes personnalisées, introuvables), non parsées et celles du sideboard ou du
    maybeboard ne sont jamais fusionnées."""
    out, first = [], {}
    side = False
    for raw in lines:
        side = side or raw.strip().rstrip(":").lower() in ("sideboard", "maybeboard")
        m = None if side else LINE_RE.match(raw)
        if not m or not m.group("set"):
            out.append(raw)
            continue
        key = raw[m.end("qty") :].lstrip("x").strip()
        if key in first:
            i, q = first[key]
            first[key] = (i, q + int(m.group("qty")))
            out[i] = re.sub(r"^\s*\d+", str(first[key][1]), out[i], count=1)
            continue
        first[key] = (len(out), int(m.group("qty")))
        out.append(raw)
    return out


def pop_commander(lines, name):
    """(ligne du commandant, autres lignes) : le commandant est homogénéisé avec le deck mais ne va pas
    dans decklist/ (destinée au bulk edit de Moxfield). Première ligne du deck principal à son nom."""
    norm = lambda n: n.strip().lower().replace(" // ", " / ")
    for i, raw in enumerate(lines):
        if raw.strip().rstrip(":").lower() in ("sideboard", "maybeboard"):
            break
        m = LINE_RE.match(raw)
        if m and norm(m.group("name")) == norm(name):
            return raw, lines[:i] + lines[i + 1 :]
    return None, lines


def parse_lines(text):
    """Lignes d'une decklist (texte déjà lu par le contrôleur)."""
    lines = []
    for raw in text.splitlines():
        if not raw.strip():
            continue
        m = LINE_RE.match(raw)
        if not m:
            lines.append({"raw": raw, "parsed": False})
            continue
        lines.append(
            {
                "raw": raw,
                "parsed": True,
                "qty": m.group("qty"),
                "name": m.group("name").strip(),
                "set": (m.group("set") or "").upper(),  # set/numéro facultatifs
                "num": m.group("num") or "",
            }
        )
    return lines


def reuse_sets(card_sets, assigned):
    """Cartes pas encore placées qui existent dans un set déjà utilisé (impressions imposées,
    favoris) : placées dans le plus utilisé de ces sets, pour ne pas ajouter un set de plus."""
    use = Counter(assigned.values())
    out = {}
    for name, sets in card_sets.items():
        if name not in assigned:
            best = max((s for s in sets if s in use), key=lambda s: (use[s], s), default=None)
            if best:
                out[name] = best
    return out


def greedy_set_cover(card_sets, faveur=lambda _name, _set_code: 0):
    """Set-cover glouton : le set qui couvre le plus de cartes restantes d'abord ; à égalité, celui des impressions
    les plus favorisées (faveur(nom, set), réglages esthétiques), puis le code de set (choix stable)."""
    uncovered = {name: dict(sets) for name, sets in card_sets.items() if sets}
    chosen_order = []
    coverage = {}

    while uncovered:
        set_counts, set_faveur = Counter(), Counter()
        for name, sets in uncovered.items():
            for set_code in sets:
                set_counts[set_code] += 1
                set_faveur[set_code] += faveur(name, set_code)
        best_set = max(set_counts, key=lambda s: (set_counts[s], set_faveur[s], s))
        count = set_counts[best_set]
        chosen_order.append((best_set, count))
        for name in list(uncovered.keys()):
            if best_set in uncovered[name]:
                coverage[name] = best_set
                del uncovered[name]

    return chosen_order, coverage


# ---------------------------------------------------------------------------
# Homogénéisation d'une liste
# ---------------------------------------------------------------------------


def choose_coverage(card_allowed, card_banned, rg, vue, *, dire):
    """Choix du set de chaque carte : sets préférés, sets déjà utilisés, set-cover glouton, puis repli sur
    les sets bannis. rg : Reglages ; vue : build_index ; dire(niveau, texte) : messages (muet pour le 2e calcul
    de --illustration, sans le motif)."""
    # --- Étape prioritaire : toute carte disponible dans un set préféré
    #     (SOS/STA/SOA) y est assignée directement, avant même de lancer le
    #     set-cover général sur le reste. ---
    priority_coverage = {}
    for name, sets in card_allowed.items():
        k = oracle_key(name, vue.aliases)
        fam = vue.famille.get(k) or vue.famille.get(k.split(" // ")[0], "cartes")
        order = []
        for e in rg.regles.favoris(
            fam
        ):  # « * » : favoris globaux ; entrée conditionnelle : si l'impression de style existe
            if e == "*":
                order += [x for x in rg.preferred if x not in order]
            elif isinstance(e, dict):
                order += [x for x in e["sets"] if (k, x) in vue.style_pick and x not in order]
            elif e not in order:
                order.append(e)
        if k in vue.land_names or k.split(" // ")[0] in vue.land_names:
            order = [rg.land_set] + [x for x in order if x != rg.land_set]
        if k in vue.lair_names:
            order = [rg.lair_set] + [x for x in order if x != rg.lair_set]
        if k in rg.forced_prints:
            fs = rg.forced_prints[k][0]
            order = [fs] + [x for x in order if x != fs]
        for preferred in order:
            if preferred in sets:
                priority_coverage[name] = preferred
                break

    if priority_coverage:
        counts = Counter(priority_coverage.values())
        dire("info", f"\n{len(priority_coverage)} carte(s) assignée(s) en priorité aux sets préférés :")
        for set_code, n in counts.most_common():
            dire("muted", f"  {set_code.upper():<6} : {n} carte(s)")

    priority_coverage.update(reuse_sets(card_allowed, priority_coverage))

    def faveur(name, set_code):
        k = oracle_key(name, vue.aliases)
        return vue.faveur.get((k, set_code)) or vue.faveur.get((k.split(" // ")[0], set_code), 0)

    remaining = {name: sets for name, sets in card_allowed.items() if name not in priority_coverage}

    dire("info", "\nCalcul de la combinaison minimale de sets pour le reste (set-cover glouton)...")
    chosen_order, coverage = greedy_set_cover(remaining, faveur)
    coverage.update(priority_coverage)  # fusionne : préférés + reste optimisé

    dire("info", "\nSets autorisés retenus (hors préférés), par ordre de sélection :")
    for set_code, count in chosen_order:
        dire("muted", f"  {set_code.upper():<6} couvre {count} carte(s) restante(s) à ce stade")

    orphans_with_banned = {name: sets for name, sets in card_banned.items() if name not in coverage and sets}
    banned_chosen_order, banned_coverage = greedy_set_cover(orphans_with_banned)

    if banned_coverage:
        dire("warn", f"\n{len(banned_coverage)} carte(s) n'existent QUE dans un set banni -> repli accepté sur :")
        for set_code, count in banned_chosen_order:
            dire("muted", f"  {set_code.upper():<6} (seule option pour {count} carte(s))")

    fallback_used = set(banned_coverage.keys())
    for name, set_code in banned_coverage.items():
        coverage[name] = set_code
    return {
        "coverage": coverage,
        "fallback_used": fallback_used,
        "priority_coverage": priority_coverage,
        "chosen_order": chosen_order,
        "banned_chosen_order": banned_chosen_order,
    }


def restrict_to_motif(card_allowed, rg, vue):
    """(candidates, cartes restreintes) : une carte qui a des impressions motif retenues (vue.motif_ok) ne garde
    qu'elles ; une carte à impression forcée (rg.forced_prints) garde toutes les siennes."""
    out, restricted = dict(card_allowed), set()
    for name in card_allowed:
        m = lookup_prints(vue.motif_ok, name, vue.aliases)
        if m and oracle_key(name, vue.aliases) not in rg.forced_prints:
            out[name] = dict(m)
            restricted.add(name)
    return out, restricted


def illustration_report(word, date, restricted, with_m, without_m, allowed_motif, allowed_full, card_banned, vue):
    """Lignes du rapport d'arbitrage de --illustration. with_m / without_m : résultats de choose_coverage
    avec et sans le motif ; vue : build_index (motif_ok, motif_rejected)."""
    motif_ok, rejected = vue.motif_ok, vue.motif_rejected

    def pick(res, name, allowed):
        st = res["coverage"].get(name)
        if st is None:
            return "introuvable"
        return f"{st.upper()} {(card_banned if name in res['fallback_used'] else allowed)[name].get(st)}"

    def n_sets(res):
        return len(set(res["coverage"].values()))

    names = sorted(allowed_full)
    L = [
        f"Illustration « {word} » (recherche Scryfall art:{word} du {date})",
        "=" * 80,
        f"{len(restricted)} carte(s) du deck avec ce motif retenu.",
        f"Coût : {n_sets(with_m)} set(s) avec motif, {n_sets(without_m)} sans.",
        "",
    ]
    if not restricted:
        L += ["Aucune carte du deck n'a d'impression acceptable avec ce motif.", ""]
    else:
        L += ["Cartes avec motif (retenue ; impression sans motif ; autres impressions avec motif) :"]
        for n in sorted(restricted):
            mine = pick(with_m, n, allowed_motif)
            others = [
                f"{st.upper()} {num}" for st, num in sorted(allowed_motif[n].items()) if f"{st.upper()} {num}" != mine
            ]
            L.append(
                f"- {n} : {mine} ; sans motif : {pick(without_m, n, allowed_full)}"
                + (f" ; autres : {', '.join(others)}" if others else "")
            )
        L.append("")
    gone = [(n, r) for n in names for r in lookup_prints(rejected, n, vue.aliases) or []]
    if gone:
        L += ["Impressions avec motif écartées :"]
        L += [f"- {n} : {st.upper()} {num} ({why})" for n, (st, num, why) in gone] + [""]
    forced = [n for n in names if n not in restricted and lookup_prints(motif_ok, n, vue.aliases)]
    if forced:
        L += ["Impressions forcées gardées (motif ignoré) :"]
        L += [
            f"- {n} : motif disponible en "
            + ", ".join(f"{st.upper()} {num}" for st, num in sorted(lookup_prints(motif_ok, n, vue.aliases).items()))
            for n in forced
        ] + [""]
    L.append("Pour revenir sur un choix : forcer l'impression voulue (page d'aperçu ou config impressions).")
    return L


REPORT_JSON_VERSION = 1


def report_data(stem, entries, counts, res, covered, cards, preferred):
    """Rapport d'homogénéisation en données (sérialisable en JSON) : vues/texte.py en tire sets_choisis.txt et
    rapport.txt, le vault le lit dans rapports/<entrée>.homogeneisation.json. Sets en minuscules, comme Scryfall ;
    entries : une entrée par ligne du deck (« etat » : change, optimal, introuvable...), valeurs telles qu'affichées ;
    counts : décomptes de rewrite_lines ; res : choose_coverage ; preferred : Reglages.preferred."""
    prio = Counter(res["priority_coverage"].values())
    return {
        "deck": stem,
        "changes": counts["changes"],
        "optimales": counts["inchangees"],
        "introuvables": counts["introuvables"],
        "sets": {
            "preferes": [[c, prio[c]] for c in preferred if prio.get(c)],
            "nb_preferes": len(res["priority_coverage"]),
            "autorises": [[c, n] for c, n in res["chosen_order"]],
            "bannis": [[c, n] for c, n in res["banned_chosen_order"]],
        },
        "couvertes": covered,
        "cartes": cards,
        "lignes": entries,
    }


def parser():
    """Options de l'homogénéisation (lues par controleurs/deck.py)."""
    ap = argparse.ArgumentParser(prog="lanceur.py homogeneise", description="Homogénéise les impressions d'une liste.")
    ap.add_argument("deck", help="decklist à homogénéiser")
    ap.add_argument("--refresh", action="store_true", help="Retélécharge les données Scryfall et MTGJSON")
    ap.add_argument("--no-clipboard", action="store_true", help="Pas de copie dans le presse-papier")
    ap.add_argument("--no-vault", action="store_true", help="Ne met pas à jour le vault Obsidian ensuite")
    ap.add_argument("--sans-rapports", action="store_true", help="N'écrit rien dans rapports/")
    ap.add_argument(
        "--ecraser",
        action="store_true",
        help="Autorise la sortie à remplacer l'entrée (sinon, la copie d'un deck de decklist/ va dans rapports/)",
    )
    ap.add_argument("--sortie", metavar="DOSSIER", help="Dossier de la liste à jour (défaut : decklist/)")
    ap.add_argument("--nom", metavar="FICHIER", help="Nom du fichier de sortie (défaut : celui de départ)")
    ap.add_argument(
        "--commandant",
        metavar="NOM",
        help="Commandant (« A ; B » pour deux partenaires) : sa ligne sort de "
        "la liste, son impression va dans config/commandants.json",
    )
    ap.add_argument(
        "--illustration",
        metavar="MOT",
        help="Privilégie les illustrations au motif Scryfall art:MOT "
        "(ex. cat) ; rapport d'arbitrage rapports/<deck>.illustration.txt",
    )
    return ap


def texte_config(rg):
    """Réglages des sets (rg : Reglages) affichés en tête de l'homogénéisation (par controleurs/deck.py)."""
    return (
        "Configuration des sets (sets_config.json) : favoris "
        f"{', '.join(s.upper() for s in rg.preferred) or '—'} ; déconseillés "
        f"{', '.join(sorted(s.upper() for s in rg.banned)) or '—'} ; bannis "
        f"{', '.join(sorted(s.upper() for s in rg.hard_banned)) or '—'} ; "
        f"terrains {rg.land_set.upper() or '—'}."
    )


def find_prints(to_query, vue, fuzzy, *, dire):
    """(card_allowed, card_banned) : impressions retenues et de repli de chaque carte à traiter, avec les messages
    des cartes trouvées par un alias et des introuvables (fuzzy(nom) : nom Scryfall le plus proche, ou None)."""
    card_allowed = {}
    card_banned = {}

    # Union des clés des deux index, pour proposer des suggestions même si
    # le nom correct se trouve uniquement dans le pool de repli.
    all_index_keys = list(vue.primary.keys()) + list(vue.fallback.keys())

    for entry in to_query:
        name = entry["name"]
        allowed = lookup_prints(vue.primary, name, vue.aliases)
        banned = lookup_prints(vue.fallback, name, vue.aliases)
        card_allowed[name] = allowed
        card_banned[name] = banned
        if (allowed or banned) and name.lower() not in vue.primary and name.lower() not in vue.fallback:
            real = resolve_alias(name, vue.aliases)
            if real:
                dire("info", f'Renommée/alias : "{name}" → "{real}" (trouvée via un nom alternatif Scryfall)')
        if not allowed and not banned:
            official = fuzzy(name)
            if official and official.lower() != name.lower():
                dire(
                    "warn",
                    f'Introuvable : "{name}" — Scryfall propose : '
                    f'"{official}" (ajoute {{"{name}": "{official}"}} '
                    f"à RENAME_MAP si c'est bien la même carte)",
                )
                continue
            suggestions = suggest_similar_names(all_index_keys, name)
            if suggestions:
                dire(
                    "warn",
                    f'Introuvable : "{name}" — as-tu voulu dire : '
                    f"{', '.join(suggestions)} ? (carte probablement "
                    f"renommée ; ajoute-la à RENAME_MAP si oui)",
                )
            else:
                dire("warn", f"Introuvable dans l'index : \"{name}\" (vérifie l'orthographe exacte)")
    return card_allowed, card_banned


def rewrite_basic(entry, rg, vue):
    """(ligne, entrée du rapport) d'un terrain de base : l'impression du set imposé, ou la ligne telle quelle s'il
    n'en a pas."""
    name = entry["name"]
    land_set = rg.land_set.upper()
    forced_num = pick_forced_basic(name, vue.forced_basics)
    if forced_num is None:
        return entry["raw"], {"etat": "basique_absent", "carte": name, "set": land_set}
    new_raw = f"{entry['qty']} {name} ({land_set}) {forced_num}"
    if (entry["set"].lower(), entry["num"]) == (rg.land_set, forced_num):
        return new_raw, {"etat": "basique_deja", "carte": name, "set": land_set}
    return new_raw, {
        "etat": "basique_change",
        "carte": name,
        "avant": [entry["set"], entry["num"]],
        "apres": [land_set, forced_num],
    }


def rewrite_lines(deck, custom_names, res, card_allowed, card_banned, rg, vue):
    """(lignes de la decklist finale, entrées du rapport, décomptes) : chaque ligne du deck récrite dans le set
    choisi (res : choose_coverage). Décomptes : changes, inchangees, introuvables, basiques_changes,
    basiques_absents."""
    coverage, fallback_used = res["coverage"], res["fallback_used"]
    updated_lines = []
    entries = []  # rapport en données (report_data) : une entrée par ligne du deck
    counts = {"changes": 0, "inchangees": 0, "introuvables": 0, "basiques_changes": 0, "basiques_absents": set()}

    for entry in deck:
        if not entry["parsed"]:
            updated_lines.append(entry["raw"])
            entries.append({"etat": "non_parse", "brut": entry["raw"]})
            continue
        name = entry["name"]
        if name.lower() in custom_names:  # carte personnalisée : aucune impression Scryfall
            updated_lines.append(f"{entry['qty']} {name}")
            entries.append({"etat": "personnalisee", "carte": name})
            continue
        if name.lower() in SKIP_NAMES:
            line, e = rewrite_basic(entry, rg, vue)
            updated_lines.append(line)
            entries.append(e)
            if e["etat"] == "basique_absent":
                counts["basiques_absents"].add(name)
            elif e["etat"] == "basique_change":
                counts["basiques_changes"] += 1
            continue

        # valeurs de cette ligne-ci (un nom peut figurer sur plusieurs lignes)
        qty, cur_set, cur_num, raw = entry["qty"], entry["set"], entry["num"], entry["raw"]

        if name not in coverage and (
            name.lower() in vue.never_skipped or name.split(" / ")[0].lower() in vue.never_skipped
        ):
            updated_lines.append(f"{qty} {name}")  # n'existe que sous un cadre jamais utilisé : sans impression
            entries.append({"etat": "sans_cadre", "carte": name})
            counts["introuvables"] += 1
            continue

        if name not in coverage:
            updated_lines.append(_strip_markers(raw))
            entries.append({"etat": "introuvable", "carte": name, "avant": [cur_set, cur_num]})
            counts["introuvables"] += 1
            continue

        new_set = coverage[name].upper()
        new_num = (
            card_banned[name].get(coverage[name]) if name in fallback_used else card_allowed[name].get(coverage[name])
        )
        banni = name in fallback_used

        k = oracle_key(name, vue.aliases)
        is_land_card = k in vue.land_names or k.split(" // ")[0] in vue.land_names
        # même set, autre impression : un terrain la change toujours ; un sort seulement si la sienne n'est pas
        # lisible ([[Cartes/Owlbear]] : AFR 331 showcase de l'export Moxfield gardée au lieu d'AFR 198)
        if (
            new_set == cur_set
            and new_num
            and cur_num != new_num
            and (is_land_card or not current_print_ok(k, cur_set, cur_num, rg, vue.oracle))
        ):
            updated_lines.append(f"{qty} {RENAME_MAP.get(name, name)} ({new_set}) {new_num}")
            entries.append(
                {
                    "etat": "change_meme_set",
                    "carte": name,
                    "avant": [cur_set, cur_num],
                    "apres": [new_set, new_num],
                    "banni": banni,
                }
            )
            counts["changes"] += 1
        elif new_set == cur_set:
            updated_lines.append(_strip_markers(raw))
            entries.append({"etat": "optimal", "carte": name, "set": cur_set, "banni": banni})
            counts["inchangees"] += 1
        else:
            updated_lines.append(f"{qty} {RENAME_MAP.get(name, name)} ({new_set}) {new_num}")
            entries.append(
                {
                    "etat": "change",
                    "carte": name,
                    "avant": [cur_set, cur_num],
                    "apres": [new_set, new_num],
                    "banni": banni,
                }
            )
            counts["changes"] += 1
    return updated_lines, entries, counts


def pop_commanders(lines, commandant):
    """(lignes sans les commandants, [(nom, set, numéro)]) : commandant « A ; B » pour deux partenaires. Leur
    impression sert à la liste Tabletop Simulator du vault."""
    cmds = []
    for name in (n.strip() for n in (commandant or "").split(";") if n.strip()):
        cmd_line, lines = pop_commander(lines, name)
        m = LINE_RE.match(cmd_line or "")
        if m:
            cmds.append((m.group("name").strip(), m.group("set"), m.group("num")))
    return lines, cmds


def homogenise(a, text, stem, oracle, alias, rg, motif=(None, None), fuzzy=lambda _name: None, *, dire):
    """Homogénéise une liste (text : contenu déjà lu, stem : nom du deck pour le rapport ; a : parser()). Rend un
    dict : lignes (decklist finale, commandants retirés), commandants ([(nom, set, numéro)], 0 à 2), rapport (données,
    mis en forme par vues/texte.py dans le contrôleur), rapport_json, illustration (lignes ou None), et les décomptes du message de fin
    (bilan_final). Rien n'est écrit : controleurs/deck.py écrit rapports/, decklist/ et config/commandants.json.
    rg : Reglages de la config des sets. oracle, alias : index partagé ; motif :
    (date, {(set, numéro)}) de --illustration (donnees.art_search) ; fuzzy(nom) : nom Scryfall le plus proche
    d'une carte introuvable, ou None (donnees.scryfall_fuzzy_name) ; dire(niveau, texte) : messages de progression."""
    commandant, illustration = a.commandant, a.illustration
    motif_date, motif = motif
    vue = build_index(oracle, alias, rg, motif, dire=dire)

    deck = parse_lines(text)
    total = len(deck)

    custom_names = {k for k, v in oracle.items() if v.get("custom")}
    to_query = [
        e for e in deck if e["parsed"] and e["name"].lower() not in SKIP_NAMES and e["name"].lower() not in custom_names
    ]
    dire(
        "info",
        f"{total} lignes au total, {len(to_query)} cartes à traiter "
        f"(repli en dernier recours seulement : "
        f"{', '.join(sorted(s.upper() for s in rg.banned))} "
        f"+ impressions au cadre non-standard).\n",
    )
    card_allowed, card_banned = find_prints(to_query, vue, fuzzy, dire=dire)

    without_motif = restricted = None
    if illustration:  # le motif passe avant la réduction des sets ; calcul sans motif pour le rapport
        without_motif = choose_coverage(card_allowed, card_banned, rg, vue, dire=lambda *_: None)
        card_allowed_full = card_allowed
        card_allowed, restricted = restrict_to_motif(card_allowed, rg, vue)
        dire(
            "info",
            f"Illustration « {illustration} » : {len(restricted)} carte(s) du deck limitée(s) à leurs "
            f"impressions avec ce motif.\n",
        )
    res = choose_coverage(card_allowed, card_banned, rg, vue, dire=dire)

    total_covered = len(res["coverage"])
    total_cards = len(card_allowed)
    dire(
        "info",
        f"\n{total_covered}/{total_cards} cartes couvertes au total "
        f"({len(res['chosen_order'])} set(s) autorisé(s) + "
        f"{len(res['banned_chosen_order'])} set(s) banni(s) en dernier recours).",
    )

    updated_lines, entries, counts = rewrite_lines(deck, custom_names, res, card_allowed, card_banned, rg, vue)
    data = report_data(stem, entries, counts, res, total_covered, total_cards, rg.preferred)
    illus = (
        illustration_report(
            illustration, motif_date, restricted, res, without_motif, card_allowed, card_allowed_full, card_banned, vue
        )
        if illustration
        else None
    )
    updated_lines = merge_duplicate_lines(updated_lines)  # ex. 18 + 5 Island devenues (SOS) 268
    updated_lines, cmds = pop_commanders(updated_lines, commandant)
    return {
        "lignes": updated_lines,
        "commandants": cmds,
        "rapport": data,
        "rapport_json": {
            "version": REPORT_JSON_VERSION,
            "commandant": commandant,
            "illustration": illustration,
            "rapport": data,
        },
        "illustration": illus,
        **counts,
        "basiques_connus": bool(vue.forced_basics),  # le set imposé a des terrains de base dans le bulk
    }


def bilan_final(res, rg):
    """Message de fin, en [(niveau, texte)] (décomptes, basiques ; rg : Reglages) ; controleurs/deck.py l'affiche,
    puis les liens des fichiers écrits."""
    land_set = rg.land_set.upper()
    lignes = [
        ("texte", "\n" + "=" * 60),
        (
            "success",
            (
                f"Terminé : {res['changes']} changements, {res['inchangees']} déjà optimales, "
                f"{res['introuvables']} introuvables."
            ),
        ),
    ]
    if res["basiques_connus"] or res["basiques_absents"]:
        absents = res["basiques_absents"]
        lignes.append(
            (
                "info",
                f"Terrains de base forcés en {land_set} : {res['basiques_changes']} ligne(s) changée(s)"
                + (f" ; sans impression {land_set} : {', '.join(sorted(absents))}" if absents else ""),
            )
        )
    else:
        lignes.append(
            (
                "warn",
                (
                    f"Aucun terrain de base du set {land_set} trouvé dans "
                    f"le bulk : basiques laissés inchangés (essaie --refresh)."
                ),
            )
        )
    return lignes
