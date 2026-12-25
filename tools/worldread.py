"""World facts taken from a save: countries, owners, population."""
from collections import defaultdict

from savefile import Save


def _db(section):
    return {k: v for k, v in section["database"].items() if isinstance(v, dict)}


class World:
    def __init__(self, path):
        s = self.save = Save(path)
        self.date = str(s["metadata"]["date"])
        self.pops = _db(s["population"])
        self.locations = {k: v for k, v in s["locations"]["locations"].items() if isinstance(v, dict)}
        self.keys = s["metadata"]["compatibility"]["locations"]     # location 1 is the first of them
        countries = s["countries"]
        self.tags = countries["tags"]
        self.by_tag = {v: k for k, v in self.tags.items()}
        self.countries = _db(countries)
        self.cultures = {k: v["name"] for k, v in _db(s["culture_manager"]).items()}
        self.religions = {k: v["key"] for k, v in _db(s["religion_manager"]).items()}

    def location_pops(self, loc_id):
        return [self.pops[i] for i in self.locations[loc_id].get("population", {}).get("pops") or [] if i in self.pops]

    def goods(self):
        """{location key: its raw good}"""
        return {self.keys[int(i) - 1]: loc["raw_material"] for i, loc in self.locations.items() if "raw_material" in loc}

    def owned(self):
        out = defaultdict(list)
        for i, loc in self.locations.items():
            if loc.get("owner") is not None:
                out[loc["owner"]].append(i)
        return out

    def mix(self, loc_ids):
        """{(race, faith): thousands}"""
        out = defaultdict(float)
        for i in loc_ids:
            for p in self.location_pops(i):
                out[self.cultures[p["culture"]], self.religions[p["religion"]]] += p.get("size", 0)
        return dict(out)
