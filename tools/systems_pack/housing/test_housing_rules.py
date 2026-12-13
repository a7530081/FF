"""Synthetic-catalog checks. Run: python -I -B -X utf8 tools/systems_pack/housing/test_housing_rules.py
No game, no server, no save. Item ids below are fixtures, not claims about the sheets."""
import os, sys, json
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import housing_rules as h

ON = {"OF_HOUSING": "1"}
CAT = {"inside": {6601}, "yard": {6686}}


def rej(f, exc=(ValueError, KeyError)):
    try:
        f()
    except exc:
        return
    raise AssertionError("accepted")


def main():
    reg = json.loads(Path(__file__).with_name("register.json").read_bytes())
    assert reg["default"] == "off" and reg["switch"] == "OF_HOUSING"
    assert reg["queued_for_integration"] is False and reg["enabled"] is False and reg["register"] == []
    plot = (0, "slot")
    vac = {plot}
    rej(lambda: h.Estate.claim("o", plot, vac, {}), PermissionError)      # default off
    assert vac == {plot}
    e = h.Estate.claim("o", plot, vac, ON)
    assert not vac
    rej(lambda: h.Estate.claim("x", plot, vac, ON))
    rej(lambda: e.travel("o", "inside", ON))                              # must pass yard
    rej(lambda: e.travel("g", "yard", ON))
    for area, item in (("yard", 6686), ("inside", 6601)):
        e.travel("o", area, ON)
        inv = {item: 1}
        a = ("o", "t", item, (1, 2, 3, 0), inv, CAT)
        rej(lambda: e.place(*a, lambda *_: False, ON))
        assert inv[item] == 1 and not e.furnishings
        rej(lambda: e.place("o", "t", item, (1, 2, float("nan"), 0), inv, CAT, lambda *_: True, ON))
        e.place(*a, lambda *_: True, ON)
        assert inv[item] == 0
        rej(lambda: e.place(*a, lambda *_: True, ON))
        rej(lambda: e.retrieve("g", "t", inv, ON))
        e.retrieve("o", "t", inv, ON)
        assert inv[item] == 1 and not e.furnishings
        rej(lambda: e.retrieve("o", "t", inv, ON))
    e.travel("o", "yard", ON)
    rej(lambda: e.place("o", "t", 6601, (0, 0, 0, 0), {6601: 1}, CAT, lambda *_: True, ON))  # indoor item in yard
    rej(lambda: e.travel("o", "outside", {}), PermissionError)
    print("PASS housing_rules (default-off, claim, travel, place/retrieve conservation, rejections)")


main()
