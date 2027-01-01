"""The long run goes on when nobody is there."""
import pytest

import long_run


def test_a_start_that_steam_missed_is_tried_again(monkeypatch):
    calls = []

    def run(*args, **kwargs):
        calls.append((args, kwargs))
        if len(calls) < 3:
            raise SystemExit("the game did not start")
        return "summary"

    monkeypatch.setattr(long_run.segment, "run", run)
    assert long_run.segment_run("part", options=["x"], pause=0) == "summary" and calls == [(("part",), {"options": ["x"]})] * 3
    calls.clear()
    with pytest.raises(SystemExit):
        long_run.segment_run("part", tries=2, pause=0)


def test_it_waits_for_memory(monkeypatch):
    free = [100, 100, 100, 500]
    monkeypatch.setattr(long_run.game, "headroom_mb", lambda: free.pop(0) if len(free) > 1 else free[0])
    assert long_run.wait_for_memory(needed=400, hours=5, pause=0)
    assert not long_run.wait_for_memory(needed=900, hours=2, pause=0)


def test_a_compressed_save_reads_the_same(tmp_path):
    save = tmp_path / "scheduled_save_1.eu5"
    save.write_bytes(b"pops={ size=1.5 }\n" * 50000)
    long_run.compress(tmp_path)
    assert save.read_bytes() == b"pops={ size=1.5 }\n" * 50000


def test_the_day_of_the_save_stays_in_the_log():
    """The game saves at the end of the first of January, and the next part begins on the second."""
    log = "\n".join(f"[x] FU|{day}, 201|SPAWN|A" for day in ("31 December", "1 January", "2 January")).replace("December, 201", "December, 200")
    assert [line.split("|")[1] for line in long_run.lines_until(log, (201, 1, 1))] == ["31 December, 200", "1 January, 201"]
    assert len(list(long_run.lines_until(log, None))) == 3


def test_late_parts_are_short(monkeypatch, tmp_path):
    """With 100 years in a part the game ran out of memory after year 1000."""
    monkeypatch.setattr(long_run, "RESULTS", tmp_path)
    monkeypatch.setattr(long_run.segment, "SAVES", tmp_path / "none")
    for name in ("stay_awake", "wait_for_memory"):
        monkeypatch.setattr(long_run, name, lambda: None)
    monkeypatch.setattr(long_run, "compress", lambda folder: None)
    monkeypatch.setattr(long_run, "parts", lambda name: [])
    monkeypatch.setattr(long_run, "join", lambda name: name)
    monkeypatch.setattr(long_run.history, "saves", lambda part: [tmp_path / part])
    years, now = [], [1]

    def segment_run(part, mods, months, *args, **kwargs):
        (tmp_path / part).mkdir()
        years.append(months // 12)
        now[0] += years[-1]
        return {}
    monkeypatch.setattr(long_run, "segment_run", segment_run)
    monkeypatch.setattr(long_run.history, "year_of", lambda save: now[0])
    long_run.run("w", [], 1, 1337, [], 200, [], 1)
    assert years == [200] * 5 + [50] * 6 + [36]
