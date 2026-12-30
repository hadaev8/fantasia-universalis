"""Checks of milestone M6 (PLAN.md) on a run of fu_play: what the gods did, read from its log and its last save.

A check returns (errors, summary) as in validate.py. The run is made with
    python tools/segment.py gods --mods fu_play --months 33 --saves "1338|1340"
"""
import json
import re
from collections import Counter, defaultdict
from functools import cache

import content
import errorlog
import export
import godplay
import playworld
import religion
from eventlog import read_copied
from paths import MOD_DIR, RESULTS
from worldread import World, bare, fixed

RUN = "gods"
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


def run_errors(name):
    """What is wrong with the run itself, without the notices about the world of 1337."""
    file = RESULTS / name / "summary.json"
    if not file.exists():
        return [f"{name}: no such run"]
    state = json.loads(file.read_text(encoding="utf-8"))["state"]
    return ([] if state == "exited" else [f"{name}: the game {state}"]) + [
        f"{name}: {n} x {what}" for what, n in errorlog.own(name).items() if any(s in what for s in SCRIPT)][:15]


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
    wrong, zeal = Counter(), []
    for date, tag, faith, god, people, z, part in log["GIVE"]:
        patron = patrons.get((tag, year(date)))
        patron = patron if patron in faiths[faith]["gods"] else None
        # The faith of a country in that year is certain if it is the same in 1337 and in the save; the few others may have either
        mine = own_faiths(name, seed).get(tag, set())
        possible = [patron] if mine == {faith} else [None] if faith not in mine and mine else [patron, None]
        wants = [p["per_million"] * float(people) / 1000 * gods[god]["audience"] * float(z) * godplay.parts(god, faiths[faith], x) for x in possible]
        zeal.append(float(z))
        if not any(near(float(part), want, 0.01) for want in wants):
            wrong[f"{tag} of {faith}"] += 1
        given[year(date)][god] += float(part)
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
    """Favour grows by deeds x share x weight and by nothing else; another patron halves it."""
    data, made = world(seed)
    faiths, b, log = {f["id"]: f for f in made["faiths"]}, religion.load("behaviour")["favour"], rows(name)
    f, errors, wrong, grew, stood, last = content.load("power")["favour"], [], [], [], 0, {}
    changed = {(tag, year(date)) for date, tag, *_ in log["PATRONCHANGE"]}
    for date, tag, god, deeds, weight, gain, favour, signs in log["FAVOUR"]:
        deeds, weight, gain, favour, y = float(deeds), float(weight), float(gain), float(favour), year(date)
        mine = [faiths[x] for x in own_faiths(name, seed).get(tag, ()) if x in faiths and god in faiths[x]["gods"]]
        held, broken = divmod(int(float(signs)), 10)
        plain = min(b["most"], max(b["least"], b["base"] + b["like"] * held + b["dislike"] * broken))
        if not plain - 0.01 <= deeds <= min(b["most"], plain + 2.6):
            wrong.append(f"{tag} {y}: deeds {deeds} from {held} likes and {broken} dislikes")
        if mine and not any(near(gain, deeds * weight * godplay.parts(god, x, god), 0.01) for x in mine):
            wrong.append(f"{tag} {y}: gain {gain} from {deeds} deeds and weight {weight}")
        if not f["people"]["least"] - 1e-6 <= weight <= f["people"]["most"] + 1e-6 or not 0 <= favour <= 100:
            wrong.append(f"{tag} {y}: weight {weight}, favour {favour}")
        if tag in last and (tag, y) not in changed and favour > last[tag] + gain + 0.02:
            wrong.append(f"{tag} {y}: favour {last[tag]} became {favour} with a gain of {gain}")
        last[tag] = favour
        grew.append(gain)
        stood += gain == 0
    if wrong:
        errors += [f"{len(wrong)} of {len(grew)} yearly counts are wrong"] + wrong[:5]
    halves = [(float(a), float(b_)) for _, _, a, b_ in log["PATRONCHANGE"]]
    if not halves or any(not near(a * f["new_patron"], b_, 0.01, 0.01) for a, b_ in halves):
        errors.append(f"a change of the patron did not halve the favour: {halves[:5]}")
    if not grew:
        return errors + ["no favour in the log"], ""
    return errors, (f"{len(grew)} yearly counts: a gain of {min(grew):.2f} to {max(grew):.2f}, {sum(grew) / len(grew):.2f} on average, "
                    f"none in {stood}; {len(halves)} changes of the patron halved the favour")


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
