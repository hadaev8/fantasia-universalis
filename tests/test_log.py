import re

import pytest

import eventlog
from eventlog import Event

HEAD = "[10:00:01][jomini_effect_impl.cpp:416]: common/on_action/fu_world.txt:12: "


def line(kind, date="3 February, 214", rest="A0A|B0B|uppsala|why"):
    return f"{HEAD}FU|{date}|{kind}|{rest}\n"


@pytest.mark.parametrize("kind", eventlog.TYPES)
def test_every_type_is_read(kind):
    events, bad = eventlog.parse(line(kind))
    assert events == [Event((214, 2, 3), kind, "A0A", "B0B", "uppsala", "why")] and not bad


def test_the_types_are_those_of_the_spec():
    from paths import ROOT
    spec = (ROOT / "SPEC.md").read_text(encoding="utf-8")
    listed = spec.split("Types in v1:")[1].split("\n")[0]
    assert re.findall(r"`(\w+)`", listed) == eventlog.TYPES


def test_repeats_are_removed_and_order_is_kept():
    text = line("SPAWN") + line("EXPAND") + line("SPAWN") + line("SPAWN", date="4 February, 214")
    events, _ = eventlog.parse(text)
    assert [(e.type, e.date[2]) for e in events] == [("SPAWN", 3), ("EXPAND", 3), ("SPAWN", 4)]


def test_other_lines_are_ignored():
    assert eventlog.parse("[10:00:01][x.cpp:1]: something else\n") == ([], [])


@pytest.mark.parametrize("text", ["FU|3 February, 214|PARTY|a|b|c|d", "FU|3 February, 214|SPAWN|a|b|c",
                                  "FU|214.2.3|SPAWN|a|b|c|d", "FU|3 Smarch, 214|SPAWN|a|b|c|d"])
def test_broken_lines_are_reported(text):
    events, bad = eventlog.parse(text)
    assert not events and len(bad) == 1


def test_empty_fields_are_allowed():
    events, bad = eventlog.parse(line("DISASTER", rest="||uppsala|plague"))
    assert events[0].who == "" and events[0].details == "plague" and not bad


def test_a_run_replaces_what_its_predecessor_did_after_the_save():
    first = [Event((y, 1, 1), "SPAWN", str(y)) for y in (1, 24, 25, 26)]
    second = [Event((y, 1, 1), "SPAWN", "new " + str(y)) for y in (25, 27)]
    assert [e.who for e in eventlog.join([first, second])] == ["1", "24", "new 25", "new 27"]


def test_a_dollar_left_by_the_game_is_dropped():
    assert eventlog.parse_line("1 May, 9|MIRACLE|A0B|god_05|nyemo|minor$ paths").details == "minor paths"


def test_parts_of_a_long_run_join_without_doubles(tmp_path, monkeypatch):
    """What a part logged after the save where the next one began did not happen."""
    import json

    import history
    import long_run
    for module in (long_run, history, eventlog):
        monkeypatch.setattr(module, "RESULTS", tmp_path)
    for i, (start, dates, saves) in enumerate([(1, ["1 May, 3", "2 January, 6"], [6]), (6, ["2 January, 6", "1 May, 9"], [11])], 1):
        part = tmp_path / f"w_part{i}"
        (part / "log").mkdir(parents=True)
        (part / "log/debug.00001.log").write_text("".join(line("SPAWN", date=d) for d in dates), encoding="utf-8")
        (part / "log/debug.state.json").write_text('{"gaps": 0}')
        (part / "from.json").write_text(json.dumps({"year": start}))
        (part / "summary.json").write_text(json.dumps(dict(state="exited", months=60, total_s=5, peak_private_mb=i, log_gaps=0)))
        for y in saves:
            (part / f"scheduled_save_{y}_01_01.eu5").write_text("")
    summary = long_run.join("w")
    assert [e.year for e in eventlog.of_run("w")[0]] == [3, 6, 9]
    assert [history.year_of(f) for f in history.saves("w")] == [6, 11]
    assert summary["parts"] == 2 and summary["months"] == 120 and summary["peak_private_mb"] == 2


def test_script_in_a_message_of_the_game_is_no_event():
    text = "Tried to localize! Key: \"FU|[GetDateString]|PRIMARY|[x]||[y]\nFU|1 May, 5|MARKET|AAA||x|"
    events, bad = eventlog.parse(text)
    assert [e.type for e in events] == ["MARKET"] and not bad
