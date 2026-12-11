"""Resolve ENpcBase customization swatches against the local chara/xls/charamake/human.cmp."""
from pathlib import Path
from struct import unpack_from


def _validate_actor(race, gender, tribe):
    if race not in range(1, 9) or tribe not in (race * 2 - 1, race * 2):
        raise ValueError(f"Unexpected native race/clan combination {race}/{tribe}")
    if gender not in (0, 1):
        raise ValueError(f"Unknown native gender {gender}")


def shared_page_count(data):
    # Eight races × two clans × two genders × five palettes precede the 80 scaling records.
    # TC ships ten shared pages. The later international layout has eighteen.
    shared_bytes = len(data) - 80 * 56 - 32 * 5 * 1024
    if shared_bytes not in (10 * 1024, 18 * 1024):
        raise ValueError(f"Unrecognized human.cmp layout of {len(data)} bytes")
    return shared_bytes // 1024


def clan_page(data, tribe, gender):
    return shared_page_count(data) + ((tribe - 1) * 2 + gender) * 5


def model_color(data, tribe, gender, channel, index):
    """Return model RGBA. Penumbra.GameData CmpData distinguishes it from UI swatches."""
    if not 0 <= index <= 255:
        raise ValueError(f"Invalid {channel} color index {index}")
    clan_start = clan_page(data, tribe, gender) * 1024
    address = {
        "skin": clan_start + index * 4,
        "hair": clan_start + 1024 + index * 8,  # Main RGBA followed by an unused sheen.
        "eyes": index * 4,
        "highlight": 1024 + index * 4,
        "mark": 3 * 1024 + index * 4,
        "lip": (4 if index & 128 else 2) * 1024 + (index & 127) * 4,
    }[channel]
    return data[address:address + 4]


def customize_scale(cmp_path, race, gender, tribe, height):
    """Interpolate the standard resident's clan and gender min/max at their ENpcBase Height."""
    _validate_actor(race, gender, tribe)
    if not 0 <= height <= 100:
        raise ValueError(f"Native height slider outside 0..100: {height}")
    data = Path(cmp_path).read_bytes()
    # xivModdingFramework CharaMakeParameter.cs reads 80 records of 14 floats from the end.
    row = (race - 1) * 10 + (tribe - 1) % 2
    offset = len(data) - 80 * 56 + row * 56 + gender * 16
    lower, upper = unpack_from("<2f", data, offset)
    return lower + (upper - lower) * height / 100


def customize_colors(cmp_path, race, gender, tribe, skin_color, hair_color, eye_color):
    """Return source RGB swatches. Gender and color indices use their native zero-based values."""
    _validate_actor(race, gender, tribe)
    data = Path(cmp_path).read_bytes()
    return {name: "#" + model_color(data, tribe, gender, name, index)[:3].hex().upper()
            for name, index in (("skin", skin_color), ("hair", hair_color), ("eyes", eye_color))}
