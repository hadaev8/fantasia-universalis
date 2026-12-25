"""The history of a world in words (SPEC 9.4): 100-200 events of the world, 3-7 of each country, in both languages.

make(data, places, tags) returns {"world": [entry], "countries": {tag: [entry]}}; an entry is (year, kind, {en, ru}).
In the game the history of the world is in the encyclopedia, that of a country in its description before the start.
The sentences are in data/chronicle.yaml.
"""
import re
from collections import Counter, defaultdict
from functools import cache

import content
import mapdata
import worldfiles
from rng import Rng
from worldfiles import join, loc_file

DATE = slice(0, 3)
TIRED = 0.96                   # each further event of the same kind counts a little less
FOUNDING = {"start": "founded", "daughter": "daughter", "overseas": "overseas", "collapse": "heir"}
SIMPLE = {"WAR_START": "war", "WAR_END": "victory", "CIVIL_WAR": "revolt", "COLLAPSE": "collapse", "SCHISM": "schism",
          "HERESY": "heresy", "RACE_EXTINCT": "extinct"}
ROMAN = ["", "", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI"]
APOSTATE = "faith_apostate"


@cache
def person_names():
    """{key of a first name or a dynasty: {en, ru}}"""
    files, out = worldfiles.race_files(), defaultdict(dict)
    for lang, folder in [("en", "english"), ("ru", "russian")]:
        text = files[f"main_menu/localization/{folder}/fu_races_l_{folder}.yml"]
        for key, name in re.findall(r'^ (fu_(?:name|dynasty)_\w+): "([^"]*)"', text, re.M):
            out[key][lang] = name
    return dict(out)


class Teller:
    def __init__(self, data, places, tags):
        self.data, self.places, self.tags = data, places, tags
        self.years, self.rng = data["years"], Rng(data["seed"], "chronicle")
        import simworld
        world, start = simworld.load(data["seed"])
        self.sentences = content.load("chronicle")["events"]
        self.start = {c["tag"]: c["name"] for c in start}
        self.faiths = {f["id"]: f["name"] for f in world["faiths"]} | {
            k: f["name"] for k, f in content.load("outcasts")["faiths"].items()}
        self.gods = {g["id"]: g["name"] for g in world["gods"]}
        self.races = {k: r["name"] for k, r in content.load("races")["races"].items()}
        self.spheres = content.load("spheres")["spheres"]
        self.live = {c["old_tag"]: tag for tag, c in data["countries"].items()}
        self.births = defaultdict(list)             # {old tag: events of its birth}; the game gives a tag again
        for e in data["events"]:
            if e[3] == "SPAWN":
                self.births[e[4]].append(e)

    # --- who is who ---

    def country(self, tag, date):
        """(name, tag of a country that lives on) of the one that had this tag then. Rebels without land have no name."""
        born = [e for e in self.births[tag] if tuple(e[DATE]) <= tuple(date)]
        last = not self.births[tag] or (born and born[-1] is self.births[tag][-1])
        if last and tag in self.live:
            return self.tags[self.live[tag]], self.live[tag]
        if tag in self.start:
            return self.start[tag], None
        return (self.places.get(born[-1][6]) if born else None), None

    def entry(self, date, kind, about=(), weight=0.0, **names):
        """None when one of the names is not known."""
        if any(v is None for v in names.values()):
            return None
        s = self.sentences[kind]
        return {"date": tuple(date), "year": date[0] + self.years, "kind": kind, "names": names,
                "variant": self.rng.integer(0, len(s["en"]) - 1),
                "about": tuple(t for t in about if t), "world": s["weight"] + (weight if s["weight"] else 0),
                "country": s.get("country", 0)}

    # --- events of the log ---

    def tell(self, e):
        date, (kind, who, whom, where, details) = e[DATE], e[3:]
        place = self.places.get(where)
        if kind == "SPAWN":
            (a, tag), (b, parent) = self.country(who, date), self.country(whom, date) if whom else (None, None)
            names = {} if details == "start" else {"whom": b}
            return self.entry(date, FOUNDING[details], (tag,), who=a, where=place, **names)
        if kind in ("WAR_START", "WAR_END"):
            (a, x), (b, y) = self.country(who, date), self.country(whom, date)
            return self.entry(date, SIMPLE[kind], (x, y), self.greatness(x, y), who=a, whom=b, **(
                {"where": place} if kind == "WAR_START" else {}))
        if kind in ("CIVIL_WAR", "COLLAPSE"):
            a, x = self.country(who, date)
            return self.entry(date, SIMPLE[kind], (x,), self.greatness(x), who=a, where=place)
        if kind == "SCHISM":
            return self.entry(date, "schism", who=self.faiths[who], whom=self.faiths[whom], **{"from": self.faiths[details]})
        if kind == "HERESY":
            return self.entry(date, "heresy", who=self.faiths[who], whom=self.faiths[whom])
        if kind == "CONVERT":
            a, x = self.country(who, date)
            return self.entry(date, "apostate" if whom == APOSTATE else "convert", (x,), self.greatness(x), who=a,
                              whom=self.faiths[whom], **{"from": self.faiths.get(details)})
        if kind == "MIRACLE":
            tier, sphere = details.split()
            a, x = self.country(who, date)
            return self.entry(date, f"miracle_{tier}", (x,), who=a, god=self.gods[whom], where=place, sphere=self.spheres[sphere])
        if kind == "DISASTER":
            tree = mapdata.hierarchy().get(where)
            wide = {"pandemic": 2, "doom": 1}.get(details)          # a region, a subcontinent
            name = self.places[tree[wide]] if wide is not None and tree else place
            return self.entry(date, details, (self.data["locations"].get(where, {}).get("owner"),), where=name)
        if kind == "GOD_REL":
            return self.entry(date, details, who=self.gods[who], whom=self.gods[whom])
        if kind == "RACE_EXTINCT":
            return self.entry(date, "extinct", who=self.races[who])
        return None                                                 # EXPAND is summed up for each country

    def greatness(self, *tags):
        """Up to 12 for the greatest countries of today."""
        if not hasattr(self, "sizes"):
            self.sizes = Counter()
            for v in self.data["locations"].values():
                if "owner" in v:
                    self.sizes[v["owner"]] += sum(p[1] for p in v["pops"])
        top = max(self.sizes.values(), default=1)
        return 12 * max((self.sizes[t] / top for t in tags if t), default=0)

    # --- what the save tells of a country ---

    def person(self, key):
        p, names = self.data["characters"][key], person_names()
        first, family = names.get(p["name"]), names.get(self.data["dynasties"].get(p.get("dynasty"), {}).get("name"))
        return first and {lang: " ".join(filter(None, [first[lang], family and family[lang]])) for lang in first}

    def facts(self, tag, settled):
        """Things without a line in the log: birth in a revolt, settlers, rulers, size."""
        c, out = self.data["countries"][tag], []
        name, terms = self.tags[tag], c["government"]["terms"]
        last = self.data["save_date"]
        end = tuple(map(int, last.split(".")))

        def back(date):
            y, m, d = map(int, date.split("."))
            return y - self.years, m, d

        if not self.births[c["old_tag"]]:
            first = min([back(t["start"]) for t in terms], default=end)
            out.append(self.entry(first, "rebels", (tag,), who=name, where=self.places[c["founded_at"]]))
        if len(settled) > 1:
            out.append(self.entry(settled[-1], "settled", (tag,), who=name, n=len(settled)))
        for t in terms:
            who = self.person(t["character"])
            if who and back(t["start"]) > (1, 1, 1):
                number = t["number"] or 0
                title = {lang: v.replace(" ", f" {ROMAN[number]} ", 1) if 1 < number < len(ROMAN) and " " in v else v
                         for lang, v in who.items()}
                e = self.entry(back(t["start"]), "ruler", (tag,), who=name, ruler=title)
                e["country"] += 12 if t is terms[-1] else 0                         # the one who rules now
                out.append(e)
        lands = sum(v.get("owner") == tag for v in self.data["locations"].values())
        out.append(self.entry(end, "size", (tag,), who=name, n=lands))
        return out


def best(entries, key, count):
    """The weightiest entries; of the same kind, each further one weighs less."""
    ranked, seen = [], Counter()
    for i, e in sorted(enumerate(entries), key=lambda x: (-x[1][key], x[1]["date"], x[0])):
        ranked.append((-e[key] * (TIRED if key == "world" else 0.75) ** seen[e["kind"]], i))
        seen[e["kind"]] += 1
    return [entries[i] for i in sorted(i for _, i in sorted(ranked)[:count])]


def in_order(entries):
    """[(year, kind, text)] by date. The same event told twice in a row is told in other words."""
    out, turn, sentences = [], {}, content.load("chronicle")["events"]
    for e in sorted(entries, key=lambda e: e["date"]):
        kind = e["kind"]
        turn[kind] = turn[kind] + 1 if kind in turn else e["variant"]
        text = {}
        for lang in content.LANGUAGES:
            variants = sentences[kind][lang]
            words = variants[turn[kind] % len(variants)].format(
                **{k: v[lang] if isinstance(v, dict) else v for k, v in e["names"].items()})
            text[lang] = words[0].upper() + words[1:]
        out.append((e["year"], kind, text))
    return out


def make(data, places, tags):
    settings, teller = content.load("play")["chronicle"], Teller(data, places, tags)
    told = [e for e in map(teller.tell, data["events"]) if e]
    low, high = settings["world"]
    span = int(data["save_date"].split(".")[0]) - int(data["history_from"].split(".")[0]) + data["years"]
    world = best([e for e in told if e["world"]], "world", min(high, low + span // 10))

    settled = defaultdict(list)
    for e in data["events"]:
        if e[3] == "EXPAND":
            _, tag = teller.country(e[4], e[DATE])
            if tag:
                settled[tag].append(tuple(e[DATE]))
    mine = defaultdict(list)
    for e in told:
        for tag in dict.fromkeys(e["about"]):
            if e["country"]:
                mine[tag].append(e)
    few, many = settings["country"]
    chosen = {}
    for tag in data["countries"]:
        every = mine[tag] + teller.facts(tag, settled[tag])
        weighty = sum(e["country"] >= 12 for e in every)
        chosen[tag] = in_order(best(every, "country", max(few, min(many, weighty))))
    return {"world": in_order(world), "countries": chosen}


# --- in the game and on paper ----------------------------------------------------------------------

def pages(story):
    size = content.load("play")["chronicle"]["page"]
    return [story["world"][i:i + size] for i in range(0, len(story["world"]), size)]


def lines(entries, lang, between="\\n"):
    return between.join(f"{year}. {text[lang]}" for year, _, text in entries)


def files(data, story):
    """Entries of the encyclopedia, descriptions of countries, and the name of the bookmark."""
    titles, texts, concepts = content.load("chronicle")["titles"], {}, []
    for i, page in enumerate(pages(story), 1):
        key = f"fu_chronicle_{i:02}"
        concepts.append(f'{key} = {{\n\ttexture = "flat_icons/effect"\n}}')
        texts[f"game_concept_{key}"] = {lang: titles["page"][lang].format(a=page[0][0], b=page[-1][0]) for lang in content.LANGUAGES}
        texts[f"game_concept_{key}_desc"] = {lang: lines(page, lang, "\\n\\n") for lang in content.LANGUAGES}
    for tag, entries in story["countries"].items():
        texts[f"country_history_{tag}"] = {lang: lines(entries, lang) for lang in content.LANGUAGES}
    faiths = {p[3] for v in data["locations"].values() for p in v["pops"]}
    gods = content.load("chronicle")["titles"]
    import simworld
    eldest = simworld.load(data["seed"])[0]["gods"][0]["name"]
    key = f"fu_bookmark_{data['seed']}"
    texts[f"{key}_name"] = {lang: gods["bookmark"][lang].format(name=eldest[lang]) for lang in content.LANGUAGES}
    texts[f"{key}_desc"] = {lang: gods["bookmark_desc"][lang].format(
        countries=len(data["countries"]), faiths=len(faiths), gods=len(data["gods"]),
        year=data["history_from"].split(".")[0]) for lang in content.LANGUAGES}
    return {"main_menu/common/game_concepts/fu_chronicle.txt": join(concepts), **loc_file("fu_chronicle", texts)}


def paper(story, tags):
    """The same for reading, both languages."""
    titles, out = content.load("chronicle")["titles"], []
    for lang in content.LANGUAGES:
        out += [f"# {titles['world'][lang]}", "", lines(story["world"], lang, "  \n"), "", f"## {titles['countries'][lang]}", ""]
        for tag, entries in story["countries"].items():
            out += [f"### {tags[tag][lang]} ({tag})", "", lines(entries, lang, "  \n"), ""]
    return "\n".join(out)


def check(data, story):
    """The numbers of SPEC 9.4, both languages, dates within the history."""
    settings, errors = content.load("play")["chronicle"], []
    first, last = (int(data["history_from"].split(".")[0]), int(data["save_date"].split(".")[0]) + data["years"])
    low, high = settings["world"]
    if not low <= len(story["world"]) <= high:
        errors.append(f"{len(story['world'])} events of the world")
    few, many = settings["country"]
    errors += [f"{tag}: no history" for tag in data["countries"] if tag not in story["countries"]]
    errors += [f"{tag}: {len(v)} events" for tag, v in story["countries"].items() if not few <= len(v) <= many]
    every = story["world"] + [e for v in story["countries"].values() for e in v]
    for year, kind, text in every:
        if not first <= year <= last:
            errors.append(f"{kind} in the year {year}")
        if not (re.search("[а-яё]", text["ru"]) and re.search("[a-z]", text["en"])) or re.search("[а-яё]", text["en"]):
            errors.append(f"{kind}: a text is not in its language")
        if any(re.search(r"[{}\[\]$#\"]|None", t) for t in text.values()):
            errors.append(f"{kind}: {text['en']}")
    kinds = Counter(k for _, k, _ in story["world"])
    if max(kinds.values(), default=0) > 0.6 * len(story["world"]):
        errors.append(f"the history of the world is all about {kinds.most_common(1)[0][0]}")
    count = Counter(map(len, story["countries"].values()))
    return errors, (f"{len(story['world'])} events of the world ({', '.join(f'{k} {n}' for k, n in kinds.most_common())}), "
                    f"countries by number of events: {dict(sorted(count.items()))}")
