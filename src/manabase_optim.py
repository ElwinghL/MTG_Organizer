"""manabase_optim.py — moteur d'optimisation de mana base (module partagé).

Mélange de deux approches :

  (3) PROBABILITÉS EXACTES : pour chaque sort du deck, on calcule avec la loi
      hypergéométrique la probabilité d'avoir assez de sources de chaque
      couleur au tour où on veut le jouer. Les terrains qui entrent engagés
      comptent un peu moins. C'est rapide (quelques dizaines de µs), donc on
      peut l'évaluer des dizaines de milliers de fois.

  (5) SIMULATION MONTE CARLO : on joue des milliers de débuts de partie
      (main de 7, mulligan gratuit, pioche, pose de terrain, cailloux,
      terrains engagés) et on mesure ce qu'on peut vraiment jouer à la courbe.
      Sert à VALIDER le résultat (avant / après) avec un modèle plus fidèle.

La recherche (recuit simulé + montée de colline exhaustive) utilise (3) comme
fonction objectif, et le résultat est ensuite comparé avec (5).

Bibliothèque standard uniquement. Ce module ne connaît pas Scryfall : il
travaille sur des structures simples construites par manabase.py.
"""

import math
import os
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import cache, partial

# Poids d'une source selon qu'elle entre engagée ou non (modèle exact).
STATUS_WEIGHT = {"untapped": 1.0, "conditional": 0.85, "tapped": 0.65}
MAX_TURN = 7  # tour maximum pris en compte pour jouer un sort
LIB_FORCED_PENALTY = 0.05  # pénalité par terrain interdit encore présent


# ---------------------------------------------------------------------------
# (3) Modèle exact
# ---------------------------------------------------------------------------


@cache
def hyper_sf(N, K, n, k):
    """P(X >= k) pour X ~ Hypergéométrique(N cartes, K sources, n piochées)."""
    if k <= 0:
        return 1.0
    if k > K or n < k:
        return 0.0
    total = math.comb(N, n)
    s = 0
    for i in range(k):
        if i > K or n - i < 0 or n - i > N - K:
            continue
        s += math.comb(K, i) * math.comb(N - K, n - i)
    return max(0.0, 1.0 - s / total)


def p_sources(N, k_eff, n, k):
    """Comme hyper_sf mais avec un nombre de sources fractionnaire
    (interpolation linéaire entre deux entiers)."""
    lo = int(k_eff)
    frac = k_eff - lo
    a = hyper_sf(N, lo, n, k)
    if frac < 1e-9:
        return a
    return a + frac * (hyper_sf(N, lo + 1, n, k) - a)


def build_groups(spells):
    """spells : liste de {"pips": [couleurs...], "cmc": int, "weight": float}.
    Regroupe les sorts identiques. Renvoie une liste de groupes :
    {"pips": [...], "req": ((couleur, k), ...), "cmc": int, "turn": int, "weight": w}."""
    agg = {}
    for s in spells:
        pips = tuple(sorted(s["pips"]))
        cmc = round(s["cmc"])
        key = (pips, cmc)
        agg[key] = agg.get(key, 0.0) + s["weight"]
    groups = []
    for (pips, cmc), w in agg.items():
        cnt = Counter(pips)
        groups.append(
            {
                "pips": list(pips),
                "req": tuple(sorted(cnt.items())),
                "cmc": cmc,
                "turn": min(max(cmc, len(pips), 1), MAX_TURN),
                "weight": w,
            }
        )
    return groups


def group_p(g, N, k_eff, caps=None, cmd_src=None, k_fetch=None):
    """Probabilité de jouer le groupe g à sa courbe : produit des marginales par couleur.
    k_fetch (fetch_k) : la part des fetchs dans k_eff, par ensemble de couleurs ; une fetch ne pose qu'un terrain,
    donc pour un sort de plusieurs de ses couleurs elle est partagée entre elles au lieu de compter pour chacune.
    caps (land_caps) : sources distinctes possibles par couleur ; au-delà, injouable (fetchs : un seul basique).
    cmd_src : (couleurs, tour) du commandant qui produit du mana, en jeu après son tour (None : aucun) ; il
    paie un symbole de la couleur goulot, ou le symbole qui manque au plafond."""
    n = 7 + g["turn"]
    req = dict(g["req"])
    free = set(cmd_src[0]) if cmd_src is not None and g["turn"] > cmd_src[1] else set()
    if caps is not None:
        short = [c for c, k in req.items() if k > caps.get(c, 0)]
        if short:
            c = short[0]
            if len(short) > 1 or c not in free or req[c] > caps.get(c, 0) + 1:
                return 0.0
            req[c] -= 1
            free = set()
    k_eff = dict(k_eff)
    for cols, w in (k_fetch or {}).items():
        both = cols & req.keys()
        for c in both:
            k_eff[c] -= w * (1 - 1 / len(both))
    ps = {c: p_sources(N, k_eff.get(c, 0.0), n, k) for c, k in req.items()}
    cands = [c for c in req if c in free]
    if cands:
        c = min(cands, key=ps.get)
        ps[c] = p_sources(N, k_eff.get(c, 0.0), n, req[c] - 1)
    p = 1.0
    for v in ps.values():
        p *= v
    return p


def exact_score(groups, N, k_eff, *, colors_only=True, caps=None, cmd_src=None, k_fetch=None):
    """Score moyen pondéré (0..1) : probabilité de pouvoir jouer chaque sort coloré à sa courbe (group_p)."""
    tot_w = 0.0
    tot = 0.0
    for g in groups:
        if colors_only and not g["req"]:
            continue
        tot += g["weight"] * group_p(g, N, k_eff, caps, cmd_src, k_fetch)
        tot_w += g["weight"]
    return tot / tot_w if tot_w else 1.0


# ---------------------------------------------------------------------------
# Recherche : recuit simulé + montée de colline exhaustive
# ---------------------------------------------------------------------------


def fetch_k(counts, opts):
    """{couleurs: sources effectives} des fetchs (option "fetch") de la configuration, comptées dans k_eff."""
    out = {}
    for o in opts:
        q = counts.get(o["name"], 0)
        if q and o.get("fetch") and o["colors"]:
            out[o["colors"]] = out.get(o["colors"], 0.0) + STATUS_WEIGHT[o["status"]] * o.get("mult", 1.0) * q
    return out


def land_caps(counts, opts, fixed_n):
    """{couleur: sources distinctes possibles} : fixed_n + options qui ne sont pas des fetchs. Une fetch ne fait
    qu'aller chercher un terrain du deck : 14 fetchs et un seul Swamp ne donnent qu'un symbole noir."""
    by_name = {o["name"]: o for o in opts}
    caps = {c: fixed_n.get(c, 0) for c in "WUBRG"}
    for n, q in counts.items():
        if not by_name[n].get("fetch"):
            for c in by_name[n]["colors"]:
                caps[c] += q
    return caps


def optimize(
    opts,
    fixed_k,
    groups,
    N,
    init,
    min_counts,
    orig,
    iters=30000,
    churn=0.0005,
    seed=0,
    limits=None,
    multi_bonus=0.0,
    climb_steps=200,
    fixed_n=None,
    cmd_src=None,
):
    """
    opts       : liste de {"name", "colors": frozenset, "status", "max_qty"
                 (None = illimité), "allowed_in": bool, "basic": bool,
                 "bonus": float (énergie ajoutée par copie : synergies)}
    fixed_k    : {couleur: sources effectives déjà fixes (terrains verrouillés,
                 cailloux...)}
    init       : {nom: qté} configuration de départ (somme = nombre de slots)
    min_counts : {nom: qté minimale}
    orig       : {nom: qté} configuration d'origine (pour pénaliser le churn)
    limits     : liste de contraintes douces (pénalité LIB_FORCED_PENALTY par
                 unité de dépassement) sur des groupes de terrains :
                   {"names": set, "min": n}                plancher
                   {"names": set, "max": n}                plafond
                   {"names": set, "ratio": r, "base": set, "fixed_base": n}
                       nb(names) <= r * (fixed_base + nb(base))
                 "weight" (défaut 1) multiplie la pénalité de la contrainte.
    multi_bonus: bonus par "couleur supplémentaire" d'un terrain (pondéré par son
                 statut tapped/untapped) : départage les plateaux de score.
    fixed_n    : {couleur: terrains / cailloux fixes qui la produisent} : active le plafond land_caps
                 (option "fetch": True = ne compte pas) ; None = pas de plafond.
    cmd_src    : (couleurs, tour) du commandant qui produit du mana (group_p), ou None.
    Renvoie (configuration {nom: qté}, score exact, nb d'itérations,
    énergie finale incluant les bonus).
    """
    rng = random.Random(seed)
    by_name = {o["name"]: o for o in opts}
    colors = "WUBRG"
    contrib = {}
    mval = {}
    for o in opts:
        w = STATUS_WEIGHT[o["status"]] * o.get("mult", 1.0)
        contrib[o["name"]] = dict.fromkeys(o["colors"], w)
        # fetch : pas de bonus multicolore, elle ne pose qu'un terrain d'une couleur (comme land_bonus) ; avec les
        # couleurs de ses cibles typées, Flood Plain passait devant Evolving Wilds chez Worf (décision de
        # l'utilisateur : se méfier de ces fetchs)
        mval[o["name"]] = o.get("bonus", 0.0) + (
            0.0 if o.get("fetch") else multi_bonus * min(2, max(0, len(o["colors"]) - 1)) * w
        )

    counts = {n: q for n, q in init.items() if q > 0}
    pool = [o["name"] for o in opts if o["allowed_in"]]
    basics_pool = [o["name"] for o in opts if o["allowed_in"] and o.get("basic")]

    k_eff = {c: float(fixed_k.get(c, 0.0)) for c in colors}
    for n, q in counts.items():
        for c, w in contrib[n].items():
            k_eff[c] += w * q
    caps = None if fixed_n is None else land_caps(counts, opts, fixed_n)
    kf = fetch_k(counts, opts)

    lims = list(limits or [])
    state = {"l1": 0, "forb": 0, "mb": 0.0, "cnt": [0] * len(lims), "base": [0] * len(lims)}

    def recount_state():
        state["l1"] = sum(abs(counts.get(n, 0) - orig.get(n, 0)) for n in set(counts) | set(orig))
        state["forb"] = sum(q for n, q in counts.items() if not by_name[n]["allowed_in"])
        state["mb"] = sum(mval.get(n, 0.0) * q for n, q in counts.items())
        for i, L in enumerate(lims):
            state["cnt"][i] = sum(q for n, q in counts.items() if n in L["names"])
            state["base"][i] = sum(q for n, q in counts.items() if n in L.get("base", ()))

    recount_state()

    def violation():
        v = 0.0
        for i, L in enumerate(lims):
            c = state["cnt"][i]
            e = 0.0
            if "min" in L:
                e += max(0, L["min"] - c)
            if "max" in L:
                e += max(0, c - L["max"])
            if "ratio" in L:
                e += max(0.0, c - L["ratio"] * (L.get("fixed_base", 0) + state["base"][i]))
            v += L.get("weight", 1.0) * e
        return v

    def energy():
        return (
            exact_score(groups, N, k_eff, caps=caps, cmd_src=cmd_src, k_fetch=kf)
            + state["mb"]
            - churn * (state["l1"] / 2)
            - LIB_FORCED_PENALTY * (state["forb"] + violation())
        )

    def bump(n, d):
        old = counts.get(n, 0)
        new = old + d
        state["l1"] += abs(new - orig.get(n, 0)) - abs(old - orig.get(n, 0))
        if not by_name[n]["allowed_in"]:
            state["forb"] += d
        state["mb"] += mval.get(n, 0.0) * d
        for i, L in enumerate(lims):
            if n in L["names"]:
                state["cnt"][i] += d
            if n in L.get("base", ()):
                state["base"][i] += d
        if new == 0:
            counts.pop(n, None)
        else:
            counts[n] = new
        for c, w in contrib[n].items():
            k_eff[c] += w * d
        if by_name[n].get("fetch") and by_name[n]["colors"]:
            cols = by_name[n]["colors"]
            kf[cols] = kf.get(cols, 0.0) + STATUS_WEIGHT[by_name[n]["status"]] * by_name[n].get("mult", 1.0) * d
        if caps is not None and not by_name[n].get("fetch"):
            for c in by_name[n]["colors"]:
                caps[c] += d

    def apply(out_n, in_n):
        """Remplace une copie de out_n par une copie de in_n."""
        bump(out_n, -1)
        bump(in_n, +1)

    def can_out(n):
        return counts.get(n, 0) > min_counts.get(n, 0)

    def can_in(n):
        mx = by_name[n]["max_qty"]
        return mx is None or counts.get(n, 0) < mx

    cur_e = energy()
    best_e, best = cur_e, dict(counts)
    t0, t1 = 0.01, 0.0003
    done = 0
    for it in range(iters):
        done += 1
        temp = t0 * (t1 / t0) ** (it / max(iters, 1))
        undo = []
        nmoves = 1 if rng.random() < 0.65 else 2
        for _ in range(nmoves):
            outs = [n for n in counts if can_out(n)]
            if not outs or not pool:
                break
            out_n = rng.choice(outs)
            src = basics_pool if (basics_pool and rng.random() < 0.3) else pool
            in_n = rng.choice(src)
            if in_n == out_n or not can_in(in_n):
                continue
            apply(out_n, in_n)
            undo.append((out_n, in_n))
        if not undo:
            continue
        new_e = energy()
        d = new_e - cur_e
        if d >= 0 or rng.random() < math.exp(d / temp):
            cur_e = new_e
            if cur_e > best_e + 1e-12:
                best_e, best = cur_e, dict(counts)
        else:
            for out_n, in_n in reversed(undo):
                apply(in_n, out_n)

    # --- Montée de colline exhaustive depuis le meilleur état trouvé ---
    counts.clear()
    counts.update(best)
    k_eff.update({c: float(fixed_k.get(c, 0.0)) for c in colors})
    for n, q in counts.items():
        for c, w in contrib[n].items():
            k_eff[c] += w * q
    if caps is not None:
        caps.update(land_caps(counts, opts, fixed_n))
    kf.clear()
    kf.update(fetch_k(counts, opts))
    recount_state()
    cur_e = energy()
    for _ in range(climb_steps):
        best_move, best_gain = None, 1e-9
        for out_n in [n for n in counts if can_out(n)]:
            for in_n in pool:
                if in_n == out_n or not can_in(in_n):
                    continue
                apply(out_n, in_n)
                gain = energy() - cur_e
                apply(in_n, out_n)
                if gain > best_gain:
                    best_move, best_gain = (out_n, in_n), gain
        if best_move is None:
            break
        apply(*best_move)
        cur_e = energy()
    final = dict(counts)
    return final, exact_score(groups, N, k_eff, caps=caps, cmd_src=cmd_src, k_fetch=kf), done, energy()


def best_of_restarts(kwargs, seeds, workers=None):
    """optimize(**kwargs, seed=s) pour chaque graine, en parallèle (un processus par processeur par défaut).
    Renvoie le meilleur résultat d'optimize (énergie) ; à égalité la première graine gagne, comme en série :
    le résultat ne dépend pas du nombre de processus."""
    run = partial(optimize, **kwargs)
    seeds = list(seeds)
    if (workers or os.cpu_count()) == 1 or len(seeds) == 1:
        results = (run(seed=s) for s in seeds)
    else:
        with ProcessPoolExecutor(workers or os.cpu_count()) as ex:
            results = list(ex.map(_seeded, [run] * len(seeds), seeds))
    best = None
    for res in results:
        if best is None or res[3] > best[3]:
            best = res
    return best


def _seeded(run, seed):
    # fonction de module : ex.map doit pouvoir la transmettre aux processus (pickle)
    return run(seed=seed)


def effective_sources(counts, contrib_by_name, fixed_k):
    """Sources effectives par couleur pour une configuration donnée."""
    k = {c: float(fixed_k.get(c, 0.0)) for c in "WUBRG"}
    for n, q in counts.items():
        for c, w in contrib_by_name[n].items():
            k[c] += w * q
    return k


# ---------------------------------------------------------------------------
# (5) Simulation Monte Carlo
# ---------------------------------------------------------------------------


def can_pay(sources, pips, cmc):
    """sources : liste de (frozenset couleurs, quantité de mana).
    Vrai si on peut payer un coût de valeur de mana `cmc` avec les symboles
    colorés `pips` (affectation par couplage, algorithme de Kuhn)."""
    total = 0
    for s in sources:
        total += s[1]
    if total < cmc:
        return False
    if not pips:
        return True
    sources = [s for s in sources for _ in range(s[1])]  # {G}{G} : deux symboles G payables
    match = {}

    def try_pip(pi, seen):
        col = pips[pi]
        for si, s in enumerate(sources):
            if col in s[0] and si not in seen:
                seen.add(si)
                if si not in match or try_pip(match[si], seen):
                    match[si] = pi
                    return True
        return False

    return all(try_pip(pi, set()) for pi in range(len(pips)))


def commander_turn(pips, cmc, tmax=8):
    """Tour où le commandant est lancé à sa courbe (simulation et cmd_src de exact_score)."""
    return min(max(round(cmc), len(pips), 1), tmax - 1)


def simulate(lib, groups, commander, demand_colors, sims=5000, seed=1, tmax=8):
    """
    lib       : liste de cartes de la bibliothèque (99) :
                ("L", frozenset couleurs, statut, quantité de mana[, sorte, basiques seuls[, types, types cherchés]])
                terrain ; sorte "basic" / "fetch" / "other" (absente : terrain ordinaire) ; types : types de base
                du terrain (Island...). Une fetch posée va chercher dans la bibliothèque un terrain de ses couleurs
                (un basique si « basiques seuls » ; un terrain d'un des « types cherchés » s'ils sont donnés : fetch
                typée, Flooded Strand) et le retire ; sans cible, elle ne donne rien.
                ("R", frozenset couleurs, quantité de mana, cmc)      caillou
                ("X",)                                                 autre
    groups    : build_groups(...) (tous les sorts, y compris sans couleur)
    commander : {"pips": [...], "cmc": int, "produced": frozenset (couleurs de son mana, facultatif)} ou None ;
                s'il produit du mana, il en donne un de plus dès le tour qui suit celui où il a pu être lancé
    demand_colors : couleurs réellement demandées par le deck
    Renvoie des statistiques moyennes sur `sims` parties (jeu en solitaire).
    """
    rng = random.Random(seed)
    n = len(lib)
    idx = list(range(n))
    by_turn = {}
    for g in groups:
        by_turn.setdefault(g["turn"], []).append(g)
    tot_w = sum(g["weight"] for g in groups) or 1.0

    cast_w = 0.0
    cmd_on = cmd_plus = 0
    lands4 = 0
    mana4 = 0
    screw5 = 0
    missed = 0
    cmd_turn = None
    if commander:
        cmd_turn = commander_turn(commander["pips"], commander["cmc"], tmax)

    def fetch_target(fetch, have, pos, end):
        """Indice (dans idx) du terrain que la fetch va chercher : une couleur qui manque d'abord."""
        found = None
        want = fetch[7] if len(fetch) > 7 else None
        for j in range(pos, end):
            e = lib[idx[j]]
            if (
                e[0] != "L"
                or len(e) < 5
                or e[4] == "fetch"
                or (fetch[5] and e[4] != "basic")
                or not e[1] & fetch[1]
                or (want and not (e[6] if len(e) > 6 else frozenset()) & want)
            ):
                continue
            if e[1] - have:
                return j
            if found is None:
                found = j
        return found

    for _ in range(sims):
        rng.shuffle(idx)
        hand = [lib[i] for i in idx[:7]]
        pos = 7
        end = n  # cartes [pos, end) de idx : la bibliothèque (une fetch en retire sa cible)
        nl = sum(1 for c in hand if c[0] == "L")
        if nl < 2 or nl > 5:  # mulligan gratuit (Commander)
            rng.shuffle(idx)
            hand = [lib[i] for i in idx[:7]]
            pos = 7
        bf_land = []  # sources de terrain disponibles
        bf_rock = []  # cailloux en jeu
        bf_cmd = []  # le commandant, s'il produit du mana et a été lancé un tour précédent
        miss_game = False
        for t in range(1, tmax + 1):
            if pos < end:
                hand.append(lib[idx[pos]])
                pos += 1
            # --- pose d'un terrain ---
            have = set()
            for s in bf_land:
                have |= s[0]
            for s in bf_rock:
                have |= s[0]
            best_i, best_sc = -1, -1.0
            for i, c in enumerate(hand):
                if c[0] != "L":
                    continue
                sc = len(c[1] - have) * 2.0 + 0.25 * len(c[1])
                st = c[2]
                if st != "tapped" and len(c) > 4 and c[4] == "fetch":
                    st = "untapped"  # fetch non engagée : se pose comme un terrain non engagé (sa cible décide)
                elif st == "conditional":
                    st = "untapped" if (t >= 2 and rng.random() < 0.7) else "tapped"
                if st == "untapped":
                    sc += 1.0
                elif t == 1:
                    sc += 1.6  # poser un terrain engagé tour 1 est gratuit
                if sc > best_sc:
                    best_sc, best_i = sc, i
            pending = None
            if best_i >= 0:
                c = hand.pop(best_i)
                st = c[2]
                if st == "conditional":
                    st = "untapped" if (t >= 2 and rng.random() < 0.7) else "tapped"
                src = (c[1], c[3])
                if len(c) > 4 and c[4] == "fetch":
                    j = fetch_target(c, have, pos, end)
                    if j is None:
                        src = None
                    else:
                        src = (lib[idx[j]][1], lib[idx[j]][3])
                        if c[2] != "tapped":
                            # fetch non engagée (1 PV, ignoré en solitaire) : le terrain cherché entre selon son
                            # propre statut ; « conditional » la ferait entrer engagée 30 % du temps dès le tour 2
                            st = lib[idx[j]][2]
                            if st == "conditional":
                                st = "untapped" if (t >= 2 and rng.random() < 0.7) else "tapped"
                        idx[j], idx[end - 1] = idx[end - 1], idx[j]
                        end -= 1
                    # « search ... then shuffle », cible trouvée ou non : la cible est le terrain le plus proche du
                    # dessus ; sans mélange, la fetch retirait le prochain terrain pioché (moins de terrains au
                    # tour 4, d'autant plus que la fetch avait de cibles)
                    rest = idx[pos:end]
                    rng.shuffle(rest)
                    idx[pos:end] = rest
                if src is None:
                    pass
                elif st == "untapped":
                    bf_land.append(src)
                else:
                    pending = src
            elif t <= 4:
                miss_game = True
            # --- mesures ---
            sources = bf_land + bf_rock + bf_cmd
            for g in by_turn.get(t, ()):
                if can_pay(sources, g["pips"], g["cmc"]):
                    cast_w += g["weight"]
            if cmd_turn is not None:
                if t == cmd_turn and can_pay(sources, commander["pips"], commander["cmc"]):
                    cmd_on += 1
                if t == cmd_turn + 1 and can_pay(sources, commander["pips"], commander["cmc"]):
                    cmd_plus += 1
            if t == 4:
                lands4 += (len(bf_land) + (1 if pending else 0)) >= 4
                mana4 += sum(s[1] for s in sources)
            if t == 5:
                got = set()
                for s in bf_land + bf_rock + bf_cmd:
                    got |= s[0]
                if pending:
                    got |= pending[0]
                if any(c not in got for c in demand_colors):
                    screw5 += 1
            if (
                cmd_turn is not None
                and commander.get("produced")
                and not bf_cmd
                and t >= cmd_turn
                and can_pay(sources, commander["pips"], commander["cmc"])
            ):
                bf_cmd.append((commander["produced"], 1))  # lancé ce tour : son mana sert au suivant
            if pending:
                bf_land.append(pending)
            # --- cailloux : on les pose avec le mana restant ---
            avail = sum(s[1] for s in bf_land + bf_rock)
            rocks = sorted((c for c in hand if c[0] == "R"), key=lambda c: c[3])
            for c in rocks:
                if c[3] <= avail:
                    avail -= c[3]
                    hand.remove(c)
                    bf_rock.append((c[1], c[2]))
        if miss_game:
            missed += 1

    # cast_w est une somme sur les parties : normalisation par groupe/tour
    # (chaque groupe n'est mesuré qu'à son tour, donc une fois par partie)
    return {
        "castable": cast_w / (tot_w * sims),
        "commander_on_curve": (cmd_on / sims) if cmd_turn is not None else None,
        "commander_plus1": (cmd_plus / sims) if cmd_turn is not None else None,
        "commander_turn": cmd_turn,
        "four_lands_t4": lands4 / sims,
        "mana_t4": mana4 / sims,
        "color_screw_t5": screw5 / sims,
        "missed_drop": missed / sims,
    }
