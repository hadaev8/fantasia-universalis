"""The layer that the history and the game of the player share: goods, special places, traits of the races, room for people."""
import goods
import places
import races
import simscript


def generate(seed=1):
    return goods.generate(seed) | places.generate(seed) | races.generate() | simscript.room_by_land()
