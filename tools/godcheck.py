"""Checks of milestone M6 (PLAN.md) on a run of fu_play: what the gods did, read from its log and its last save.

A check returns (errors, summary) as in validate.py. The run is made with
    python tools/segment.py gods --mods fu_play --months 33 --saves "1338|1340"
"""
import json
import re
from collections import Counter, defaultdict
from statistics import median
from functools import cache

import yaml

import castbook
import content
import errorlog
import export
import godplay
import mapdata
import playworld
import religion
import worldfiles
from eventlog import read_copied
from paths import MOD_DIR, RESULTS, ROOT
from worldread import World, bare, fixed

RUN = "gods"
MONTHS = "January February March April May June July August September October November December".split()
# Errors of script and texts. The rest are notices about the state in which the history left the world; validate.py setup judges that.
SCRIPT = ("Script", "Failed to", "Unknown", "Invalid", "Unexpected", "Targetted", "missing", "invalid", "not found", "Could not", "Error")
CLOSE = 0.002                                # of a number: the log has five digits, the game rounds each step


@cache
def rows(name):
    """{kind: [fields after the kind]} of the lines FU_<kind>|... in the log of a run."""
    out = defaultdict(list)
    folder = RESULTS / name / "log"
    if not folder.exists():
        raise SystemExit(f"no log in {folder}")
    for line in read_copied(folder).split("\n"):
        if m := re.search(r"\bFU_([A-Z]+)\|(.*)", line):
            out[m[1]].append(m[2].strip().split("|"))
    return out


def year(text):
    return int(re.search(r"(\d+)\s*$", text)[1])


@cache
def world(seed):
    """(world.json, world.yaml with the relations of 1337)"""
    data = export.load(seed)
    return data, playworld.world_now(data)


@cache
def last_save(name):
    files = sorted((RESULTS / name).glob("*.eu5"), key=lambda f: f.stat().st_mtime)
    if not files:
        raise SystemExit(f"{name}: no save")
    return World(files[-1])


# The sides of a new civil war have no culture for a moment, and the game's own conditions for the names of estates ask for it
NEWBORN = re.compile(r"Invalid right side during comparison '(dialect|culture|language|religion_group)' Script location: common/customizable_localization/estates.txt")


def run_errors(name):
    """What is wrong with the run itself, without the notices about the world of 1337."""
    file = RESULTS / name / "summary.json"
    if not file.exists():
        return [f"{name}: no such run"]
    state = json.loads(file.read_text(encoding="utf-8"))["state"]
    return ([] if state == "exited" else [f"{name}: the game {state}"]) + [
        f"{name}: {n} x {what}" for what, n in errorlog.own(name).items() if any(s in what for s in SCRIPT) and not NEWBORN.search(what)][:15]


def with_run(name, found):
    return run_errors(name) + found[0], found[1]


def near(a, b, part=CLOSE, least=0.002):
    return abs(a - b) <= max(least, part * max(abs(a), abs(b)))


@cache
def own_faiths(name, seed):
    """{tag: the faiths of the country in 1337 and in the save}"""
    saves = sorted((RESULTS / name).glob("*.eu5"), key=lambda f: f.stat().st_mtime)
    kept = RESULTS / name / "faiths.json"         # reading a save takes a minute, so what is needed of it is kept
    if saves and not (kept.exists() and kept.stat().st_mtime > saves[-1].stat().st_mtime):
        save = last_save(name)
        kept.write_text(json.dumps({str(save.tags[i]): bare(save.religions[c["primary_religion"]]) for i, c in save.countries.items()
                                    if c.get("primary_religion") in save.religions}), encoding="utf-8")
    out = {tag: {c["faith"]} for tag, c in world(seed)[0]["countries"].items()}
    for tag, faith in (json.loads(kept.read_text(encoding="utf-8")) if kept.exists() else {}).items():
        out.setdefault(tag, set()).add(faith)
    return out


def check_pools(name=RUN, seed=1):
    """The income of each god is what SPEC 5.1 says, and no pool holds more than ten years of it."""
    data, made = world(seed)
    gods, faiths = {g["id"]: g for g in made["gods"]}, {f["id"]: f for f in made["faiths"]}
    p, log, errors = content.load("power")["power"], rows(name), []
    given, patrons = defaultdict(Counter), {}
    for date, tag, god, *_ in log["FAVOUR"]:
        patrons[tag, year(date)] = god
    wrong, zeal, parts = Counter(), [], []
    for date, tag, faith, god, people, z, part in log["GIVE"]:
        patron = patrons.get((tag, year(date)))
        patron = patron if patron in faiths[faith]["gods"] else None
        # The faith of a country in that year is certain if it is the same in 1337 and in the save; the few others may have either
        mine = own_faiths(name, seed).get(tag, set())
        possible = [patron] if mine == {faith} else [None] if faith not in mine and mine else [patron, None]
        wants = [p["per_million"] * float(people) / 1000 * gods[god]["audience"] * float(z) * godplay.parts(god, faiths[faith], x) for x in possible]
        zeal.append(float(z))
        parts.append((year(date), god, tag, faith, float(part), wants))
        given[year(date)][god] += float(part)
    # Holy sites raise what everybody gives to a god by up to a fifth (SPEC 5.8): one and the same factor for a god in a year
    factor = defaultdict(list)
    for y, god, _, _, part, wants in parts:
        if max(wants) > 0.05:                                   # less is mostly rounding
            factor[y, god].append(part / max(wants))
    holy = {k: median(v) for k, v in factor.items()}
    errors += [f"{god} in {y}: everybody gives {h:.2f} times the formula" for (y, god), h in holy.items() if not 0.99 <= h <= 1.21]
    for y, god, tag, faith, part, wants in parts:
        if not any(near(part, want * holy.get((y, god), 1), 0.02, 0.003) for want in wants):
            wrong[f"{tag} of {faith}"] += 1
    if wrong:
        errors.append(f"{sum(wrong.values())} of {len(zeal)} parts differ from the formula: {wrong.most_common(4)}")
    if not zeal or min(zeal) < 1 + p["zeal"]["least"] - 1e-6 or max(zeal) > 1 + p["zeal"]["most"] + 0.3 + 1e-6 or len(set(zeal)) < 5:
        errors.append(f"temples and commandments give {sorted(set(zeal))[:3]} to {sorted(set(zeal))[-3:]}")
    pools = defaultdict(dict)
    for date, god, power, income, gifts, own in log["POOL"]:
        pools[year(date) - 1][god] = tuple(map(float, (power, income, gifts, own)))
    whole = [y for y in sorted(pools) if y > min(pools)]                    # the first year begins in April
    if not whole or set(pools[whole[0]]) != set(gods):
        return errors + ["no whole year in the log"], ""
    first = whole[0]
    for g, (power, income, _, _) in pools[first].items():
        if not near(income, given[first][g], 0.005, 0.05):
            errors.append(f"{g}: income {income:.2f} in {first}, but the countries gave {given[first][g]:.2f}")
        if power > max(p["least_pool"], p["years_held"] * income) * 1.001:
            errors.append(f"{g}: power {power:.0f} is more than {p['years_held']} years of {income:.1f}")
    # Independent of the script: the people of the export
    want = godplay.incomes(data, made)
    total, model = sum(x[1] for x in pools[first].values()), sum(want.values())
    if not 0.7 < total / model < 1.6:
        errors.append(f"all gods together had {total:.0f} in {first}, the people of 1337 would give {model:.0f}")
    return errors, (f"{len(gods)} gods had {total:.0f} power in {first} (by the people of 1337 without zeal: {model:.0f}); "
                    f"{len(zeal)} gifts by the formula, zeal {min(zeal):.1f} to {max(zeal):.1f}, {sum(zeal) / len(zeal):.2f} on average")


def check_favour(name=RUN, seed=1):
    """Favour with each god of the faith grows by deeds x share x weight and by nothing else; a new patron begins with what it felt already."""
    data, made = world(seed)
    faiths, b, log = {f["id"]: f for f in made["faiths"]}, religion.load("behaviour")["favour"], rows(name)
    f, errors, wrong, grew, stood, last, held_by = content.load("power")["favour"], [], [], [], 0, {}, {}
    changed = {(tag, year(date)) for date, tag, *_ in log["PATRONCHANGE"]}
    there = defaultdict(set)
    for _, tag, faith, *_ in log["GIVE"]:
        there[tag].add(faith)
    events = {3, 5, 10, 20, 100}                    # what an event, a schism or the demand of one gives at once
    for date, tag, god, deeds, weight, gain, favour, signs in log["FAVOUR"]:
        deeds, weight, gain, favour, y = float(deeds), float(weight), float(gain), float(favour), year(date)
        # also a faith that it had only in between: its people give to it
        mine = [faiths[x] for x in {*own_faiths(name, seed).get(tag, ()), *there[tag]} if x in faiths and god in faiths[x]["gods"]]
        held, broken = divmod(int(float(signs)), 10)
        plain = min(b["most"], max(b["least"], b["base"] + b["like"] * held + b["dislike"] * broken))
        if not max(b["least"], plain - 3) - 0.01 <= deeds <= min(b["most"], plain + 2.6):          # what stands in the book of the demands and events
            wrong.append(f"{tag} {y}: deeds {deeds} from {held} likes and {broken} dislikes")
        if mine and not any(near(gain, deeds * weight * godplay.parts(god, x, god), 0.01) for x in mine):
            wrong.append(f"{tag} {y}: gain {gain} from {deeds} deeds and weight {weight}")
        if not f["people"]["least"] - 1e-6 <= weight <= f["people"]["most"] + 1e-6 or not f["least"] <= favour <= f["most"]:
            wrong.append(f"{tag} {y}: weight {weight}, favour {favour}")
        if tag in last and (tag, y) not in changed and favour > last[tag] + gain + 0.02 and not any(near(favour - gain - last[tag], e, 0.02, 0.02) for e in events):
            wrong.append(f"{tag} {y}: favour {last[tag]} became {favour} with a gain of {gain}")
        last[tag] = favour
        held_by[tag, y] = (god, weight, mine)
        grew.append(gain)
        stood += gain == 0
    others, before = [], {}
    for date, tag, god, deeds, gain, favour in log["LIKING"]:
        deeds, gain, favour, y = float(deeds), float(gain), float(favour), year(date)
        patron, weight, mine = held_by.get((tag, y), (None, 0, []))
        if mine and not any(god in x["gods"] and near(gain, deeds * weight * godplay.parts(god, x, patron), 0.01) for x in mine):
            wrong.append(f"{tag} {y}: {god}, not the patron, gains {gain} from {deeds} deeds and weight {weight}")
        if (tag, god) in before and not near(favour, max(f["least"], min(f["most"], before[tag, god] + gain)), 0.02, 0.02) and (tag, y) not in changed and (tag, y - 1) not in changed:
            wrong.append(f"{tag} {y}: {god}, not the patron, went from {before[tag, god]} to {favour} with a gain of {gain}")
        before[tag, god] = favour
        others.append(gain)
    if not others:
        errors.append("no god but the patron counts anything")
    if wrong:
        errors += [f"{len(wrong)} of {len(grew)} yearly counts are wrong"] + wrong[:5]
    first = min((d for d, *_ in log["FAVOUR"]), key=lambda d: year(d), default="")
    early = [(float(a), float(b_)) for d, _, a, b_, *_ in log["PATRONCHANGE"] if first and year(d) < year(first)]      # nobody has counted yet
    if any(not near(a * f["others_at_start"], b_, 0.01, 0.01) for a, b_ in early):
        errors.append(f"a new patron did not begin with its own favour: {early[:5]}")
    if not grew:
        return errors + ["no favour in the log"], ""
    return errors, (f"{len(grew)} yearly counts: a gain of {min(grew):.2f} to {max(grew):.2f}, {sum(grew) / len(grew):.2f} on average, "
                    f"none in {stood}; {len(others)} counts of other gods, {sum(others) / len(others) if others else 0:.2f} on average; {len(log['PATRONCHANGE'])} changes of the patron")


def check_modifiers(name=RUN, seed=1):
    """Every country with gods has the modifier of the head in its faith and that of its patron, each with a name in both languages."""
    data, made = world(seed)
    gods, faiths = {g["id"]: g for g in made["gods"]}, {f["id"]: f for f in made["faiths"]}
    known, table, errors = religion.aspects(), religion.load("religious_modifiers"), []
    text = (MOD_DIR / "fu_play/in_game/common/religions/fu_religions.txt").read_text(encoding="utf-8-sig")
    for f in faiths.values():
        body = re.search(rf"^fu_{f['id']} = \{{(.*?)^\}}", text, re.M | re.S)[1]
        for m, v in religion.modifier(gods[f["head"]]["aspects"], known, table).items():
            if f"{m} = {v}" not in body:
                errors.append(f"{f['id']}: no {m} = {v} of the head {f['head']}")
    for lang in ("english", "russian"):
        words = (MOD_DIR / f"fu_play/main_menu/localization/{lang}/fu_patrons_l_{lang}.yml").read_text(encoding="utf-8-sig")
        errors += [f"{lang}: no {what} for {g}" for g in gods for what in ("NAME", "DESC") if f"STATIC_MODIFIER_{what}_fu_patron_{godplay.number(g)}:" not in words]
    save, kinds = last_save(name), Counter()
    for c in save.real():
        country = save.countries[c]
        faith = faiths.get(bare(save.religions.get(country.get("primary_religion"), "")))
        held = [m["modifier"].removeprefix("fu_patron_") for m in modifiers_of(country) if str(m.get("modifier")).startswith("fu_patron_")]
        patron = patron_of(country)
        if not faith:
            errors += [f"{save.tags[c]}: a patron without gods"] if held else []
        elif patron is None or held != [godplay.number(patron)] or patron not in faith["gods"]:
            kinds["wrong"] += 1
            if kinds["wrong"] < 6:
                errors.append(f"{save.tags[c]} of {faith['id']}: patron {patron}, modifiers {held}")
        else:
            kinds["doubled" if patron == faith["head"] else "two different"] += 1
    if kinds["wrong"] >= 6:
        errors.append(f"... {kinds['wrong']} countries in all")
    if min(kinds["doubled"], kinds["two different"]) < 100:
        errors.append("too few countries of one kind")
    return errors, f"{kinds['doubled']} countries with a doubled modifier, {kinds['two different']} with two different ones"


def modifiers_of(country):
    found = (country.get("timed_modifiers") or {}).get("timed_modifiers") or []
    return [m for m in found if isinstance(m, dict)]


def variables_of(country):
    """{name: number, or the key of an object}"""
    out = {}
    for x in (country.get("variables") or {}).get("data", []):
        d = x["data"]
        out[x["flag"]] = d["object"] if "object" in d else fixed(d["identity"]) if d.get("type") == "value" and "identity" in d else d.get("identity", True)
    return out


def patron_of(country):
    return bare(variables_of(country).get("fu_patron"))


# --- miracles ------------------------------------------------------------------------------------

def check_whims(name="whims", seed=1):
    """The gods agree as often as the chance says, for each kind of target, and what they do instead is shared out as in data/temper.yaml (a run of fu_trial_whims)."""
    import temperbook
    log, t, errors, parts = rows(name), content.load("temper"), [], []
    gods = {g["id"]: temperbook.whim(g["aspects"]) for g in world(seed)[1]["gods"]}
    tried = [(god, kind, float(c), float(w), verdict) for _, _, god, kind, c, w, verdict in log["WHIM"] if verdict != "agreed"]
    if len(tried) < 1000:
        return errors + [f"only {len(tried)} requests"], ""
    errors += sorted({f"{g}: a whim of {w:g} in the game, {gods[g]} here" for g, _, _, w, _ in tried if w != gods[g]})[:5]
    near_to = lambda n, p, total: abs(n - p * total) <= 3.5 * (p * (1 - p) * total) ** 0.5 + 1  # noqa: E731
    fair = [x for x in tried if x[4] != "mishap"]
    for kind in ("own", "harm", "help"):
        mine = [(c, v == "does") for _, k, c, _, v in fair if k == kind]
        want, got = sum(c for c, _ in mine) / 100, sum(v for _, v in mine)
        spread = sum(c / 100 * (1 - c / 100) for c, _ in mine) ** 0.5
        if len(mine) < 50 or abs(want - got) > 3.5 * spread + 1:
            errors.append(f"{kind}: {got} of {len(mine)} agreed, {want:.0f} expected")
        # Between the request and the answer the trial changes what the gods feel, so a few fall under the limit
        if kind != "own" and sum(c < t["computer"] for c, _ in mine) > 0.08 * len(mine):
            errors.append(f"{kind}: {sum(c < t['computer'] for c, _ in mine)} requests of the computer with a chance under {t['computer']}")
        parts.append(f"{kind} {got} of {len(mine)} ({want:.0f} expected)")
    able = [x for x in tried if x[3] > 0]
    mishaps, p = sum(x[4] == "mishap" for x in able), t["mishap"]["chance"] / 100
    if not near_to(mishaps, p, len(able)) or any(x[4] != "does" for x in tried if x[3] == 0):
        errors.append(f"{mishaps} mishaps in {len(able)} requests, or a god without whims that did not do it")
    how = Counter(x[4] for x in fair if x[4] != "does")
    errors += [f"nothing that {v}" for v in t["fails"] if not how[v]]
    own, shares = Counter(x[4] for x in fair if x[1] == "own" and x[4] != "does"), t["fails"]
    errors += [f"{v}: {own[v]} of {sum(own.values())}, {n} of 100 expected" for v, n in shares.items() if not near_to(own[v], n / 100, sum(own.values()))]
    answers = Counter(row[2] for row in log["ANSWER"])
    errors += [f"no answer {a}" for a in ("GRANTED", "INSTEAD", "REFUSED", "DECLINED", "MISHAP") if not answers[a]]
    agreed = sum(v[-1] == "agreed" for v in log["WHIM"]) + sum(x[4] == "does" for x in tried)
    if answers["GRANTED"] != agreed:
        errors.append(f"{agreed} times a god agreed, {answers['GRANTED']} miracles")
    return errors, f"{len(tried)} requests: {', '.join(parts)}; {dict(how)}, {mishaps} mishaps; answers {dict(answers)}"


def check_requests(name="miracles", seed=1):
    """Who had most favour is answered first, a refusal gives 75% back, and each tier takes its favour and its power (SPEC 5.3)."""
    tiers, log, errors, wrong = content.load("power")["tiers"], rows(name), [], []
    asked, answers = {}, Counter()
    by_price = {t["favour"]: (k, t["power"]) for k, t in tiers.items()}
    by_price |= {round(0.85 * t["favour"]): (k, t["power"]) for k, t in tiers.items()} | {0: ("minor", tiers["minor"]["power"])}       # an event made it cheaper or free

    if not log["ANSWER"]:
        return ["nobody asked for anything"], ""
    order = defaultdict(list)
    for date, tag, miracle, favour in log["ASK"]:
        asked.setdefault(tag, []).append((miracle, float(favour)))
    turn = Counter()
    for date, tag, answer, god, power, had, now, paid in log["ANSWER"]:
        power, had, now, paid = map(float, (power, had, now, paid))
        tier, cost = by_price.get(round(paid), (None, None))
        if tier is None or turn[tag] >= len(asked.get(tag, [])):
            wrong.append(f"{tag} {date}: an answer without a request, paid {paid}")
            continue
        miracle, favour = asked[tag][turn[tag]]
        turn[tag] += 1
        if castbook.table()[castbook.base(miracle.lower().replace("__", "."))]["tier"] != tier:       # "Hope": a flag that is also a word of the game
            wrong.append(f"{tag} {date}: {miracle} cost {paid}")
        if paid > had + 0.01:
            wrong.append(f"{tag} {date}: paid {paid} of {had}")
        back = {"GRANTED": 0, "INSTEAD": 0, "REFUSED": 0.75, "BUSY": 0.75, "NOTARGET": 1, "DECLINED": 1, "MISHAP": 1}[answer]
        # Between the two days there may be a yearly gain, a change of the patron or the miracle itself
        if answer not in ("GRANTED", "INSTEAD") and not had - paid + back * paid - 0.02 <= now <= had - paid + back * paid + 4.6:
            wrong.append(f"{tag} {date}: {answer} left {now} of {had}, price {paid}")
        answers[answer, tier] += 1
        if date.startswith("1 "):                   # the day of the requests; a bargain is closed one day later
            order[date, god].append(had)
    for (date, god), had in order.items():
        if had != sorted(had, reverse=True):
            wrong.append(f"{god} {date}: did not begin with the highest favour: {had[:5]}")
    errors += [f"{len(wrong)} answers are wrong"] + wrong[:6] if wrong else []
    errors += [f"no {tier} miracle was granted" for tier in tiers if not answers["GRANTED", tier]]
    if not any(a == "REFUSED" for a, _ in answers):
        errors.append("no request was refused")
    prices = [m for m, e in castbook.read().items() if "price" in e]
    for lang in ("english", "russian"):
        words = (MOD_DIR / f"fu_play/main_menu/localization/{lang}/fu_miracles_l_{lang}.yml").read_text(encoding="utf-8-sig")
        errors += [f"{m}: the price cannot be read in {lang}" for m in prices if f" fu_m_{castbook.base(m)}_price: \"" not in words]
    total = {a: sum(n for (x, _), n in answers.items() if x == a) for a in ("GRANTED", "REFUSED", "BUSY", "NOTARGET")}
    return errors, (f"{sum(total.values())} answers: {total['GRANTED']} granted ({', '.join(f'{t} {answers['GRANTED', t]}' for t in tiers)}), "
                    f"{total['REFUSED']} refused, {total['BUSY']} while the god was busy, {total['NOTARGET']} without a target; {len(order)} times a god had to choose the order")


def check_miracles(name, wanted):
    """Each miracle in `wanted` has a script and texts, and in the run it changed what it should."""
    script, texts, log = castbook.read(), castbook.texts(), rows(name)
    errors, seen, good = castbook.problems(), defaultdict(list), set()
    for date, miracle, goes, a, b in log["LOOK"]:
        seen[miracle].append((goes, float(a), float(b)))
    does = {"up": lambda a, b: b > a, "down": lambda a, b: b < a, "change": lambda a, b: a != b, "same": lambda a, b: a == b}
    for m in script:
        if castbook.base(m) not in wanted:
            continue
        looks = seen.get(m, [])
        right = [x for x in looks if does[x[0]](*x[1:])]
        if not looks:
            errors.append(f"{m}: did not happen in the run")
        elif not right:
            errors.append(f"{m}: happened {len(looks)} times without the effect it should have ({looks[0][0]}): {[x[1:] for x in looks[:3]]}")
        else:
            good.add(m)
    said = Counter(texts[m]["text"][lang] for m in texts for lang in ("en", "ru")) + Counter(
        v for m, row in castbook.table().items() for v in row["name"].values())
    errors += [f"two miracles share a name or a text: {t[:60]}" for t, n in said.items() if n > 1]
    return errors, f"{len(good)} ways of {len(wanted)} miracles did what they should"


def first_miracles():
    return {*castbook.COMMON, "dreams"}


def miracles_of_world(seed):
    return {m for m, gods in castbook.grants(world(seed)[1]).items() if gods}


def other_miracles(seed):
    return set(castbook.table()) - miracles_of_world(seed)


# --- mighty miracles and the reach (SPEC 5.3, 5.8) ------------------------------------------------

PRICE = {"secret": "down", "gold": "down", "crown": "down", "oath": "up", "silence": "up", "neighbour": "up", "shame": "down", "people": "up",
         "envy": "up", "unrest": "down", "heir": "up", "trophy": "down"}                      # the others cost nothing


def reach(data, tag, straits, holy=()):
    """Number of foreign places in reach of a country on the first day (data/holy_places.yaml)."""
    land = mapdata.locations()
    owner = {p: v.get("owner") for p, v in data["locations"].items() if p in land}
    provinces = defaultdict(set)
    for p in owner:
        provinces[land[p]["province"]].add(p)
    edge = {q for p, o in owner.items() if o == tag for q in [*land[p]["neighbours"], *(land[p]["straits"] if straits else [])] if owner.get(q) not in (None, tag)}
    edge |= {at for kind, o, at, _ in data["buildings"] if kind == "fu_order_house" and o == tag and at in owner}
    wide = {land[s["place"]]["area"] for s in holy if s["worth"] >= 3 and owner.get(s["place"]) == tag}      # such a site reaches over its area
    near_by = {x for p in edge for x in provinces[land[p]["province"]]} | {p for p in owner if land[p]["area"] in wide}
    return len({x for x in near_by if owner[x] not in (None, tag)})


def check_mighty(name="mighty", seed=1):
    """Each sphere and each price works, one country wins an age, it takes all favour, and nothing beyond the reach is offered."""
    import mightybook
    log, errors, d = rows(name), mightybook.problems(), content.load("mighty")
    does = {"up": lambda a, b: b > a, "down": lambda a, b: b < a}
    good, sizes = set(), defaultdict(set)
    seen = defaultdict(list)
    for _, m, goes, a, b in log["LOOK"]:
        if m.startswith("mighty_"):
            seen[m.removeprefix("mighty_")].append((goes, float(a), float(b)))
    for s in d["spheres"]:
        right = [x for x in seen[s] if does[x[0]](*x[1:])]
        if right:
            good.add(s)
        else:
            errors.append(f"{s}: " + (f"happened {len(seen[s])} times without its effect: {seen[s][:3]}" if seen[s] else "did not happen"))
    for _, tag, god, sphere, twist, age, favour in log["MIGHTY"]:
        sizes[sphere].add(int(float(age)))
        if float(favour) < 100:
            errors.append(f"{tag} got {sphere} with {favour} favour")
    paid = defaultdict(list)
    for _, tag, twist, a, b in log["PAID"]:
        twist = {"ducats": "gold"}.get(twist.lower(), twist.lower())       # a flag that is also a text of the game is written as the text
        paid[twist].append((float(a), float(b)))
    for t, goes in PRICE.items():
        if not any(does[goes](*x) for x in paid[t]):
            errors.append(f"price {t}: {paid[t][:3] or 'never paid'}")
    first, heroes = log["FIRST"], defaultdict(list)
    for date, tag, god, favour, age in log["HERO"]:
        heroes[date].append((tag, god))
    if len(heroes) < 2 or len(first) != len(heroes):
        errors.append(f"{len(heroes)} ages began, {len(first)} had a winner")
    for date, chosen in heroes.items():
        if len({g for _, g in chosen}) != len(chosen):
            errors.append(f"{date}: a god chose twice")
    import sites
    data, made = world(seed)
    holy = sites.of_history(data, made)
    for _, tag, n in log["REACH"]:
        n, least, most = float(n), reach(data, tag, False, holy), reach(data, tag, True, holy)
        if not least * 0.97 - 1 <= n <= most * 1.03 + 1:          # a few places may have changed their owner in the first month
            errors.append(f"{tag}: {n:.0f} foreign places in reach, by the map {least} to {most}")
    if not log["REACH"]:
        errors.append("the reach was not written")
    if not log["MONASTERY"]:
        errors.append("nobody built a monastery")
    built = [[float(x) for x in line[2:]] for line in log["BUILT"]]       # ordered like any other building: in the capital, abroad
    if len(built) != 1 or min(built[0]) < 1:
        errors.append(f"monasteries in the capital and abroad were ordered, the game counts {built}")
    return errors, (f"{len(good)} of {len(d['spheres'])} spheres work, {sum(any(does[g](*x) for x in paid[t]) for t, g in PRICE.items())} of {len(PRICE)} prices; "
                    f"{len(first)} winners in {len(heroes)} ages; reach as on the map for {len(log['REACH'])} countries; {len(log['MONASTERY'])} monasteries")


# --- holy sites (SPEC 5.8) ------------------------------------------------------------------------

def check_sites(name="sites", seed=1):
    """Every faith with land has a site that it can explain; the owner has the bonus as long as the place, and who lost it has a reason for war."""
    import sites
    data, made = world(seed)
    log, errors, start, tree = rows(name), [], sites.of_history(data, made), mapdata.hierarchy()
    holy = {f["id"]: [s for s in start if s["god"] in f["gods"]] for f in made["faiths"]}
    with_land = Counter(c["faith"] for c in data["countries"].values())
    errors += [f"{f} has {n} countries and no holy site" for f, n in with_land.items() if f in holy and not holy[f]]
    for f, mine in holy.items():
        where = Counter(tuple(tree[s["place"]]) for s in mine)
        errors += [f"{f} has {n} sites in {p[-1]}" for p, n in where.items() if n > 1]
    at = {x[2]: tuple(map(float, x[3:6])) for x in log["SITEAT"]}
    for s in start:
        if at.get(s["place"]) != (1, s["worth"], s["worth"]):
            errors.append(f"{s['place']}: number, importance and note are {at.get(s['place'])}, not 1, {s['worth']}, {s['worth']}")
    new = {k: v for k, v in at.items() if k.startswith("new_")}
    errors += [f"{k}: a mighty miracle left {v}, not one site of importance 5" for k, v in new.items() if v != (1, 5, 5)]
    if not new:
        errors.append("no site was made in play")
    taken = defaultdict(dict)
    for _, tag, place, when, bonus, reasons, care in log["TAKEN"]:
        taken[place][when] = float(bonus), float(reasons), float(care)
    whole = {p: x for p, x in taken.items() if len(x) == 3}
    lost = [p for p, x in whole.items() if x["after"][0] != x["before"][0]]
    won = [p for p, x in whole.items() if x["back"][0] != x["after"][0]]
    wanted = [p for p, x in whole.items() if x["before"][1] == x["back"][1] == 0 and (x["after"][1] >= 1) == (x["after"][2] >= 1)]
    if len(whole) < 5 or min(len(won), len(lost), len(wanted)) < 0.7 * len(whole):
        errors.append(f"of {len(whole)} sites that changed hands and came back {len(lost)} took their bonus with them, {len(won)} brought it back, "
                      f"{len(wanted)} were a reason for war as they should: {dict(list(whole.items())[:4])}")
    gone = {x[2]: tuple(map(float, x[3:5])) for x in log["GONE"]}
    if len(gone) != 2 or gone["after"][1] != 0 or not near(gone["before"][0] - gone["after"][0], 10, 0, 0.2):
        errors.append(f"destroying a site: {gone}")
    built = [tuple(map(float, x[2:5])) for x in log["BUILT"]]
    known, gods = religion.aspects(), {g["id"]: g for g in made["gods"]}
    there = {sites.sphere(gods[s["god"]], known) for s in start}
    if ("order" in there and not any(b[0] for b in built)) or ("prosperity" in there and not any(b[1] for b in built)) or any(max(b[:2]) > b[2] for b in built):
        errors.append(f"courts, workshops and importance: {sorted(set(built))[-5:]}")
    return errors, (f"{len(start)} sites in 1337 for {sum(1 for f in with_land if holy.get(f))} faiths with land, {len(new)} new ones; {len(whole)} changed hands: "
                    f"{len(lost)} took their bonus with them, {len(won)} brought it back, {len(wanted)} were a reason for war as they should, until they were back")


# --- weather that is moved (PLAN 6.5e) ------------------------------------------------------------

def check_weather(name="weather"):
    """Weather goes from one place to another, each place on its way feels it once, both ends change, and the computer sends it too."""
    log, errors, land = rows(name), [], mapdata.locations()
    days = lambda date: (year(date) - 1337) * 365 + MONTHS.index(date.split()[1].strip(",")) * 30 + int(date.split()[0])  # noqa: E731
    fronts = [(days(d), a, b) for d, _, a, b in log["FRONT"]]
    felt = defaultdict(list)
    for d, _, place in log["FELT"]:
        felt[place].append(days(d))
    if len(fronts) < 8 or len(felt) < 100:
        return [f"{len(fronts)} fronts, {len(felt)} places felt them"], ""
    twice = [p for p, x in felt.items() if any(b - a < 48 for a, b in zip(sorted(x), sorted(x)[1:]))]
    errors += [f"{len(twice)} places felt a front twice: {twice[:5]}"] if twice else []
    near_to = lambda a, b: a == b or b in land[a]["neighbours"] or land[a]["area"] == land[b]["area"]  # noqa: E731
    came = [any(0 <= x - d <= 45 for p, x2 in felt.items() if p in land and near_to(b, p) for x in x2) for d, _, b in fronts if b in land]
    if sum(came) < 0.7 * len(came):
        errors.append(f"only {sum(came)} of {len(came)} fronts were felt where they should end")
    asked = {(tag, m.lower()) for _, tag, m, *_ in log["ASK"]}
    script, sent = castbook.read(), set()
    names = [m for m, e in script.items() if "fu_front" in e["do"] and "scope:target_2" in e["do"]]
    does = {"up": lambda a, b: b > a, "down": lambda a, b: b < a}
    for _, m, goes, a, b in log["LOOK"]:
        if m in names and does[goes](float(a), float(b)):
            sent.add(m)
    errors += [f"{m}: nobody sent it with success" for m in names if m not in sent]
    kinds = Counter(x[2] for x in log["WEATHER"])
    errors += [f"no {k} weather" for k in ("wild", "deed") if not kinds[k]]
    return errors, (f"{len(fronts)} fronts passed {sum(map(len, felt.values()))} places, each once; {sum(came)} of {len(came)} came to their end; "
                    f"{len(sent)} of {len(names)} miracles of weather sent by {len({t for t, _ in asked})} countries of the computer, {kinds['wild']} wild, {kinds['deed']} from battlefields")


# --- casting by hand (PLAN 6.5b) ------------------------------------------------------------------

def check_casting(name="casting"):
    """What a player points at happens once and at its price, only within reach; the computer asks for miracles too."""
    log, errors = rows(name), []
    cases, favour = defaultdict(dict), {}
    for _, tag, m, case, can, has, price in log["CAST"]:
        cases[tag, m][case] = float(can)
        favour[tag, m, case] = float(has), float(price)
    want = {"near": 1, "far": 0, "poor": 0, "again": 0}
    for case, right in want.items():
        wrong = [f"{m} of {t}" for (t, m), c in cases.items() if case in c and c[case] != right]
        n = sum(case in c for c in cases.values())
        if wrong or n < 5:
            errors.append(f"{case}: {len(wrong)} of {n} times the action was {'open' if right == 0 else 'closed'}: {wrong[:5]}")
    by_hand = {t for t, _ in cases}
    asked, others = Counter(), set()
    for _, tag, m, *_ in log["ASK"]:
        if tag in by_hand:
            asked[tag, m.lower().replace("__", ".")] += 1
        else:
            others.add(tag)
    fired = [k for k in cases if asked[k] == 1]
    paid = [k for k in cases if near(favour[(*k, "again")][0], 90 - favour[(*k, "again")][1], 0.01, 0.01)]
    if len(fired) < len(cases) or len(paid) < len(cases):
        errors.append(f"of {len(cases)} miracles {len(fired)} were asked for once, {len(paid)} at their price")
    came = {tag for _, tag, answer, *_ in log["ANSWER"] if answer == "GRANTED"}
    if len(by_hand & came) < 0.8 * len(by_hand):
        errors.append(f"only {len(by_hand & came)} of {len(by_hand)} were granted, though their gods can pay")
    if len(others) < 20:
        errors.append(f"only {len(others)} countries of the computer asked by themselves")
    return errors, (f"{len(cases)} miracles pointed at a place by hand: open in reach, closed out of reach, without favour and while one waits; "
                    f"{len(fired)} asked for once and paid; {len(others)} countries of the computer asked by themselves")


# --- demands (SPEC 5.4) ---------------------------------------------------------------------------

def check_demands(name="demands"):
    """Every aspect has a demand; each kind of task can be fulfilled and bargained, some fail; all four answers happen, and the next demand is 4 to 8 years away."""
    import demandbook
    log, errors = rows(name), demandbook.problems()
    asks, voices, spheres = demandbook.table(), content.load("voices")["voices"], religion.load("behaviour")["spheres"]
    errors += [f"voices: {s} has no {w}" for s in spheres for w in (*demandbook.SAYS, "help", "harm") if set(voices.get(s, {}).get(w) or {}) != {"en", "ru"}]
    open_, ends, said = {}, defaultdict(Counter), Counter()
    fold = lambda t: t.lower().replace(" ", "_")  # noqa: E731
    for date, tag, what, task, n, half in log["DEMAND"]:
        what, task = fold(what), {"ducats": "gold"}.get(fold(task), fold(task))      # some flags are words of the game
        said[what] += 1
        if what in ("fulfilled", "bargained", "refused") and task != "no_task":
            ends[task][what] += 1
    kinds = {t for t, _, _ in asks.values()}
    for t in sorted(kinds):
        for what in ("fulfilled", "bargained"):
            if not ends[t][what]:
                errors.append(f"{t}: never {what}")
    for a in ("asked", "comply", "bargain", "refuse", "pretend", "caught"):
        if not said[a]:
            errors.append(f"nobody came to: {a}")
    if not any(ends[t]["refused"] for t in ("peace", "wild")) or not ends["ship"]["refused"]:
        errors.append("a broken or late task did not count as refused")
    lies = said["lies"]
    if lies and not 0.05 <= said["caught"] / lies <= 0.20:
        errors.append(f"of {lies} that lied {said['caught']} were caught within a year, not 10 to 20 in a hundred")
    wait = [float(y) - int(d.split()[-1]) for d, _, y in log["NEXT"]]
    if not wait or min(wait) < 2 or max(wait) > 8 or max(wait) < 7:
        errors.append(f"the next demand comes in {min(wait, default=0)} to {max(wait, default=0)} years")
    return errors, (f"{len(asks)} aspects, {len(kinds)} kinds of tasks; {said['asked']} demands: {said['comply']} complied, {said['bargain']} bargained, {said['refuse']} refused, "
                    f"{said['pretend']} pretended, {said['caught']} of {lies} liars caught; ends " + ", ".join(f"{t} {sum(ends[t].values())}" for t in sorted(kinds)))


# --- what the gods do by themselves (SPEC 5.6) ------------------------------------------------------

def check_deeds(name="deeds", seed=1):
    """For a reason, minor and medium ones only, no country twice, about seven a year; every god has a voice for every answer; the counts fill the book."""
    import castbook
    import deedbook
    _, made = world(seed)
    log, errors, data = rows(name), [], castbook.table()
    voices, spheres = content.load("voices")["voices"], religion.load("behaviour")["spheres"]
    errors += [f"no voice of {s} for {w}" for s in spheres for w in ("fulfilled", "bargained", "refused", "caught", "counted", "help", "harm")
               if set(voices.get(s, {}).get(w) or {}) != {"en", "ru"}]
    ways, whys, seen = Counter(), Counter(), Counter()
    grants = castbook.grants(made)
    for date, tag, god, way, why, m, _ in log["DEED"]:
        way, why, m = way.lower(), why.lower().replace(" ", "_"), castbook.base(m.lower().replace("__", ".").replace(" ", "_"))
        ways[way] += 1
        whys[why] += 1
        seen[tag] += 1
        if (way == "help") != (why in deedbook.LIKED):
            errors.append(f"{date}: {god} did {m} to {tag}: {way}, because {why}")
        if m in data and (data[m]["tier"] == "great" or data[m]["unasked"] != way):
            errors.append(f"{m} is {data[m]['tier']} and may {data[m]['unasked']}, the god used it to {way}")
        if m in grants and god not in grants[m]:
            errors.append(f"{god} has no {m}")
    n = sum(ways.values())
    if n < 30 or min(ways["help"], ways["harm"]) < 0.25 * n:
        errors.append(f"{ways['help']} acts help, {ways['harm']} harm")
    errors += [f"{t}: touched {k} times" for t, k in seen.items() if k > 1]
    for why in ("good_deeds", "refused", "caught", "fulfilled", "counted"):
        if not whys[why]:
            errors.append(f"never a deed because of: {why}")
    # What the gods put by in a year is enough for so many. The gifts of the trial last into the next spring, so the months from May on count.
    late = [d for d, *_ in log["DEED"] if d.split()[-1] == "1338" and MONTHS.index(d.split()[1].strip(",")) >= 4]
    a_year = round(len(late) * 12 / 8)
    if not 3 <= a_year <= 20:
        errors.append(f"{a_year} acts a year at the end, not about 7")
    counted = {s.lower() for _, _, s in log["COUNTED"]}
    there = {religion.two_spheres(g["aspects"], religion.aspects())[0] for g in made["gods"] if not g["esoteric"]}
    missing = there - counted - {"death", "feelings", "fate"}          # a death with an heir, a work of art and a battle won against a larger army are rare
    if missing:
        errors.append(f"no count was full for {sorted(missing)}")
    return errors, f"{n} acts: {dict(ways)}, because of {dict(whys)}; {a_year} a year at the end; counts full for {len(counted)} spheres of {len(there)} in this world"


# --- events of the spheres (SPEC 5.10) ---------------------------------------------------------------

def check_events(name="events", spheres=False):
    """Every event has a script and texts; every option was taken in the trial, and what it changes at once did change. With spheres: the table too."""
    import spherebook
    table, script, errors = content.load("events")["events"], spherebook.read(), spherebook.problems()
    options = {(e, o) for e, x in table.items() for o in "abc"[:len(x["options"])]}
    if spheres:
        count = Counter(x["sphere"] for x in table.values())
        errors += [f"{s}: {count[s]} events, not 5 or 6" for s in religion.load("behaviour")["spheres"] if count[s] not in (5, 6)]
        given = Counter(m for x in script.values() for m in re.findall(r"MARK\((\w+)\)", " ".join(x.values()))) + Counter(["war"])
        errors += [f"the mark of {s} is given by {given[s]} options" for s in content.load("marks")["marks"] if not given[s]]
    # Words of the script, and the number that has to move, and where to
    moves = [(r"MONTHS\(\d", "gold", 1), (r"MONTHS\(-", "gold", -1), (r"^[^{}]*\badd_stability = \d", "stability", 1), (r"\badd_stability = -", "stability", -1),
             (r"\badd_prestige = \d", "prestige", 1), (r"\badd_prestige = -", "prestige", -1), (r"create_country_from_location|fu_ev_part_leaves|abandon_location", "land", -1),
             (r"change_location_owner = root", "land", 1), (r"fu_(?:win|add)_favour = \{ amount = \d", "favour", 1), (r"set_war_exhaustion = 0|add_war_exhaustion = -", "weary", -1),
             (r"add_war_exhaustion = \d", "weary", 1), (r"add_army_tradition = \d", "tradition", 1), (r"add_army_tradition = -", "tradition", -1)]
    most = {"stability": 100, "prestige": 100, "favour": 100, "tradition": 100}
    least = {"stability": -100, "prestige": 0, "weary": 0, "tradition": 0}
    done, seen = set(), list(spherebook.SEEN)
    for row in rows(name)["TRIED"]:
        date, tag, event, option = row[:4]
        event = event.strip()
        done.add((event, option))
        now = {k: tuple(float(v or 0) for v in pair.split(">")) for k, pair in zip(seen, row[4:])}
        text = spherebook.straight(script[event][option])
        own = re.sub(r"scope:\w+(?:\.\w+)* \??= \{(?:[^{}]|\{[^{}]*\})*\}", "", text)      # what other countries lose or gain is not seen here
        for word, what, way in moves:
            if re.search(word, own):
                a, b = now[what]
                at_limit = a >= most.get(what, 1e9) - 0.01 if way > 0 else a <= least.get(what, -1e9) + 0.01
                if (b - a) * way <= 0 and not at_limit:
                    errors.append(f"{event} {option}: {what} went from {a:g} to {b:g}")
    missing = sorted(options - done)
    errors += [f"{e} {o}: nobody could take it" for e, o in missing]
    return errors, f"{len(table)} events with {len(options)} options; {len(done)} options taken in the trial"


# --- the computer (SPEC 5.5) ---------------------------------------------------------------------------

MONTH = {m: n for n, m in enumerate("January February March April May June July August September October November December".split())}


def day(date):
    """Days since the beginning of the calendar, near enough to compare dates of the log."""
    d, m, y = date.replace(",", "").split()
    return int(y) * 365 + MONTH[m] * 30.4 + int(d)


def check_ai(name="ai"):
    """One request a year, of the tier it saves for; in need the best it can pay; and its answers to demands follow the ruler."""
    log, errors = rows(name), []
    price = {1: 20, 2: 40, 3: 80}
    tiers = {k: n for n, k in enumerate(("minor", "medium", "great"), 1)}
    looked, last, wrong, why = {}, {}, [], Counter()
    for date, tag, need, tier, favour in log["AI"]:
        tier, favour, need = int(float(tier)), float(favour), need.lower().replace(" ", "_")
        if tag in last and day(date) - last[tag] < 355:
            wrong.append(f"{tag} {date}: looked for a miracle twice within a year")
        if need == "in_need" and favour < 80 and price.get(tier + 1, 999) <= favour:
            wrong.append(f"{tag} {date}: in need, but took tier {tier} with {favour:.0f}")
        last[tag], looked[tag, date] = day(date), (need, tier)
    asked = Counter()
    for date, tag, miracle, favour in log["ASK"]:
        if (tag, date) not in looked:
            wrong.append(f"{tag} {date}: asked without having looked")
            continue
        need, tier = looked[tag, date]
        asked[tiers[castbook.table()[castbook.base(miracle.lower().replace("__", ".").replace(" ", "_"))]["tier"]]] += 1
        why[need] += 1
        if tiers[castbook.table()[castbook.base(miracle.lower().replace("__", ".").replace(" ", "_"))]["tier"]] != tier:
            wrong.append(f"{tag} {date}: {miracle} is not of tier {tier}")
    errors += [f"{len(wrong)} requests break the rules"] + wrong[:6] if wrong else []
    errors += [f"no request: {w}" for w in ("saves", "in_need") if not why[w]] + [f"no request of tier {t}" for t in (1, 2) if not asked[t]]
    kinds, answers = {(tag, date): k.lower() for date, tag, k in log["KIND"]}, defaultdict(Counter)
    for date, tag, what, *_ in log["DEMAND"]:
        if what.lower() in ("comply", "bargain", "refuse", "pretend") and (tag, date) in kinds:
            answers[kinds[tag, date]][what.lower()] += 1
    total = Counter(a for c in answers.values() for a in c.elements())
    errors += [f"nobody came to: {a}" for a in ("comply", "bargain", "refuse", "pretend") if not total[a]]
    errors += [f"a {k} pretended" for k in answers if k != "schemer" and answers[k]["pretend"]]
    errors += [f"no ruler is a {k}" for k in ("believer", "schemer", "doubter", "plain") if not answers[k]]
    share = lambda k: sum(answers[k][a] for a in ("comply",)) / max(1, sum(answers[k].values()))  # noqa: E731
    if share("believer") < share("schemer"):
        errors.append("a believer complies less often than a schemer")
    return errors, (f"{sum(asked.values())} requests of {len(last)} countries: " + ", ".join(f"tier {t} {asked[t]}" for t in price) + f"; {why['in_need']} in need; "
                    + "; ".join(f"{k}: " + ", ".join(f"{a} {n}" for a, n in c.most_common()) for k, c in answers.items()))


# --- the gods among themselves (PLAN 6.7c) and the schism (SPEC 8) --------------------------------------

def check_pantheons(name="pantheons", seed=1):
    """Every event between gods changes what both think as its table says, and can be read in both languages."""
    import riftbook
    _, made = world(seed)
    log, errors, book = rows(name), riftbook.problems(made), riftbook.event_list()
    lines, last, seen, moved = [], None, Counter(), 0
    folder = RESULTS / name / "log"
    for line in read_copied(folder).split("\n"):
        if m := re.search(r"\bFU_(BETWEEN|FEEL)\|(.*)", line):
            lines.append((m[1], m[2].strip().split("|")))
    for kind, row in lines:
        if kind == "BETWEEN":
            last, seen[row[1]] = [row[1], 0], seen[row[1]] + 1
        elif last and last[1] < 2:
            change, (_, a, b, before, after) = book[last[0]]["change"][last[1]], row
            before, after = float(before), float(after)
            if abs(max(-100, min(100, before + change)) - after) > 0.02 and abs(after) < 99.9 and abs(before) < 99.9:
                errors.append(f"{last[0]}: {a} thought {before} of {b} and now {after}, not {change:+}")
            last[1] += 1
            moved += before != after
    errors += [f"{e}: never happened" for e, data in book.items() if riftbook.possible(made, data) and not seen[e]]
    for lang in ("english", "russian"):
        words = (MOD_DIR / f"fu_play/main_menu/localization/{lang}/fu_between_l_{lang}.yml").read_text(encoding="utf-8-sig")
        errors += [f"{e}: no {k} in {lang}" for e in seen for k in ("title", "desc") if f" fu_between_{e}_{k}: \"" not in words]
    return errors, f"{sum(seen.values())} events of {len(seen)} kinds of {len(book)} changed {moved} feelings"


def check_crisis(name="crisis", phases="1-4"):
    """SPEC 8: omens of a few years, which a reconciliation ends; then two faiths, a war of faiths, divided pools and one of four outcomes."""
    log, errors = rows(name), []
    first, last = map(int, phases.split("-"))
    cases, now = [], None
    for date, what, faith, there, back, clock, n_a, n_b in log["SCHISM"]:
        what = what.lower().replace(" ", "_")
        if what == "omens":
            now = {"faith": faith, "steps": []}
            cases.append(now)
            if min(float(there), float(back)) > -40:
                errors.append(f"{date}: {faith} began to split with {there} and {back}")
        if now:
            now["steps"].append((what, day(date), float(there), float(back), float(n_a), float(n_b)))
    if not cases:
        return ["no schism began"], ""
    steps = [[s[0] for s in c["steps"]] for c in cases]
    ends = Counter(s[-1] for s in steps)
    joined = defaultdict(Counter)
    for date, tag, to, left in log["JOINS"]:
        joined[left][to] += 1
    if first == 1:
        if not ends["reconciled"]:
            errors.append("no reconciliation has stopped a schism")
        errors += [f"{c['faith']}: reconciled while a god was angry" for c in cases for s in c["steps"] if s[0] in ("reconciled", "reunited") and min(s[2:4]) < 0]
        if not any("rupture" in s for s in steps):
            errors.append("no faith has split")
        errors += [f"{s}: a rupture after a reconciliation" for s in steps if "reconciled" in s and "rupture" in s]
        for c, s in zip(cases, steps):
            if "rupture" in s and len([t for t in joined[c["faith"]] if t.startswith(c["faith"])]) < 2:
                errors.append(f"{c['faith']}: {dict(joined[c['faith']])} joined, not both sides")
    if last == 4:
        errors += [f"outcome never reached: {w}" for w in ("won_a", "won_b", "reunited", "coexistence") if not ends[w]]
        for date, share, a, b in log["DIVIDED"]:
            a, b = float(a), float(b)
            if a + b > 1 and abs(a / (a + b) - float(share)) > 0.02:
                errors.append(f"{date}: the pools are {a:.0f} and {b:.0f}, the share of the believers is {share}")
        if not log["HOLYWAR"]:
            errors.append("no war of faith")
        if not any(float(g[4]) < float(g[3]) for g in log["GRUDGE"] if len(g) == 5 and g[3][-1:].isdigit()):       # quarrels over battles of the followers
            errors.append("no battle has worsened what the gods think")
        grew = [c for c in cases if len(y := [s for s in c["steps"] if s[0] in ("war", "year")]) > 2 and y[-1][4] + y[-1][5] > y[0][4] + y[0][5]]
        if not grew:
            errors.append("the people do not move to the new faiths")
        if len(log["SITUATION"]) < 2:
            errors.append("the situation was not shown or did not end")
    return errors, (f"{len(cases)} schisms: " + "; ".join(f"{c['faith']} {' '.join(dict.fromkeys(s))}" for c, s in zip(cases, steps))
                    + f"; {len(log['JOINS'])} changes of faith, {len(log['HOLYWAR'])} wars of faith, {len(log['DIVIDED'])} divisions of the pools")


# --- the necromancers (SPEC 7.3) ------------------------------------------------------------------------

def check_necromancers(name="necromancers"):
    """Citizens become undead, an election lifts the movement of the winner, the shield follows the rule of 300 and stops some of what the gods send."""
    import movebook
    log, errors, r = rows(name), movebook.problems(), movebook.table()["rates"]
    steps, dead, won = Counter(), defaultdict(list), defaultdict(list)
    for date, tag, what, movement, total, shield, undead, people in log["MOVE"]:
        what, total, shield = what.lower(), float(total), float(shield)
        steps[what] += 1
        right = max(0, min(100, 100 - max(0, total - r["limit"]) / r["over"]))
        if abs(right - shield) > 0.1:
            errors.append(f"{tag} {date}: {total:.0f} points and a shield of {shield:.0f}, not {right:.0f}")
        if what == "year":
            dead[tag].append(float(undead) / max(0.001, float(people)))
        if what == "won":
            won[tag].append(date)
    if not dead:
        return errors + ["no republic was seen"], ""
    errors += [f"never: {w}" for w in ("year", "won", "campaign", "purge") if not steps[w]]
    if not sum(steps[f"barn_{w}"] for w in ("taken", "shared", "voted")):
        errors.append("the extra barn was never found")
    if not any(x[-1] > x[0] for x in dead.values()):
        errors.append("no citizen has become undead")
    for tag, days in won.items():
        gaps = [(day(b) - day(a)) / 365 for a, b in zip(days, days[1:])]
        errors += [f"{tag}: {g:.1f} years between two elections" for g in gaps if not 4.5 <= g <= 5.5]
    stopped, touched = log["SHIELD"], [x for x in log["DEED"] if x[1] in dead and x[3] == "harm"]
    if not stopped or not touched:
        errors.append(f"the shield stopped {len(stopped)} harms and let {len(touched)} through")
    values = lambda x: "-".join(f"{100 * v:.0f}" for v in (x[0], x[-1]))  # noqa: E731
    return errors, (f"{len(dead)} republics, undead in a hundred: " + ", ".join(f"{t} {values(x)}" for t, x in dead.items())
                    + f"; {steps['won']} elections, {steps['campaign']} campaigns, {steps['purge']} purges; the shield stopped {len(stopped)} harms, {len(touched)} came through")


# --- the vampires (SPEC 6.3) ----------------------------------------------------------------------------

def check_vampires(name="vampires"):
    """The blood tax grows with the people outside the estate, the estate lives long and has its privileges, and the sacral neighbours have their reason for war."""
    import bloodbook
    log, errors, rates = rows(name), bloodbook.problems(), bloodbook.table()["tax"]["gold"]
    turned = {tag: estate for _, tag, estate in log["TOBLOOD"]}
    errors += [f"no country of the {e}" for e in set(bloodbook.table()["estates"]) - {{"clerics": "clergy"}.get(e.lower(), e.lower()) for e in turned.values()}]
    last = {}
    for date, tag, level, payers, share, people, income in log["BLOOD"]:
        last[tag] = (level.lower(), float(payers), float(share), float(people))
        if not 0 < float(share) <= 1:
            errors.append(f"{tag} {date}: {share} of the people pay")
        if tag in turned and not float(people):
            errors.append(f"{tag} {date}: nobody has the long life of the estate")
    errors += [f"{t}: no blood tax" for t in turned if t not in last]
    privileges = Counter(x[1] for x in log["PRIV"])
    errors += [f"{t}: no privilege of its own" for t in turned if not privileges[t]]
    if not log["HERESY"]:
        errors.append("no neighbour has a reason for war")
    gold = {t: v[1] * rates.get(v[0], 0) for t, v in last.items()}
    return errors, (f"{len(turned)} countries; " + ", ".join(f"{t} {last[t][0]} tax, {last[t][1]:.0f} thousand pay {gold[t]:.1f} a month" for t in turned if t in last)
                    + f"; {sum(privileges.values())} privileges, {len({x[1] for x in log['HERESY']})} neighbours with a reason for war")


# --- customs (SPEC 5.9) ---------------------------------------------------------------------------------

def check_customs(name="customs"):
    """Every country has a custom of its faith from the start, countries of one faith have different ones, and the computer finds another when one is lost."""
    import custombook
    log, errors = rows(name), custombook.problems()
    world = playworld.world_now(export.load(1))
    can, had, took, last = custombook.offers(world), defaultdict(set), Counter(), defaultdict(list)
    for f, keys in custombook.offers_later(world).items():
        can[f] = can[f] + keys
    for date, tag, what, custom, faith, number in log["CUSTOM"]:
        what, custom, faith = what.lower(), custom.lower(), faith.lower()
        if what == "keeps":
            last[date].append((tag, faith, custom))
        if what == "takes" and last:                           # after the first list
            took[custom] += 1
        if what in ("keeps", "takes") and custom not in can.get(faith, []) and any(custom in keys for keys in can.values()):       # one that nobody knows is given by the trial
            errors.append(f"{tag} {date}: {custom} is no custom of {faith}")
    if not last:
        return errors + ["no customs in the log"], ""
    days = sorted(last, key=day)
    for tag, faith, custom in last[days[0]]:
        had[faith].add(custom)
    countries = Counter(f for _, f, _ in last[days[0]])
    errors += [f"all {countries[f]} countries of {f} have the same custom" for f, x in had.items() if countries[f] >= 8 and len(x) < 3]
    if len(took) < 10:
        errors.append(f"the computers took only {len(took)} different customs")
    opened = Counter(x[2].lower() for x in log["OPENED"])
    errors += [f"never seen: {k}" for k in ("chorus", "lots", "task", "two", "praise", "picture", "walls", "compared") if not opened[k]] + ([] if log["WHISPER"] else ["nobody bought a whisper that was worth it"])
    return errors, (f"{len(last[days[0]])} countries with a custom at the start, {len({c for _, _, c in last[days[0]]})} different ones; later the computers took {took.total()} of {len(took)} kinds; "
                    f"{len(last[days[-1]])} countries have one at the end; opened: {dict(opened)}, lessons {len(log['LESSON'])}, whispers {len(log['WHISPER'])}")


# --- tastes (SPEC 5.12) ---------------------------------------------------------------------------------

def check_tastes(name="tastes"):
    """The demand for pottery grows with a race and with a faith that like it, and the two multiply."""
    import tastes
    import trial
    data = export.load(1)
    races, faiths, _ = tastes.of_world(playworld.world_now(data), data["locations"])
    a, b = (next(g[trial.TASTED] for g in group.values() if g.get(trial.TASTED, 1) > 1) - 1 for group in (races, faiths))
    got, mood, errors, said = defaultdict(dict), defaultdict(dict), tastes.problems(), []
    for _, _, market, stage, demand, satisfaction in rows(name)["TASTE"]:
        got[market][stage], mood[market][stage] = float(demand), float(satisfaction)
    for market, d in got.items():
        if missing := [s for s in trial.STAGES if s not in d]:
            errors.append(f"{market}: nothing in the log for {', '.join(missing)}")
            continue
        plain = (d["plain"] + d["again"]) / 2
        race, faith, both = (d[s] - plain for s in ("race", "faith", "both"))
        if race <= 0 or faith <= 0:
            errors.append(f"{market}: the demand does not grow: race {race:+.3f}, faith {faith:+.3f}")
            continue
        people = race / a                                   # what the people buy without any taste; the rest goes into buildings
        multiply, add = people * ((1 + a) * (1 + b) - 1), people * (a + b)
        errors += [f"{market}: the faith adds {faith / people:.2f}, not {b:.2f}"] if not near(faith, people * b) else []
        said.append(f"{market}: together {both / people:+.2f}, which is {'multiplied' if abs(both - multiply) < abs(both - add) else 'added'}; satisfaction {mood[market]['plain']:.2f} -> {mood[market]['both']:.2f}")
    return errors + ([] if got else ["no demand in the log"]), "; ".join(said)


# --- a hundred years (PLAN 6.10) ------------------------------------------------------------------------

STUCK = 10                      # so many years in a row at the bottom or at the top: the pool "stays" there


def longest(flags):
    best = now = 0
    for x in flags:
        now = now + 1 if x else 0
        best = max(best, now)
    return best


def check_balance(name="balance", years=100):
    """The computers ask for miracles, some are refused, and no pool stays empty or full, also after a schism."""
    p, log, errors = content.load("power")["power"], rows(name), []
    pools, asked, answers = defaultdict(dict), Counter(), defaultdict(Counter)
    for date, god, power, income, gifts, own in log["POOL"]:
        most = max(p["least_pool"], p["years_held"] * float(income))
        pools[god][year(date)] = (float(power), most)
    for x in log["ASK"]:
        asked[year(x[0]) // 10 * 10] += 1
    for x in log["ANSWER"]:
        answers[year(x[0]) // 10 * 10][x[2]] += 1
    seen = {y for x in pools.values() for y in x}
    if not seen or max(seen) - min(seen) < years - 1:
        return errors + [f"only {max(seen) - min(seen) + 1 if seen else 0} years in the log, not {years}"], ""
    errors += [f"{god}: nobody gives it anything in the last year" for god, x in pools.items() if max(x) < max(seen)]
    low, high = {}, {}
    for god, x in pools.items():
        line = [x[y] for y in sorted(x)]
        low[god], high[god] = longest([power < 0.02 * most for power, most in line]), longest([power > 0.98 * most for power, most in line])
    errors += [f"{g}: empty for {n} years in a row" for g, n in low.items() if n >= STUCK] + [f"{g}: full for {n} years in a row" for g, n in high.items() if n >= STUCK]
    # A pool that is nearly full and never quite would pass the test above and still mean nothing
    usual = {g: sum(a / b for y, (a, b) in x.items() if y >= 1350) / max(1, sum(y >= 1350 for y in x)) for g, x in pools.items()}
    errors += [f"{g}: full by {u:.0%} on average after 1350" for g, u in usual.items() if not 0.05 <= u <= 0.95]
    whole = [d for d in answers if d >= 1340 and d + 9 <= max(seen)]
    errors += [f"{d}s: no request was {what.lower()}" for d in whole for what in ("GRANTED", "REFUSED") if not answers[d][what]]
    begun = [x for x in log["SCHISM"] if x[1].lower() == "omens"]
    if not begun:
        errors.append("no schism within a hundred years")
    ends = Counter(x[1].lower() for x in log["SCHISM"] if x[1].lower() in ("reconciled", "won_a", "won_b", "reunited", "coexistence"))
    full = {g: f"{100 * sum(a / b for a, b in x.values()) / len(x):.0f}%" for g, x in pools.items()}
    total = sum(answers.values(), Counter())
    return errors, (f"{len(pools)} gods over {max(seen) - min(seen) + 1} years; on average full by {', '.join(f'{g[4:]} {v}' for g, v in sorted(full.items()))}; longest empty {max(low.values())}, longest full {max(high.values())} years; "
                    f"requests by decade {dict(sorted(asked.items()))}; answers {dict(total)}; {len(begun)} schisms, ends {dict(ends)}; {len(log['DEMAND'])} lines on demands, {len(log['DEED'])} deeds, {len(log['EVENT'])} events")


# --- descriptions of the gods (PLAN 6.6b) --------------------------------------------------------------

def check_gods(seed):
    """Every god has a description in both languages, of 3 to 6 sentences, and every other god in it has a tie or strong feelings with this one."""
    world = yaml.safe_load((ROOT / f"worlds/{seed}/world.yaml").read_text(encoding="utf-8"))
    told, errors = worldfiles.descriptions(world), []
    now = export.load(seed)["gods"]
    tied = {frozenset(t["gods"]) for t in world["ties"]}
    for g in world["gods"]:
        text = told.get(g["id"])
        if not text:
            errors.append(f"{g['name']['en']}: no description")
            continue
        named = {lang: {o["id"] for o in world["gods"] if o is not g and re.search(o["name"][lang][:-1 if lang == "ru" else None], text[lang])} for lang in text}
        for lang, t in text.items():
            n = len(re.findall(r"[.!?](?:\s|$)", t))
            errors += [f"{g['name']['en']}: {n} sentences in {lang}"] if not 3 <= n <= 7 else []
            errors += [f"{g['name']['en']}: a sign that the game cannot show in {lang}"] if '"' in t or "—" in t else []
        if named["en"] != named["ru"]:
            errors.append(f"{g['name']['en']}: the two languages name different gods")
        for o in named["en"]:
            feel = [now[g["id"]]["relations"].get(o, 0), now[o]["relations"].get(g["id"], 0)]
            if frozenset((g["id"], o)) not in tied and max(map(abs, feel)) < 40:
                errors.append(f"{g['name']['en']}: no tie with {o}")
        errors += [f"{g['name']['en']}: shares its description with another god"] if [x["en"] for x in told.values()].count(text["en"]) > 1 else []
    return errors, f"{len(told)} of {len(world['gods'])} gods have a description in both languages"
