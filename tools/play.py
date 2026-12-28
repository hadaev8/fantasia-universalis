"""Start the game with graphics, to play or to look at a world, also when memory is short.

    python tools/play.py                                    fu_play in Russian
    python tools/play.py --mods fu_sim --language l_english

The game needs about 14 GB. When other programs hold much memory, Windows enlarges the page file too slowly, and the game
crashes while it draws the map. So this process first reserves memory, without writing into it, until the page file is
large. Then it starts the game and gives the memory back bit by bit as the game asks for it. It ends by itself when the
game has loaded or is gone, and never closes the game. The page file can grow to about 27 GB and shrinks after a restart
of Windows.
"""
import argparse
import ctypes
import shutil
import time

import game

BLOCK_MB = 256
MOST = 64                       # blocks, 16 GB
DISK_LEFT_GB = 20               # the page file grows on this disk
RESERVE_S = 70
START_MB = 7500                 # free to promise when the game starts
KEEP_MB = 6000                  # while it loads; below this we give memory back
SPARE_MB = 8500                 # above this we take some again, or the page file would shrink
LOADED_MB = 5000                # the game uses more than this once it has loaded
WATCH_S = 2400


class Reserve:
    """Memory promised to this process and never used."""

    def __init__(self):
        self.kernel, self.blocks = ctypes.windll.kernel32, []
        self.kernel.VirtualAlloc.restype = ctypes.c_void_p
        self.kernel.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong, ctypes.c_ulong]
        self.kernel.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong]

    def take(self):
        """One block more. False if Windows can not promise it now."""
        if len(self.blocks) >= MOST:
            return False
        block = self.kernel.VirtualAlloc(None, BLOCK_MB << 20, 0x3000, 4)      # reserve and commit, read and write
        if block:
            self.blocks.append(block)
        return bool(block)

    def give(self):
        self.kernel.VirtualFree(self.blocks.pop(), 0, 0x8000)                   # release


def enlarge(reserve, seconds=RESERVE_S):
    """Ask for memory until the page file is large, then leave enough of it for the start."""
    end = time.time() + seconds
    while time.time() < end and len(reserve.blocks) < MOST and shutil.disk_usage("C:/").free > DISK_LEFT_GB << 30:
        if not reserve.take():
            time.sleep(0.5)
    while reserve.blocks and game.free_memory_mb()[1] < START_MB:
        reserve.give()


def balance(reserve):
    """Give back what the game needs and take again what nobody uses. Returns what is free to promise."""
    free = game.free_memory_mb()[1]
    while free > SPARE_MB and reserve.take():
        free -= BLOCK_MB
    while free < KEEP_MB and reserve.blocks:
        reserve.give()
        free += BLOCK_MB
    return free


def watch(reserve, pid):
    """Until the game has been loaded for four minutes, or is gone. Returns whether it runs."""
    end, look, loaded = time.time() + WATCH_S, 0, 0
    while time.time() < end and loaded <= 12:
        free = balance(reserve)
        if time.time() > look:
            look = time.time() + 20
            if not game.alive(pid):
                return False
            used = game.memory_mb(pid)
            loaded = loaded + 1 if used > LOADED_MB else 0
            print(time.strftime("%X"), f"game {used} MB, reserved {len(reserve.blocks) * BLOCK_MB}, free {free}", flush=True)
        time.sleep(0.1)
    return game.alive(pid)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--mods", nargs="*", default=["fu_play"])
    p.add_argument("--language", default="l_russian")
    a = p.parse_args(argv)
    if game.pids():
        raise SystemExit("eu5.exe is already running; close it first")
    reserve = Reserve()
    enlarge(reserve)
    game.prepare_userdir(a.mods, ["Graphics.maximize_tick_speed=false", f'System.language="{a.language}"'])
    pid = game.launch(["-debug_mode", "-userdir", game.USERDIR])
    print(f"pid {pid}, reserved {len(reserve.blocks) * BLOCK_MB} MB", flush=True)
    if not watch(reserve, pid):
        raise SystemExit("the game is gone; look at .run/userdir/logs/error.log and .run/userdir/crashes")
    print("the game is loaded")


if __name__ == "__main__":
    main()
