"""Build mods from mod_src/ into the neighbouring mod/ folder.

    python tools/build.py fu_probe
    python tools/build.py fu_sim --seed 1
"""
import argparse
import ast
import json
import shutil
from functools import cache
from pathlib import Path

import assimilation
import common
import fast_ticks
import game
import playworld
import probe_world
import simworld
import trial
import vanilla
from paths import MOD_DIR, MOD_SRC, ROOT, USERDIR

BOM = b"\xef\xbb\xbf"
SCRIPT_SUFFIXES = {".txt", ".yml", ".gui"}
MARKER = ".fu_build"                       # proves that we created a folder and may clear it
GAME_VERSION = "1.4.*"

# build name -> source layers, later layers win
BUILDS = {
    "fu_assimilation": ["assimilation"],    # paired minorities in the M0 world
    "fu_probe": ["probe"],                 # own world, vanilla databases left in place
    "fu_strip": ["probe", "strip"],        # the same world with vanilla content removed
    "fu_flood": ["probe", "flood"],        # the same world that floods debug.log
    "fu_fast": ["probe", "fast"],          # the same world with frame drawing during ticks switched off
    "fu_dense": ["dense"],                 # 600 neighbouring countries, for diplomacy
    "fu_sim": ["common", "sim"],           # a generated world in year 1, for the simulation
    "fu_quick": ["common", "sim", "quick"],     # the same, but centuries of events happen within decades, for tests
    "fu_play": ["common", "play"],         # what a history left behind, for the player (tools/export.py)
    "fu_trial": ["trial"],                 # above fu_play: makes things happen that a short run would not see (tools/trial.py)
    **{f"fu_trial_{x}": [f"trial_{x}"] for x in trial.TOPICS},      # the same for one item of the plan
}
WORLDS = {name for name, layers in BUILDS.items() if "common" in layers}  # builds made from worlds/<seed>
SEEDED = {layer for name in WORLDS for layer in BUILDS[name]}         # layers that need the seed of a world
GENERATED = {"common": common.generate, "sim": simworld.generate, "play": playworld.generate, "quick": simworld.generate_quick,
             "assimilation": assimilation.generate,
             "probe": probe_world.generate, "strip": probe_world.generate_strip,
             "flood": probe_world.generate_flood,
             "fast": fast_ticks.generate,
             "dense": probe_world.generate_dense, "trial": trial.generate,
             **{f"trial_{x}": f for x, f in trial.TOPICS.items()}}     # layer -> function returning {path: text or bytes}


@cache
def imported(module):
    """The tools that a tool imports, inside functions too, but not those that it needs only as a program of its own."""
    found = set()
    for top in ast.parse((ROOT / "tools" / f"{module}.py").read_text(encoding="utf-8")).body:
        if not (isinstance(top, ast.If) and "__name__" in ast.unparse(top.test)):
            for node in ast.walk(top):
                found |= {a.name for a in node.names} if isinstance(node, ast.Import) else {
                    node.module} if isinstance(node, ast.ImportFrom) else set()
    return {m for m in found if (ROOT / "tools" / f"{m}.py").exists()}


def tools_of(name):
    """The tools that make a build. Not by what is loaded: some are imported only when the build is made."""
    found = {"build"} | ({"vanilla"} if name in WORLDS else set())      # build imports the generators of every build, so it is not followed
    todo = {GENERATED[layer].__module__ for layer in BUILDS[name] if layer in GENERATED} | found - {"build"}
    while todo:
        module = todo.pop()
        found.add(module)
        todo |= imported(module) - found
    return found


def newer_sources(name, mod_dir=MOD_DIR):
    """Files of the sources that were changed after the build was made: a run would test the old rules without a word."""
    marker = mod_dir / name / MARKER
    if name not in BUILDS or not marker.exists():
        return []
    made = marker.stat().st_mtime
    files = [f for layer in BUILDS[name] if (MOD_SRC / layer).exists() for f in (MOD_SRC / layer).rglob("*") if f.is_file()]
    files += (ROOT / "data").glob("*.yaml")
    files += [ROOT / "tools" / f"{module}.py" for module in tools_of(name)]
    return sorted(f.name for f in files if f.stat().st_mtime > made)


def metadata(name, layer_dirs):
    meta = {
        "name": name,
        "id": f"fantasia_universalis.{name}",
        "version": "0.0.1",
        "supported_game_version": GAME_VERSION,
        "short_description": "Fantasia Universalis technical build",
        "tags": ["Overhaul"],
        "relationships": [],
        "game_custom_data": {},
    }
    for layer in layer_dirs:
        extra = layer / "metadata.json"
        if extra.exists():
            meta.update(json.loads(extra.read_text(encoding="utf-8")))
    return meta


def clear(target):
    if target.exists():
        if not (target / MARKER).exists():
            raise SystemExit(f"{target} was not made by build.py; not touching it")
        shutil.rmtree(target)


def needs_bom(rel):
    """Script files need a BOM; files of a bookmark's setup folder must not have one (M0)."""
    parts = Path(rel).parts
    in_bookmark_setup = parts[:2] == ("main_menu", "setup") and parts[2] != "templates"
    return Path(rel).suffix in SCRIPT_SUFFIXES and not in_bookmark_setup


def write(target, rel, data):
    out = target / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if needs_bom(rel):
        data = BOM + data.removeprefix(BOM).replace(b"\r\n", b"\n")
    out.write_bytes(data)


def in_use(target, playsets=USERDIR / "playsets.json"):
    """A game that loads a half-written folder crashes, and a long run starts the game again at every part."""
    return playsets.exists() and f"{target.as_posix()}/" in playsets.read_text(encoding="utf-8") and bool(game.pids())


def build(name, mod_dir=MOD_DIR, src=MOD_SRC, seed=1, categories=None):
    """categories: which vanilla content to remove from a generated world, None for all (mod_src/common/vanilla.yaml)."""
    layers = [src / layer for layer in BUILDS[name]]
    missing = [str(p) for p in layers if not p.is_dir() and p.name not in GENERATED]
    if missing:
        raise SystemExit(f"missing sources: {missing}")
    target = Path(mod_dir) / name
    if in_use(target):
        raise SystemExit(f"a running game was started with {name}; rebuild it after that run")
    clear(target)
    target.mkdir(parents=True)
    (target / MARKER).write_text("made by tools/build.py; safe to delete\n", encoding="utf-8")
    cleaned = vanilla.generate(categories, name) if name in WORLDS else {"files": {}, "folders": []}
    for rel, text in cleaned["files"].items():
        write(target, rel, text.encode("utf-8"))
    for layer in layers:
        made = GENERATED.get(layer.name, dict)(**({"seed": seed} if layer.name in SEEDED else {}))
        for rel, text in made.items():
            write(target, rel, text if isinstance(text, bytes) else text.encode("utf-8"))
        for f in sorted(layer.rglob("*")):
            rel = f.relative_to(layer)
            if f.is_dir() or f.name == ".gitkeep" or rel in (Path("metadata.json"), Path("vanilla.yaml")):
                continue
            write(target, rel, f.read_bytes())
    meta_file = target / ".metadata" / "metadata.json"
    meta_file.parent.mkdir()
    meta = metadata(name, layers)
    if cleaned["folders"]:
        meta["game_custom_data"]["replace_paths"] = cleaned["folders"]
    meta_file.write_text(json.dumps(meta, indent="\t", ensure_ascii=False), encoding="utf-8")
    return target


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("names", nargs="*", default=list(BUILDS))
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--categories", help="remove only these categories of vanilla content, as in world,religion")
    a = p.parse_args()
    for name in a.names:
        print(build(name, seed=a.seed, categories=a.categories and a.categories.split(",")))
