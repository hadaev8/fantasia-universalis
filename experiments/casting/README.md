# A spell aimed on the map

A trial for "Casting on the map" in [PLAN.md](../../PLAN.md). Not run in the game yet.

    python experiments/casting/build_probe.py      builds mod/fu_cast; it needs only the plain game
    python experiments/casting/run_probe.py start  a window of its own user folder; refuses while the game is running
    python experiments/casting/run_probe.py log

Start a game as any country and press a button over the map. Tea Rain gives the chosen place a modifier for a year.
One button aims at the whole world, the other at the own land.

To find out:

1. Does a click on the map choose the place, or only the list at the side?
2. Is one click enough, or does a confirmation follow? Each cast writes a line `FU_CAST` to the log.
3. Does our text with an icon (`fu_cast_at_cursor`) show in the tooltip at the cursor?
4. Does `source = world` work at all? No action of the plain game uses it. How long does the game stop, with 20,893 places to choose from?
5. Can the list at the side be left out or made small?
