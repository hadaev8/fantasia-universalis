# Works of art as magical things

Can a work of art be an artifact with effects of its own? Tried on 01.01.2027 in world 1 without graphics, three runs of 3 to 6 months (`build_artifacts.py`). Nothing here is a feature.

**Yes.** A new file in `in_game/common/artist_work` adds kinds of works. `allow = { always = no }` keeps artists from making them, so only script does.

| What | Result |
|---|---|
| `country_modifier` of a kind | goes to the owner. Bonus 10: quality 100 gives 10, quality 10 gives 1. Two of one kind give 20. The unmodded game never uses it |
| `location_modifier` of a kind | goes to the place, by quality as well. **Only one work counts in a place:** two gave 10, not 20, and of two different kinds only one worked |
| Given to another country (`move_art`, `set_art_owner`) | both bonuses go with it |
| Destroyed (`destroy_art`) | both bonuses end |
| Procession (`start_periphora_towards`) | works for any kind and any faith, not only for Orthodox icons |
| Effect by script (`add_country_modifier` on the `owner` each month) | works, so an effect can have conditions: a race, a faith, a war |

## What to watch

- **A work cannot hold a variable.** Reach it by its key (`work_of_art:fu_my_ring`, from `key = fu_my_ring` in `create_art`; also works for one made by script) or keep it in a global variable.
- Ask `exists = work_of_art:x` first. A destroyed work stays there, with `is_art_destroyed = yes`.
- `add_country_modifier` and `add_location_modifier` take `modifier = x`. The game's own list says `name`, which fails.
- **By the game's numbers** (not tried): when a place is conquered, a work is taken in 40% of the cases and destroyed in 10%. `captured = no` is for works that cannot be carried away. Hooks: `on_work_of_art_looted`, `_moved`, `_created`, `_destroyed`.
- Our own history destroys works in a great cataclysm.

## Not tried

The window, a picture and a name of our own (pictures stand in `main_menu/gfx/interface/icons/work_of_art`), selling, and what the computer does with such a thing.
