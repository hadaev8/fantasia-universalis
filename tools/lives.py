"""Lives of countries and peoples, from the log of a history (SPEC 9.3, 9.4). A tag and a slot are used again and again.

countries(events) returns {number: life}, peoples(events, homes) a list of lives. Dates are lists [year, month, day].
A log from before the numbers gives no countries.
"""


def _date(e):
    return list(e.date)


def countries(events):
    lives, now = {}, {}                             # now: {tag: number} of the countries that live
    for e in events:
        words = e.details.split()
        if e.type == "SPAWN" and len(words) == 4:
            why, number, people, faith = words
            lives[int(number)] = {"tag": e.who, "born": _date(e), "why": why, "parent": now.get(e.whom) if e.whom else None,
                                  "people": people, "faith": faith, "capitals": [[_date(e), e.where]]}
            now[e.who] = int(number)
        elif e.type == "CAPITAL" and len(words) in (2, 3) and int(words[1]) in lives:
            lives[int(words[1])]["capitals"].append([_date(e), e.where])
        elif e.type == "END" and len(words) == 4 and int(words[1]) in lives:
            how, number, people, most = words
            lives[int(number)] |= {"ended": _date(e), "how": how, "by": now.get(e.whom) if e.whom else None,
                                   "last_people": people, "last_capital": e.where, "most": int(float(most))}
            if now.get(e.who) == int(number):
                del now[e.who]
    return lives


def living(lives):
    """{tag: number}"""
    return {v["tag"]: n for n, v in lives.items() if "ended" not in v}


def number(country):
    """The number that a country of a save carries, None before its first yearly pulse."""
    for x in (country.get("variables") or {}).get("data", []):
        if x["flag"] == "fu_life":
            return int(x["data"]["identity"]) // 100000
    return None


def settle(lives, saved, date):
    """{key: number} of the countries in a save, {key: (number, tag, people, faith, capital)}. A revolt that wins gets another tag
    without a word in the log, even one that is in use, so the number decides. A country that the game made in the last year has none: it gets its life here."""
    now = {}
    for key, (n, tag, people, faith, capital) in saved.items():
        if n is None:
            n = max(lives, default=0) + 1
            lives[n] = {"born": date, "why": "other", "parent": None, "people": people, "faith": faith, "capitals": [[date, capital]]}
        if n in lives:
            lives[n]["tag"] = tag
            now[key] = n
    for n in {n for n, v in lives.items() if "ended" not in v} - set(now.values()):       # one in some thousands goes without any hook of the game
        one = lives[n]
        lives[n] |= {"ended": date, "how": "landless", "by": None, "last_people": one["people"],
                     "last_capital": one["capitals"][-1][1], "most": 1}
    return now


def until(events, date):
    """The events up to the day of a save. The game goes on for some days after the last one. date: (year, month, day)"""
    return [e for e in events if tuple(e.date) <= tuple(date)]


def peoples(events, homes, start=(1, 1, 1)):
    """homes: {slot: place} of year 1. parent and into are places in the list."""
    out = [{"slot": s, "born": list(start), "parent": None, "home": place} for s, place in sorted(homes.items())]
    now = {life["slot"]: i for i, life in enumerate(out)}
    for e in events:
        if e.type != "PEOPLE":
            continue
        if e.details == "born":
            out.append({"slot": e.who, "born": _date(e), "parent": now.get(e.whom), "home": e.where})
            now[e.who] = len(out) - 1
        elif e.who in now:
            out[now.pop(e.who)] |= {"ended": _date(e), "into": now.get(e.whom)}
    return out
