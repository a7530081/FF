"""Compile payable MSQ rewards without opening a character or inferring prizes.

The MSQ sheet carries optional-item HQ and fixed-item stain. Older projections
omit some of these columns. Preserve the source value, reject disagreement,
and keep the option order that the server uses for zero-based selections.
"""
import hashlib
import json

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


# Same reviewed pair as RunService.FlightProgress.cs. New quest/zone data
# requires a joint index and host review, even if another sheet still says 2.
_FLIGHT_INDEX = "0a944a515fc4c8f641eebe3c0f63b6237b57f88d6f0e39fb10eeb869ff6e63e3"
_EXPANSIONS = {"hw": 1, "sb": 2, "shb": 3, "ew": 4, "dt": 5}


def _reviewed_json(root, relative, digest, error="reward-current-source"):
    path = root / relative
    _need(path.resolve(strict=True) == path and 0 < path.stat().st_size <= 131_072,
          error)
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    _need(hashlib.sha256(raw).hexdigest() == digest, error)
    return json.loads(raw)


def _current_route(ctx):
    """Check the host's exact quest, expansion, set, territory and current."""
    root = ctx["root"]
    try:
        index = _reviewed_json(root, "work/codex/integration/flight-progress/main.json", _FLIGHT_INDEX)
        sheet = _reviewed_json(root, "data/original-client/travel/flight.json", index["sourceSha256"])
    except (OSError, ValueError, RuntimeError) as exc:
        raise _Rejected("reward-current-source") from exc
    q = ctx["id"]
    ex = ctx["story"]["expansion"]["id"]
    routes = [r for r in index["routes"] if r["quest"] == q]
    _need(len(routes) == 1 and type(ex) is int and
          routes[0]["exVersion"] == ex == _EXPANSIONS.get(ctx["lane"].partition("-")[0]),
          "reward-current-route")
    columns = ("exVersion", "compFlgSetRow", "territory")
    matches = [tuple(group[k] for k in columns) + (row["aetherCurrentRow"],)
               for group in sheet["compFlgSets"] for row in group["currents"] if row["quest"] == q]
    _need(matches == [tuple(routes[0][k] for k in (*columns, "aetherCurrentRow"))],
          "reward-current-route")


# CollectionActivityView.QuestEmotes awards only a registered, completed and
# paid quest's exact emote. A link alone can represent multiple animations.
# quest -> (source lane, emote, unlockLink)
_EMOTE_ROUTES = {
    67775: ("hw-4", 122, 306),
    67777: ("hw-4", 121, 305),
    68016: ("sb-1", 154, 68016),
    68498: ("sb-4", 166, 68498),
    68558: ("sb-4", 172, 68558),
    68612: ("sb-4", 183, 68612),
    68684: ("sb-4", 190, 68684),
    69602: ("shb-4", 231, 69602),
}
_EMOTE_SOURCE = "18112167458641a9ca692ffdf718f2911d50c42f7fd938799827e3418bef26f2"
_EMOTE_MIRROR = _BASE | {"currency", "emote", "action", "generalActions", "systemReward",
                         "instanceContentUnlock", "unlocks", "evidence"}


def _emote_block(ctx, sheet, mirror):
    story, definition = ctx["story"], ctx["definition"]
    lane, emote, link = _EMOTE_ROUTES[ctx["id"]]
    ex = story["expansion"]["id"]
    _need(type(story["id"]) is type(definition["questId"]) is int and
          ctx["lane"] == lane and definition["lane"] == "xdef-" + lane and
          type(ex) is int and ex == _EXPANSIONS[lane.partition("-")[0]], "reward-emote-route")
    _need(story["unlockParams"] == definition.get("unlockParams", []) == [] and
          not any(p["instruction"].startswith(("UNLOCK", "SCREENIMAGE"))
                  for p in story["questParams"]), "reward-unlocks")
    _need(definition["items"].get("rewards") is mirror and mirror.get("evidence") == "client-sheet",
          "reward-emote-projection")
    try:
        source = _reviewed_json(ctx["root"], "data/original-client/e27-sys-emotes/emotes.json",
                                _EMOTE_SOURCE, "reward-emote-source")
    except (OSError, ValueError, RuntimeError) as exc:
        raise _Rejected("reward-emote-source") from exc
    row = source["emotes"][str(emote)]
    _need(type(row["unlockLink"]) is int and row["unlockLink"] == link and
          type(row["timeline0"]) is int and row["timeline0"] > 0 and
          type(row["name"]) is str and row["name"], "reward-emote-source")
    expected = {"id": emote, "name": row["name"]}
    unlock = [{"kind": "emote", "name": row["name"], "basis": "local-sheet Quest reward column"}]
    for view in (sheet, mirror):
        _need(view.get("emote") == expected and type(view["emote"]["id"]) is int, "reward-emote")
        _need(view.get("unlocks") == unlock, "reward-unlocks")
        reason = _special({k: v for k, v in view.items() if k not in ("emote", "unlocks")})
        if reason:
            return reason
    _need(mirror.keys() == _EMOTE_MIRROR, "reward-emote-projection")
    return ""


def _special_block(ctx, sheet, mirror):
    """A quest current is recorded by QuestCompleteCore's paid + completed pair.
    ReadFlightProgress counts that pair exactly once. Never award a ground
    current, flight permission, compass, duty unlock or invented item here.
    """
    if ctx["id"] in _EMOTE_ROUTES:
        return _emote_block(ctx, sheet, mirror)
    reason = _special(sheet) or _special(mirror)
    reward = sheet["otherReward"]
    if (reason != "reward-otherReward" or reward != {"id": 2, "name": "風脈泉"}
            or type(reward["id"]) is not int):
        return reason
    unlock = [{"kind": "otherReward", "name": reward["name"],
               "basis": "local-sheet Quest reward column"}]
    _need(sheet["unlocks"] == mirror.get("unlocks") == unlock, "reward-unlocks")
    story = ctx["story"]
    # SCREENIMAGE rows describe presentation. Any actual unlock in addition
    # to this current still needs its own settlement path (67183, 67196).
    params = [p for p in story["questParams"] if p["instruction"].startswith("SCREENIMAGE")]
    _need(story["unlockParams"] == ctx["definition"].get("unlockParams", params) == params
          and not any(p["instruction"].startswith("UNLOCK") for p in story["questParams"]),
          "reward-unlocks")
    lane = ctx["lane"]
    if lane in ("hw-2", "hw-3"):
        _need(mirror.get("otherReward") == reward and type(mirror["otherReward"]["id"]) is int,
              "reward-otherReward")
    else:
        _need("otherReward" not in mirror, "reward-otherReward")
    if lane == "hw-2":
        columns = mirror.get("sheetSpecialColumns")
        _need(columns == {"OtherReward": 2} and type(columns["OtherReward"]) is int,
              "reward-extra-columns")
    else:
        _need("sheetSpecialColumns" not in mirror, "reward-extra-columns")
    _current_route(ctx)
    # Both records still have to pass the normal checks for every other column.
    covered = {"unlocks", "otherReward", "sheetSpecialColumns"}
    for row in (sheet, mirror):
        reason = _special({k: v for k, v in row.items() if k not in covered})
        if reason:
            return reason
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
        reason = _special_block(ctx, sheet, mirror)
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
