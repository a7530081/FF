"""Read-only locator for TC 5xxx MSQ battles carried by InstanceContent.

Returns locations and optional script evidence only. This is not an entry
handler, a terrain availability claim, or a receipt for a completed duty.
"""
import re


# Local TC 2026.11.05 projection, restricted to the 33 surveyed MSQ rows.
# InstanceContent -> (CFC, TerritoryType, shared content code, BG).
# The test rechecks both back-links and the type columns in the native
# sheets. Keep lookups independent of the machine's extracted data folder.
_INDEX = {
    5001: (167, 533, "ec001", "ffxiv/roc_r1/fld/r1f1/level/r1f1"),
    5003: (194, 592, "ec003", "ffxiv/wil_w1/fld/w1fa/level/w1fa"),
    5004: (222, 633, "ec004", "ffxiv/lak_l1/pvp/l1p1/level/l1p1"),
    5005: (237, 665, "ec005", "ex2/02_est_e3/twn/e3t1/level/e3t1"),
    5008: (246, 688, "ec006", "ex2/02_est_e3/fld/e3f3/level/e3f3"),
    5017: (269, 684, "ec007", "ex2/01_gyr_g3/evt/g3e3/level/g3e3"),
    5024: (282, 403, "ec008", "ex2/01_gyr_g3/dun/g3d2/level/g3d2"),
    5025: (582, 769, "ec009", "ex2/02_est_e3/evt/e3e9/level/e3e9"),
    5026: (609, 797, "ec010", "ex2/02_est_e3/fld/e3f3/level/e3f3"),
    5028: (648, 830, "ec011", "ex2/01_gyr_g3/dun/g3d5/level/g3d5"),
    5031: (680, 860, "ec013", "ex3/01_nvt_n4/fld/n4f3/level/n4f3"),
    5032: (681, 859, "ec012", "ex3/01_nvt_n4/btl/n4b1/level/n4b1"),
    5035: (702, 893, "ec018", "ex2/05_zon_z3/btl/z3b1/level/z3b1"),
    5038: (724, 914, "ec021", "ex3/01_nvt_n4/btl/n4b3/level/n4b3"),
    5041: (743, 932, "ec024", "ex3/01_nvt_n4/fld/n4f6/level/n4f6"),
    5042: (764, 954, "ec025", "ffxiv/sea_s1/fld/s1fa/level/s1fa"),
    5044: (780, 977, "ec027", "ffxiv/lak_l1/pvp/l1p1/level/l1p1"),
    5045: (793, 1011, "ec029", "ex4/02_mid_m5/fld/m5f2/level/m5f2"),
    5046: (795, 1014, "ec032", "ex4/01_nvt_n5/fld/n5f1/level/n5f1"),
    5047: (798, 1013, "ec031", "ex4/04_uvs_u5/evt/u5e1/level/u5e1"),
    5049: (804, 1012, "ec030", "ex4/02_mid_m5/btl/m5b1/level/m5b1"),
    5051: (812, 1010, "ec028", "ex4/02_mid_m5/btl/m5b1/level/m5b1"),
    5060: (865, 1049, "ec043", "ffxiv/wil_w1/fld/w1f1/level/w1f1"),
    5061: (867, 1052, "ec044", "ffxiv/wil_w1/dun/w1d5/level/w1d5"),
    5062: (874, 1091, "ec046", "ex4/05_zon_z5/dun/z5d1/level/z5d1"),
    5063: (885, 1068, "ec045", "ffxiv/roc_r1/fld/r1fd/level/r1fd"),
    5065: (910, 1120, "ec048", "ex4/02_mid_m5/fld/m5f2/level/m5f2"),
    5067: (960, 1177, "ec049", "ex4/03_kld_k5/dun/k5d2/level/k5d2"),
    5068: (828, 1210, "ec050", "ex5/02_ykt_y6/evt/y6e1/level/y6e1"),
    5069: (982, 1212, "ec052", "ex5/02_ykt_y6/fld/y6f3/level/y6f3"),
    5070: (983, 1211, "ec051", "ex5/02_ykt_y6/fld/y6f3/level/y6f3"),
    5075: (998, 1213, "ec053", "ex5/01_xkt_x6/twn/x6t1/level/x6t1"),
    5081: (1009, 1244, "ec063", "ex5/01_xkt_x6/fld/x6f1/level/x6f1"),
}

_SEQUENCE = r"p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_"
_DIRECTOR = re.compile(
    rf"(?:not \({_SEQUENCE}\d+\) and )*{_SEQUENCE}(\d+) and "
    r"p3 == DIRECTOR_RESULT_ID_INSTANCE_CONTENT and \.\.\. == (QUESTBATTLE\d+)"
)


def _single(values):
    return values[0] if len(values) == 1 else None


def _prompt(raw, symbol):
    hits = []
    for sc in raw.get("scenes", ()):
        for call in sc.get("steps", ()):
            args = call.get("args")
            if (call.get("method") == "YesNoQuestBattle" and isinstance(args, list)
                    and args[:1] == [{"define": symbol}]):
                hits.append(sc.get("scene"))
    scene = _single(hits)
    if type(scene) is int and 0 <= scene < 65536 and sum(sc.get("scene") == scene for sc in raw["scenes"]) == 1:
        return scene
    return None


def _sequence(raw, story, symbol):
    # Dispatch's best-effort assignment puts e.g. 67775/13 one step early.
    # Only the positive test for this content in IsAcceptDirectorResult
    # identifies the sequence. 70000/70058 have earlier dungeon branches.
    hits = []
    hook = raw.get("hooks", {}).get("IsAcceptDirectorResult", {})
    for call in hook.get("steps", ()):
        match = _DIRECTOR.fullmatch(call.get("condition") or "")
        if (match and match[2] == symbol and call.get("method") == "return"
                and call.get("args") == [True] and call["args"][0] is True):
            hits.append(int(match[1]))
    seq = _single(hits)
    if seq is not None and 0 < seq < 255 and sum(
            s.get("seq") == seq for s in story.get("objectives", {}).get("sequences", ())) == 1:
        return seq
    return None


def locations(ctx):
    """List confirmed MSQ battle locations. Missing or ambiguous script fields are None."""
    story, raw = ctx["story"], ctx["raw"]
    if (story.get("id") != ctx["id"] or raw.get("questId") != ctx["id"]
            or story.get("nativeId") != raw.get("nativeId")):
        return []
    content = story.get("content", {})
    params = story.get("questParams", ())
    defines = raw.get("defines", {})

    def linked(symbol, value):
        return (_single([p.get("value") for p in params if p.get("instruction") == symbol]) == value
                and defines.get(symbol, {}).get("value") == value)

    result = []
    for entry in content.get("questBattles", ()):
        battle, symbol = entry.get("questBattleId"), entry.get("instruction", "")
        if (type(battle) is not int or battle not in _INDEX or not isinstance(symbol, str)
                or not re.fullmatch(r"QUESTBATTLE\d+", symbol)):
            continue
        cfc, territory, _, bg = _INDEX[battle]
        # TERRITORYTYPE1 is the arena in three quests and 70000 uses
        # TERRITORYTYPE2. A field sharing the same BG is not the arena.
        target = _single([t for t in content.get("territoryParams", ()) if t.get("territoryId") == territory])
        if (not linked(symbol, battle) or not target or target.get("bg") != bg
                or not re.fullmatch(r"TERRITORYTYPE\d+", str(target.get("instruction", "")))
                or not linked(target["instruction"], territory)):
            continue
        result.append(dict(battle=battle, cfc=cfc, territory=territory, bgKey=bg.rsplit("/", 1)[-1], bg=bg,
                           scene=_prompt(raw, symbol), seq=_sequence(raw, story, symbol)))
    return result
