"""Take historical content out of the vanilla scripts (SPEC 10.3).

mod_src/common/vanilla.yaml names what goes. Other vanilla scripts still refer to it, so each file that does is
copied into the build with those references resolved: a condition on something that does not exist becomes
"always = no", an effect with it is dropped. The rest of the file, comments included, stays as it was.

    python tools/vanilla.py                 what would be removed and rewritten
    python tools/vanilla.py --show in_game/common/auto_modifiers/country.txt
"""
import argparse
import difflib
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from functools import cache

import yaml

from paths import GAME_DIR, MOD_SRC, RUN_DIR

TOKEN = re.compile(r'#[^\n]*|"(?:[^"\\]|\\.)*"|[{}]|\?=|!=|>=|<=|==|[=<>]|[^\s{}=<>!?#"]+|[!?]')
OPERATORS = {"=", "?=", "!=", ">=", "<=", "==", "<", ">"}
WORD_BLOCKS = {"rgb", "hsv", "hsv360", "hex", "LIST"}        # "color = rgb { 1 2 3 }"

# folder of in_game/common -> prefix by which script refers to its keys, as in "religion:catholic"
PREFIXES = {"religions": "religion", "religion_groups": "religion_group", "gods": "god", "cultures": "culture",
            "culture_groups": "culture_group", "languages": "language", "situations": "situation",
            "disasters": "disaster_type", "religious_aspects": "religious_aspect", "religious_schools": "religious_school",
            "religious_figures": "religious_figure", "religious_focuses": "religious_focus",
            "religious_factions": "religious_faction", "holy_sites": "holy_site", "holy_site_types": "holy_site_type",
            "international_organizations": "international_organization_type", "avatars": "avatar",
            "missions": "mission", "formable_countries": "formable_country", "resolutions": "resolution",
            "international_organization_special_statuses": "special_status",
            "religious_order_types": "religious_order_type", "religious_order_callings": "calling",
            "language_families": "language_family", "generic_actions": "generic_action", "laws": "law",
            "decisions": "decision", "casus_belli": "casus_belli"}
# Things that the vanilla world folder of 1337 creates. Ours does not, so every reference to one is void.
ONLY_IN_SETUP = {"character", "dynasty", "work_of_art", "international_organization"}

TRIGGERS = re.compile(r"(limit|trigger|potential|allow|visible|enabled|is_valid|valid|filter|AND|OR|NOT|NOR|NAND"
                      r"|and|or|not|\w+_visible|\w+_enabled|remove_if|show_if|show_message_if|candidate_country|locked|priority|ai_prerequisite|allowed_locations"
                      r"|can_\w+|is_\w+|any_\w+|all_\w+|\w+_trigger|trigger_if|trigger_else_if|trigger_else"
                      r"|\w*_potential|\w*_allow|hidden_trigger|exists|will_\w+)$")
EFFECTS = re.compile(r"(effect|immediate|after|option|on_\w+|every_\w+|random_\w+|ordered_\w+|hidden_effect|\w+_effect"
                     r"|complete|abandon|start_effect|while)$")
VALUES = re.compile(r"(ai_will_do|ai_chance|weight|chance|weight_multiplier|scales_with|\w*_weight|\w*_score|\w*_chance"
                    r"|mean_time_to_happen|scale|score|desire|\w+_desire|order_by)$")
ARITHMETIC = {"value", "add", "subtract", "multiply", "divide", "min", "max", "modulo", "factor", "base", "modifier",
              "round", "ceiling", "floor", "desc", "format", "abs"}
START = {"scripted_triggers": "trigger", "scripted_effects": "effect", "script_values": "value"}
# Conditions with arguments, as in "has_special_status_in_international_organization = { type = x }", unlike blocks
# that hold conditions. The keys of common/scripted_triggers belong here too.
WITH_ARGUMENTS = re.compile(r"((country_)?(has|had)_\w+|num_of_\w+|relative_\w+|is_in_same_\w+"
                            r"|\w+_(percentage|population)(_in_country)?)$")
EVENT = re.compile(r"[\w-]+\.\d+$")


class Node:
    """key op value; a loose word has no op. A value is a word or a list of nodes."""
    __slots__ = ("key", "op", "value", "start", "end", "inner")

    def __init__(self, key, op, value, start, end, inner=None):
        self.key, self.op, self.value, self.start, self.end, self.inner = key, op, value, start, end, inner


def parse(text):
    """The nodes of a file with their places in the text."""
    tokens = [m for m in TOKEN.finditer(text) if m[0][0] != "#"]
    i = 0

    def many():
        nonlocal i
        out = []
        while i < len(tokens) and tokens[i][0] != "}":
            first = tokens[i]
            i += 1
            if first[0] == "{":                                 # a block without a key
                body, end = inside()
                out.append(Node("", "", body, first.start(), end, first.end()))
                continue
            if i < len(tokens) and tokens[i][0] in OPERATORS:
                op = tokens[i][0]
                i += 1
                if i >= len(tokens) or tokens[i][0] == "}":
                    out.append(Node(first[0], op, "", first.start(), tokens[i - 1].end()))
                    continue
                word = tokens[i]
                i += 1
                if word[0] in WORD_BLOCKS and i < len(tokens) and tokens[i][0] == "{":
                    i += 1
                    _, end = inside()
                    out.append(Node(first[0], op, word[0], first.start(), end))
                elif word[0] == "{":
                    body, end = inside()
                    out.append(Node(first[0], op, body, first.start(), end, word.end()))
                else:
                    out.append(Node(first[0], op, word[0], first.start(), word.end()))
            else:
                out.append(Node(first[0], "", None, first.start(), first.end()))
        return out

    def inside():
        nonlocal i
        body = many()
        end = tokens[i].end() if i < len(tokens) else len(text)
        i += 1
        return body, end

    out = []
    while i < len(tokens):
        out += many()
        i += 1                                                  # a stray closing brace, as in some vanilla files
    return out


# --- what goes ----------------------------------------------------------------------------------

@cache
def roots():
    """The game and its add-ons; all of them are read by the game."""
    return [GAME_DIR, *sorted(d for d in (GAME_DIR / "dlc").iterdir() if d.is_dir())]


@cache
def sources():
    """{path in the game: file} of all scripts that may refer to removed content."""
    out = {}
    for root in roots():
        for part in ["in_game/common", "in_game/events", "main_menu/common"]:
            for f in sorted((root / part).rglob("*.txt")) if (root / part).exists() else []:
                out[f.relative_to(root).as_posix()] = f
    return out


def load(rel):
    return sources()[rel].read_text(encoding="utf-8-sig", errors="replace")


@cache
def tree(rel):
    return parse(load(rel))


@cache
def settings():
    return yaml.safe_load((MOD_SRC / "common/vanilla.yaml").read_text(encoding="utf-8"))


def plan(categories=None, build=None):
    """What the chosen categories take away or change; None means all: {folders, files, drop, disable, change, replace}.
    A category with `builds` holds for these builds only."""
    out = {"folders": [], "files": [], "drop": [], "disable": {}, "change": {}, "replace": {}}
    for name, c in settings()["categories"].items():
        if build in c.get("builds", [build]) and (categories is None or name in categories):
            out["folders"] += c.get("folders", [])
            out["files"] += [rel for pattern in c.get("files", []) for rel in expand(pattern)]
            out["drop"] += c.get("drop", [])
            out["disable"].update(c.get("disable", {}))
            out["change"].update(c.get("change", {}))
            out["replace"].update(c.get("replace", {}))
    return out


def expand(pattern):
    """A file, or every file of a folder except some: "folder/* -a -b"."""
    path, *kept = pattern.split()
    if not path.endswith("/*"):
        if path not in sources():
            raise SystemExit(f"vanilla.yaml: no file {path}")
        return [path]
    folder = path[:-1]
    names = {folder + k[1:] + ".txt" for k in kept}
    found = [rel for rel in sources() if rel.startswith(folder) and "/" not in rel[len(folder):]]
    if not found or names - set(found):
        raise SystemExit(f"vanilla.yaml: {pattern}: no such files {sorted(names - set(found))}")
    return [rel for rel in found if rel not in names and "readme" not in rel]


@cache
def scripted(folder):
    """Names of the triggers or effects that the game defines in script."""
    return {n.key for rel in sources() if rel.startswith(f"in_game/common/{folder}/") for n in tree(rel) if n.op}


def in_folder(rel, folders):
    """Replacing a folder does not touch the folders inside it."""
    parent = rel.rsplit("/", 1)[0]
    return parent in {f"in_game/{f}" for f in folders} | {f"main_menu/{f}" for f in folders}


def missing(folders, files):
    """{prefix: keys that no longer exist}; "tag" and "event" are kinds of their own."""
    gone, kept = defaultdict(set), defaultdict(set)
    for rel in sources():
        lost = rel in files or in_folder(rel, folders)
        parts = rel.split("/")
        if parts[1] == "events":
            if lost:
                gone["event"] |= {n.key for n in tree(rel) if EVENT.match(n.key)}
        elif parts[0] == "in_game" and parts[2] in PREFIXES:
            keys = gone if lost else kept
            for n in tree(rel):
                if n.op and isinstance(n.value, list):
                    keys[PREFIXES[parts[2]]].add(n.key)
                    for d in n.value if parts[2] == "languages" else []:
                        if d.key == "dialects" and isinstance(d.value, list):
                            keys["dialect"] |= {x.key for x in d.value if x.op}
                    if parts[2] == "laws":
                        keys["policy"] |= {x.key for x in n.value if isinstance(x.value, list)}
    if "setup/countries" in folders:
        for root in roots():
            for f in (root / "in_game/setup/countries").glob("*.txt"):
                if f.name != "_default.txt":
                    gone["c"] |= {n.key for n in parse(f.read_text(encoding="utf-8-sig", errors="replace")) if n.op}
    return {k: v - kept[k] for k, v in gone.items() if v - kept[k]}


# --- references ---------------------------------------------------------------------------------

class Rewriter:
    def __init__(self, gone, drop=(), disable=None, change=None, replace=None):
        self.gone, self.drop, self.disable, self.change = gone, set(drop), disable or {}, change or {}
        self.replace = replace or {}
        self.links = re.compile(r"(?<![\w:])(" + "|".join(sorted([*gone, *ONLY_IN_SETUP], key=len, reverse=True))
                                + r"):([\w-]+)")
        self.bare = defaultdict(set)            # key of a statement -> names that no longer exist after it
        for prefix, keys in settings()["bare"].items():
            for key in keys:
                self.bare[key] |= gone.get(prefix, set())
        self.lists = {key: set().union(*(gone.get(p, set()) for p in kinds)) for key, kinds in settings()["lists"].items()}

    def void(self, word):
        """Does a word refer to something that is gone?"""
        if not isinstance(word, str) or not word:
            return False
        if any(prefix in ONLY_IN_SETUP or name in self.gone.get(prefix, ()) for prefix, name in self.links.findall(word)):
            return True
        return word.strip('"') in self.gone.get("event", ())

    def is_void(self, node):
        """The same for a whole statement, "tag = SWE" included, where the kind follows from the key."""
        return (self.void(node.key) or isinstance(node.value, str)
                and (self.void(node.value) or node.value.strip('"') in self.bare.get(node.key, ())))

    def edits(self, nodes, kind, out, nested=False):
        """Collect (start, end, new text) for a list of nodes."""
        self.close(nodes, out)
        for n in nodes:
            void = self.is_void(n) or n.op and n.key in self.drop
            if not void and isinstance(n.value, list):
                void = any(c.key == "type" and c.value in self.gone.get(prefix, ()) for prefix, keys in
                           settings()["arguments"].items() if n.key.endswith(tuple(keys)) for c in n.value)
            if not void and isinstance(n.value, list) and kind == self.kind_inside(n.key, kind) == "effect":
                # An effect whose object is gone goes as a whole: trigger_event_silently = { id = x.1 days = 5 }
                void = any(c.op and (c.key in ("id", "type", "religion", "culture", "target", "tag", "event", "situation",
                                               "special_status", "international_organization")
                                     or n.key in scripted("scripted_effects")) and self.is_void(c) for c in n.value)
            elif not void and isinstance(n.value, list) and kind == "trigger" and nested:
                void = (WITH_ARGUMENTS.match(n.key) or n.key in scripted("scripted_triggers")) \
                    and any(c.op and self.is_void(c) for c in n.value)
            elif not void and n.key == "dynamic_historical_event":      # when an event comes, and to which countries
                tags = [c for c in n.value if c.key == "tag"]
                void = "c" in self.gone and tags        # formable countries such as SPA are defined nowhere
            if void:
                if kind == "trigger" and n.op:
                    out.append((n.start, n.end, "always = yes" if n.op == "!=" else "always = no"))
                elif kind == "value" and n.key == "value":
                    out.append((n.start, n.end, "value = 0"))
                else:
                    out.append((n.start, n.end, ""))
            elif isinstance(n.value, list):
                if n.key in self.lists:
                    out += [(w.start, w.end, "") for w in n.value if not w.op and w.key in self.lists[n.key]]
                else:
                    self.edits(n.value, self.kind_inside(n.key, kind), out, True)
        return out

    def close(self, nodes, out):
        """A thing that only removed peoples might use must not become open to all."""
        for key, gate in settings()["whitelists"].items():
            listed = [n for n in nodes if n.key == key and n.op]
            names = [w for n in listed for w in ([c.key for c in n.value] if isinstance(n.value, list) else [n.value])]
            if names and all(name in self.lists.get(key, ()) or name in self.bare.get(key, ()) for name in names):
                self.shut(nodes, gate, listed[0].start, out)

    @staticmethod
    def shut(nodes, gate, at, out):
        """Make the condition "gate" of a thing false; write one at the place "at" if it has none."""
        for n in nodes:
            if n.key == gate and isinstance(n.value, list):
                out.append((n.inner, n.inner, " always = no"))
                return
        out.append((at, at, f"{gate} = {{ always = no }} "))

    @staticmethod
    def kind_inside(key, kind):
        if kind == "value" and key in ARITHMETIC | {"if", "else_if", "else"}:
            return kind
        if TRIGGERS.match(key) and not (kind == "effect" and key.startswith(("is_", "can_"))):
            return "trigger"
        if VALUES.match(key):
            return "value"
        if EFFECTS.match(key) and kind != "trigger":
            return "effect"
        return kind

    def rewrite(self, rel):
        """The new text of a file, or None when nothing in it has to change."""
        folder = rel.split("/")[2] if rel.count("/") > 2 else ""
        edits = self.edits(tree(rel), START.get(folder, "data"), [])
        for key in self.disable.get(rel, []):
            [thing] = [n for n in tree(rel) if n.key == key]
            self.shut(thing.value, "trigger" if folder == "on_action" else "potential", thing.inner, edits)
        for key, statements in self.change.get(rel, {}).items():
            [thing] = [n for n in tree(rel) if n.key == key]
            for name, value in statements.items():
                there = [n for n in thing.value if n.key == name]
                edits.append((there[0].start, there[0].end, f"{name} = {value}") if there
                             else (thing.inner, thing.inner, f" {name} = {value}"))
        if not edits and rel not in self.replace:
            return None
        text, out, at = load(rel), [], 0
        for start, end, new in sorted(edits):
            if start < at:
                raise ValueError(f"{rel}: two changes of the same text near {text[start:start + 60]!r}")
            out += [text[at:start], new]
            at = end
        text = "".join(out) + text[at:]
        for old, new in self.replace.get(rel, {}).items():
            if old not in text:
                raise ValueError(f"{rel} has changed: there is no {old!r}")
            text = text.replace(old, new)
        return text


def make(categories=None, build=None):
    """{"files": {path: text} of emptied and rewritten files, "folders": folders for replace_paths}"""
    p = plan(categories, build)
    rewriter = Rewriter(missing(p["folders"], set(p["files"])), p["drop"], p["disable"], p["change"], p["replace"])
    out = {rel: "# Removed by Fantasia Universalis\n" for rel in p["files"] if not in_folder(rel, p["folders"])}
    for rel in sources():
        if rel not in out and not in_folder(rel, p["folders"]):
            text = rewriter.rewrite(rel)
            if text is not None:
                out[rel] = text
    return {"files": out, "folders": p["folders"]}


def generate(categories=None, build=None):
    """make(), kept in .run/cache: it depends only on the game, this file and vanilla.yaml."""
    build = build if any(build in c.get("builds", []) for c in settings()["categories"].values()) else None      # one cache for all others
    stamp = hashlib.sha256(repr((categories, build)).encode())
    for f in [__file__, MOD_SRC / "common/vanilla.yaml"]:
        stamp.update(open(f, "rb").read())
    for rel, f in sources().items():
        stat = f.stat()
        stamp.update(f"{rel} {stat.st_size} {stat.st_mtime_ns}".encode())
    kept = RUN_DIR / "cache" / f"vanilla_{'all' if categories is None else '_'.join(categories) or 'none'}{f'_{build}' if build else ''}.json"
    if kept.exists():
        data = json.loads(kept.read_text(encoding="utf-8"))
        if data["stamp"] == stamp.hexdigest():
            return data
    data = {"stamp": stamp.hexdigest(), **make(categories, build)}
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(json.dumps(data), encoding="utf-8")
    return data


def bare_references():
    """Which statements name removed things without a prefix: a help for filling "bare" in vanilla.yaml."""
    p = plan()
    folders, files = p["folders"], set(p["files"])
    gone, found = missing(folders, files), defaultdict(Counter)

    def walk(nodes, rel):
        for n in nodes:
            if isinstance(n.value, list):
                walk(n.value, rel)
            elif isinstance(n.value, str):
                for prefix, keys in gone.items():
                    if n.value.strip('"') in keys and prefix != "event":
                        found[prefix, n.key][rel.split("/")[2]] += 1

    for rel in sources():
        if rel not in files and not in_folder(rel, folders):
            walk(tree(rel), rel)
    return found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--show", help="the changes in one file")
    p.add_argument("--bare", action="store_true", help="statements that name removed things without a prefix")
    a = p.parse_args()
    if a.bare:
        for (prefix, key), where in sorted(bare_references().items(), key=lambda x: -sum(x[1].values())):
            print(f"{sum(where.values()):6} {prefix:32} {key:36} {dict(where.most_common(4))}")
        return
    data = generate()
    made, folders = data["files"], data["folders"]
    if a.show:
        print("\n".join(difflib.unified_diff(load(a.show).splitlines(), made[a.show].splitlines(), lineterm="", n=1)))
        return
    emptied = [r for r, t in made.items() if t.startswith("# Removed")]
    print(len(folders), "folders replaced,", len(emptied), "files emptied,", len(made) - len(emptied), "rewritten")
    print(Counter(r.split("/")[2] for r in made if r not in emptied).most_common(60))


if __name__ == "__main__":
    main()
