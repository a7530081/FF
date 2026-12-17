"""Resolve a named ARR overlay for both children before either one starts.

Run with -I -S -B. No arguments prints only changed ARR settings as JSON.
--keys and --list display the output allowlist and the supported selectors.
The existing service selector is expanded by each child, never exported here.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parents[1]
_DATA = _ROOT / "data" / "original-client"

# The two existing presets remain the only sources of quest IDs and stages.
sys.path[:0] = [str(_HERE), str(_HERE.parent / "codex/integration/arr-continuation")]
try:
    import arr_profile
    import continuation
    import local_services
finally:
    del sys.path[:2]

SELECTOR = arr_profile.SELECTOR
_CONTEST = "OF_QB59_CONTEST"
_CONTEST_BASE = {f"{city}-contest": f"{city}-coast" for city in continuation.CITIES}
PROFILES = arr_profile.PROFILES + continuation.PROFILES + tuple(_CONTEST_BASE)
_LOCK = "OF_QUEST_LOCK_INTERIM"

# Deliberately independent of preset expansion: a new switch needs review here.
KEYS = frozenset("OF_" + key for key in """
AMBUSH BEACON CONTACT DUTY DUTY_COMBAT DUTY_MANOR_TRIAL DUTY_TOTO_TRIAL DUTY_WIRE
E27_GC FLOATING KEEPSAKE LIMSA_TOOLS MILKROOT MUSHROOMS OPENING
QB11 QB12 QB13 QB14 QB18_TRIAL QB24 QB35 QB36 QB38 QB39 QB44 QB45 QB46 QB47 QB48
QB57 QB57_NAMES QB58 QB58_NAMES QB59_CONTEST QB_PROMPT QUEST_ALLOW_HANDOVER QUEST_BATTLE
QUEST_CUTSCENE_FLAGS QUEST_EMOTE QUEST_EOBJ QUEST_EOBJ_SPAWN QUEST_EVENT_ENEMIES
QUEST_EXCHANGE QUEST_INTRO QUEST_LOCK_INTERIM QUEST_RANGE QUEST_RANGE_FALLBACK
QUEST_REPORT_TRADE QUEST_SCENE_FLAGS QUEST_SHIP_PARTS QUEST_TRADE_MULTI QUEST_TRIAL
QUEST_VARS QUEST_VARS_SEED ROOM_WARP SCENES_NEW SUPPLY SURVEY SYLPH_LETTER TAVERN WINE
""".split())
_OFF_ONLY = {"OF_ARR_LIVE_ULDAH", "OF_NO_QUESTS", "OF_NO_TRAVEL"}
_INPUTS = KEYS.union(_OFF_ONLY, local_services.SYSTEMS, {local_services.SELECTOR})


def _options(env):
    # Look at names only until a profile has been requested. Never read or echo
    # values from unrelated keys, including unknown names in guarded namespaces.
    if any(key.upper() == _CONTEST for key in env):
        raise ValueError("The contest switch must come from a named profile")
    names = [key for key in env if key.upper() == SELECTOR]
    if len(names) > 1:
        raise ValueError("Duplicate ARR selector")
    if not names:
        return {}
    name = env[names[0]]
    if name == "":
        return {}
    if name not in PROFILES:
        raise ValueError("Unknown ARR profile")
    options = {SELECTOR: name}
    for raw in env:
        key = raw.upper()
        if key == SELECTOR:
            continue
        if key in _INPUTS:
            if key in options:
                raise ValueError("Duplicate content setting")
            value = env[raw]
            if key in _OFF_ONLY and value not in ("0", ""):
                raise ValueError("Conflicting content setting")
            options[key] = value
        elif (key.startswith(arr_profile._SCOPED) or key in arr_profile._OTHER
              or key in continuation._EXTRAS):
            raise ValueError("Unsupported content setting")
    return options


def _exists(relative):
    # Only fixed project dependencies requested by the named presets are probed.
    path = _DATA / relative
    if Path(relative).anchor or not path.is_relative_to(_DATA) or ".." in path.parts or path.resolve() != path:
        raise ValueError("Invalid content dependency")
    return path.is_file()


def _dependency(relative, limit):
    if not _exists(relative):
        raise ValueError("Missing contest dependency: " + relative)
    with (_DATA / relative).open("rb") as source:
        raw = source.read(limit + 1)
    if not 0 < len(raw) <= limit:
        raise ValueError("Invalid contest dependency size")
    return raw


def _validate_contest():
    # The binding is pinned identically to QuestBattlePrompt. The scene contains
    # the seq 1 prompt for battle 59 and the distinct seq 255 reward interaction.
    for path, digest in (
        ("quest-battles/instance-qb59.json", "ed18945897a8eacd18780e12430515c7214f9e8632ca28704cb965938724a1e6"),
        ("quests/scenes/66347.json", "fcb39daabb49ab1ae8d014ecbf6249ed66427197a41d36cbf925be7b224a41df"),
    ):
        raw = _dependency(path, 8192)
        if hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != digest:
            raise ValueError("Unreviewed contest dependency: " + path)
    if _exists("quests/trial/66347.json") or _exists("quests/trial/scenes/66347.json"):
        raise ValueError("Unexpected contest override")
    # Quest 66347 already lives in the base catalogue. It does not belong in
    # OF_QUEST_TRIAL or in the ordinary defeat-all battle bindings.
    try:
        base = json.loads(_dependency("quest-battles/instance-bindings.json", 1024*1024))
        quests = json.loads(_dependency("quests/playable.json", 4*1024*1024))
        matches = [row for row in quests["quests"] if row["questId"] == 66347]
        if (not isinstance(base["battles"], list)
                or any(b["questBattleId"] == 59 or b["questId"] == 66347 for b in base["battles"])
                or len(matches) != 1 or matches[0]["requirements"]["previous"] != [66346]
                or matches[0]["sceneMapFile"] != "scenes/66347.json"
                or [b["questBattleId"] for b in matches[0]["questBattles"]] != [59]
                or "quest-battle" not in matches[0]["capabilities"]):
            raise ValueError("Ambiguous or mismatched contest route")
    except (KeyError, TypeError, json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError("Malformed contest catalogue") from exc


def resolve(env):
    """Pure overlay relative to the initial environment. Resolve exactly once."""
    options = _options(env)
    if not options:
        return {}
    selected = options[SELECTOR]
    name = _CONTEST_BASE.get(selected, selected)
    provider = continuation if name in continuation.PROFILES else arr_profile
    if options.get(_LOCK, "") not in ("", "0"):
        raise ValueError("Temporary skill grants conflict with ARR progression")
    request = {**options, SELECTOR: name}
    if provider is arr_profile:
        # The original 12 presets predate this switch. Keep their validator
        # unchanged and enforce the stricter skill requirement in this dispatcher.
        request.pop(_LOCK, None)
    services = local_services.resolve(request)
    overlay = provider.resolve(request)
    if any(request.get(k) and k not in services and k not in overlay and k not in _OFF_ONLY
           for k in continuation._EXTRAS):
        raise ValueError("Conflicting continuation switches")
    merged = {**request, **services, **overlay}
    provider.validate(merged, expected_profile=name, exists=_exists)
    if overlay.pop(SELECTOR, None) != name or _CONTEST in overlay or not overlay.keys() <= KEYS:
        raise ValueError("Unapproved ARR profile output")
    if selected in _CONTEST_BASE:
        _validate_contest()
        overlay[_CONTEST] = "1"
    overlay[_LOCK] = "0"
    return {k: v for k, v in overlay.items() if options.get(k) != v}


def main(argv):
    try:
        if not argv:
            result = resolve(os.environ)
        elif argv == ["--keys"]:
            result = sorted(KEYS)
        elif argv == ["--list"]:
            result = PROFILES
        else:
            raise ValueError("Expected no arguments, --keys or --list")
    except (OSError, RuntimeError, ValueError) as error:
        # Validation messages contain fixed descriptions and known option names.
        # Do not expose OS paths from file-system exceptions.
        message = str(error) if isinstance(error, ValueError) else "Dependency check failed"
        print("ARR profile refused:", message, file=sys.stderr)
        return 2
    print(json.dumps(result, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
