"""Checks from PLAN.md. Every command exits with 0 only when the check passes.

    python tools/validate.py build fu_probe
    python tools/validate.py data aspects
    python tools/validate.py seeds --count 1000
    python tools/validate.py spawns --seed 1
    python tools/validate.py setup fu_play
"""
import argparse
import json
import re
import sys
from collections import Counter

import build as builder
import checks
import chronicle
import content
import errorlog
import export
import history
import mapdata
import placenames
import playworld
import raw_goods
import removal
import simworld
import spawns
import vanilla
import worldgen
from paths import GAME_DIR, RESULTS, ROOT
from worldread import World


def brace_balance(text):
    """Return the final brace depth, ignoring comments and strings."""
    text = re.sub(r'"[^"\n]*"|#[^\n]*', "", text)
    depth = 0
    for ch in text:
        depth += (ch == "{") - (ch == "}")
        if depth < 0:
            return depth
    return depth


def check_build(name):
    target = builder.build(name)
    errors = []
    meta = target / ".metadata" / "metadata.json"
    data = json.loads(meta.read_text(encoding="utf-8"))
    for key in ["name", "id", "version", "supported_game_version", "game_custom_data"]:
        if key not in data:
            errors.append(f"metadata.json: no '{key}'")
    scripts = [f for f in target.rglob("*") if f.suffix in builder.SCRIPT_SUFFIXES]
    if not scripts:
        errors.append("no script files")
    for f in scripts:
        raw = f.read_bytes()
        rel = f.relative_to(target)
        if raw.startswith(builder.BOM) != builder.needs_bom(rel):
            errors.append(f"{rel}: UTF-8 BOM is {'missing' if builder.needs_bom(rel) else 'not allowed here'}")
        text = raw.decode("utf-8-sig")
        if f.suffix == ".txt" and brace_balance(text) != 0:
            errors.append(f"{rel}: unbalanced braces")
    if name in builder.WORLDS:
        errors += check_script(target)
    return errors, f"{target} ({len(scripts)} script files)"


def script(target, rel):
    return mapdata.strip_comments((target / rel).read_text(encoding="utf-8-sig"))


def top_keys(text):
    """Keys at the outermost level of a file."""
    out, depth = [], 0
    for word, sym in re.findall(r"([\w:.\-]+)\s*=|([{}])", re.sub(r'"[^"\n]*"', "", text)):
        if sym:
            depth += 1 if sym == "{" else -1
        elif depth == 0:
            out.append(word)
    return out


def check_script(target):
    """Keys of ours begin with fu_, everything they refer to exists, both languages have every text."""
    errors, common = [], "in_game/common"
    ours = {}
    for f in target.glob(f"{common}/*/fu_*.txt"):
        folder = f.parent.name
        keys = top_keys(script(target, f.relative_to(target)))
        ours.setdefault(folder, []).extend(keys)
        if folder != "on_action":                       # vanilla hooks are extended under their own names
            errors += [f"{folder}: key {k} does not begin with fu_" for k in keys if not k.startswith("fu_")]
    for folder, keys in ours.items():
        errors += [f"{folder}: {k} twice" for k, n in Counter(keys).items() if n > 1 and folder != "on_action"]
    cultures, religions, gods = (script(target, f"{common}/{x}/fu_{x}.txt") for x in ["cultures", "religions", "gods"])
    for text, pattern, folder in [
            (cultures, r"language = (\w+)", "languages"), (cultures, r"culture_groups = \{ (\w+)", "culture_groups"),
            (religions, r"\bgroup = (\w+)", "religion_groups"), (gods, r"\breligion = (\w+)", "religions"),
            (religions, r"^\t\t(\w+) = (?:enemy|negative|positive|kindred)", "religions")]:
        found = set(re.findall(pattern, text, re.M))
        if not found or found - set(ours.get(folder, [])):
            errors.append(f"{folder}: unknown {sorted(found - set(ours.get(folder, [])))[:5]}, or none is used")
    known = set()
    for f in (GAME_DIR / "main_menu/common/modifier_type_definitions").glob("*.txt"):
        known.update(re.findall(r"^(\w+)\s*=", f.read_text(encoding="utf-8-sig"), re.M))
    for text in [cultures, religions]:
        for body in re.findall(r"_modifier = \{([^}]*)\}", text):
            errors += [f"unknown modifier {m}" for m in re.findall(r"(\w+) =", body) if m not in known]
    for religion in re.findall(r"^\w+ = \{.*?^\}", religions, re.M | re.S):
        if "global_pop_assimilation_speed_modifier = -10" not in religion:      # SPEC 3.2
            errors.append(f"{religion.split()[0]} does not block assimilation")
    looks = {t for body in re.findall(r"tags = \{([^}]*)\}", cultures) for t in body.split()}
    vanilla = " ".join(f.read_text(encoding="utf-8-sig") for f in (GAME_DIR / common / "cultures").glob("*.txt"))
    errors += [f"unknown look {x}" for x in looks if x not in vanilla]
    texts = {lang: set(re.findall(r"^ ([\w.]+):", " ".join(f"\n{f.read_text(encoding='utf-8-sig')}" for f in (
        target / "main_menu/localization" / lang).glob("*.yml")), re.M)) for lang in ["english", "russian"]}
    if texts["english"] != texts["russian"]:
        errors.append(f"texts in one language only: {sorted(texts['english'] ^ texts['russian'])[:5]}")
    wanted = {k for x in ["cultures", "religions", "gods", "religion_groups", "languages"] for k in ours.get(x, [])}
    wanted |= set(re.findall(r"fu_(?:name|dynasty)_\w+", script(target, f"{common}/languages/fu_languages.txt")))
    errors += [f"no text for {k}" for k in sorted(wanted - texts["english"])]
    return errors


def check_setup(name, seed):
    """Every country of the generator has land, a capital, people and a government in the build."""
    target = builder.build(name, seed=seed)
    world, countries = simworld.load(seed)
    folder = "main_menu/setup/fu_sim"
    text = script(target, f"{folder}/10_countries.txt")
    made = {m[1]: m[2] for m in re.finditer(r"^\t\t(\w+) = \{(.*?)^\t\t\}", text, re.M | re.S)}
    defined = set(top_keys(script(target, "in_game/setup/countries/fu_countries.txt")))
    pops = {m[1]: re.findall(r"type = (\w+) size = ([\d.]+) culture = fu_(\w+) religion = fu_(\w+)", m[2]) for m in
            re.finditer(r"^\t(\w+) = \{(.*?)^\t\}", script(target, f"{folder}/06_pops.txt"), re.M | re.S)}
    races = content.load("races")["races"]
    faiths = {f["id"]: f["kind"] for f in world["faiths"]} | dict.fromkeys(content.load("outcasts")["faiths"], "active")
    land, people, errors = mapdata.locations(), 0, []
    areas = {p["area"] for p in land.values()}
    if set(made) != {c["tag"] for c in countries} or defined != set(made):
        errors.append("the build and the generator have different countries")
    for c in countries:
        body, own = made.get(c["tag"], ""), pops.get(c["location"], [])
        for part in [f"own_control_core = {{ {c['location']} }}", f"capital = {c['location']}", "ruler = random"]:
            if part not in body:
                errors.append(f"{c['tag']}: no '{part}'")
        included = re.search(r'include = "(\w+)"', body)
        template = target / f"main_menu/setup/templates/{included and included[1]}.txt"
        if not template.exists() or f"type = {c['government']}\n" not in template.read_text(encoding="utf-8-sig"):
            errors.append(f"{c['tag']}: no template for a {c['government']}")
        seen = set(re.search(r"discovered_areas = \{([^}]*)\}", body)[1].split())
        if land[c["location"]]["area"] not in seen or seen - areas:
            errors.append(f"{c['tag']}: wrong discovered areas")
        if any(r not in races or faiths.get(f) != "active" for _, _, r, f in own):
            errors.append(f"{c['tag']}: people of an unknown race or of a dormant faith")
        size = sum(float(n) for _, n, _, _ in own)
        if size < 5 or not any((r, f) == (c["race"], c["faith"]) for _, _, r, f in own):
            errors.append(f"{c['tag']}: {size:.1f} thousand people, or none of its own race and faith")
        people += size
    if set(pops) != {c["location"] for c in countries}:
        errors.append("people in locations without a country")
    wild = script(target, "in_game/map_data/location_templates.txt")
    foreign = [x for x in re.findall(r"\b(?:culture|religion) = (\w+)", wild) if not x.startswith("fu_")]
    if foreign:
        errors.append(f"wild people of vanilla races or faiths: {sorted(set(foreign))[:5]}")
    bookmark = script(target, "main_menu/common/bookmarks/00_bookmarks.txt")
    if "start_date = 1.1.1" not in bookmark or folder.removeprefix("main_menu/") not in bookmark:
        errors.append("the bookmark does not lead to this world")
    found = script(target, f"{folder}/03_markets.txt").count("add_market")
    if not 40 <= found <= 100:
        errors.append(f"{found} markets")
    return errors, f"{len(made)} countries, {people / 1000:.1f} million people, {found} markets"


def records(target, rel, depth):
    """{key: body} of the blocks at this depth of a setup file."""
    tabs = "\t" * depth
    return {m[1]: m[2] or m[3] for m in re.finditer(
        rf"^{tabs}(\w+) = \{{(?: ([^\n]*) \}}$|\n(.*?)^{tabs}\}})", script(target, rel), re.M | re.S)}


def check_play(name, seed):
    """The setup of the build holds everything of worlds/<seed>/export/world.json, and nothing it refers to is missing."""
    data, target, errors = export.load(seed), builder.build(name, seed=seed), []
    folder = playworld.setup_folder(seed)

    def need(ok, what):
        if not ok:
            errors.append(what)

    made = records(target, f"{folder}/10_countries.txt", 2)
    need(set(made) == set(data["countries"]) == set(top_keys(script(target, "in_game/setup/countries/fu_countries.txt")))
         - {"DUMMY", "PIR", "MER"}, "the build and the export have different countries")
    people = records(target, f"{folder}/05_characters.txt", 1)
    houses = records(target, f"{folder}/04_dynasties.txt", 1)
    need(set(people) == set(data["characters"]) and set(houses) == set(data["dynasties"]), "different persons or dynasties")
    owner = {}
    for tag, body in made.items():
        for locs in re.findall(r"own_control_\w+ = \{ ([^}]*) \}", body):
            for loc in locs.split():
                need(loc not in owner, f"{loc} has two owners")
                owner[loc] = tag
        need(owner.get(re.search(r"\bcapital = (\w+)", body)[1]) == tag, f"{tag}: the capital is not its own")
        for part in ["government = {", "ruler_term = {", "discovered_"]:
            need(part in body, f"{tag}: no '{part}'")
        for who in re.findall(r"(?:ruler|heir|consort|active_regent|character) = (\w+)", body):
            need(who in people, f"{tag}: unknown person {who}")
        need(set(re.findall(r"^\t\t\tdynasty = (\w+)", body, re.M)) <= set(houses), f"{tag}: unknown dynasty")
    need(owner == {k: v["owner"] for k, v in data["locations"].items() if "owner" in v}, "other owners than in the export")
    size = Counter()
    for loc, body in records(target, f"{folder}/06_pops.txt", 1).items():
        for n, race, faith in re.findall(r"size = ([\d.]+) culture = fu_(\w+) religion = fu_(\w+)", body):
            size[race, faith] += float(n)
    then = Counter()
    for v in data["locations"].values():
        for _, n, race, faith, _ in v["pops"]:
            then[race, faith] += n
    need(set(size) == set(then) and all(abs(size[k] - then[k]) < 0.01 * then[k] + 0.01 for k in then), "other people")
    asleep = {m[1] for m in re.finditer(r"^fu_(\w+) = \{(?:(?!^\}).)*?enable = ", script(
        target, "in_game/common/religions/fu_religions.txt"), re.M | re.S)}
    need(not {f for _, f in size} & asleep, f"believers of faiths that sleep: {sorted({f for _, f in size} & asleep)}")
    text = script(target, "in_game/map_data/location_templates.txt")
    for loc, good in re.findall(r"^(\w+)\s*=\s*\{[^}]*?raw_material = (\w+)", text, re.M):
        need(data["locations"].get(loc, {}).get("good", good) == good, f"{loc}: {good} is not its raw good")
    foreign = {x for x in re.findall(r"\b(?:culture|religion) = (\w+)", text) if not x.startswith("fu_")}
    need(not foreign, f"vanilla races or faiths: {sorted(foreign)[:5]}")
    wars = script(target, f"{folder}/16_wars.txt")
    need(wars.count("truce = {") == len(data["wars"]) and "war = {" not in wars, "a war that was going on has no truce")
    for rel, words in [("12_diplomacy", r"(?:first|second) = (\w+)"), ("16_wars", r"(?:attacker|defender) = (\w+)"),
                       ("07_cities_and_buildings", r"\btag = (\w+)"), ("05_characters", r"\btag = (\w+)")]:
        need(set(re.findall(words, script(target, f"{folder}/{rel}.txt"))) <= set(made), f"{rel}: unknown countries")
    bookmark = script(target, "main_menu/common/bookmarks/00_bookmarks.txt")
    settings = content.load("play")
    need(f"start_date = {settings['start']}" in bookmark and folder.removeprefix("main_menu/") in bookmark,
         "the bookmark does not lead to this world")
    present = {f.stem for f in (target / folder).glob("*.txt")}
    wanted = {"02_core", "03_markets", "04_dynasties", "05_characters", "06_pops", "07_cities_and_buildings",
              "08_institutions", "09_roads", "10_countries", "12_diplomacy", "14_development", "16_wars"}
    need(wanted <= present, f"no files {sorted(wanted - present)}")
    return errors, (f"{len(made)} countries, {len(owner)} owned locations, {sum(size.values()) / 1000:.1f} million people, "
                    f"{len(people)} persons, {len(data['wars'])} truces")


def check_names(seed):
    data = export.load(seed)
    return placenames.check(data, *placenames.make(data))


def check_chronicle(seed):
    data = export.load(seed)
    return chronicle.check(data, chronicle.make(data, *placenames.make(data)))


def check_m0():
    """tests/M0.md must answer all ten questions, and SPEC.md must refer to it."""
    path = ROOT / "tests" / "M0.md"
    if not path.exists():
        return ["tests/M0.md does not exist"], str(path)
    text = path.read_text(encoding="utf-8")
    errors = []
    blocks = dict(re.findall(r"^## Q(\d+)\.[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S))
    for n in map(str, range(1, 11)):
        body = blocks.get(n, "")
        for part in ["Answer", "Evidence", "Consequence"]:
            m = re.search(rf"^\*\*{part}:\*\* *(\S.*)$", body, re.M)
            if not m or re.search(r"\bTBD\b|\bTODO\b", m[1]):
                errors.append(f"Q{n}: no '{part}'")
    if "tests/M0.md" not in (ROOT / "SPEC.md").read_text(encoding="utf-8"):
        errors.append("SPEC.md does not refer to tests/M0.md")
    return errors, str(path)


def check_seeds(count):
    """Worlds 1 to count pass every check, and together they use every aspect."""
    errors, unseen = [], set(content.aspects())
    for seed in range(1, count + 1):
        try:
            world = worldgen.make_world(seed)
            errors += [f"seed {seed}: {e}" for e in checks.check_world(world)]
        except Exception as e:                     # one broken seed must not hide the others
            errors.append(f"seed {seed}: {type(e).__name__}: {e}")
            continue
        unseen -= {a for g in world["gods"] for a in g["aspects"]}
    errors += [f"aspect {a} never appears" for a in sorted(unseen)]
    return errors, f"{count} worlds, {len(content.aspects()) - len(unseen)} of {len(content.aspects())} aspects seen"


def check_spawns(seed):
    world = worldgen.make_world(seed)
    countries = spawns.make_countries(world)
    land = {c["tag"]: mapdata.locations()[c["location"]] for c in countries}
    return (checks.check_countries(world, countries),
            f"{len(countries)} countries, " + ", ".join(
                f"{k} {n}" for k, n in Counter(p["continent"] for p in land.values()).most_common()))


def run_errors(name):
    """What is wrong with a finished run, and its summary."""
    file = RESULTS / name / "summary.json"
    if not file.exists():
        return [f"{name}: no such run"], {}
    summary = json.loads(file.read_text(encoding="utf-8"))
    errors = [] if summary["state"] == "exited" else [f"{name}: the game {summary['state']}"]
    errors += [f"{name}: no save"] if not list((RESULTS / name).glob("*.eu5")) else []
    return errors + [f"{name}: {n} x {what}" for what, n in errorlog.own(name).items()], summary


def check_errorlog():
    """The game started after each category of vanilla content was removed (tools/removal.py)."""
    errors, counts = [], []
    for name, categories in removal.steps():
        found, summary = run_errors(name)
        errors += found
        if summary:
            if summary.get("stamp") != vanilla.generate(categories)["stamp"]:
                errors.append(f"{name}: the rules of removal have changed since this run; run tools/removal.py")
            counts.append(f"{categories[-1]} {sum(sum(c.values()) for c in errorlog.group(name).values())}")
    return errors, "game messages after each removal: " + ", ".join(counts)


def check_run(name, until):
    """A long run reached the given year without a crash or an error of ours."""
    errors, summary = run_errors(name)
    saves = sorted((RESULTS / name).glob("*.eu5"), key=lambda f: f.stat().st_mtime)
    if not saves:
        return errors, name
    world = World(saves[-1])
    if int(world.date.split(".")[0]) < until:
        errors.append(f"{name}: the last save is of {world.date}")
    errors += [f"{name}: not ours: {k}" for k in [*world.cultures.values(), *world.religions.values()]
               if not k.startswith("fu_")]
    return errors, (f"{world.date}, {len(world.owned())} countries, "
                    f"{sum(p.get('size', 0) for p in world.pops.values()) / 1000:.1f} million people, "
                    f"{summary.get('total_s')} s")


def check_goods(seed, name):
    """The build and the saves of a run have the goods of tools/raw_goods.py, and no populated region starved."""
    target, wanted = builder.build("fu_sim", seed=seed), raw_goods.of_world(seed)
    text = script(target, "in_game/map_data/location_templates.txt")
    built = dict(re.findall(r"^(\w+)\s*=\s*\{[^}\n]*\braw_material = (\w+)", text, re.M))
    errors, _ = run_errors(name)
    wrong = [k for k, g in wanted.items() if built.get(k) != g]
    errors += [f"{len(wrong)} locations of the build have another good: {wrong[:5]}"] if wrong else []
    if not history.saves(name):
        return errors, name
    first, last = history.ends(name)
    for world in (first, last):
        found = world.goods()
        wrong = [k for k, g in wanted.items() if found.get(k) != g]
        if len(wrong) > len(wanted) / 1000:             # events of the game change a few
            errors.append(f"{world.date}: {len(wrong)} locations have another good: {wrong[:5]}")
    before, after = history.people_by_region(first), history.people_by_region(last)
    change = {r: after.get(r, 0) / n for r, n in before.items() if n >= 100}
    errors += [f"{r}: only {v:.0%} of the people are left" for r, v in change.items() if v < 0.5]
    worst = sorted(change, key=change.get)[:3]
    return errors, (f"{len(wanted)} locations, {len(set(wanted.values()))} goods, {first.date} to {last.date}, "
                    "slowest regions: " + ", ".join(f"{r} {change[r]:.0%}" for r in worst))


def with_errors(name, found):
    """A check of a run, together with what is wrong with the run itself."""
    return run_errors(name)[0] + found[0], found[1]


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("name", choices=builder.BUILDS)
    sub.add_parser("m0")
    data = {"aspects": checks.check_aspects, "spheres": checks.check_spheres, "races": checks.check_races}
    d = sub.add_parser("data")
    d.add_argument("name", choices=data)
    s = sub.add_parser("seeds")
    s.add_argument("--count", type=int, default=1000)
    sub.add_parser("map")
    sp = sub.add_parser("spawns")
    sp.add_argument("--seed", type=int, required=True)
    st = sub.add_parser("setup")
    st.add_argument("name", choices=builder.WORLDS)
    st.add_argument("--seed", type=int, default=1)
    for cmd in ["names", "chronicle"]:
        sub.add_parser(cmd).add_argument("--seed", type=int, default=1)
    sub.add_parser("errorlog")
    g = sub.add_parser("goods")
    g.add_argument("--seed", type=int, default=1)
    g.add_argument("--name", default="goods", help="run of fu_sim in .run/results")
    r = sub.add_parser("run")
    r.add_argument("--until", type=int, required=True, help="year that the run had to reach")
    r.add_argument("--name", default="ten_years", help="run in .run/results")
    ev = sub.add_parser("events")
    ev.add_argument("types", nargs="+", choices=history.eventlog.TYPES)
    ev.add_argument("--name", default=history.QUICK, help="run in .run/results")
    for cmd, run in [("tech", history.TRIAL), ("outcasts", history.QUICK)]:
        sub.add_parser(cmd).add_argument("--name", default=run)
    ac = sub.add_parser("accept")
    ac.add_argument("--trend", action="store_true", help="judge a run of a century by where it is heading")
    ac.add_argument("--seed", type=int, default=1)
    ac.add_argument("--name", help="run in .run/results")
    a = p.parse_args(argv)
    errors, summary = {"build": lambda: check_build(a.name), "m0": check_m0, "data": lambda: data[a.name](),
                       "seeds": lambda: check_seeds(a.count), "map": checks.check_map,
                       "spawns": lambda: check_spawns(a.seed), "names": lambda: check_names(a.seed),
                       "chronicle": lambda: check_chronicle(a.seed),
                       "setup": lambda: (check_play if a.name == "fu_play" else check_setup)(a.name, a.seed),
                       "goods": lambda: check_goods(a.seed, a.name),
                       "errorlog": check_errorlog, "run": lambda: check_run(a.name, a.until),
                       "events": lambda: with_errors(a.name, history.check_events(a.name, a.types)),
                       "tech": lambda: history.check_tech(a.name),
                       "outcasts": lambda: history.check_outcasts(a.name),
                       "accept": lambda: with_errors(a.name or history.TRIAL, history.check_trend(a.name or history.TRIAL))
                       if a.trend else history.check_world(a.name or f"world_{a.seed}")}[a.cmd]()
    for e in errors:
        print("FAIL", e)
    print("FAILED" if errors else "OK", summary)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
