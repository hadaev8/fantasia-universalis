"""Checks of the data files and of generated worlds. Each function returns a list of errors.

The limits are written out here again on purpose: a mistake in the generator must not excuse itself.
"""
import re
from collections import Counter
from itertools import combinations

import content
import mapdata
import names
import naming
import spawns
from paths import GAME_DIR, ROOT

DRAFT = ROOT / "Фиксированные точки сеттинга.txt"
CYRILLIC, LATIN = re.compile("[а-яё]", re.I), re.compile("[a-z]", re.I)


# --- data files ---------------------------------------------------------------------------------

def spec_rows(heading):
    """Cells of the table rows in one section of SPEC.md, without bold marks."""
    spec = (ROOT / "SPEC.md").read_text(encoding="utf-8")
    section = re.search(rf"^#+ {re.escape(heading)}[^\n]*\n(.*?)(?=^#+ |\Z)", spec, re.M | re.S)[1]
    return [[c.strip(" *") for c in line.strip("|").split("|")]
            for line in section.splitlines() if line.startswith("|")][2:]


def check_text(where, text):
    """Both languages are filled in, each in its own script."""
    errors = []
    for lang, wanted, foreign in [("en", LATIN, CYRILLIC), ("ru", CYRILLIC, LATIN)]:
        value = (text or {}).get(lang)
        if not isinstance(value, str) or not wanted.search(value) or foreign.search(value):
            errors.append(f"{where}: bad '{lang}' text: {value}")
    return errors


def check_state_words():
    """The export needs a usable title even for a dormant faith or one without a lifestyle."""
    data, styles = content.load("state_words"), set(content.load("lifestyles")["lifestyles"])
    ranks = ["rank_county", "rank_duchy", "rank_kingdom", "rank_empire"]
    governments = {"monarchy", "republic", "theocracy", "steppe_horde", "tribe"}
    errors = []
    if data["ranks"] != ranks or set(data["states"]) != governments:
        errors.append("state words: wrong ranks or governments")
    for title, word in data["words"].items():
        if word.get("gender") not in ("m", "f", "n") or not naming.six(word.get("ru")):
            errors.append(f"state words: {title} needs a gender and six cases")
    distinct = set()
    for government, rows in data["states"].items():
        if "default" not in rows:
            errors.append(f"state words: {government} has no default")
        for style, titles in rows.items():
            if style != "default" and style not in styles:
                errors.append(f"state words: unknown lifestyle {style}")
            if len(titles) != len(ranks) or any(t not in data["words"] and not (t == "-" and style != "default") for t in titles):
                errors.append(f"state words: {government} {style} needs one known title per rank")
            elif any(t != "-" and t != d for t, d in zip(titles, rows.get("default", []))):
                distinct.add(style)
    return errors + [f"state words: {s} has no distinct title" for s in sorted(styles - distinct)]


def check_faith_names(world, files):
    """Check the localization that actually goes to play, including groups and both godless teachings."""
    errors = []
    keys = [f["id"] for f in world["faiths"] + world["pantheons"]] + [*content.load("outcasts")["faiths"], "godless"]
    for lang in ("english", "russian"):
        text = files[f"main_menu/localization/{lang}/fu_faiths_l_{lang}.yml"]
        rows = dict(re.findall(r'^ fu_(\w+): "(.+)"$', text, re.M))
        seen = {}
        for key in keys:
            name, adj = rows.get(key), rows.get(key + "_ADJ")
            if not name or not adj:
                errors.append(f"{key}: missing {lang} name or adjective")
                continue
            if naming.plain(name) in seen:
                errors.append(f"{key}: {seen[naming.plain(name)]} has the name {name} too")
            seen[naming.plain(name)] = key
            if lang == "russian" and not re.fullmatch("[А-ЯЁ][а-яё-]+[сц]кая", adj):
                errors.append(f"{key}: not a whole Russian adjective: {adj}")
    return errors


def check_aspects():
    data, errors = content.load("aspects"), []
    every = data["aspects"]
    if [a["number"] for a in every] != list(range(1, 115)):
        errors.append("numbers are not 1 to 114 in order")
    if len({a["id"] for a in every}) != len(every):
        errors.append("ids repeat")
    for a in every:
        if not re.fullmatch(r"[a-z][a-z_]*", a["id"]):
            errors.append(f"{a['id']}: bad id")
        errors += check_text(f"{a['id']} name", a.get("name")) + check_text(f"{a['id']} desc", a.get("desc"))

    roman = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}
    for name, count, price in spec_rows("4.1."):
        numeral, title = name.split(" ", 1)
        group = data["groups"][roman[numeral]]
        got = sum(a["group"] == roman[numeral] for a in every)
        if (got, group["price"], group["name"]["en"]) != (int(count), float(price), title):
            errors.append(f"group {name}: {got} aspects at {group['price']}, the spec has {count} at {price}")

    spheres = content.load("spheres")["spheres"]
    english = {title["en"]: key for key, title in spheres.items()}
    for row in spec_rows("4.2."):
        if len(row) == 7 and row[0] in english:             # the other table there lists single aspects
            got = sum(a["sphere"] == english[row[0]] for a in every)
            if got != int(row[1]):
                errors.append(f"sphere {row[0]}: {got} aspects, the spec has {row[1]}")
    listed = {int(n): (english[sphere], name) for sphere, cell in spec_rows("Appendix A.")
              for n, name in (item.strip().split(" ", 1) for item in cell.split(";"))}
    draft = DRAFT.read_text(encoding="utf-8-sig").split("Аспекты богов: общий список")[1]
    draft = {int(n): name.strip().rstrip(".") for n, name in re.findall(r"^\s*(\d+)\.\s+([^:\n]+)", draft, re.M)}
    for a in every:
        if listed.get(a["number"]) != (a["sphere"], a["name"]["en"]):
            errors.append(f"{a['id']}: Appendix A has {listed.get(a['number'])}")
        if draft.get(a["number"]) != a["name"]["ru"]:
            errors.append(f"{a['id']}: the draft has {draft.get(a['number'])}")
    return errors, f"{len(every)} aspects, {len(data['groups'])} groups, {len({a['sphere'] for a in every})} spheres"


def check_spheres():
    data, errors = content.load("spheres"), []
    keys, table = list(data["spheres"]), data["compatibility"]
    if len(keys) != 14 or list(table) != keys or any(len(row) != 14 for row in table.values()):
        return ["the table is not 14 by 14 in the order of the spheres"], ""
    for key, text in data["spheres"].items():
        errors += check_text(f"sphere {key}", text)
    for i, a in enumerate(keys):
        for j, b in enumerate(keys):
            if not -60 <= table[a][j] <= 40:
                errors.append(f"{a}, {b}: {table[a][j]} is outside -60 to 40")
            if table[a][j] != table[b][i]:
                errors.append(f"{a}, {b}: the table is not symmetrical")

    pairs, seen = content.load("aspect_pairs")["pairs"], set()
    for a, b, value in pairs:
        if a not in content.aspects() or b not in content.aspects() or a == b:
            errors.append(f"pair {a}, {b}: not two known aspects")
        elif frozenset((a, b)) in seen:
            errors.append(f"pair {a}, {b}: listed twice")
        elif not -60 <= value <= 40:
            errors.append(f"pair {a}, {b}: {value} is outside -60 to 40")
        seen.add(frozenset((a, b)))
    for pair in [("war", "peace"), ("knowledge", "oblivion")]:      # named in SPEC 4.3
        if frozenset(pair) not in seen:
            errors.append(f"pair {pair}: missing")

    styles = content.load("lifestyles")["lifestyles"]
    if [s["name"]["en"] for s in styles.values()] != [row[0] for row in spec_rows("4.5.")]:
        errors.append("lifestyles differ from SPEC 4.5")
    for key, s in styles.items():
        errors += check_text(f"{key} name", s["name"]) + check_text(f"{key} desc", s["desc"])
        for word in s["faith_names"]:
            errors += check_text(f"{key} faith name", word)
        if set(s["spheres"]) - set(keys):
            errors.append(f"{key}: unknown spheres")
        if not s["governments"] or set(s["governments"]) - {"monarchy", "republic", "theocracy", "steppe_horde", "tribe"}:
            errors.append(f"{key}: unknown government")
        if s["free"] and s["governments"] == ["monarchy"]:
            errors.append(f"{key}: no other government than a monarchy")
    heresies = content.load("heresies")["heresies"]
    for key, h in heresies.items():
        errors += check_text(f"{key} name", h["name"]) + check_text(f"{key} desc", h["desc"])
    return errors, f"14x14 table, {len(pairs)} pairs, {len(styles)} lifestyles, {len(heresies)} heresies"


def check_races():
    races, errors = content.load("races")["races"], []
    listed = [(row[0], float(row[1].rstrip("%"))) for row in spec_rows("6.1.")]
    living = [(r["name"]["en"], r["share"]) for key, r in races.items() if key != "undead"]
    if living != listed:
        errors.append(f"races or shares differ from SPEC 6.1: {living}")
    if len(living) != 49 or "undead" not in races or races["undead"]["share"] != 0:
        errors.append("there must be 49 living races and the undead with share 0")
    if round(sum(r["share"] for r in races.values()), 6) != 100:
        errors.append("shares do not add up to 100")
    known = None
    if GAME_DIR.exists():
        text = (GAME_DIR / "in_game/map_data/location_templates.txt").read_text(encoding="utf-8-sig")
        known = {key: set(re.findall(rf"\b{key} = (\w+)", text)) 
                 for key in ["topography", "vegetation", "climate", "raw_material"]}
        known["raw_material"] |= {f"fu_{k}" for k in content.load("goods")["goods"]}
    for key, r in races.items():
        errors += check_text(f"{key} name", r["name"]) + check_text(f"{key} desc", r["desc"])
        lands = [r["prefers"], r["prefers"].get("or", {}), r.get("home", {}), r["bad"]]
        for kind, values in [x for land in lands for x in land.items() if x[0] != "or"]:
            if kind in ["island", "by_sea", "river"]:
                errors += [] if values is True else [f"{key}: {kind} must be true"]
            elif known and (kind not in known or set(values) - known[kind]):
                errors.append(f"{key}: the game has no such {kind}: {values}")

        if set(r.get("lifestyles", {})) - set(content.load("lifestyles")["lifestyles"]):
            errors.append(f"{key}: unknown lifestyles")
    for key, s in content.load("lifestyles")["lifestyles"].items():
        for kind, values in s["places"].items():
            if kind != "coast" and known and set(values) - known[{"goods": "raw_material"}.get(kind, kind)]:
                errors.append(f"{key}: the game has no such {kind}: {values}")
    for form, looks in content.load("god_forms").items():
        for aspect, look in looks.items() if form != "others" else []:
            errors += check_text(f"{form} {aspect}", look) + [f"{form}: no aspect {aspect}"] * (aspect not in content.aspects())
    for key, f in content.load("outcasts")["faiths"].items():
        errors += check_text(f"{key} name", f["name"]) + check_text(f"{key} desc", f["desc"])

    slavery = content.load("slavery")
    errors += [f"slavery: no aspect {a}" for a in slavery["aspects"] if a not in content.aspects()]
    errors += [f"slavery: no view {v}" for v in slavery["aspects"].values() if v not in slavery["views"]]

    generators = content.load("names")
    if set(generators["races"]) != set(races):
        errors.append("names.yaml and races.yaml list different races")
    for key, parts in {"gods": generators["gods"], **generators["races"]}.items():
        kinds = ["male", "female", "neuter"] if key == "gods" else ["male", "female", "dynasty", "place"]
        for kind in kinds:
            made = names.every(parts, kind)
            if len(made) < 1000:
                errors.append(f"{key} {kind}: only {len(made)} names")
            for name in made:
                try:
                    russian = names.cyrillic(name)
                    if key == "gods":
                        names.genitive(russian)
                    if not re.fullmatch("[A-Z][a-z]+", name) or not re.fullmatch("[А-ЯЁ][а-яё]+", russian):
                        errors.append(f"{key} {kind}: bad name {name} {russian}")
                except ValueError as e:
                    errors.append(f"{key} {kind}: {e}")
    return errors, f"{len(living)} living races and the undead, {len(generators['races'])} name generators"


# --- generated worlds ---------------------------------------------------------------------------

def check_gods(world):
    gods, aspects, errors = world["gods"], content.aspects(), []
    if len(gods) != 14:
        errors.append(f"{len(gods)} gods")
    for lang in content.LANGUAGES:
        if len({g["name"][lang] for g in gods}) != len(gods):
            errors.append(f"names of gods repeat in '{lang}'")
    for g in gods:
        prices = [aspects[a]["price"] for a in g["aspects"]]
        strange = sum(aspects[a]["price"] for a in g["aspects"] if aspects[a]["group"] == 5)
        if not 1 <= g["budget"] <= 4:
            errors.append(f"{g['id']}: budget {g['budget']}")
        if not prices or len(set(g["aspects"])) != len(prices):
            errors.append(f"{g['id']}: no aspects, or one is repeated")
            continue
        if sum(prices) > g["budget"] + 1e-6 or abs(sum(prices) - g["spent"]) > 0.006:
            errors.append(f"{g['id']}: aspects cost {sum(prices):.2f}, budget {g['budget']}, spent {g['spent']}")
        if abs(sum(prices) / len(prices) - g["audience"]) > 0.001 or not 0.25 <= g["audience"] <= 1:
            errors.append(f"{g['id']}: audience {g['audience']}")
        if g["esoteric"] != (strange > g["budget"] / 2 + 1e-6):
            errors.append(f"{g['id']}: wrong esoteric mark")
    looks = content.load("god_forms")
    if Counter(g["form"] for g in gods if g["form"] != "human") != {"beast": 1, "bodiless": 1}:
        errors.append(f"forms of the gods: {[g['form'] for g in gods]}")
    for g in gods:
        if g["form"] != "human" and g["look"] not in [looks[g["form"]].get(a) for a in g["aspects"]]:
            errors.append(f"{g['id']}: the look has nothing to do with its aspects")
        if (g["form"] == "bodiless") != g["name"]["en"].endswith("o") or g["form"] == "bodiless" and g["female"]:
            errors.append(f"{g['id']}: {g['name']['en']} is not a name for this form")
    if sum(g["esoteric"] for g in gods) > 4:
        errors.append("more than 4 esoteric gods")
    return errors


def check_pantheons(world):
    r, errors = world["relations"], []
    gods = {g["id"]: g for g in world["gods"]}
    for a in gods:
        if set(r.get(a, {})) != set(gods) - {a}:
            errors.append(f"{a}: relations are not complete")
            return errors
        errors += [f"R({a}, {b}) = {v}" for b, v in r[a].items() if not isinstance(v, int) or not -100 <= v <= 100]
    if sorted(g for p in world["pantheons"] for g in p["gods"]) != sorted(gods):
        errors.append("the pantheons do not hold every god exactly once")
        return errors
    for p in world["pantheons"]:
        if not 1 <= len(p["gods"]) <= 5:
            errors.append(f"{p['id']}: {len(p['gods'])} gods")
        head = gods.get(p["head"])
        if p["head"] not in p["gods"] or head["esoteric"]:
            errors.append(f"{p['id']}: bad head {p['head']}")
        elif any(gods[g]["audience"] > head["audience"] and not gods[g]["esoteric"] for g in p["gods"]):
            errors.append(f"{p['id']}: the head does not have the highest audience")
        leaders = [g for g in p["gods"] if not gods[g]["esoteric"]]
        for g in leaders if len(leaders) > 1 else []:       # esoteric gods may be there for want of a better place
            if not any(min(r[g][x], r[x][g]) >= 20 for x in p["gods"] if x != g):
                errors.append(f"{p['id']}: {g} has no friend there")
        if len(p["rift"]) != (2 if len(leaders) > 1 else 0) or set(p["rift"]) - set(leaders):
            errors.append(f"{p['id']}: bad rift {p['rift']}")
        elif p["rift"]:
            worst = min(min(r[a][b], r[b][a]) for a, b in combinations(leaders, 2))
            a, b = p["rift"]
            if min(r[a][b], r[b][a]) != worst:
                errors.append(f"{p['id']}: the rift is not between the gods who get on worst")
    return errors


def check_faiths(world):
    gods = {g["id"]: g for g in world["gods"]}
    pantheons = {p["id"]: p for p in world["pantheons"]}
    faiths, errors = world["faiths"], []
    styles, heresies = content.load("lifestyles")["lifestyles"], content.load("heresies")["heresies"]
    active = [f for f in faiths if f["kind"] == "active"]
    if not 16 <= len(active) <= 24:
        errors.append(f"{len(active)} active faiths")
    if len({f["id"] for f in faiths}) != len(faiths):
        errors.append("ids of faiths repeat")
    for lang in content.LANGUAGES:
        if len({f["name"][lang] for f in faiths}) != len(faiths):
            errors.append(f"names of faiths repeat in '{lang}'")
    for f in faiths:
        if f["head"] not in f["gods"] or gods[f["head"]]["esoteric"] or f["lifestyle"] not in styles:
            errors.append(f"{f['id']}: bad head or lifestyle")
        if f["kind"] != "successor" and (f["head"] != pantheons[f["pantheon"]]["head"]
                                         or f["gods"] != pantheons[f["pantheon"]]["gods"]):
            errors.append(f"{f['id']}: does not follow its pantheon")
    for key in pantheons:
        own = [f["lifestyle"] for f in active if f["pantheon"] == key]
        if not 1 <= len(own) <= 3 or len(set(own)) != len(own):
            errors.append(f"{key}: lifestyles {own}")
    for f in active:
        family = [d for d in faiths if d["parent"] == f["id"]]
        heirs = [d for d in family if d["kind"] == "successor"]
        if len(heirs) != 2 or [d["heresy"] in heresies for d in family if d["kind"] == "heresy"] != [True]:
            errors.append(f"{f['id']}: must have 2 successors and 1 heresy")
            continue
        p = pantheons[f["pantheon"]]
        if p["rift"]:
            good = ({d["head"] for d in heirs} == set(p["rift"]) and {d["lifestyle"] for d in heirs} == {f["lifestyle"]}
                    and sorted(heirs[0]["gods"] + heirs[1]["gods"]) == sorted(p["gods"]))
        else:
            good = (all(d["gods"] == p["gods"] for d in heirs)
                    and len({f["lifestyle"], *(d["lifestyle"] for d in heirs)}) == 3)
        if not good:
            errors.append(f"{f['id']}: the successors do not divide the gods or the ways of life")
    if len(faiths) != 4 * len(active):
        errors.append("dormant faiths without a parent")
    return errors


def check_world(world):
    return check_gods(world) + check_pantheons(world) + check_faiths(world)


# --- the map and the countries of year 1 --------------------------------------------------------

def check_map():
    land, errors = mapdata.locations(), []
    if not 20000 < len(land) < 22000:
        errors.append(f"{len(land)} locations")
    if len({p["continent"] for p in land.values() if not p["continent"].endswith("ocean_continent")}) != 5:
        errors.append("there must be 5 continents")
    for name, p in land.items():
        if not all(p[k] for k in ["continent", "region", "area", "province", "topography", "vegetation", "climate",
                                  "goods", "size", "landmass"]):
            errors.append(f"{name}: something is missing: {p}")
        for other in p["neighbours"]:
            if name not in land[other]["neighbours"]:
                errors.append(f"{name}, {other}: neighbours on one side only")
            elif mapdata.distance(p, land[other]) > 600:
                errors.append(f"{name}, {other}: neighbours {mapdata.distance(p, land[other]):.0f} pixels apart")
        if not p["neighbours"] and not p["coast"] and p["landmass"] < 5:
            errors.append(f"{name}: a small island without a coast")
    # Facts anyone can see on a map of Earth.
    for a, b in [("stockholm", "uppsala"), ("london", "rochester"), ("aachen", "maastricht")]:
        if b not in land[a]["neighbours"]:
            errors.append(f"{a} and {b} must be neighbours")
    if not land["stockholm"]["coast"] or land["aachen"]["coast"] or "reggiocal" not in land["messina"]["straits"]:
        errors.append("wrong coasts or straits")
    pairs = sum(len(p["neighbours"]) for p in land.values()) // 2
    return errors, f"{len(land)} locations, {pairs} borders, {sum(p['coast'] for p in land.values())} on a coast"


def check_countries(world, countries):
    """SPEC 9.1: about 400 countries, all continents, at least 3 per race, spacing, faiths in regions."""
    land, races, errors = mapdata.locations(), content.load("races")["races"], []
    if abs(len(countries) / spawns.COUNTRIES - 1) > 0.05:
        errors.append(f"{len(countries)} countries")
    for key in ["tag", "location"]:
        if len({c[key] for c in countries}) != len(countries):
            errors.append(f"the same {key} twice")
    for lang in content.LANGUAGES:
        if len({c["name"][lang] for c in countries}) != len(countries):
            errors.append(f"names of countries repeat in '{lang}'")
    started = {land[c["location"]]["continent"] for c in countries}
    if started != {"europe", "asia", "africa", "america", "oceania"}:
        errors.append(f"countries only on {sorted(started)}")
    by_race, by_faith = {}, {}
    for c in countries:
        by_race.setdefault(c["race"], []).append(land[c["location"]])
        by_faith.setdefault(c["faith"], []).append(c)
        if (c["race"] == "vampire") != (c["faith"] == "faith_blood"):
            errors.append(f"{c['tag']}: {c['race']} with {c['faith']}")
    for key, r in races.items():
        own = by_race.get(key, [])
        if key != "undead" and (len(own) < spawns.MIN_PER_RACE or abs(len(own) / len(countries) - r["share"] / 100) > 0.01):
            errors.append(f"{key}: {len(own)} countries, the share is {r['share']}%")
        if own and sum(spawns.fits(p, r["prefers"]) == 1 for p in own) < len(own) / 2:
            errors.append(f"{key}: most countries lie on land that does not suit the race")
    active = {f["id"] for f in world["faiths"] if f["kind"] == "active"}
    if set(by_faith) != active | {"faith_blood"}:
        errors.append(f"faiths without countries or unknown: {sorted(set(by_faith) ^ (active | {'faith_blood'}))}")
    errors += [f"{f}: {len(own)} countries" for f, own in by_faith.items() if not 5 <= len(own) <= len(countries) * 0.15]
    free = sum(c["government"] not in ("monarchy", "tribe") for c in countries) / len(countries)
    if not 0.15 <= free <= 0.25:
        errors.append(f"{free:.0%} are not monarchies")
    # Nobody starts next to another country, and nearby countries of one race share a faith more often.
    same, nearest = {True: [], False: []}, []
    for c in countries:
        here = land[c["location"]]
        others = sorted(((mapdata.distance(here, land[o["location"]]), o["tag"], o) for o in countries if o is not c))
        nearest.append(others[0][0])
        if {o["location"] for _, _, o in others[:8]} & {x for n in here["neighbours"] for x in [n, *land[n]["neighbours"]]}:
            errors.append(f"{c['tag']}: another country is at most two steps away")
        for _, _, o in others[:4]:
            same[c["race"] == o["race"]].append(c["faith"] == o["faith"])
    if min(nearest) < 45:
        errors.append(f"two capitals are {min(nearest):.0f} pixels apart")
    kin, strangers = (sum(same[k]) / len(same[k]) for k in (True, False))
    if kin <= strangers or kin < 0.4:
        errors.append(f"near countries share a faith in {kin:.0%} of cases within a race, {strangers:.0%} between races")
    return errors
