"""Names for everything on the map, in the language of the race that lives there (SPEC 9.4). No name of Earth is left.

    python tools/placenames.py --seed 1         samples of each kind, for reading

make(data) takes the world of tools/export.py and returns {key of the game: {en, ru}} for locations, provinces, areas,
regions and continents, and {tag: {en, ru}} for countries.
"""
import argparse
import re
import sys
from collections import Counter, defaultdict

import content
import mapdata
import names
import simworld
from paths import GAME_DIR
from rng import Rng

LEVELS = ["continent", "subcontinent", "region", "area", "province"]
LOC = "main_menu/localization"
# The vanilla files with names of places. Ours have the same paths, so they replace them.
FILES = ["location_names/location_names", "province_names", "area", "region_names"]
KINDS = {                               # what a place without people is called; Russian names stand in apposition
    "sea_zones": [("Gulf of {}", "Залив {}"), ("{} Roads", "Рейд {}"), ("{} Bank", "Банка {}"), ("{} Waters", "Воды {}")],
    "lakes": [("Lake {}", "Озеро {}")],
    "impassable_mountains": [("{} Mountains", "Горы {}"), ("{} Heights", "Высоты {}")],
    "non_ownable": [("{} Wastes", "Пустошь {}")]}
SEAS = {"province": ("{} Sea", "Море {}"), "area": ("{} Sea", "Море {}"), "region": ("{} Ocean", "Океан {}"),
        "subcontinent": ("{} Ocean", "Океан {}"), "continent": ("{} Ocean", "Океан {}")}
SHORT_TRIES = 12                        # then the name gets one more syllable: 3000 short ones are too few for a race


def of_race(rng, race, taken):
    """A name that nobody has yet, in either language."""
    parts = content.load("names")["races"][race]
    for attempt in range(10000):
        middle = rng.pick(parts["middle"]) if attempt >= SHORT_TRIES or rng.chance(names.MIDDLE_CHANCE) else ""
        if attempt >= SHORT_TRIES:
            middle += rng.pick(parts["middle"])
        en = rng.pick(parts["start"]) + middle + rng.pick(parts["place"])
        ru = names.cyrillic(en)
        if en not in taken and ru not in taken:
            taken.update((en, ru))
            return {"en": en, "ru": ru}
    raise ValueError(f"no names are left for the race {race}")


def pattern(race):
    """What a name of the race looks like: a start, up to two middles, an ending."""
    p = content.load("names")["races"][race]
    start, middle, place = ("|".join(p[k]) for k in ("start", "middle", "place"))
    return re.compile(rf"(?:{start})(?:{middle}){{0,2}}(?:{place})")


def dressed(name, form):
    return {"en": form[0].format(name["en"]), "ru": form[1].format(name["ru"])}


def undressed(name):
    """The name inside "Gulf of X" and the like."""
    for en, _ in [f for forms in KINDS.values() for f in forms] + list(SEAS.values()):
        m = re.fullmatch(re.escape(en).replace(r"\{\}", "(.+)"), name)
        if m:
            return m[1]
    return name


def main_races(data):
    """{location, province, area, region ...: the race that most of its people belong to}; the empty ones follow
    the nearest people."""
    people, tree = defaultdict(Counter), mapdata.hierarchy()
    for loc, v in data["locations"].items():
        for _, size, race, _, _ in v["pops"]:
            for key in (loc, *tree[loc]):
                people[key][race] += size

    def most(key):
        return max(sorted(people[key]), key=people[key].get) if key in people else None

    out = {key: most(key) for key in people}
    lived = [{"location": loc, "race": out[loc], "faith": None} for loc in data["locations"] if loc in out]
    empty = [loc for loc in mapdata.locations() if loc not in out]
    out |= {loc: c["race"] for loc, c in simworld.nearest(lived, empty).items()}
    world = Counter()
    for v in data["locations"].values():
        for _, size, race, _, _ in v["pops"]:
            world[race] += size
    rng = Rng(data["seed"], "races of empty places")
    for loc, path in tree.items():                  # seas and mountains; an ocean far from any shore was named by
        for key in reversed(path):                  # whoever sailed there first
            if key not in out:
                near = [out[k] for k in path[:path.index(key)] if k in out]
                out[key] = near[-1] if near else rng.weighted(dict(sorted(world.items())))
        out.setdefault(loc, out[path[-1]])
    return out


def is_sea():
    """Provinces, areas and so on that have only water."""
    dry, every = set(), set()
    for loc, path in mapdata.hierarchy().items():
        every.update(path)
        if mapdata.special().get(loc) not in ("sea_zones", "lakes"):
            dry.update(path)
    return every - dry


def make(data):
    """({key: name}, {tag: name})"""
    seed, race, rng = data["seed"], main_races(data), Rng(data["seed"], "place names")
    tree, special, seas = mapdata.hierarchy(), mapdata.special(), is_sea()
    founders = {c["location"]: c for c in simworld.load(seed)[1]}
    taken, out = {n for c in founders.values() for n in c["name"].values()}, {}

    # A country of year 1 gave its name to the place where it began, if its race still lives there.
    out.update({loc: c["name"] for loc, c in founders.items() if race[loc] == c["race"]})
    size = {loc: sum(p[1] for p in v["pops"]) for loc, v in data["locations"].items()}
    for loc in sorted(tree, key=lambda k: (-size.get(k, 0), k)):        # large places get the short names
        if loc not in out:
            name = of_race(rng, race[loc], taken)
            out[loc] = dressed(name, rng.pick(KINDS[special[loc]])) if loc in special else name

    inside = defaultdict(list)
    for loc, path in tree.items():
        if loc not in special:
            inside[path[-1]].append(loc)
    for depth, level in reversed(list(enumerate(LEVELS))):
        for key in sorted({path[depth] for path in tree.values()} - set(tree)):    # two provinces share a key with a location
            chief = max((x for x in inside.get(key, []) if race[x] == race[key]), key=lambda x: (size.get(x, 0), x), default=None)
            if chief:                                                   # a province is called after its chief town
                out[key] = out[chief]
            else:
                name = of_race(rng, race[key], taken)
                out[key] = dressed(name, SEAS[level]) if key in seas else name
    return out, countries(data, out, rng, taken)


def countries(data, places, rng, taken):
    """Countries of year 1 keep their names, a later one is called after its capital, its province or a new word."""
    start, out, used = {c["tag"]: c["name"] for c in simworld.load(data["seed"])[1]}, {}, set()
    for tag, c in data["countries"].items():
        if tag in start:
            out[tag] = start[tag]
            used.add(start[tag]["en"])
    lands = defaultdict(list)
    for loc, v in data["locations"].items():
        if "owner" in v:
            lands[v["owner"]].append(loc)
    for tag, c in data["countries"].items():
        if tag not in out:
            wishes = [places[c["capital"]], places[c["founded_at"]], places[mapdata.hierarchy()[c["capital"]][-1]],
                      *(places[x] for x in lands[tag])]
            name = next((n for n in wishes if n["en"] not in used), None) or of_race(rng, c["race"], taken)
            out[tag] = name
            used.add(name["en"])
    return out


def loc_files(data, places):
    """The vanilla files of names with ours, for English and Russian, and nothing in those of single languages."""
    out, spare = {}, Rng(data["seed"], "names of old keys")
    taken = {n for v in places.values() for n in v.values()}
    where, extra = {}, {}
    for f in FILES:
        text = (GAME_DIR / LOC / "english" / f"{f}_l_english.yml").read_text(encoding="utf-8-sig")
        for key in re.findall(r"^\s*([\w.\-]+):\s*\"", text, re.M):
            where.setdefault(key, f)
    for key in where:                                   # forms such as firth_of_tay_THE, and keys that the map has lost
        if key not in places and key != "dummy":
            base = re.sub(r"_(THE|SHORT|ADJ)$", "", key)
            extra[key] = places[base] if base in places else of_race(spare, "human", taken)
    every = {**places, **extra}
    for lang, folder in [("en", "english"), ("ru", "russian")]:
        rows = defaultdict(list)
        for key, name in every.items():
            rows[where.get(key, FILES[0])].append(f' {key}: "{name[lang]}"\n')
        for f in FILES:
            out[f"{LOC}/{folder}/{f}_l_{folder}.yml"] = f"l_{folder}:\n" + "".join(rows[f])
        # "Estocolmo" for Spaniards, and what is told of Stockholm and Paris
        single = sorted((GAME_DIR / LOC / folder / "location_names").glob(f"*_l_{folder}.yml"))
        for path in [*single, GAME_DIR / LOC / folder / f"location_flavor_l_{folder}.yml"]:
            rel = path.relative_to(GAME_DIR).as_posix()
            if rel not in out:
                out[rel] = f"l_{folder}:\n"
    return out


def check(data, places, tags):
    """Every place has a name in both languages, made in the way of its main race, and no two locations share one."""
    race, errors, tree = main_races(data), [], mapdata.hierarchy()
    wanted = set(tree) | {k for path in tree.values() for k in path}
    errors += [f"no name for {k}" for k in sorted(wanted - set(places))]
    for lang in content.LANGUAGES:
        errors += [f"{n} locations are called {name}" for name, n in Counter(places[x][lang] for x in tree).items() if n > 1]
        errors += [f"{n} countries are called {name}" for name, n in Counter(v[lang] for v in tags.values()).items() if n > 1]
    looks = {r: pattern(r) for r in set(race.values())}
    foreign = [k for k in sorted(wanted) if not looks[race[k]].fullmatch(undressed(places[k]["en"]))]
    errors += [f"{k}: {places[k]['en']} is not a name of the race {race[k]}" for k in foreign]
    errors += [f"{k}: {places[k]['ru']} is not in Russian letters" for k in sorted(wanted)
               if not re.fullmatch(r"[А-ЯЁа-яё ]+", places[k]["ru"])]
    errors += [f"{t}: no name" for t in set(data["countries"]) - set(tags)]
    count = Counter(race[k] for k in mapdata.locations())
    long = sum(len(places[k]["en"]) > 14 for k in mapdata.locations()) / len(mapdata.locations())
    return errors, (f"{len(tree)} locations and {len(wanted) - len(tree)} larger lands, {len(tags)} countries; {long:.0%} of "
                    "the names are longer than 14 letters; " + ", ".join(f"{r} {n}" for r, n in count.most_common()))


if __name__ == "__main__":
    import export
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=1)
    world = export.load(p.parse_args().seed)
    made, called = make(world)
    pick = Rng("samples")
    for title, keys in [("locations", list(mapdata.locations())), *((k, [x for x, v in mapdata.special().items() if v == k])
                        for k in KINDS), *((level, sorted({v[i] for v in mapdata.hierarchy().values()})) for i, level in enumerate(LEVELS))]:
        print(f"{title:22}", "; ".join(f"{made[k]['en']} {made[k]['ru']}" for k in [pick.pick(keys) for _ in range(6)]))
    print(f"{'countries':22}", "; ".join(f"{n['en']} {n['ru']}" for n in list(called.values())[-8:]))
    problems, summary = check(world, made, called)
    print(len(problems), problems[:10], summary)
