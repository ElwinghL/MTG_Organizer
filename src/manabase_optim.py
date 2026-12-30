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
from typing import NamedTuple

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


class _Etat:
    """Configuration en cours de la recherche et ce qui en découle (sources, plafonds, fetchs, pénalités), tenu à
    jour copie par copie : l'énergie se réévalue sans tout recompter."""

    def __init__(
        self, opts, fixed_k, groups, N, orig, min_counts, *, churn, limits, multi_bonus, fixed_n, cmd_src
    ) -> None:
        self.opts, self.fixed_k, self.groups, self.N, self.orig = opts, fixed_k, groups, N, orig
        self.min_counts, self.churn, self.fixed_n, self.cmd_src = min_counts, churn, fixed_n, cmd_src
        self.by_name = {o["name"]: o for o in opts}
        self.contrib = {}
        self.mval = {}
        for o in opts:
            w = STATUS_WEIGHT[o["status"]] * o.get("mult", 1.0)
            self.contrib[o["name"]] = dict.fromkeys(o["colors"], w)
            # fetch : pas de bonus multicolore, elle ne pose qu'un terrain d'une couleur (comme land_bonus) ; avec les
            # couleurs de ses cibles typées, Flood Plain passait devant Evolving Wilds chez Worf (décision de
            # l'utilisateur : se méfier de ces fetchs)
            self.mval[o["name"]] = o.get("bonus", 0.0) + (
                0.0 if o.get("fetch") else multi_bonus * min(2, max(0, len(o["colors"]) - 1)) * w
            )
        self.lims = list(limits or [])

    def charger(self, counts):
        """Repart de la configuration counts : tout est recompté."""
        self.counts = counts
        self.k_eff = effective_sources(counts, self.contrib, self.fixed_k)
        self.caps = None if self.fixed_n is None else land_caps(counts, self.opts, self.fixed_n)
        self.kf = fetch_k(counts, self.opts)
        orig = self.orig
        self.l1 = sum(abs(counts.get(n, 0) - orig.get(n, 0)) for n in set(counts) | set(orig))
        self.forb = sum(q for n, q in counts.items() if not self.by_name[n]["allowed_in"])
        self.mb = sum(self.mval.get(n, 0.0) * q for n, q in counts.items())
        self.cnt = [sum(q for n, q in counts.items() if n in L["names"]) for L in self.lims]
        self.base = [sum(q for n, q in counts.items() if n in L.get("base", ())) for L in self.lims]

    def violation(self):
        v = 0.0
        for i, L in enumerate(self.lims):
            c = self.cnt[i]
            e = 0.0
            if "min" in L:
                e += max(0, L["min"] - c)
            if "max" in L:
                e += max(0, c - L["max"])
            if "ratio" in L:
                e += max(0.0, c - L["ratio"] * (L.get("fixed_base", 0) + self.base[i]))
            v += L.get("weight", 1.0) * e
        return v

    def score(self):
        return exact_score(self.groups, self.N, self.k_eff, caps=self.caps, cmd_src=self.cmd_src, k_fetch=self.kf)

    def energy(self):
        return self.score() + self.mb - self.churn * (self.l1 / 2) - LIB_FORCED_PENALTY * (self.forb + self.violation())

    def bump(self, n, d):
        counts, o = self.counts, self.by_name[n]
        old = counts.get(n, 0)
        new = old + d
        self.l1 += abs(new - self.orig.get(n, 0)) - abs(old - self.orig.get(n, 0))
        if not o["allowed_in"]:
            self.forb += d
        self.mb += self.mval.get(n, 0.0) * d
        for i, L in enumerate(self.lims):
            if n in L["names"]:
                self.cnt[i] += d
            if n in L.get("base", ()):
                self.base[i] += d
        if new == 0:
            counts.pop(n, None)
        else:
            counts[n] = new
        for c, w in self.contrib[n].items():
            self.k_eff[c] += w * d
        if o.get("fetch") and o["colors"]:
            cols = o["colors"]
            self.kf[cols] = self.kf.get(cols, 0.0) + STATUS_WEIGHT[o["status"]] * o.get("mult", 1.0) * d
        if self.caps is not None and not o.get("fetch"):
            for c in o["colors"]:
                self.caps[c] += d

    def apply(self, out_n, in_n):
        """Remplace une copie de out_n par une copie de in_n."""
        self.bump(out_n, -1)
        self.bump(in_n, +1)

    def can_out(self, n):
        return self.counts.get(n, 0) > self.min_counts.get(n, 0)

    def can_in(self, n):
        mx = self.by_name[n]["max_qty"]
        return mx is None or self.counts.get(n, 0) < mx


def _recuit(e, rng, iters, pool, basics_pool):
    """Recuit simulé depuis la configuration chargée dans e ; renvoie la meilleure configuration vue."""
    cur_e = e.energy()
    best_e, best = cur_e, dict(e.counts)
    t0, t1 = 0.01, 0.0003
    for it in range(iters):
        temp = t0 * (t1 / t0) ** (it / max(iters, 1))
        undo = []
        nmoves = 1 if rng.random() < 0.65 else 2
        for _ in range(nmoves):
            outs = [n for n in e.counts if e.can_out(n)]
            if not outs or not pool:
                break
            out_n = rng.choice(outs)
            src = basics_pool if (basics_pool and rng.random() < 0.3) else pool
            in_n = rng.choice(src)
            if in_n == out_n or not e.can_in(in_n):
                continue
            e.apply(out_n, in_n)
            undo.append((out_n, in_n))
        if not undo:
            continue
        new_e = e.energy()
        d = new_e - cur_e
        if d >= 0 or rng.random() < math.exp(d / temp):
            cur_e = new_e
            if cur_e > best_e + 1e-12:
                best_e, best = cur_e, dict(e.counts)
        else:
            for out_n, in_n in reversed(undo):
                e.apply(in_n, out_n)
    return best


def _montee(e, pool, climb_steps):
    """Montée de colline exhaustive : applique le meilleur échange d'une copie tant qu'il améliore l'énergie."""
    cur_e = e.energy()
    for _ in range(climb_steps):
        best_move, best_gain = None, 1e-9
        for out_n in [n for n in e.counts if e.can_out(n)]:
            for in_n in pool:
                if in_n == out_n or not e.can_in(in_n):
                    continue
                e.apply(out_n, in_n)
                gain = e.energy() - cur_e
                e.apply(in_n, out_n)
                if gain > best_gain:
                    best_move, best_gain = (out_n, in_n), gain
        if best_move is None:
            break
        e.apply(*best_move)
        cur_e = e.energy()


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
    """Cherche les N terrains (quantités par terrain) au meilleur score, par recuit simulé puis montée de colline.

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
    e = _Etat(
        opts,
        fixed_k,
        groups,
        N,
        orig,
        min_counts,
        churn=churn,
        limits=limits,
        multi_bonus=multi_bonus,
        fixed_n=fixed_n,
        cmd_src=cmd_src,
    )
    e.charger({n: q for n, q in init.items() if q > 0})
    pool = [o["name"] for o in opts if o["allowed_in"]]
    basics_pool = [o["name"] for o in opts if o["allowed_in"] and o.get("basic")]
    e.charger(_recuit(e, random.Random(seed), iters, pool, basics_pool))
    _montee(e, pool, climb_steps)
    return dict(e.counts), e.score(), iters, e.energy()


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


def _statut(st, t, rng):
    """Statut d'entrée d'un terrain : « conditional » entre non engagé 70 % du temps dès le tour 2."""
    if st == "conditional":
        return "untapped" if (t >= 2 and rng.random() < 0.7) else "tapped"
    return st


class _Table(NamedTuple):
    """Ce qui ne change pas d'une partie à l'autre de simulate."""

    lib: list
    by_turn: dict
    commander: dict | None
    cmd_turn: int | None
    demand_colors: list
    tmax: int


class _Partie:
    """Une partie en solitaire : main, bibliothèque (cartes [pos, end) de idx ; une fetch en retire sa cible) et
    sources en jeu."""

    def __init__(self, tb, idx, rng) -> None:
        self.tb, self.idx, self.rng = tb, idx, rng
        lib = tb.lib
        rng.shuffle(idx)
        self.hand = [lib[i] for i in idx[:7]]
        nl = sum(1 for c in self.hand if c[0] == "L")
        if nl < 2 or nl > 5:  # mulligan gratuit (Commander)
            rng.shuffle(idx)
            self.hand = [lib[i] for i in idx[:7]]
        self.pos = 7
        self.end = len(lib)
        self.bf_land = []  # sources de terrain disponibles
        self.bf_rock = []  # cailloux en jeu
        self.bf_cmd = []  # le commandant, s'il produit du mana et a été lancé un tour précédent

    def jouer(self, tot):
        """Joue les tours 1 à tmax et ajoute les mesures de la partie aux totaux tot."""
        tb = self.tb
        commander = tb.commander
        miss_game = False
        for t in range(1, tb.tmax + 1):
            if self.pos < self.end:
                self.hand.append(tb.lib[self.idx[self.pos]])
                self.pos += 1
            pose, pending = self.poser_terrain(t)
            if not pose and t <= 4:
                miss_game = True
            sources = self.bf_land + self.bf_rock + self.bf_cmd
            self.mesurer(t, sources, pending, tot)
            if (
                tb.cmd_turn is not None
                and commander.get("produced")
                and not self.bf_cmd
                and t >= tb.cmd_turn
                and can_pay(sources, commander["pips"], commander["cmc"])
            ):
                self.bf_cmd.append((commander["produced"], 1))  # lancé ce tour : son mana sert au suivant
            if pending:
                self.bf_land.append(pending)
            self.poser_cailloux()
        if miss_game:
            tot["missed"] += 1

    def poser_terrain(self, t):
        """Pose le meilleur terrain de la main. Renvoie (un terrain posé, source engagée qui servira au tour
        suivant ou None) ; une source non engagée va directement dans bf_land."""
        rng = self.rng
        have = set()
        for s in self.bf_land:
            have |= s[0]
        for s in self.bf_rock:
            have |= s[0]
        best_i, best_sc = -1, -1.0
        for i, c in enumerate(self.hand):
            if c[0] != "L":
                continue
            sc = len(c[1] - have) * 2.0 + 0.25 * len(c[1])
            # fetch non engagée : se pose comme un terrain non engagé (sa cible décide)
            fetch_libre = c[2] != "tapped" and len(c) > 4 and c[4] == "fetch"
            st = "untapped" if fetch_libre else _statut(c[2], t, rng)
            if st == "untapped":
                sc += 1.0
            elif t == 1:
                sc += 1.6  # poser un terrain engagé tour 1 est gratuit
            if sc > best_sc:
                best_sc, best_i = sc, i
        if best_i < 0:
            return False, None
        c = self.hand.pop(best_i)
        st = _statut(c[2], t, rng)
        src = (c[1], c[3])
        if len(c) > 4 and c[4] == "fetch":
            src, st = self.chercher(c, st, have, t)
        if src is None:
            return True, None
        if st == "untapped":
            self.bf_land.append(src)
            return True, None
        return True, src

    def chercher(self, fetch, st, have, t):
        """Résout une fetch posée : renvoie (source du terrain cherché ou None sans cible, statut d'entrée)."""
        lib, idx, rng = self.tb.lib, self.idx, self.rng
        j = self.fetch_target(fetch, have)
        if j is None:
            src = None
        else:
            src = (lib[idx[j]][1], lib[idx[j]][3])
            if fetch[2] != "tapped":
                # fetch non engagée (1 PV, ignoré en solitaire) : le terrain cherché entre selon son
                # propre statut ; « conditional » la ferait entrer engagée 30 % du temps dès le tour 2
                st = _statut(lib[idx[j]][2], t, rng)
            idx[j], idx[self.end - 1] = idx[self.end - 1], idx[j]
            self.end -= 1
        # « search ... then shuffle », cible trouvée ou non : la cible est le terrain le plus proche du
        # dessus ; sans mélange, la fetch retirait le prochain terrain pioché (moins de terrains au
        # tour 4, d'autant plus que la fetch avait de cibles)
        rest = idx[self.pos : self.end]
        rng.shuffle(rest)
        idx[self.pos : self.end] = rest
        return src, st

    def fetch_target(self, fetch, have):
        """Indice (dans idx) du terrain que la fetch va chercher : une couleur qui manque d'abord."""
        lib, idx = self.tb.lib, self.idx
        found = None
        want = fetch[7] if len(fetch) > 7 else None
        for j in range(self.pos, self.end):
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

    def mesurer(self, t, sources, pending, tot):
        """Ajoute aux totaux ce qui se mesure au tour t."""
        tb = self.tb
        commander = tb.commander
        for g in tb.by_turn.get(t, ()):
            if can_pay(sources, g["pips"], g["cmc"]):
                tot["cast_w"] += g["weight"]
        if tb.cmd_turn is not None:
            if t == tb.cmd_turn and can_pay(sources, commander["pips"], commander["cmc"]):
                tot["cmd_on"] += 1
            if t == tb.cmd_turn + 1 and can_pay(sources, commander["pips"], commander["cmc"]):
                tot["cmd_plus"] += 1
        if t == 4:
            tot["lands4"] += (len(self.bf_land) + (1 if pending else 0)) >= 4
            tot["mana4"] += sum(s[1] for s in sources)
        if t == 5:
            got = set()
            for s in sources:
                got |= s[0]
            if pending:
                got |= pending[0]
            if any(c not in got for c in tb.demand_colors):
                tot["screw5"] += 1

    def poser_cailloux(self):
        """Pose les cailloux de la main, du moins cher au plus cher, avec le mana restant."""
        avail = sum(s[1] for s in self.bf_land + self.bf_rock)
        rocks = sorted((c for c in self.hand if c[0] == "R"), key=lambda c: c[3])
        for c in rocks:
            if c[3] <= avail:
                avail -= c[3]
                self.hand.remove(c)
                self.bf_rock.append((c[1], c[2]))


def simulate(lib, groups, commander, demand_colors, sims=5000, seed=1, tmax=8):
    """Simule `sims` parties en solitaire (Monte-Carlo) : sorts lancés à temps, commandant, terrains et mana au tour 4.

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
    idx = list(range(len(lib)))
    by_turn = {}
    for g in groups:
        by_turn.setdefault(g["turn"], []).append(g)
    tot_w = sum(g["weight"] for g in groups) or 1.0
    cmd_turn = commander_turn(commander["pips"], commander["cmc"], tmax) if commander else None
    tb = _Table(lib, by_turn, commander, cmd_turn, demand_colors, tmax)
    tot = {"cast_w": 0.0, "cmd_on": 0, "cmd_plus": 0, "lands4": 0, "mana4": 0, "screw5": 0, "missed": 0}
    for _ in range(sims):
        _Partie(tb, idx, rng).jouer(tot)

    # cast_w est une somme sur les parties : normalisation par groupe/tour
    # (chaque groupe n'est mesuré qu'à son tour, donc une fois par partie)
    return {
        "castable": tot["cast_w"] / (tot_w * sims),
        "commander_on_curve": (tot["cmd_on"] / sims) if cmd_turn is not None else None,
        "commander_plus1": (tot["cmd_plus"] / sims) if cmd_turn is not None else None,
        "commander_turn": cmd_turn,
        "four_lands_t4": tot["lands4"] / sims,
        "mana_t4": tot["mana4"] / sims,
        "color_screw_t5": tot["screw5"] / sims,
        "missed_drop": tot["missed"] / sims,
    }
