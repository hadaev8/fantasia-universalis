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
from concurrent.futures import ProcessPoolExecutor
from collections import Counter

import build as builder
import checks
import chronicle
import content
import errorlog
import export
import godcheck
import history
import kinds
import mapdata
import peoples
import placenames
import playworld
import places
import raw_goods
import removal
import simscript
import simworld
import spawns
import vanilla
import worldgen
import worldfiles
import worldnames
from paths import GAME_DIR, RESULTS, ROOT
from worldread import World, entries, order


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
        text = script(target, f.relative_to(target))
        keys = top_keys(text)
        if folder == "languages":
            keys.extend(re.findall(r"^\t\t(\w+_dialect) = \{", text, re.M))
        ours.setdefault(folder, []).extend(keys)
        if folder != "on_action":                       # vanilla hooks are extended under their own names
            errors += [f"{folder}: key {k} does not begin with fu_" for k in keys if not k.startswith("fu_")
                       and not (folder == "government_types" and k.startswith("INJECT:"))]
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
    for root in (GAME_DIR, target):
        for f in (root / "main_menu/common/modifier_type_definitions").glob("*.txt"):
            known.update(re.findall(r"^(\w+)\s*=", f.read_text(encoding="utf-8-sig"), re.M))
    for text in [cultures, religions]:
        for body in re.findall(r"_modifier = \{([^}]*)\}", text):
            errors += [f"unknown modifier {m}" for m in re.findall(r"(\w+) =", body) if m not in known]
    for religion in re.findall(r"^\w+ = \{.*?^\}", religions, re.M | re.S):
        godless = religion.split()[0].removeprefix("fu_") in content.load("outcasts")["faiths"]
        speed = content.load("peoples")["assimilation"]["never" if godless else "faiths"]
        if f"global_pop_assimilation_speed_modifier = {speed}\n" not in religion:      # SPEC 3.2
            errors.append(f"{religion.split()[0]} has another speed of assimilation than {speed}")
    looks = {t for body in re.findall(r"tags = \{([^}]*)\}", cultures) for t in body.split()}
    vanilla = " ".join(f.read_text(encoding="utf-8-sig") for f in (GAME_DIR / common / "cultures").glob("*.txt"))
    errors += [f"unknown look {x}" for x in looks if x not in vanilla]
    grammar = {target / worldnames.FORMS, target / worldnames.RANK_FORMS}
    texts = {lang: set(re.findall(r"^ ([\w.]+):", " ".join(f"\n{f.read_text(encoding='utf-8-sig')}" for f in (
        target / "main_menu/localization" / lang).glob("fu_*.yml") if f not in grammar), re.M))
             for lang in ["english", "russian"]}
    if texts["english"] != texts["russian"]:
        errors.append(f"texts in one language only: {sorted(texts['english'] ^ texts['russian'])[:5]}")
    wanted = {k for x in ["cultures", "religions", "gods", "religion_groups", "languages"] for k in ours.get(x, [])}
    wanted |= {f"{k}_ADJ" for x in ["religions", "religion_groups"] for k in ours.get(x, [])}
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
        if any(peoples.race_of(r) not in races or faiths.get(f) != "active" for _, _, r, f in own):
            errors.append(f"{c['tag']}: people of an unknown race or of a dormant faith")
        size = sum(float(n) for _, n, _, _ in own)
        if size < 5 or not any((peoples.race_of(r), f) == (c["race"], c["faith"]) for _, _, r, f in own):
            errors.append(f"{c['tag']}: {size:.1f} thousand people, or none of its own race and faith")
        people += size
    homes = {c["location"] for c in countries}
    if not homes <= set(pops) or any(kind != "tribesmen" for loc in set(pops) - homes for kind, *_ in pops[loc]):
        errors.append("a country without people, or people of nobody who are not tribesmen")
    wild = script(target, "in_game/map_data/location_templates.txt")
    foreign = [x for x in re.findall(r"\b(?:culture|religion) = (\w+)", wild) if not x.startswith("fu_")]
    if foreign:
        errors.append(f"wild people of vanilla races or faiths: {sorted(set(foreign))[:5]}")
    bookmark = script(target, "main_menu/common/bookmarks/00_bookmarks.txt")
    if f"start_date = {simscript.calendar()[0]}.1.1" not in bookmark or folder.removeprefix("main_menu/") not in bookmark:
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
    need(set(made) == set(data["countries"]) | set(data["others"]) == set(top_keys(script(target, "in_game/setup/countries/fu_countries.txt")))
         - {"DUMMY", "PIR", "MER"}, "the build and the export have different countries")
    people = records(target, f"{folder}/05_characters.txt", 1)
    houses = records(target, f"{folder}/04_dynasties.txt", 1)
    need(set(people) == set(data["characters"]) and set(houses) == set(data["dynasties"]), "different persons or dynasties")
    owner = {}
    for tag, body in made.items():
        if tag in data["others"]:                                   # looked at by check_kinds
            continue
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
        for _, n, race, faith, _, slot in v["pops"]:
            then[f"{race}_{slot}", faith] += n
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


def check_kinds(seed, name=None):
    """The countries that do not live by land, the tribes and the slaves (PLAN 5.9). name: a run of fu_play; then also what
    became of them until its last save."""
    data, target, errors, s = export.load(seed), builder.build("fu_play", seed=seed), [], content.load("kinds")

    def need(ok, what):
        if not ok:
            errors.append(what)

    views, folder, others, land = kinds.views(seed), playworld.setup_folder(seed), data["others"], data["locations"]
    made = records(target, f"{folder}/10_countries.txt", 2)
    number = Counter(o["kind"] for o in others.values())
    towns = any(v["rank"] != "rural_settlement" for v in land.values())
    for kind in ("pop", "league", "order", *(["bank"] if towns else [])):
        need(number[kind], f"no country of the kind {kind}")
    script_kind = {"pop": "pop", "army": "army"}
    seen, reforms = {}, script(target, "in_game/common/government_reforms/fu_kinds.txt")
    for tag, o in others.items():
        body = made.get(tag, "")
        need(re.search(r"^\t\t\ttype = (\w+)", body, re.M)[1] == script_kind.get(o["kind"], "building"), f"{tag}: another kind")
        need(o["capital"] in land and ("own_control" in body) == bool(o.get("land")), f"{tag}: other land than it should have, or no capital")
        need(all("owner" not in land[k] for k in o.get("land", [])), f"{tag}: camps on the land of others")
        for k in o.get("places", []):
            need("owner" not in land[k] and k not in seen, f"{tag}: {k} belongs to somebody")
            seen[k] = tag
        for k in o.get("houses", []):
            need("owner" in land[k], f"{tag}: a house in {k}, which has no owner")
        need(not (o["reform"] or "").startswith("fu_") or f"\n{o['reform']} = {{" in "\n" + reforms, f"{tag}: no reform {o['reform']}")
    sizes, free = Counter(), Counter()
    for v in land.values():
        for kind, n, race, faith, _, slot in v["pops"]:
            sizes[kind] += n
            if "owner" not in v:
                free[kind] += n
    for tag, c in data["countries"].items():
        if c["government"]["type"] == "tribe":
            need(c["government"]["heir_selection"] in ("tribal_oldest_male", "fu_clan_mothers"), f"{tag}: a tribe with {c['government']['heir_selection']}")
    owner_faith = {t: c["faith"] for t, c in data["countries"].items()}
    before = Counter()
    for v in export.history_end(seed)["locations"].values():
        before[v.get("owner")] += sum(p[1] for p in v["pops"] if p[0] == "slaves")
    after = Counter()
    for v in land.values():
        after[v.get("owner")] += sum(p[1] for p in v["pops"] if p[0] == "slaves")
    for t, f in owner_faith.items():
        need(not views.get(f, {}).get("slavery_blocked") or after[t] <= before[t] + 1e-6, f"{t}: new slaves although its gods forbid it")
    share = {k: n / sum(sizes.values()) for k, n in sizes.items()}
    need(0.05 <= share.get("tribesmen", 0) <= 0.3 and 0 < share.get("slaves", 0) <= 0.15,
         f"tribesmen {share.get('tribesmen', 0):.1%}, slaves {share.get('slaves', 0):.1%}")
    cultures = script(target, "in_game/common/cultures/fu_cultures.txt")
    need(cultures.count("auto_slave_raid = yes") == len(data["slavers"]), "another number of peoples that take slaves")
    texts = script(target, "main_menu/localization/russian/fu_countries_l_russian.yml")
    need(all(f" {t}: " in texts and f" {t}_ADJ: " in texts for t in others), "countries without a name")
    facts = (", ".join(f"{k} {n}" for k, n in sorted(number.items())) + f"; hordes that live by their army {sum('kind' in c for c in data['countries'].values())}"
             f", tribes {sum(c['government']['type'] == 'tribe' for c in data['countries'].values())}, tribesmen {share.get('tribesmen', 0):.1%}, "
             f"slaves {share.get('slaves', 0):.1%}, {len(data['slavers'])} peoples that take slaves")
    if name:
        found, more = kinds_in(data, name)
        errors, facts = errors + found, f"{facts}; {more}"
    return errors, facts


def living_of(save):
    """(date, {tag: (type, what a country of this type lives by, gold)}) of a save"""
    world = World(save)
    houses, land, out = Counter(b.get("owner") for b in entries(world.save["building_manager"]).values() if b.get("level")), world.owned(), {}
    for i, tag in world.tags.items():
        c = world.countries[i]
        if c.get("country_type") == "Real":
            has = {"pop": c.get("last_months_population", 0) if c.get("type") == "pop" else 0, "building": houses[i],
                   "army": len(c.get("owned_subunits") or []) + len(land.get(i, []))}
            out[str(tag)] = (c.get("type"), has.get(c.get("type"), len(land.get(i, []))), c["currency_data"].get("gold", 0))
    return world.date, out


def kinds_in(data, name):
    """What became of the countries of check_kinds in a run of fu_play: most have to exist, and not to stand idle."""
    saves = sorted((RESULTS / name).glob("scheduled_save*.eu5"), key=export.date_of)
    groups = {}
    for tag, o in data["others"].items():
        groups.setdefault(o["kind"], []).append(tag)
    groups["horde"] = [t for t, c in data["countries"].items() if c.get("kind") == "army"]

    with ProcessPoolExecutor(2) as two:
        (from_day, then), (to_day, now) = two.map(living_of, (saves[0], saves[-1]))
    errors, facts = [], []
    for kind, tags in groups.items():
        alive = [t for t in tags if t in now and now[t][1] > 0]
        moved = [t for t in alive if t in then and now[t][1] != then[t][1]]
        middle = lambda x: sorted(x)[len(x) // 2] if x else 0
        facts.append(f"{kind} {len(alive)} of {len(tags)} exist, {len(moved)} changed, median {middle([then[t][1] for t in tags if t in then]):g} -> "
                     f"{middle([now[t][1] for t in alive]):g}, gold {middle([now[t][2] for t in alive]):.0f}")
        if len(alive) <= len(tags) / 2:
            errors.append(f"{kind}: only {len(alive)} of {len(tags)} are left")
        if kind != "pop" and len(moved) <= len(alive) / 2:          # societies only hold the place of people on empty land
            errors.append(f"{kind}: {len(alive) - len(moved)} of {len(alive)} did nothing")
    return errors, f"{from_day} to {to_day}: " + "; ".join(facts)


def check_names(seed):
    errors = checks.check_state_words()
    if errors:
        return errors, "invalid state words"
    data = export.load(seed)
    places, tags = placenames.make(data)
    (wrong, towns), (false, countries) = placenames.check(data, places, tags), worldnames.check(data, places)
    world = simworld.load(seed)[0]
    files = worldfiles.faith_files(world, data["awake"], worldnames.faith_names(worldnames.make(data, places)))
    errors = checks.check_faith_names(world, files)
    return wrong + false + errors, f"{towns}; {countries}; {len(world['pantheons'])} pantheons and godless teachings"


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
    if order(world.date)[0] < until:
        errors.append(f"{name}: the last save is of {world.date}")
    errors += [f"{name}: not ours: {k}" for k in [*world.cultures.values(), *world.religions.values()]
               if not k.startswith("fu_")]
    return errors, (f"{world.date}, {len(world.owned())} countries, "
                    f"{sum(p.get('size', 0) for p in world.pops.values()) / 1000:.1f} million people, "
                    f"{summary.get('total_s')} s")


def buildings(world):
    """{building type: Counter of the raw goods where it stands}, in levels"""
    out = {}
    for b in entries(world.save["building_manager"]).values():
        if "type" in b:
            place = world.locations.get(str(b["location"]), world.locations.get(b["location"], {}))
            out.setdefault(b["type"], Counter())[place.get("raw_material")] += b.get("level", 1)
    return out


def check_special(seed, first, last):
    """Our own goods and the anomalies are there and somebody lives with them. Countries build little in their first
    centuries, so whether our buildings stand and work is seen in the run of the test build, which starts with one of each."""
    goods, marked, land = raw_goods.of_world(seed), raw_goods.anomalies_of(seed), mapdata.locations()
    errors, count = [], Counter(goods.values())
    errors += [] if 1 <= len(marked) <= 2 else [f"{len(marked)} anomalies"]
    owned = {last.keys[int(i) - 1] for locs in last.owned().values() for i in locs}
    homes = {first.keys[int(i) - 1] for locs in first.owned().values() for i in locs}
    text = last.save.raw("locations")
    for loc in marked:
        errors += [f"{loc}: {goods[loc]} in {land[loc]['climate']}"] if goods[loc] != "rice" else []
        errors += [] if homes & set(spawns.around(loc, spawns.NEAR + 1)) else [f"{loc}: no country starts nearby"]
    found = len(re.findall(r"\bfu_winter_rice\b", text))
    errors += [f"the modifier is in {found} locations of {len(marked)}"] if found != len(marked) else []
    ours = {k: g for k, g in goods.items() if g.startswith("fu_")}
    errors += [f"nobody owns a location with {g}" for g in sorted(set(ours.values()))
               if not any(k in owned for k in ours if ours[k] == g)]
    errors += [f"{k} is still free" for k in marked if k not in owned]
    works, built = set(), {}
    for world in map(history.World, history.saves("quick")):        # disasters may take the place before the run ends
        built |= {k: built.get(k, Counter()) | v for k, v in buildings(world).items()}
        works |= {b["type"] for b in entries(world.save["building_manager"]).values() if "type" in b
                  if any(isinstance(v, dict) and "missing" in v and v.get("input", 1) for v in b.values())}
    stands = {k: sum(built.get(f"fu_{k}", {}).values()) for k in content.load("goods")["buildings"]}
    errors += [f"{k} does not stand in the run quick" for k, n in stands.items() if not n]
    errors += [f"{k} has no input in the run quick" for k, n in stands.items() if n and f"fu_{k}" not in works]
    wrong = set(built.get("fu_mammoth_hunting_grounds", {})) - {"fu_mammoths"}
    errors += [f"mammoths are hunted where there are none: {wrong}"] if wrong else []
    return errors, ", ".join([
        *(f"{g} {count[g]} ({sum(k in owned for k in ours if ours[k] == g)} owned)" for g in sorted(set(ours.values()))),
        "winter rice in " + " and ".join(f"{k} ({'owned' if k in owned else 'free'})" for k in marked),
        *(f"{k} {n}" for k, n in stands.items())])


def check_goods(seed, name, special=False):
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
    if special:
        more, facts = check_special(seed, first, last)
        return errors + more, facts
    return errors, (f"{len(wanted)} locations, {len(set(wanted.values()))} goods, {first.date} to {last.date}, "
                    "slowest regions: " + ", ".join(f"{r} {change[r]:.0%}" for r in worst))


def joined(*checks):
    return [e for errors, _ in checks for e in errors], "; ".join(text for _, text in checks)


def check_places(seed, name="quick"):
    """Every unique place and deposit is in the saves of a run, with its modifier; the texts are in the build."""
    wanted = Counter(k for keys in places.of_locations(seed).values() for k in keys)
    made, _ = places.of_world(seed)
    errors, _ = run_errors(name)
    text = history.ends(name)[1].save.raw("locations")
    found = Counter(re.findall(r"\bfu_(?:place|near|deposit)_\w+", text))
    errors += [f"{k}: in {found[k]} locations of {n}" for k, n in wanted.items() if found[k] != n]
    errors += [f"{k} is missing" for k in content.load("places")["places"] if k not in made]
    more, goods = history.deposit_output(history.ends(name)[1])
    bonuses = [d["bonus"] for d in content.load("places")["deposits"]]
    errors += [f"deposit {k}: a worker brings only {v:.2f} times as much" for k, v in more.items() if v < 1 + bonuses[k] / 2]
    return errors, (f"{len(made)} unique places, {sum(n for k, n in wanted.items() if 'deposit' in k)} rich deposits; output of a worker: "
                    + ", ".join(f"+{bonuses[k]:.0%} gives {v:.2f}" for k, v in sorted(more.items())) + f"; seen with {goods} goods")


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
    ki = sub.add_parser("kinds")
    ki.add_argument("--seed", type=int, default=1)
    ki.add_argument("--name", help="run of fu_play in .run/results: also what became of them")
    sub.add_parser("errorlog")
    g = sub.add_parser("goods")
    g.add_argument("--seed", type=int, default=1)
    g.add_argument("--name", default="goods", help="run of fu_sim in .run/results")
    g.add_argument("--special", action="store_true", help="look at our own goods and the anomalies")
    pl = sub.add_parser("places")
    pl.add_argument("--seed", type=int, default=1)
    pl.add_argument("--name", default="quick", help="run of fu_sim or fu_quick in .run/results")
    r = sub.add_parser("run")
    r.add_argument("--until", type=int, required=True, help="year that the run had to reach")
    r.add_argument("--name", default="ten_years", help="run in .run/results")
    ev = sub.add_parser("events")
    ev.add_argument("types", nargs="*", metavar="TYPE", help=", ".join(history.eventlog.TYPES))
    ev.add_argument("--name", help=f"run in .run/results ({history.QUICK}; with --spheres a run of fu_play and fu_trial_events)")
    ev.add_argument("--spheres", action="store_true", help="the events of the spheres instead: the table, and what every option did")
    ev.add_argument("--seed", type=int, default=1, help="of the world that the run was made from")
    for cmd, run in [("tech", history.TRIAL), ("outcasts", history.QUICK), ("peoples", history.TRIAL)]:
        sub.add_parser(cmd).add_argument("--name", default=run)
    for cmd in ["pools", "favour", "modifiers", "whims"]:            # milestone M6: a run of fu_play
        x = sub.add_parser(cmd)
        x.add_argument("--name", default={"favour": "ai", "whims": "whims"}.get(cmd, godcheck.RUN), help="run in .run/results; favour needs one without a trial layer")
        x.add_argument("--seed", type=int, default=1)
        if cmd == "modifiers":
            x.add_argument("--religion", action="store_true", required=True)
    sub.add_parser("requests").add_argument("--name", default="miracles")
    mi = sub.add_parser("miracles")
    mi.add_argument("--name", help="run in .run/results: miracles, or mighty for the mighty ones")
    mi.add_argument("--seed", type=int, default=1, help="the miracles that a god of this world grants")
    mi.add_argument("--first", action="store_true", help="the two common ones and the one of Dreams")
    mi.add_argument("--aspects", action="store_true", help="those of the aspects that no god of the world has")
    mi.add_argument("--mighty", action="store_true", help="the mighty miracles and the reach, on a run of fu_play and fu_trial_mighty")
    si = sub.add_parser("sites")
    si.add_argument("--name", default="sites", help="a run of fu_play and fu_trial_sites")
    si.add_argument("--seed", type=int, default=1)
    sub.add_parser("ai")
    sub.add_parser("pantheons")
    sub.add_parser("necromancers")
    sub.add_parser("balance").add_argument("--years", type=int, default=100)
    sub.add_parser("customs")
    sub.add_parser("tastes")
    sub.add_parser("vampires")
    sub.add_parser("crisis").add_argument("--phases", default="1-4")
    sub.add_parser("gods").add_argument("--seed", type=int, default=1)
    sub.add_parser("casting").add_argument("--name", default="casting", help="a run of fu_play and fu_trial_casting")
    sub.add_parser("demands").add_argument("--name", default="demands", help="a run of fu_play and fu_trial_demands")
    deeds = sub.add_parser("deeds")
    deeds.add_argument("--name", default="deeds", help="a run of fu_play and fu_trial_deeds")
    deeds.add_argument("--seed", type=int, default=1)
    sub.add_parser("weather").add_argument("--name", default="weather", help="a run of fu_play and fu_trial_weather")
    ac = sub.add_parser("accept")
    ac.add_argument("--trend", action="store_true", help="judge a run of a century by where it is heading")
    ac.add_argument("--seed", type=int, default=1)
    ac.add_argument("--name", help="run in .run/results")
    a = p.parse_args(argv)
    errors, summary = {"build": lambda: check_build(a.name), "m0": check_m0, "data": lambda: data[a.name](),
                       "seeds": lambda: check_seeds(a.count), "map": checks.check_map,
                       "spawns": lambda: check_spawns(a.seed), "names": lambda: check_names(a.seed),
                       "chronicle": lambda: check_chronicle(a.seed), "kinds": lambda: check_kinds(a.seed, a.name),
                       "setup": lambda: (check_play if a.name == "fu_play" else check_setup)(a.name, a.seed),
                       "goods": lambda: check_goods(a.seed, a.name, a.special),
                       "places": lambda: check_places(a.seed, a.name),
                       "errorlog": check_errorlog, "run": lambda: check_run(a.name, a.until),
                       "events": lambda: (godcheck.with_run(a.name or "events", godcheck.check_events(a.name or "events", True)) if a.spheres
                                          else with_errors(a.name or history.QUICK, history.check_events(a.name or history.QUICK, a.types, a.seed))),
                       "pools": lambda: godcheck.with_run(a.name, godcheck.check_pools(a.name, a.seed)),
                       "favour": lambda: godcheck.with_run(a.name, godcheck.check_favour(a.name, a.seed)),
                       "whims": lambda: godcheck.with_run(a.name, godcheck.check_whims(a.name, a.seed)),
                       "requests": lambda: godcheck.with_run(a.name, godcheck.check_requests(a.name)),
                       "miracles": lambda: godcheck.with_run(a.name or "mighty", godcheck.check_mighty(a.name or "mighty", a.seed)) if a.mighty else
                       godcheck.with_run(a.name or "miracles", godcheck.check_miracles(a.name or "miracles", godcheck.first_miracles() if a.first else
                                                             godcheck.other_miracles(a.seed) if a.aspects else godcheck.miracles_of_world(a.seed))),
                       "vampires": lambda: godcheck.with_run("vampires", godcheck.check_vampires()),
                       "customs": lambda: godcheck.with_run("customs", godcheck.check_customs()),
                       "tastes": lambda: godcheck.with_run("tastes", godcheck.check_tastes()),
                       "balance": lambda: godcheck.with_run("balance", godcheck.check_balance(years=a.years)),
                       "necromancers": lambda: godcheck.with_run("necromancers", godcheck.check_necromancers()),
                       "pantheons": lambda: godcheck.with_run("pantheons", godcheck.check_pantheons()),
                       "crisis": lambda: godcheck.with_run("crisis", godcheck.check_crisis(phases=a.phases)),
                       "ai": lambda: godcheck.check_ai(getattr(a, "name", None) or "ai"),
                       "gods": lambda: godcheck.check_gods(a.seed),
                       "casting": lambda: godcheck.with_run(a.name, godcheck.check_casting(a.name)),
                       "demands": lambda: godcheck.with_run(a.name, godcheck.check_demands(a.name)),
                       "deeds": lambda: godcheck.with_run(a.name, godcheck.check_deeds(a.name, a.seed)),
                       "weather": lambda: godcheck.with_run(a.name, godcheck.check_weather(a.name)),
                       "sites": lambda: godcheck.with_run(a.name, godcheck.check_sites(a.name, a.seed)),
                       "modifiers": lambda: godcheck.with_run(a.name, godcheck.check_modifiers(a.name, a.seed)),
                       "tech": lambda: history.check_tech(a.name),
                       "outcasts": lambda: history.check_outcasts(a.name),
                       "peoples": lambda: joined(history.check_assimilation(a.name), history.check_views(a.name)),
                       "accept": lambda: with_errors(a.name or history.TRIAL, history.check_trend(a.name or history.TRIAL))
                       if a.trend else history.check_world(a.name or f"world_{a.seed}")}[a.cmd]()
    for e in errors:
        print("FAIL", e)
    print("FAILED" if errors else "OK", summary)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
