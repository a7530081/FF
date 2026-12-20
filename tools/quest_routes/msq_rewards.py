"""Compile payable MSQ rewards without opening a character or inferring prizes.

The MSQ sheet carries optional-item HQ and fixed-item stain. Older projections
omit some of these columns. Preserve the source value, reject disagreement,
and keep the option order that the server uses for zero-based selections.
"""
_BASE = {"gil", "expFactor", "items", "optionalItems"}
_SINGLE = ("currency", "emote", "action", "otherReward", "instanceContentUnlock",
           "gcTypeReward", "expAmount")
_MANY = ("generalActions", "systemReward", "unlocks")
_SHEET = _BASE.union(_SINGLE, _MANY)
_PROJECTED = _SHEET.union({"systemRewards", "sheetSpecialColumns", "evidence"})
_PRIZE = {"itemId", "name", "count", "hq", "stain"}


class _Rejected(Exception):
    pass


def _need(valid, code):
    if not valid:
        raise _Rejected(code)


def _projection(definition):
    nested = definition.get("items", {})
    _need(isinstance(nested, dict), "reward-definition")
    views = [row[key] for row, key in ((definition, "rewards"), (nested, "rewards"),
                                       (nested, "reward")) if key in row]
    _need(len(views) == 1 and isinstance(views[0], dict), "reward-definition")
    return views[0]


def _special(row):
    for field in _SINGLE:
        if row.get(field) is not None:
            return "reward-" + field
    for field in (*_MANY, "systemRewards"):
        if row.get(field, []) != []:
            return "reward-" + field
    if row.get("sheetSpecialColumns", {}) != {}:
        return "reward-extra-columns"
    return ""


def _prizes(ctx, column, source, projected):
    _need(type(source) is list and type(projected) is list and
          len(source) == len(projected), "reward-group")
    prizes = []
    seen = set()
    for item, mirror in zip(source, projected):
        _need(isinstance(item, dict) and isinstance(mirror, dict) and
              item.keys() <= _PRIZE and mirror.keys() <= _PRIZE, "reward-item-schema")
        key, count, name = item["itemId"], item["count"], item["name"]
        _need(type(key) is int and 1 < key <= 2_147_483_647 and
              type(name) is str and name, "reward-item")
        _need(type(count) is int and 0 < count <= 2_147_483_647, "reward-item-count")
        _need(type(mirror["itemId"]) is int and type(mirror["count"]) is int and
              (key, count, name) == (mirror["itemId"], mirror["count"], mirror["name"]),
              "reward-item-conflict")
        _need(key not in seen, "reward-duplicate-item")
        seen.add(key)
        # QuestRewardItemDef has no stain. Never silently strip an actual dye.
        _need(("stain" in item if column == "items" else "hq" in item) and
              all(type(p.get("stain", 0)) is int and p.get("stain", 0) == 0
                  for p in (item, mirror)), "reward-item-columns")
        hq = item.get("hq", False)
        _need(type(hq) is bool and mirror.get("hq", hq) is hq, "reward-hq-conflict")
        if column == "optionalItems" and "hq" not in mirror:
            _need(ctx["lane"] in ("arr", "hw-2"), "reward-missing-hq")
        record = ctx["items"].get(key)
        _need(isinstance(record, dict) and record.get("id") == key and record.get("name") == name,
              "reward-item-unavailable")
        _need(not hq or record.get("canHq") is True, "reward-hq-unavailable")
        prizes.append({"id": key, "count": count, "hq": hq})
    return prizes


def make_rewards(ctx):
    """Return a complete host payment or an empty payment with a blocking reason."""
    try:
        story, definition = ctx["story"], ctx["definition"]
        _need(type(ctx["id"]) is int and story["id"] == definition["questId"] == ctx["id"],
              "reward-identity")
        # Keep the factor, including zero at cap. QuestExpTable computes the
        # award at turn-in using both the quest level and the player's level.
        level = story["requirements"]["classJobLevel"]
        _need(type(level) is int and level == definition["level"] and 1 <= level <= 100,
              "reward-level")
        sheet, mirror = story["rewards"], _projection(definition)
        _need(isinstance(sheet, dict) and sheet.keys() == _SHEET and
              _BASE <= mirror.keys() <= _PROJECTED, "reward-columns")
        reason = _special(sheet) or _special(mirror)
        _need(not reason, reason)
        for field, limit in (("gil", 999_999_999), ("expFactor", 2_147_483_647)):
            value = sheet[field]
            _need(type(value) is int and 0 <= value <= limit and
                  type(mirror[field]) is int and value == mirror[field], "reward-" + field)
        fixed = _prizes(ctx, "items", sheet["items"], mirror["items"])
        choices = _prizes(ctx, "optionalItems", sheet["optionalItems"], mirror["optionalItems"])
        _need(all(item["id"] >= len(choices) for item in choices), "reward-choice-ambiguous")
        return {"gil": sheet["gil"], "expFactor": sheet["expFactor"], "items": fixed,
                "optional": choices, "block": ""}
    except (_Rejected, KeyError, TypeError, AttributeError) as exc:
        reason = str(exc) if isinstance(exc, _Rejected) else "reward-incomplete"
        return {"gil": 0, "expFactor": 0, "items": [], "optional": [], "block": reason}
