"""Describe the effect of a confirmed TC housing warning without changing an estate."""
import json
from functools import lru_cache
from pathlib import Path

EFFECTS = {
    2: "clear_appearance_return_contract", 9: "clear_appearance_return_contract",
    16: "clear_appearance_return_contract",
    4: "discard_serving_dish", 11: "discard_serving_dish",
    5: "lose_inserted_item", 12: "lose_inserted_item",
    6: "lose_aquarium_contents", 13: "lose_aquarium_contents",
    7: "lose_framed_work", 14: "lose_framed_work",
    8: "lose_wallpaper", 15: "lose_wallpaper",
    17: "lose_fish_print", 18: "lose_fish_print"
}


@lru_cache(maxsize=1)
def records():
    return json.loads(Path(__file__).with_name("warning-rows.json").read_bytes())


def removal_effect(furniture, item, move, warning, *, enabled=False):
    if enabled is not True or any(type(x) is not int for x in (furniture,item,warning)):
        return None
    row = records().get(str(furniture))
    if row is None or row[0] != item:
        return None
    if move == "placed_to_inventory":
        expected = row[1]
    elif move == "storage_to_inventory":
        expected = row[2]
    else:
        return None
    if expected == warning:
        return EFFECTS.get(expected)
    return None

