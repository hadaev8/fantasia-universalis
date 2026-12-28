"""The history of a world, as script writes it to debug.log (SPEC 9.3).

    FU|<date>|<type>|<who>|<whom>|<where>|<details>

    python tools/eventlog.py NAME               how many events of each type a run has, by century
    python tools/eventlog.py NAME SCHISM        the events of one type
"""
import argparse
import re
from collections import Counter
from dataclasses import astuple, dataclass

from logcopy import read_copied
from paths import RESULTS

TYPES = ["SPAWN", "EXPAND", "WAR_START", "WAR_END", "COLLAPSE", "CIVIL_WAR", "SCHISM", "HERESY", "CONVERT", "MIRACLE",
         "DISASTER", "GOD_REL", "GRUDGE", "RACE_EXTINCT", "MARKET", "STRUCK", "CUSTOM", "WEATHER", "FORTUNE", "UPHEAVAL", "WINDFALL",
         "PEOPLE", "HOUSES", "ARMY", "END", "CAPITAL", "BATTLE", "SIEGE", "LEADER",
         "RANK", "TAKEN", "SUBJECT", "VIEW", "PRIMARY"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December"]
LINE = re.compile(r"\bFU\|([^\r\n]*)")
DATE = re.compile(r"(\d+) (\w+), (\d+)$")


@dataclass(frozen=True)
class Event:
    date: tuple                 # (year, month, day)
    type: str
    who: str = ""
    whom: str = ""
    where: str = ""
    details: str = ""

    @property
    def year(self):
        return self.date[0]


def parse_line(text):
    """The part after "FU|". Raises ValueError when it does not follow the format.

    The game leaves a "$" behind an argument of a scripted effect when there is a bar in the text.
    """
    parts = text.split("|")
    if len(parts) != 6:
        raise ValueError(f"{len(parts)} fields instead of 6: {text!r}")
    date = DATE.match(parts[0])
    if not date or date[2] not in MONTHS:
        raise ValueError(f"unknown date: {text!r}")
    if parts[1] not in TYPES:
        raise ValueError(f"unknown type: {text!r}")
    return Event((int(date[3]), MONTHS.index(date[2]) + 1, int(date[1])), *(p.replace("$", "").strip() for p in parts[1:]))


def parse(text):
    """(events without repeats in the order of the log, the lines that could not be read).

    The same line twice is one event: a copy of a rotated log may overlap with the next one, and script
    writes the end of a war once for each side.
    """
    events, bad = {}, []
    for m in LINE.finditer(text):
        if m[1].startswith("[GetDateString]"):              # script quoted in a message of the game
            continue
        try:
            events[parse_line(m[1])] = None
        except ValueError as e:
            bad.append(str(e))
    return list(events), bad


def join(parts):
    """Events of runs that continue one another. What a run did after the save that the next one began with is dropped."""
    out = []
    for events in parts:
        if events:
            start = events[0].date
            out = [e for e in out if e.date < start]
        out += events
    return list(dict.fromkeys(out))


def of_run(name):
    folder = RESULTS / name / "log"
    if not folder.exists():
        raise SystemExit(f"no log in {folder}")
    return parse(read_copied(folder))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("type", nargs="?", choices=TYPES)
    a = p.parse_args()
    events, bad = of_run(a.run)
    if a.type:
        for e in events:
            if e.type == a.type:
                print(e.year, *astuple(e)[2:], sep=" | ")
        return
    table = Counter((e.type, (e.year - 1) // 100) for e in events)
    centuries = sorted({c for _, c in table})
    print(f"{'':14}", *(f"{100 * c + 1:>6}" for c in centuries))
    for t in TYPES:
        print(f"{t:14}", *(f"{table[t, c]:>6}" for c in centuries))
    print(len(bad), "lines could not be read", bad[:3])


if __name__ == "__main__":
    main()
