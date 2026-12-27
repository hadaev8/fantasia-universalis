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
