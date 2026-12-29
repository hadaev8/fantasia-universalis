# A miracle aimed on the map

Miracle, magic, ritual and spell are the same thing in this project; the documents say miracle.

A trial for "Casting on the map" in [PLAN.md](../../PLAN.md). Run in the game 1.4.10 on 28.12.2026: it works.

    python experiments/casting/build_probe.py      builds mod/fu_cast; it needs only the plain game
    python experiments/casting/run_probe.py start  a window of its own user folder; refuses while the game is running
    python experiments/casting/run_probe.py log

Start a game as any country and press a button over the map. Tea Rain gives the chosen place a modifier for a year.
Three buttons:

- **anywhere**: first a region, then a place in it
- **own land**: a place of the own country, in one step
- **no list**: the same, but without columns for the list at the side

## What the trial showed

The author clicked, the log has the casts: own land over Sarai and Srednyaya Akhtuba, two seconds apart, and anywhere over Moscow, a foreign city.

- **Aiming a miracle works**, at own and at foreign places. The author wants this order: first the miracle, then the place, without a confirmation.
- **The whole world cannot be offered in one step.**
  - `source = world` stands in the game's readme, but the button stayed off with it. No action of the plain game uses it.
  - With an explicit list (`every_ownable_location`, about 20,900 places) the game ran at 7 frames a second before the click, probably because it looks through the list while the button is shown. After the click it hung; it was closed after more than two minutes.
  - With a region first and a place second the author noticed no lag.
- **Without columns** the miracle can still be cast, but the game writes a failed assertion: "There is no column to display in this stage". So keep one column.
- **A button needs a parent that is large enough.** A widget is drawn outside its parent, but takes no clicks there. In the top bar, 40 high, the buttons were seen and the click went to the map. Now they hang in `ingame_topbar.gui`, in the window that fills the screen.
- **A button needs its action as data**: `datacontext = "[GetGenericAction('...')]"`. Without it the tooltip is empty and the error log gets a line for every frame.

Not noted down: whether the place was chosen by a click on the map or in the list, and whether our text shows at the cursor. How many places one step can bear is not measured either.
