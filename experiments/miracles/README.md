# Trials for the miracles

Do the commands behind [miracles.yaml](../../data/miracles.yaml) do what the miracles need? Nothing here is a feature.

    python experiments/miracles/build_probe.py      builds mod/fu_miracles, a layer above fu_play (world 1)
    python tools/segment.py miracles --mods fu_play fu_miracles --months 7
    python experiments/rewards/read_probe.py miracles
    python experiments/miracles/reach.py            how many foreign places each rule of reach offers, in world 1
    python experiments/miracles/build_religion.py   builds mod/fu_religion_trial: bonuses and commands of the later tables (see its head)

Run in the game 1.4.10 on 29.12.2026, four times, about two minutes each, without graphics.


## These work

- **Land and people:** a village becomes a town, a new market, a place changes its owner without a war and becomes a core, a part of a
  group changes its class, faith or people (`split_pop` with `type`, `religion` or `culture`), a foreign people is accepted.
- **Rule:** another law, a societal value set to a number, loans paid, half of a treasury gone, research lost.
- **Persons:** new traits, a nickname, an heir of one's choice, a person of a foreign court comes, a work of art comes.
- **Countries:** an alliance with a far country, all treaties of two countries ended, a truce removed, rivals reconciled.
- **War:** all levies of a country stood within three days (25 of 25), morale from 0.95 to 0.05, a breach in a siege, a fortress that
  falls at once, an occupied place that is free again, war score +20.

## What to watch

- **`remove_ruler` leaves the throne empty,** in our trial for a whole year. Give the heir the throne with `set_new_ruler`.
- **`change_siege_progress` did nothing** in 46 sieges, with -100 and with +1; nor did it two days later, where we looked. Giving the place to the besieger and
  back in the same moment does not start the siege again either.
- **An army cannot be stopped, only slowed.** After a month 45% of the free armies stood somewhere else, 26% of those with `lock_unit`, 23% of those with
  95% less speed, 19% with both (64 to 609 armies in a group).
- **`remove_commander = leader`** inside the army works; the computer names another one within a month.
- **`create_market` needs a `price`** also when it is free: `price = price:create_market price_modifier = 0`.
- **World 1 starts without a war,** so a trial with armies has to declare its own.

## Open

- **Road:** `add_road_to` from a capital to that of a neighbour gave no road, also five days later. Perhaps only from place to place.
- **Wedding:** two adults of two courts were not married, also with `marry_character_ignore_blocks`. To try with rulers and heirs.
- **Garrison:** it can be made smaller, but +1000 changed nothing. Perhaps it was full; a modifier of the place may do it.
- **Regiments:** three regiments made for a country at peace were gone a month later.
- **Prisoners:** no army had any in a year with 25 wars.
- Not measured: `damage_unit_percent` (the army of the trial was too small), `lift_fog_of_war`, `block_treaties`; they gave no error.

## The third trial: commands for the events

`build_religion.py --events`, run twice on 29.12.2026, for [events.yaml](../../data/events.yaml).

- **Work:** land given up (`abandon_location`), the centre of a market moved, another capital, a new country made of one place that is a subject at
  once, a made person with chosen skills on its throne or in the council, a child as chosen heir, a person of another court as ruler, one
  country made to declare war on another, void loans, a castle above its maximum level, rebels at half of their progress.
- **`transfer_gold_from_estate`** never gives more than half of the gold of the estate.
- **`add_to_cabinet`** belongs into `random_cabinet = { limit = { NOT = { exists = cabinet_member } } … }`: it needs an empty seat.
- **`set_regent`** beside a living ruler: both are there a month later. Who of them reigns, we did not see.
- **`start_revolt`** did not show: a month later the country was not at war. `start_civil_war` did.
- **`at_war_with`** is no trigger; it is `is_at_war_with`.

## The second trial

`build_religion.py`, run twice on 29.12.2026. These work:

- **Customs and holy sites:** one country took the bonuses of all 86 customs, one place those of all 14 kinds of sites, without an error.
- **Monastery:** built at once by script in a foreign country and at home; both stood. The log complains twice: our trial building has no production
  method, and `construct_building` did not pass a check when the file was read. To clear up when the real building is made. Not tried: whether the computer builds it, and the expulsion.
- **State:** another faith of the state (`change_religion`), rebels that rise as a country of their own (`start_civil_war`).
- **Armies:** strength from 0.45 to 0.2 and back to 0.35 with `add_subunit_strength_percentage`. `destroy_unit` gave no error, but the country had
  more than 50 regiments before and after, so it is not measured.
- **The pull on a value** does what its number says: over 2,195 countries a pull of 0.1 moved the value by 0.11 a month more than none, a pull of 1 by
  1.0. By themselves the countries moved by 0.35 a month towards spiritualist, so a pull of 0.05 from a god or a custom is a nudge and not a command.
