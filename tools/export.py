"""From the last save of a history to the world that the player starts in (SPEC 9.4).

    python tools/export.py extract --seed 1 --check         save and log -> worlds/1/export/world.json
    python tools/export.py build --seed 1 --check-repeat    world.json -> the build fu_play and chronicle.md
    python tools/export.py compare --seed 1                 a run of fu_play against world.json

The run is the one named in data/play.yaml, another one with --name.
Dates are moved by whole years, so that the last save falls into the year in which the game starts.
World.json has no numbers of the save in it: countries have tags, places their keys, people an id with fu_.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from functools import cache, cached_property
from pathlib import Path

import content
import history
import lives
import mapdata
import peoples
import raw_goods
import spawns
import simworld
import vanilla
from paths import RESULTS, ROOT
from savefile import many
from worldread import World, bare, entries, fixed, order

MOVED = 0.015                                   # on the first day the game sends surplus laborers back to the fields, into the largest
                                                # group there: 0.9 to 1.1% of all people change race, most in large mixed cities
UNSET = -999                                    # a societal value that the country does not have
STATUS = {"core": "core", "integrated": "integrated", "conquered": "conquered", "colonized": "colony"}
PASSING = {"secessionists"}                     # subjects only while a civil war lasts


def inheritance(government, law):
    """The law of inheritance, or the usual one when a country kept that of an earlier government, which the game allows."""
    if law in laws_of_inheritance()[government] or law == simworld.WOMEN[government] or (government, law) == ("republic", "fu_five_years"):
        return law
    return (simworld.WOMEN if law in simworld.WOMEN.values() else simworld.HEIRS)[government]


@cache
def laws_of_inheritance():
    """{government: the laws that it may have}"""
    out = defaultdict(set)
    for rel in vanilla.sources():
        if rel.startswith("in_game/common/government_types/"):
            for n in vanilla.tree(rel):
                out[n.key.rpartition(":")[2]] |= {c.value for c in n.value if c.key == "heir_selection"} if n.op else set()
    return out


def folder(seed):
    return ROOT / "worlds" / str(seed) / "export"


def shift_date(date, years):
    y, m, d = map(int, str(date).split("."))
    return f"{y + years}.{m}.{d}"


FIRST_DAY = "1.1.1"                        # a save leaves this date out: who has no birthday was born on it


def person(char_id):
    return f"fu_c_{char_id}"


def discovered(pairs, keys):
    """Keys of the locations that a country knows; the save holds them as pairs of a first number and how many follow."""
    return {keys[i - 1] for a, n in zip(pairs[::2], pairs[1::2]) for i in range(a, a + n + 1) if 0 < i <= len(keys)}


@cache
def parts_of_the_map():
    """({area: its locations}, {province: its locations})"""
    areas, provinces = defaultdict(set), defaultdict(set)
    for loc, (_, _, _, area, province) in mapdata.hierarchy().items():
        areas[area].add(loc)
        provinces[province].add(loc)
    return areas, provinces


def summed_up(known, own):
    """The same as whole areas and, where only a part is known, whole provinces."""
    (areas, provinces), tree = parts_of_the_map(), mapdata.hierarchy()
    whole = {a for a in {tree[k][3] for k in known} if areas[a] <= known}
    parts = {p for k in known if tree[k][3] not in whole for p in [tree[k][4]]
             if provinces[p] <= known or provinces[p] & own}
    return sorted(whole), sorted(parts)


@cache
def read(save_file):
    """Reading a save takes ten seconds and more."""
    return World(save_file)


class Extract:
    """What the build needs from one save."""

    def __init__(self, seed, save_file):
        self.seed, self.world = seed, read(save_file)
        self.save = self.world.save
        settings = content.load("play")
        self.years = order(str(settings["start"]))[0] - order(self.world.date)[0]
        self.keys = self.world.keys
        self.owned = self.world.real()
        self.start = {c["tag"]: c for c in simworld.load(seed)[1]}
        self.tag = self.new_tags()
        self.generations = settings["ancestors"]

    def date(self, value):
        return shift_date(value, self.years)

    def race(self, i):
        return self.world.races[i]

    def people_of(self, i):
        """The slot of a people inside its race."""
        return peoples.number_of(self.world.cultures[i])

    def faith(self, i):
        return bare(self.world.religions[i])

    def place(self, i):
        return self.keys[i - 1]

    def new_tags(self):
        """{country of the save: tag}. Countries of year 1 keep theirs. The game makes tags with AAA for those born
        later and uses them again in play, so these countries get tags of our own."""
        free = iter([t for t in spawns.free_tags() if t not in self.start])
        return {c: t if (t := str(self.world.tags[c])) in self.start else next(free) for c in sorted(self.owned)}

    # --- people of note -------------------------------------------------------------------------

    def characters(self):
        """The living at the courts of living countries, everyone who ruled these countries, and dead ancestors."""
        every = {k: {"birth_date": FIRST_DAY} | v for k, v in entries(self.save["character_db"]).items()}
        terms = entries(self.save["rulerterm_manager"])
        self.terms = defaultdict(list)
        home = {k: v["country"] for k, v in every.items() if v.get("country") in self.tag and "alive_data" in v}
        for c in self.tag:
            for t in self.world.countries[c]["government"].get("ruler_terms") or []:
                rulers = (terms.get(t, {}).get("ruler") or {})
                for r in rulers.get("characters", []) if isinstance(rulers, dict) else []:
                    who = every.get(r.get("character"))
                    if who:
                        self.terms[c].append((terms[t], r))
                        home.setdefault(r["character"], c)      # also one who lives on in a country that is left out
            g = self.world.countries[c]["government"]
            if g.get("regency") and "alive_data" in every.get(g.get("active_regent"), {}):
                home.setdefault(g["active_regent"], c)
        layer = dict(home)
        for _ in range(self.generations):
            parents = {}
            for k, c in layer.items():
                for p in (every[k].get("father"), every[k].get("mother")):
                    if p in every and p not in home and "alive_data" not in every[p]:
                        parents.setdefault(p, c)
            home.update(parents)
            layer = parents
        self.people, self.home = every, home
        wed, out = self.couples(), {}
        for k in self.by_age():
            v = every[k]
            one = {"tag": self.tag[home[k]], "name": v["first_name"], "race": self.race(v["culture"]),
                   "people": self.people_of(v["culture"]), "faith": self.faith(v["religion"]), "female": v.get("female") == "yes",
                   "skills": [round(v.get(s, 0)) for s in ("adm", "dip", "mil")],
                   "born": self.date(v["birth_date"]), "birthplace": self.place(v["birth"]), "estate": v["estate"]}
            if "dynasty" in v and v["dynasty"] in self.dynasty:
                one["dynasty"] = self.dynasty[v["dynasty"]]
            if "alive_data" not in v:
                one["died"] = self.date(v["death_data"]["death_date"])
            for parent in ("father", "mother"):
                if v.get(parent) in home:
                    one[parent] = person(v[parent])
            if k in wed:
                one["spouse"] = person(wed[k])
            if v.get("traits"):
                one["traits"] = list(v["traits"])
            out[person(k)] = one
        return out

    def cabinet(self):
        """{tag: [minister and what they do, in the order of the seats]}. After characters(). An action aimed at rebels or at
        a province that its country no longer has is left out, its minister stays."""
        out, provinces = defaultdict(list), entries(self.save["provinces"])
        for seat in sorted(entries(self.save["cabinet_manager"]).values(), key=lambda s: s.get("index", 0)):
            c, who = seat["params"].get("actor", 0), seat.get("character")
            if c not in self.tag or self.home.get(who) != c or "alive_data" not in self.people[who]:
                continue
            one, done = {"who": person(who)}, seat.get("implemented_government_action") or {}
            targets = {}
            for t in seat["params"].get("named_targets") or []:
                kind, i = t["target"]["type"], t["target"].get("identity", 0)
                if kind == "prov" and provinces.get(i, {}).get("owner") == c:
                    targets[t["flag"]] = ["province", self.place(provinces[i]["capital"])]
                elif kind == "reli" and i in self.world.religions:
                    targets[t["flag"]] = ["religion", self.world.religions[i]]
                elif kind == "cult" and i in self.world.cultures:
                    targets[t["flag"]] = ["culture", self.world.cultures[i]]
                else:
                    targets = None
                    break
            if done.get("object") and targets is not None:
                one |= {"does": done["object"], "since": self.date(str(done["date"])), "targets": targets}
                if "societal_values" in seat:
                    one["value"] = [seat["societal_values"], seat.get("dir", 0)]
            out[self.tag[c]].append(one)
        return dict(sorted(out.items()))

    def art(self):
        """The works of art that still stand, the oldest first. After characters(): an artist who is not exported is left out."""
        works = [w for w in entries(self.save["work_of_art_manager"]).values() if "type" in w and "destroyed_date" not in w]
        return [{"type": w["type"], "at": self.place(w["location"]), "from": self.place(w["origin"]),
                 "quality": round(w.get("quality", 0)), "made": self.date(str(w["creation_date"])),
                 **({"key": w["key"]} if "key" in w else {}),
                 **({"artist": person(w["artist"])} if w.get("artist") in self.home else {})}
                for w in sorted(works, key=lambda w: order(str(w["creation_date"])))]

    def by_age(self):
        """Parents come before their children, otherwise the game crashes. A date alone is not enough: the save can hold
        a child with the birth date of a parent."""
        done, out = set(), []

        def add(first):
            todo = [first]
            while todo:
                k = todo[-1]
                wait = [p for p in (self.people[k].get("father"), self.people[k].get("mother"))
                        if p in self.home and p not in done and p not in todo]
                if wait:
                    todo += wait
                    continue
                todo.pop()
                if k not in done:
                    done.add(k)
                    out.append(k)

        for k in sorted(self.home, key=lambda k: (order(str(self.people[k]["birth_date"])), k)):
            add(k)
        return out

    def couples(self):
        """{person: husband or wife}, both alive and both kept. The save lists former ones too; a ruler's consort goes first."""
        out = {}

        def marry(a, b):
            if (a in self.home and b in self.home and a != b and a not in out and b not in out
                    and all("alive_data" in self.people[x] for x in (a, b))
                    and (self.people[a].get("female") == "yes") != (self.people[b].get("female") == "yes")):
                out[a], out[b] = b, a

        for c in self.tag:
            g = self.world.countries[c]["government"]
            marry(g.get("ruler"), g.get("consort"))
        for k in sorted(self.home):
            for other in self.people[k].get("spouse") or []:
                if k in (self.people.get(other, {}).get("spouse") or []):
                    marry(k, other)
        return out

    def dynasties(self):
        self.dynasty, out = {}, {}
        for k, v in entries(self.save["dynasty_manager"]).items():
            key = f"fu_d_{k}"               # two families can have the same name
            self.dynasty[k] = key
            out[key] = {"name": v["name"], "home": self.place(v["home"]), "type": v.get("dynasty_name_type")}
        return out

    # --- countries ------------------------------------------------------------------------------

    @cached_property
    def alive(self):
        return {k for k in self.home if "alive_data" in self.people[k]}

    def government(self, c):
        g, out = self.world.countries[c]["government"], {}
        out["type"], out["heir_selection"] = g["type"], inheritance(g["type"], g["heir_selection"])
        alive = self.alive
        for role in ("ruler", "consort", "heir"):
            if g.get(role) in alive:
                out[role] = person(g[role])
        if "ruler" not in out and g.get("regency") and g.get("active_regent") in alive:
            out["regency"] = {"type": g["regency"], "regent": person(g["active_regent"]),
                              "start": self.date(g["start_regency_date"]),
                              "end": self.date(g["end_regency_date"]) if "end_regency_date" in g else None}
        out["laws"] = {k: v["object"] for k, v in (g.get("implemented_laws") or {}).items()}
        out["reforms"] = [r["object"] for r in g.get("implemented_reforms") or []]
        out["privileges"] = [p["object"] for p in g.get("implemented_privileges") or []]
        out["values"] = {k: v for k, v in g["societal_values"].items() if v != UNSET}
        out["parliament"] = (g.get("parliament") or {}).get("parliament_type")
        out["regnal_numbers"] = dict(g.get("regnal_numbers") or {})
        out["terms"] = [
            {"character": person(r["character"]), "start": self.date(t.get("start_date", self.first_day())),
             "end": self.date(t["end_date"]) if "end_date" in t else None, "number": r.get("regnal_number")}
            for t, r in self.terms[c]]
        return out

    def first_day(self):
        """Rulers of the first day have no date in the save."""
        return self.save.raw("start_date").strip()

    def country(self, c):
        v = self.world.countries[c]
        mine = {self.place(i) for i in self.owned[c]}
        areas, provinces = summed_up(discovered(self.known.get(c, []), self.keys), mine)
        variables = {x["flag"]: x["data"] for x in (v.get("variables") or {}).get("data", [])}
        patron = variables.get("fu_patron", {}).get("object")
        capital = v["capital"] if v["capital"] in self.owned[c] else max(self.owned[c], key=self.people_in)
        rank = (v.get("country_rank_history") or [{}])[-1].get("country_rank")
        return {
            "old_tag": str(self.world.tags[c]), "life": lives.number(v), "founded_at": self.place(v.get("game_start_capital", capital)),
            "capital": self.place(capital), "race": self.race(v["primary_culture"]),
            "people": self.people_of(v["primary_culture"]), "faith": self.faith(v["primary_religion"]),
            "patron": bare(patron), "rank": rank, "color": v[None][0] if v.get(None) else None,
            "accepted": [[self.race(i), self.people_of(i)] for i in v.get("accepted_cultures") or []],
            "tolerated": [[self.race(i), self.people_of(i)] for i in v.get("tolerated_cultures") or []],
            "court_language": v["court_language"], "liturgical_language": v["liturgical_language"],
            "currencies": {k: x for k, x in v["currency_data"].items()},
            "advances": sorted(v.get("researched_advances") or {}),
            "areas": areas, "provinces": provinces, "government": self.government(c),
            **({"mentality": v["ai_personality"]} if "ai_personality" in v else {}),
            **({"kind": "army"} if v.get("type") == "army" else {})}

    def people_in(self, loc):
        return sum(p.get("size", 0) for p in self.world.location_pops(loc)), -loc

    # --- land -----------------------------------------------------------------------------------

    def rights(self):
        """{location: the rights of a town, such as staple_port}"""
        return {i: v["type"] for i, v in entries(self.save["townrights_manager"]).items()}

    def locations(self):
        out, rights = {}, self.rights()
        for i, v in self.world.locations.items():
            pops = [[p["type"], p["size"], self.race(p["culture"]), self.faith(p["religion"]), p.get("literacy", 0),
                     self.people_of(p["culture"])]
                    for p in self.world.location_pops(i) if p.get("size", 0) > 0]
            owner = v.get("owner") if v.get("owner") in self.tag else None
            if not pops and owner is None:
                continue
            one = {"pops": pops, "good": v.get("raw_material"), "rank": v.get("rank"),
                   "development": v.get("development", 0), "prosperity": v.get("prosperity", 0)}
            if owner is not None:
                stage = next((x["integration"] for x in v["integration_data"] if isinstance(x, dict)
                              and x.get("integration_owner") == owner), "none")
                if stage == "none":             # neither core nor conquered, as the only home of a few tiny countries
                    stage = "core" if self.world.countries[owner].get("capital") == i else "conquered"
                one |= {"owner": self.tag[owner], "status": STATUS[stage],
                        "cores": sorted(self.tag[c] for c in v.get("cores", []) if c in self.tag and c != owner),
                        "institutions": v.get("institutions") or {}}
                one["works"] = round(v.get("max_raw_material_workers") or 0)
                if held := sorted(rights[i] for i in v.get("town_rights") or [] if i in rights):
                    one["rights"] = held
            out[self.place(i)] = one
        return dict(sorted(out.items()))

    # --- between countries ----------------------------------------------------------------------

    def relations(self):
        """Alliances and the like, subjects, marriages between courts, rivals."""
        d, out = self.save["diplomacy_manager"], {"mutual": [], "oneway": [], "subjects": [], "marriages": [], "rivals": []}

        def pairs(kind):
            for r in many(d.get(kind)):
                if r.get("first") in self.tag and r.get("second") in self.tag:
                    targets = {t["flag"]: t["target"] for t in r.get("named_targets", [])}
                    yield [self.tag[r["first"]], self.tag[r["second"]]], targets, self.date(r["start_date"])

        for kind, save_kind in [("mutual", "scripted_mutual"), ("oneway", "scripted_oneway")]:
            out[kind] = [[*two, t["scripted_relation_type"]["object"], since] for two, t, since in pairs(save_kind)]
        out["subjects"] = [[*two, t["subject_type"]["object"], since] for two, t, since in pairs("dependency")
                           if t["subject_type"]["object"] not in PASSING]
        # A save leaves zeros out, so a target without an identity is person 0.
        # One of the couple may live in a society by now, whose persons are not kept.
        couples = [(two, [t[x].get("identity", 0) for x in ("first", "second")], since) for two, t, since in pairs("royal_marriage")]
        out["marriages"] = [[*two, *map(person, couple), since] for two, couple, since in couples if all(k in self.home for k in couple)]
        out["rivals"] = [[self.tag[c], self.tag[r["country"]]] for c, v in d.items() if c in self.tag
                         for r in (v.get("rivals_2") or {}).get("list", []) if r["country"] in self.tag]
        return {k: sorted(v) for k, v in out.items()}

    def unions(self):
        out = []
        for v in entries(self.save["international_organization_manager"]).values():
            members = [self.tag[c] for c in v["all_members"] if c in self.tag]
            if len(members) > 1:
                out.append({"type": v["type"], "members": members, "leader": self.tag.get(v.get("leader")),
                            "created": self.date(v["creation_date"]),
                            "laws": {k: x["object"] for k, x in (v.get("implemented_laws") or {}).items()}})
        return sorted(out, key=lambda u: (order(u["created"]), u["members"]))

    def wars(self):
        """The two sides of each war that is still going on."""
        out = []
        for w in entries(self.save["war_manager"]).values():
            if w.get("previous") != "yes":
                sides = {"Attacker": [], "Defender": []}
                for p in w["all"]:
                    if p.get("status") == "Active" and p["country"] in self.tag:
                        sides[p["all_history"][-1]["request"]["side"]].append(self.tag[p["country"]])
                if all(sides.values()):
                    out.append([sorted(sides["Attacker"]), sorted(sides["Defender"])])
        return sorted(out)

    def buildings(self):
        out = [[v["type"], self.tag[v["owner"]], self.place(v["location"]), v["level"]]
               for v in entries(self.save["building_manager"]).values()
               if v.get("level") and v["owner"] in self.tag]
        return sorted(out)

    # --- countries that do not live by land -----------------------------------------------------

    def others(self):
        """Societies of pops with their places, leagues, banks and orders with their houses (tools/kinds.py)."""
        houses, homes = defaultdict(list), defaultdict(lambda: defaultdict(float))
        for v in entries(self.save["building_manager"]).values():
            if v.get("level"):
                houses[v["owner"]].append((v["type"], self.place(v["location"])))
        societies = {c for c, v in self.world.countries.items() if v.get("country_type") == "Real" and v.get("type") == "pop"}
        for i, loc in self.world.locations.items():
            for p in self.world.location_pops(i) if loc.get("owner") is None else []:
                if p.get("owner") in societies:
                    homes[self.place(i)][p["owner"]] += p.get("size", 0)
        places = defaultdict(list)
        for place, who in homes.items():
            places[max(who, key=lambda c: (who[c], -c))].append(place)      # a place has one society in the setup
        rules, out = content.load("kinds")["buildings"], []
        for c, v in sorted(self.world.countries.items()):
            if c in self.tag or v.get("country_type") != "Real" or v.get("type") not in ("pop", "building"):
                continue
            one = {"race": self.race(v["primary_culture"]), "people": self.people_of(v["primary_culture"]), "faith": self.faith(v["primary_religion"])}
            if v["type"] == "pop" and places[c]:
                out.append({"kind": "pop", **one, "places": sorted(places[c])})
                continue
            for kind, rule in rules.items():
                mine = sorted({place for what, place in houses[c] if what == rule["building"]})
                if v["type"] == "building" and mine:                # by its houses: it may have changed its reform
                    seat = self.place(v["capital"]) if "capital" in v else None
                    out.append({"kind": kind, **one, "capital": seat if seat in mine else mine[0], "houses": mine})
                    break
        return out

    def slavers(self):
        """Peoples with the habit of taking slaves, such as orc_2; tools/kinds.py leaves out those whose gods forbid it now."""
        return sorted(bare(v["name"]) for v in entries(self.save["culture_manager"]).values()
                      if any(x["flag"] == "fu_slavers" for x in (v.get("variables") or {}).get("data", [])))

    # --- faiths and gods ------------------------------------------------------------------------

    def gods(self):
        """Power, yearly income, and what each god thinks of the others by now."""
        maps = {m["name"]: {bare(x["key"]["object"]): fixed(x["value"].get("identity", 0)) for x in m["list"]
                            if x["value"].get("type") == "value"}
                for m in self.save["variables"].get("map_data", [])}
        return {g: {"power": power, "income": maps["fu_income"].get(g, 0),
                    "relations": dict(sorted(maps[f"fu_opinion_{g.removeprefix('god_')}"].items()))}
                for g, power in sorted(maps["fu_power"].items())}

    def awake(self):
        """{faith that slept in year 1: when it woke}"""
        sleeping = [f["id"] for f in simworld.load(self.seed)[0]["faiths"] if f["kind"] != "active"]
        sleeping += [k for k, f in content.load("outcasts")["faiths"].items() if f.get("dormant")]
        now, out = order(self.world.date), {}
        for v in entries(self.save["religion_manager"]).values():
            if bare(v["key"]) in sleeping and order(str(v.get("enable", "9999.1.1"))) <= now:
                out[bare(v["key"])] = self.date(v["enable"])
        return dict(sorted(out.items()))

    # --- all of it ------------------------------------------------------------------------------

    def institutions(self):
        out = {}
        for k, v in self.save["institution_manager"]["institutions"].items():
            if isinstance(v, dict) and v.get("active") == "yes":
                out[k] = self.place(v["origin"])
        return out

    def result(self):
        self.known = self.save["terra_incognita"]["countries"]
        dynasties = self.dynasties()
        characters = self.characters()
        used = {c.get("dynasty") for c in characters.values()}
        roads = self.save["road_network"].get("roads") or []
        return {
            "seed": self.seed, "save_date": self.world.date, "years": self.years,
            "history_from": self.date(self.first_day()),
            "countries": {self.tag[c]: self.country(c) for c in self.tag},
            "locations": self.locations(),
            "dynasties": {k: v for k, v in dynasties.items() if k in used},
            "characters": characters, "cabinet": self.cabinet(), "art": self.art(),
            "buildings": self.buildings(),
            "roads": sorted([self.place(r["from"]), self.place(r["to"]), r["type"]] for r in roads),
            "markets": sorted(self.place(m["center"]) for m in entries(self.save["market_manager"]).values()),
            "institutions": self.institutions(),
            "relations": self.relations(), "unions": self.unions(), "wars": self.wars(),
            "gods": self.gods(), "awake": self.awake(), "views": self.world.views(),
            "others": self.others(), "slavers": self.slavers()}


# --- the file ------------------------------------------------------------------------------------

def dump(data):
    """JSON with one line for each country, place or person, so that two versions can be compared."""
    def line(x):
        return json.dumps(x, ensure_ascii=False, separators=(",", ":"))

    parts = []
    for key, value in data.items():
        if isinstance(value, dict) and value:
            parts.append(f'"{key}":{{\n' + ",\n".join(f"{line(str(k))}:{line(v)}" for k, v in value.items()) + "}")
        elif isinstance(value, list) and value:
            parts.append(f'"{key}":[\n' + ",\n".join(map(line, value)) + "]")
        else:
            parts.append(f'"{key}":{line(value)}')
    return "{" + ",\n".join(parts) + "}\n"


def run_of(name):
    return name or content.load("play")["run"]


def extract(seed, name=None):
    files = history.saves(run_of(name))
    if not files:
        raise SystemExit(f"no saves in the run {run_of(name)}")
    data = {"run": run_of(name), **Extract(seed, files[-1]).result()}
    events, bad = history.eventlog.of_run(run_of(name))
    if bad:
        raise SystemExit(f"{len(bad)} lines of the log cannot be read, the first: {bad[0]}")
    day = [int(x) for x in data["save_date"].split(".")][:3]
    events = lives.until(events, day)
    data["events"] = [[*e.date, e.type, e.who, e.whom, e.where, e.details] for e in events]
    data["lives"] = lives.countries(events)
    if data["lives"]:
        saved = {t: (c.pop("life"), c["old_tag"], f"{c['race']}_{c['people']}", c["faith"], c["capital"])
                 for t, c in data["countries"].items()}
        living = lives.settle(data["lives"], saved, day)
        for t, n in living.items():
            data["countries"][t]["life"] = n
    homes = {f"{peoples.race_of(k)}_{peoples.number_of(k)}": v for k, v in peoples.first_homes(simworld.load(seed)[1]).items()}
    data["peoples"] = lives.peoples(events, homes)
    return data


def write(seed, data):
    folder(seed).mkdir(parents=True, exist_ok=True)
    path = folder(seed) / "world.json"
    path.write_text(dump(data), encoding="utf-8", newline="\n")
    return path


def load(seed):
    """The world of play: the end of the history with tribes, slaves and the countries that do not live by land."""
    import kinds                                # it needs modules that need this one
    return kinds.place(history_end(seed))


def history_end(seed):
    path = folder(seed) / "world.json"
    if not path.exists():
        raise SystemExit(f"no {path}; run: python tools/export.py extract --seed {seed}")
    text = path.read_text(encoding="utf-8")
    for n in content.load("play")["unlucky_persons"]:
        text = text.replace(f'"{person(n)}"', f'"fu_cx_{n}"')
    data = json.loads(text)
    for k, name in raw_goods.found_in(seed).items():    # a history may be older than these goods
        data["locations"][k]["good"] = content.load("raw_goods")["found"][name]["good"]
    for c in data.get("countries", {}).values():        # it asks the market of the capital, and the start has none yet
        if c["government"].get("laws", {}).get("coin_laws") == "barter_exchange":
            del c["government"]["laws"]["coin_laws"]
    return data


# --- checks --------------------------------------------------------------------------------------

def check_extract(seed, data):
    """Everything in SPEC 9.4 is there, agrees with the save, and points only to things that exist."""
    world, errors = read(history.saves(data["run"])[-1]), []
    countries, land, people = data["countries"], data["locations"], data["characters"]
    owned = {k: v for k, v in land.items() if "owner" in v}

    def need(ok, text):
        if not ok:
            errors.append(text)

    real = world.real()
    need(len(countries) == len(real), f"{len(countries)} countries, the save has {len(real)}")
    need(len(owned) == sum(map(len, real.values())), "other land than in the save")
    size = sum(p.get("size", 0) for p in world.pops.values())
    found = sum(p[1] for v in land.values() for p in v["pops"])
    need(abs(size - found) < 0.001 * size, f"{found:.0f} thousand people, the save has {size:.0f}")
    need(set(countries) == {v["owner"] for v in owned.values()}, "countries without land or land without a country")
    if data["lives"]:                               # a log from before the numbers has none
        without = [t for t, c in countries.items() if "life" not in c]
        need(not without, f"{len(without)} countries without a life in the log: {without[:5]}")
        need(len({c.get("life") for c in countries.values()}) == len(countries), "two countries have one life")
        gone = set(lives.living(data["lives"])) - {c["old_tag"] for c in countries.values()}
        need(not gone, f"{len(gone)} countries live in the log and not in the save: {sorted(gone)[:5]}")
    starts = {c["tag"] for c in simworld.load(seed)[1]}
    faiths = {f["id"]: f["kind"] for f in simworld.load(seed)[0]["faiths"]} | dict.fromkeys(
        content.load("outcasts")["faiths"], "active")
    races, gods = content.load("races")["races"], {g["id"] for g in simworld.load(seed)[0]["gods"]}
    for tag, c in countries.items():
        g = c["government"]
        need(tag in starts or c["old_tag"] not in starts, f"{tag}: a tag of year 1 was changed")
        need(land.get(c["capital"], {}).get("owner") == tag, f"{tag}: the capital is not its own")
        need(c["race"] in races and c["faith"] in faiths, f"{tag}: unknown race or faith")
        need(faiths.get(c["faith"]) == "active" or c["faith"] in data["awake"], f"{tag}: its faith {c['faith']} sleeps")
        need(c["patron"] is None or c["patron"] in gods, f"{tag}: unknown patron {c['patron']}")
        need("ruler" in g or "regency" in g, f"{tag}: neither a ruler nor a regent")
        need(c["areas"] or c["provinces"], f"{tag}: knows no land")
        for k in [g.get(x) for x in ("ruler", "heir", "consort")] + [t["character"] for t in g["terms"]]:
            need(k is None or k in people, f"{tag}: unknown person {k}")
    seen = set()
    for k, p in people.items():
        need(p["tag"] in countries, f"{k}: belongs to no country")
        need(all(p.get(x) is None or p[x] in seen for x in ("father", "mother")), f"{k}: comes before a parent")
        need("spouse" not in p or people[p["spouse"]].get("spouse") == k, f"{k}: married on one side only")
        need("dynasty" not in p or p["dynasty"] in data["dynasties"], f"{k}: unknown dynasty")
        need("died" not in p or order(p["born"]) <= order(p["died"]), f"{k}: died before being born")
        seen.add(k)
    for a, b, *couple, _ in data["relations"]["marriages"]:
        need(all(k in people for k in couple), f"{a} and {b}: a marriage of an unknown person")
    need(set(data["gods"]) == gods and all(len(g["relations"]) == len(gods) - 1 for g in data["gods"].values()),
         "gods or their relations are missing")
    need(all(-100 <= r <= 100 for g in data["gods"].values() for r in g["relations"].values()),
         "an opinion of a god is outside -100 to 100")
    start = order(str(content.load("play")["start"]))
    latest = max(order(p["born"]) for p in people.values())
    need(latest <= start, f"somebody is born on {latest}")
    for part in ["buildings", "markets", "relations", "events", "institutions"]:
        need(data[part], f"no {part}")
    need(any(v["development"] for v in owned.values()), "no development")
    need(not {t for x in data["relations"].values() for r in x for t in r[:2]} - set(countries), "relations with the dead")
    for side in [t for w in data["wars"] for s in w for t in s]:
        need(side in countries, f"a war of {side}, which does not exist")
    alive = sum("died" not in p for p in people.values())
    facts = (f"{data['run']}, {data['save_date']} becomes {start[0]}: {len(countries)} countries, {len(owned)} owned "
             f"locations, {found / 1000:.1f} million people, {alive} living and {len(people) - alive} dead persons, "
             f"{len(data['buildings'])} buildings, {len(data['wars'])} wars going on, faiths that woke: "
             f"{', '.join(data['awake']) or 'none'}")
    return errors, facts


# --- the build ------------------------------------------------------------------------------------

def make(seed, out=None):
    """The build fu_play and chronicle.md from world.json. out: put both there instead."""
    import build as builder                     # these need this module in turn
    import chronicle
    import playworld
    target = builder.build("fu_play", seed=seed, **({"mod_dir": out} if out else {}))
    paper = (out or folder(seed)) / "chronicle.md"
    _, _, tags, story = playworld.told(seed)
    paper.write_text(chronicle.paper(story, tags), encoding="utf-8", newline="\n")
    return target, paper


def digests(target, paper):
    """{file: its fingerprint}"""
    return {str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest()
            for root, files in [(target, target.rglob("*")), (paper.parent, [paper])] for f in files if f.is_file()}


def differences(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def repeats(seed, name, made):
    """Extraction and build once more in another process with another order of sets. Returns the files that differ."""
    with tempfile.TemporaryDirectory() as tmp:
        code = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import export; "
                "out = Path(sys.argv[2]); seed = int(sys.argv[3]); "
                "text = export.dump(export.extract(seed, sys.argv[4] or None)); "
                "(out / 'world.json').write_text(text, encoding='utf-8', newline='\\n'); export.make(seed, out)")
        subprocess.run([sys.executable, "-c", code, str(Path(__file__).parent), tmp, str(seed), name or ""], check=True,
                       env={**os.environ, "PYTHONHASHSEED": "7"})
        again = digests(Path(tmp) / "fu_play", Path(tmp) / "chronicle.md")
        same = (Path(tmp) / "world.json").read_bytes() == (folder(seed) / "world.json").read_bytes()
    return differences(made, again) + ([] if same else ["world.json"])


# --- the first day in the game --------------------------------------------------------------------

def date_of(save_file):
    """The date stands at the beginning of a save, so the rest does not have to be read."""
    with open(save_file, encoding="utf-8", errors="replace") as file:
        return order(re.search(r"\bdate=([\d.]+)", file.read(2000))[1])


def first_save(name):
    if not (files := history.saves(name)):
        raise SystemExit(f"no saves in the run {name}")
    return min(files, key=date_of)


def unread(run_folder):
    """Places in our setup that the game could not read. With tens of thousands of persons a key can be taken for a word
    of the game; its number then goes into unlucky_persons of data/play.yaml."""
    text = "".join(f.read_text(encoding="utf-8", errors="replace") for f in run_folder.glob("debug*.log"))
    return sorted(set(re.findall(r'"(Unexpected token: \w+, near line: \d+)" in file: "(setup/\S+)"', text)))


def state(world):
    """What compare looks at. Every value is {key: something}, with tags and keys instead of numbers."""
    s, tags, out = world.save, {c: str(t) for c, t in world.tags.items()}, {}
    place = lambda i: world.keys[i - 1]
    real = {c: tags[c] for c in world.real()}
    land = {place(i): v for i, v in world.locations.items()}
    out["owner"] = {k: real[v["owner"]] for k, v in land.items() if v.get("owner") in real}
    for what, at in [("race", 0), ("faith", 1)]:
        out[what] = Counter()
        for i in world.locations:
            for pair, n in world.mix([i]).items():
                out[what][place(i), bare(pair[at])] += n
    out["people"] = Counter()
    for i in world.locations:
        for p in world.location_pops(i):
            culture = p["culture"]
            out["people"][place(i), (world.races[culture], peoples.number_of(world.cultures[culture]))] += p.get("size", 0)
    out["good"] = {k: v.get("raw_material") for k, v in land.items()}
    out["rank"] = {k: v.get("rank") for k, v in land.items() if v.get("owner") in real}
    out["development"] = {k: v.get("development", 0) for k, v in land.items() if v.get("owner") in real}
    kinds_of = {i: v["type"] for i, v in entries(s["townrights_manager"]).items()}
    out["works"] = {k: round(v.get("max_raw_material_workers") or 0) for k, v in land.items()}
    out["rights"] = {k: sorted(kinds_of[i] for i in v.get("town_rights") or []) for k, v in land.items()}
    out["literacy"] = Counter()                     # who can read, in thousands
    for i in world.locations:
        for p in world.location_pops(i):
            out["literacy"][place(i), p["type"]] += p.get("literacy", 0) * p.get("size", 0) / 100
    names = {k: v.get("first_name") for k, v in entries(s["character_db"]).items()}
    for what in ["advances", "laws", "reforms", "privileges", "ruler", "country faith", "capital", "values", "gold"]:
        out[what] = {}
    for c, tag in real.items():
        v = world.countries[c]
        g = v["government"]
        out["advances"][tag] = set(v.get("researched_advances") or {})
        out["laws"][tag] = {k: x["object"] for k, x in (g.get("implemented_laws") or {}).items()}
        out["reforms"][tag] = {x["object"] for x in g.get("implemented_reforms") or []}
        out["privileges"][tag] = {x["object"] for x in g.get("implemented_privileges") or []}
        out["ruler"][tag] = names.get(g.get("ruler"))
        out["country faith"][tag] = bare(world.religions[v["primary_religion"]])
        out["capital"][tag] = place(v["capital"])
        out["values"][tag] = {k: x for k, x in g["societal_values"].items() if x != UNSET}
        out["gold"][tag] = v["currency_data"].get("gold", 0)
    d = s["diplomacy_manager"]
    pairs = lambda kind: {frozenset((tags.get(r.get("first")), tags.get(r.get("second")))) for r in many(d.get(kind))}
    out["marriages"], out["mutual"] = pairs("royal_marriage"), pairs("scripted_mutual")
    out["unions"] = {frozenset(tags.get(m) for m in v["all_members"]) for v in
                     entries(s["international_organization_manager"]).values()
                     if v["type"] == "union"}
    out["wars"] = sum(w.get("previous") != "yes" for w in entries(s["war_manager"]).values())
    return out


def compare(data, now):
    """Owners, population and faiths must be those of the export (SPEC 9.4); the rest is compared as well."""
    errors, facts, land, countries = [], [], data["locations"], data["countries"]

    def same(what, then, share=1.0):
        found = now[what]
        wrong = sorted((k for k in then if found.get(k) != then[k]), key=str)
        extra = sorted((k for k in found if k not in then), key=str) if what == "owner" else []
        facts.append(f"{what} {1 - len(wrong) / max(1, len(then)):.1%}")
        if len(wrong) > (1 - share) * len(then) or extra:
            errors.append(f"{what}: {len(wrong)} of {len(then)} differ, {len(extra)} too many, as "
                          + "; ".join(f"{k}: {found.get(k)} instead of {then.get(k)}" for k in (wrong + extra)[:3]))

    def close(what, then, limit):
        """The sum of all differences as a share of the whole."""
        found = now[what]
        off = sum(abs(found.get(k, 0) - then.get(k, 0)) for k in set(found) | set(then)) / max(1e-9, sum(map(abs, then.values())))
        facts.append(f"{what} off by {off:.2%}")
        if off > limit:
            worst = sorted(set(found) | set(then), key=lambda k: (-abs(found.get(k, 0) - then.get(k, 0)), str(k)))[:3]
            errors.append(f"{what}: off by {off:.1%}, as " + "; ".join(
                f"{k}: {found.get(k, 0):.2f} instead of {then.get(k, 0):.2f}" for k in worst))

    owned = {k: v for k, v in land.items() if "owner" in v}
    camps = {k: tag for tag, o in data.get("others", {}).items() for k in o.get("land", [])}
    same("owner", {k: v["owner"] for k, v in owned.items()} | camps)
    for what, at in [("race", 2), ("faith", 3)]:
        then = Counter()
        for k, v in land.items():
            for p in v["pops"]:
                then[k, p[at]] += p[1]
        close(what, then, MOVED)
    then = Counter()
    for k, v in land.items():
        for _, n, race, _, _, people in v["pops"]:
            then[k, (race, people)] += n
    close("people", then, MOVED)
    same("good", {k: v["good"] for k, v in land.items() if v["good"]})
    same("rank", {k: v["rank"] for k, v in owned.items()})
    same("works", {k: v["works"] for k, v in owned.items() if "works" in v}, 0.99)
    same("rights", {k: v["rights"] for k, v in owned.items() if "rights" in v})
    close("development", {k: v["development"] for k, v in owned.items()}, 0.05)
    literate = Counter()
    for k, v in land.items():
        for kind, n, _, _, part, _ in v["pops"]:
            literate[k, kind] += n * part / 100
    close("literacy", literate, 0.5)                 # the game starts with the most that a place allows
    same("capital", {t: c["capital"] for t, c in countries.items()})
    same("country faith", {t: c["faith"] for t, c in countries.items()}, 0.998)     # an overlord can convert a vassal on the first day
    same("ruler", {t: data["characters"][c["government"]["ruler"]]["name"] for t, c in countries.items()
                   if "ruler" in c["government"]}, 0.98)
    # The game gives the advances of an institution at once, and the history kept those of a home_only one closed.
    from playworld import at_home
    for t, c in countries.items():
        if t in now["advances"] and any(at_home(data, k, c["capital"]) for k in content.load("play")["home_only"]):
            now["advances"][t] = now["advances"][t] & set(c["advances"])
    same("advances", {t: set(c["advances"]) for t, c in countries.items()}, 0.98)
    now["laws"] = {t: {k: v for k, v in laws.items() if k in countries.get(t, {}).get("government", {}).get("laws", {})}
                   for t, laws in now["laws"].items()}          # the build adds the laws that every country needs
    same("laws", {t: c["government"]["laws"] for t, c in countries.items()}, 0.95)
    for what in ["reforms", "privileges"]:
        same(what, {t: set(c["government"][what]) for t, c in countries.items()}, 0.95)
    close("gold", {t: c["currencies"].get("gold", 0) for t, c in countries.items()}, 0.1)
    for what, then in [("marriages", {frozenset(m[:2]) for m in data["relations"]["marriages"]}),
                       ("mutual", {frozenset(m[:2]) for m in data["relations"]["mutual"]}),
                       ("unions", {frozenset(u["members"]) for u in data["unions"] if u["type"] == "union"})]:
        facts.append(f"{what} {len(then & now[what])} of {len(then)}")
        if len(then & now[what]) < 0.9 * len(then):
            errors.append(f"{what}: only {len(then & now[what])} of {len(then)}")
    if now["wars"]:
        errors.append(f"{now['wars']} wars on the first day")
    return errors, ", ".join(facts)


def report(errors, facts):
    for e, n in Counter(re.sub(r"^\w+: ", "", e) for e in errors).items():
        if n > 5:
            print("FAIL", n, "times:", e)
    for e in errors[:20]:
        print("FAIL", e)
    print("FAILED" if errors else "OK", facts)
    return 1 if errors else 0


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    ex = sub.add_parser("extract")
    ex.add_argument("--check", action="store_true")
    ex.add_argument("--seed", type=int, default=1)
    ex.add_argument("--name", help="run in .run/results")
    bu = sub.add_parser("build")
    bu.add_argument("--check-repeat", action="store_true", help="extract and build again and compare every file")
    bu.add_argument("--seed", type=int, default=1)
    bu.add_argument("--name", help="run that world.json was made from")
    co = sub.add_parser("compare")
    co.add_argument("--seed", type=int, default=1)
    co.add_argument("--name", help="run of fu_play in .run/results, play_<seed> by default")
    a = p.parse_args(argv)
    if a.cmd == "compare":
        world = read(first_save(a.name or f"play_{a.seed}"))
        errors, facts = compare(load(a.seed), state(world))
        errors += [f"{file}: {what}" for what, file in unread(RESULTS / (a.name or f"play_{a.seed}"))]
        return report(errors, f"{world.date}: {facts}")
    if a.cmd == "build":
        made = digests(*make(a.seed))
        differ = repeats(a.seed, a.name, made) if a.check_repeat else []
        return report([f"{f} differs" for f in differ], f"{len(made)} files" + (", the same twice" if a.check_repeat else ""))
    data = extract(a.seed, a.name)
    print(write(a.seed, data))
    return report(*check_extract(a.seed, data)) if a.check else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
