"""The start with graphics. No game is started here."""
import pytest

import game
import play


class Machine:
    """A computer that can promise so many MB."""

    def __init__(self, monkeypatch, free):
        self.free, self.blocks = free, []
        monkeypatch.setattr(game, "free_memory_mb", lambda: (0, self.free))

    def take(self):
        if len(self.blocks) >= play.MOST or self.free < play.BLOCK_MB:
            return False
        self.blocks.append(1)
        self.free -= play.BLOCK_MB
        return True

    def give(self):
        self.blocks.pop()
        self.free += play.BLOCK_MB


def test_the_game_starts_with_enough_memory(monkeypatch):
    pc = Machine(monkeypatch, 12000)
    play.enlarge(pc, seconds=0.6)
    assert play.START_MB <= pc.free < play.START_MB + play.BLOCK_MB and pc.blocks


def test_memory_goes_back_to_the_game_as_it_asks(monkeypatch):
    pc = Machine(monkeypatch, 12000)
    assert play.balance(pc) <= play.SPARE_MB and pc.blocks
    pc.free -= 4000                                             # the game takes them
    assert play.balance(pc) >= play.KEEP_MB or not pc.blocks
    pc.free = 100
    play.balance(pc)
    assert not pc.blocks


def test_windows_promises_memory_and_takes_it_back():
    reserve = play.Reserve()
    assert reserve.take() and len(reserve.blocks) == 1
    reserve.give()
    assert not reserve.blocks


def test_a_second_game_is_refused_before_anything_is_reserved(monkeypatch):
    monkeypatch.setattr(game, "pids", lambda: [1])
    monkeypatch.setattr(play, "Reserve", lambda: pytest.fail("reserved memory"))
    with pytest.raises(SystemExit):
        play.main([])


def test_it_starts_with_graphics_and_ends_when_the_game_is_gone(monkeypatch):
    seen = {}
    monkeypatch.setattr(game, "pids", lambda: [])
    monkeypatch.setattr(play, "Reserve", lambda: Machine(monkeypatch, 9000))
    monkeypatch.setattr(play, "enlarge", lambda reserve: None)
    monkeypatch.setattr(game, "prepare_userdir", lambda mods, settings: seen.update(mods=mods, settings=settings))
    monkeypatch.setattr(game, "launch", lambda args: seen.update(args=args) or 5)
    monkeypatch.setattr(game, "alive", lambda pid: False)
    with pytest.raises(SystemExit, match="gone"):
        play.main(["--mods", "fu_sim"])
    assert seen["mods"] == ["fu_sim"] and "-nographics" not in seen["args"] and "-handsoff" not in seen["args"]
    assert 'System.language="l_russian"' in seen["settings"]
