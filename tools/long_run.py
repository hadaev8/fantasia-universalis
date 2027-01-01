"""A long run in parts: each goes on from the last save of the one before, so that the memory of the game starts afresh.

    python tools/long_run.py world_1 --mods fu_sim --last 1338 --saves "101|201|...|1338" --step 250 --option=-seed --option=1

A part that the memory guard or a crash stops is not lost: the next one starts from its last save. The parts are
.run/results/NAME_part1, NAME_part2 and so on. At the end their saves and logs are joined in .run/results/NAME; what a
part logged after the save where the next one began is left out, because it did not happen in the history that goes on.
The game saves at the end of the day, so the events of that day belong to the part that made the save.
With --join only the last step is made. With --resume the run goes on after the parts that are there.

Before a part starts, the saves of the part before are compressed in place (they are text, five times smaller), because the
page file grows into the free disk, and the run waits while other programs hold the memory that the game needs.
"""
import argparse
import ctypes
import json
import re
import shutil
import subprocess
import time

import eventlog
import game
import history
import segment
from logcopy import read_copied
from paths import RESULTS

NEEDED_MB = 20000        # what a late part takes at its peak (13 GB), what a save needs on top, and what the guard leaves alone
LATE, LATE_STEP = 1000, 50         # from this year on parts are no longer than this: with 100 years the game ran out of memory
DATE = re.compile(r"\bFU\w*\|(\d+) (\w+), (\d+)\|")


def parts(name):
    found = [f for f in RESULTS.glob(f"{name}_part*") if f.name.removeprefix(f"{name}_part").isdigit()]
    return sorted(found, key=lambda f: int(f.name.rsplit("part", 1)[1]))


def lines_until(text, date):
    """The lines of our log up to a date (year, month, day) and with that day, None for all of them."""
    for line in text.splitlines():
        m = DATE.search(line)
        if m and (date is None or (int(m[3]), eventlog.MONTHS.index(m[2]) + 1, int(m[1])) <= date):
            yield line


def join_log(out, found, ends):
    """ends: the year in which the next part began, None for the last one"""
    text = []
    for part, end in zip(found, ends):
        text += lines_until(read_copied(part / "log"), end and (end, 1, 1))
    (out / "log/debug.00001.log").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")


def join(name):
    """The parts as one run, as if the game had never been closed."""
    out, found = RESULTS / name, parts(name)
    (out / "log").mkdir(parents=True)
    ends = [json.loads((p / "from.json").read_text(encoding="utf-8"))["year"] for p in found[1:]] + [None]
    summaries = [json.loads((p / "summary.json").read_text(encoding="utf-8")) for p in found]
    join_log(out, found, ends)
    for part, end in zip(found, ends):
        for f in history.saves(part.name):
            if end is None or history.year_of(f) <= end:
                shutil.move(f, out / f.name)
    shutil.copy2(found[0] / "log/debug.state.json", out / "log")
    for f in found[-1].glob("*.log"):
        shutil.copy2(f, out)
    summary = summaries[-1] | dict(name=name, months=sum(s["months"] for s in summaries), parts=len(found),
                                   total_s=sum(s["total_s"] for s in summaries),
                                   peak_private_mb=max(s["peak_private_mb"] for s in summaries),
                                   log_gaps=sum(s["log_gaps"] for s in summaries))
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return summary


def stay_awake():
    """Windows does not go to sleep by itself until this program ends, whatever happens to the one that started it."""
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)         # continuous, system required


def compress(folder):
    """Windows keeps the files compressed and programs read them as before."""
    for f in folder.glob("*.eu5"):
        subprocess.run(["compact", "/c", "/exe:lzx", str(f)], capture_output=True, stdin=subprocess.DEVNULL)


def wait_for_memory(needed=NEEDED_MB, hours=3, pause=60):
    """Wait until the system can promise what the game needs. After the time is over the part is tried all the same."""
    for i in range(int(hours * 3600 / pause) if pause else hours):
        if game.headroom_mb() >= needed:
            return True
        if not i:
            print(f"waiting for memory: {game.headroom_mb()} of {needed} MB can be promised", flush=True)
        time.sleep(pause)
    return False


def segment_run(*args, tries=3, pause=120, **kwargs):
    """segment.run, once more after a while if Steam did not start the game: nobody may be there, and no internet either."""
    for left in reversed(range(tries)):
        try:
            return segment.run(*args, **kwargs)
        except SystemExit as error:
            if not left:
                raise
            print(f"{error}; trying again", flush=True)
            time.sleep(pause)


def run(name, mods, first, last, saves, step, options, limit_h, resume=False):
    if (RESULTS / name).exists() or parts(name) and not resume:
        raise SystemExit(f"{name} is there already; rename it first")
    stay_awake()
    done = parts(name)
    load = history.saves(done[-1].name)[-1] if done else None
    now, number, failed = history.year_of(load) if load else first, len(done), 0
    while now < last:
        number += 1
        end = min(last, now + (min(step, LATE_STEP) if now >= LATE else step))
        stops = sorted({y for y in saves if y > now} | {end})
        part = f"{name}_part{number}"
        wait_for_memory()
        s = segment_run(part, mods, (end - now) * 12 + 1, "|".join(map(str, stops)), load, limit_s=limit_h * 3600, options=options)
        (RESULTS / part / "from.json").write_text(json.dumps({"year": now, "save": load and load.name}), encoding="utf-8")
        made = history.saves(part)
        print(json.dumps(s | {"from": now, "last_save": made and history.year_of(made[-1])}), flush=True)
        if not made:                            # not even one save: once more from the same place, then give up
            failed += 1
            shutil.rmtree(RESULTS / part)
            number -= 1
            if failed == 2:
                raise SystemExit("two parts in a row without a save")
            continue
        load, now, failed = made[-1], history.year_of(made[-1]), 0
        for f in segment.SAVES.glob("scheduled_save*"):         # the copy that the game was started from
            f.unlink()
        compress(RESULTS / part)
    return join(name)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("name")
    p.add_argument("--mods", nargs="*", default=["fu_sim"])
    p.add_argument("--first", type=int, default=1)
    p.add_argument("--last", type=int)
    p.add_argument("--saves", default="")
    p.add_argument("--step", type=int, default=250, help="years in a part")
    p.add_argument("--option", action="append", default=[])
    p.add_argument("--limit", type=float, default=6, help="hours for one part")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--join", action="store_true")
    a = p.parse_args()
    print(json.dumps(join(a.name) if a.join else run(
        a.name, a.mods, a.first, a.last, [int(y) for y in a.saves.split("|") if y], a.step, " ".join(a.option).split(),
        a.limit, a.resume)))
