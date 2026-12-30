"""Group the script errors of a run, so that thousands of repeats become a short list.

    python tools/errorlog.py sim01              the files with most errors
    python tools/errorlog.py sim01 --file auto_modifiers/country.txt
"""
import argparse
import re
import sys
from collections import Counter, defaultdict

from paths import RESULTS

START = re.compile(r"^\[\d\d:\d\d:\d\d\](?:\[[A-Z]\])?\[([\w.]+):(\d+)\]:? ?(.*)")
PLACE = re.compile(r"((?:common|events|setup|gui|gfx|map_data|localization|music|sound|in_game|main_menu|loading_screen)"
                   r"/[\w/.\- ]+?\.(?:txt|gui|yml|csv|map|info|asset|settings|dds))(?::(\d+)| line:? (\d+)|[^\n]*?line:? (\d+))?")


def messages(run):
    """Each error of a run as one text. game.log has them all; error.log is cut at 6 MB."""
    folder = RESULTS / run
    files = [folder / "game.log"]
    if not files[0].exists():
        files = sorted(folder.glob("error.*.log"), reverse=True) + [folder / "error.log"]
    for path in files:
        current = []
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if START.match(line):
                    if current:
                        yield "".join(current)
                    current = [line]
                elif current:
                    current.append(line)
        if current:
            yield "".join(current)


def group(run):
    """{file: Counter of (line, message)}. Messages without a file are under the source of the game."""
    out = defaultdict(Counter)
    for text in messages(run):
        if "Dynamic name loc key" in text:      # 17 thousand notices about names in removed languages
            continue
        head = START.match(text)
        place = PLACE.search(text)
        what = re.sub(r"\[\d\d:\d\d:\d\d\]", "", text.strip())
        what = re.sub(r"\s+", " ", what.split("]:", 1)[-1])[:240]
        if place:
            out[place[1]][int(place[2] or place[3] or place[4] or 0), what] += 1
        else:
            out["(" + head[1] + ")"][int(head[2]), re.sub(r"\d+", "N", what)] += 1
    return out


# Notices about our keys that are right as they are.
EXPECTED = ["Culture has no pops in the setup: fu_",            # free slots of peoples; the dead rise later
            "_maintenance => produces", "# fu_repair_set_of_",    # the game lists the recipes of every building
            "has been queued twice with the same data",         # the game calls a hook twice on one day, for two reforms
            "'var:schismatic_clergy_rebel'",                    # a vanilla hook reads its variable before it exists
            # a vanilla hook at the end of a war; our own checks that both sides still exist
            "'scope:winner' returned an invalid object Script location: common/on_action/_hardcoded.txt"]


def own(run):
    """Errors that concern this mod: its files and keys all begin with fu_."""
    return Counter(what for c in group(run).values() for (_, what), n in c.items() for _ in range(n)
                   if "fu_" in what and not any(e in what for e in EXPECTED))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--file", help="show the errors of files whose path contains this")
    p.add_argument("--top", type=int, default=40)
    a = p.parse_args()
    groups = group(a.run)
    total = Counter({f: sum(c.values()) for f, c in groups.items()})
    print(sum(total.values()), "errors in", len(total), "files")
    for f, n in total.most_common(None if a.file else a.top):
        if a.file and a.file not in f:
            continue
        shown = groups[f].most_common(a.top if a.file else 1)
        print(f"{n:7} {f} ({len(groups[f])} kinds)")
        for (line, what), k in shown:
            print(f"        {k:6} line {line}: {what[:200]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
