"""Whole-sequence proofs for six adjacent MSQ dialogue and travel gaps.

The older HW lists provide listeners without a dispatch index. Match their
ordered hooks, text anchors and intervening movie handlers as one unit. For
the indexed quests, keep the current target and account for unused slots,
including cancellations and the mounted flight. Never open a partial chain.
"""
import math

import msq_batch as batch
import msq_landing as land
import msq_sites as sites
from msq_area_evidence import _check, _one


# Each review pins the full raw script, story sheet, XDEF and dispatch. Any
# change to another speaker's assignment or to a nested branch needs review.
_REVIEW = {
    67139: ("hw-1", "scene-gap", "b34ea0d8cb4c2c209e9896c2444383ac7c1901f2e9413da98b8f96cfef7aa6aa"),
    67187: ("hw-3", "scene-index", "8b0dd86b897c9185872be1edc9e770c52776dc3169657e422dfccd2426cf2add"),
    67188: ("hw-3", "scene-index", "aefb9ebac37d73d9a14ba5f3bdf21be156551299fd96234c944ec5e5821e3822"),
    67692: ("hw-3", "scene-index", "e92e87ffec301cd380dff654911f2d97a25c21ea6eb0fc368a16388dede442c4"),
    67889: ("hw-4", "scene-unbound", "05801305de43f6df1990f3361ae739d88512ea488af4f7ec5f27e69dd33bf5a3"),
    70494: ("dt-3", "scene-unbound", "243e5fdfe550e3494033014e630abfd5cfae917e528e310644b7ddfaa80f2ded"),
}
# Sequence -> NPC, Level, territory, native scenes, optional landing Level.
_ROUTES = {
    67139: {1: (1012585, 5852722, 419, [4, 5], None),
            2: (1011223, 5820725, 418, [8, 9], 5862870)},
    67187: {1: (1012389, 5859799, 130, [3], None),
            2: (1012391, 5859813, 141, [5, 6, 7], None)},
    67188: {1: (1003027, 3877984, 205, [3, 4], 5861505),
            2: (1012396, 5916153, 133, [8], None),
            3: (1006756, 4254780, 133, [12, 13], 5862298)},
    67692: {1: (1011223, 5820725, 418, [2, 3], 5827491),
            2: (1015978, 6080405, 418, [6], None)},
    67889: {1: (1000460, 3854439, 133, [4, 5], 6530874),
            2: (1012395, 5916152, 133, [6], None)},
    70494: {1: (1048004, 10401218, 1192, [4, 5, 6], 10406920),
            4: (1048011, 10406938, 1192, [17, 18], 10866546)},
}
_MOVIES = {
    67139: [(4, 804), (9, 805), (13, 806)],
    67187: [(3, 875), (6, 876)],
    67188: [(4, 877), (13, 878)],
    67692: [(3, 1044), (3, 1045), (3, 1046)],
    67889: [(5, 1299)],
    70494: [(11, 3400), (18, 3401)],
}
_POINTS = {
    67139: ((418, 5862870, "QST_HeaVna302", (111.562, 24.389, -10.183), -0.3172502),),
    67188: ((205, 3877982, "QST_ENPC_001", (42.652, 5.816, 39.552), -2.3076874),
            (133, 5861505, "QST_HeaVna603", (-158.003, 4.0, -7.494), 2.82110881),
            (132, 5862298, "QST_HeaVna603", (39.104, -8.0, 99.832), -2.04577232)),
    67692: ((419, 5827750, "QST_WARP_01", (14.334, 16.01, -7.501), -1.57045102),
            (418, 5827491, "QST_WARP_01", (111.128, 24.383, -8.102), -0.20859304)),
    67889: ((133, 6530874, "QST_HeaVnf103", (-160.749, 4.0, -10.616), 2.24467299),),
    70494: ((1192, 10406920, "QST_KinGmf113", (-531.133, -10.0, -470.639), 0.5729895),
            (1192, 10866546, "QST_KinGmf113", (-501.127, 18.99, -836.814), -3.08440156)),
}
# Target dialogue around each movie, including the adjacent incidental
# listener that bounds a segment when a movie has no spoken target line.
_LINES = {
    67139: ((5, "ALPHINAUD_000_010"), (8, "TEMPLEKIGHTGATE_000_030")),
    67187: ((4, "URIANGER_000_007"), (5, "URIANGER_000_040"), (7, "URIANGER_000_041"),
            (8, "ALPHINAUD_000_032"), (10, "PIPPIN_000_031")),
    67188: ((3, "KANESENNA_000_011"), (5, "DOORMANLOTUS_000_010"),
            (8, "TATARU_000_020"), (8, "TATARU_000_021"), (12, "YMHITRA_000_030"),
            (12, "YMHITRA_000_031")),
    67692: ((2, "TEMPLEKIGHTGATE_000_030"), (6, "LUCIA_000_040"), (7, "TATARU_000_032")),
    67889: ((3, "SERPENTHONORGUARD_000_002"), (4, "SILENTCONJURER_000_020"),
            (6, "ALPHINAUD_000_030")),
    70494: ((4, "CLEYRACURATOR_000_030"), (17, "WUKLAMAT_000_120")),
}


def _line(ctx, ops, key, column="dialogue"):
    row = _one(v for v in ctx["story"]["text"][column] if v["key"] == key)
    full = "TEXT_" + ctx["story"]["nativeId"].upper() + "_" + key
    op = _one(v for v in ops if v.get("textKey") == full)
    _check(row["text"] and op["text"] and {"define": full} in op["args"])
    return op


def _moves(ctx):
    q = ctx["id"]
    if q not in _POINTS:
        _check(not ctx["story"]["content"]["popRanges"])
        return {}
    markers = land.review_pops(ctx)
    _check(tuple(v["pin"] for v in markers.values()) == _POINTS[q])
    moves = {p: dict(territory=z, pop=p, position=list(pos), yaw=yaw)
             for z, p, _, pos, yaw in _POINTS[q]}
    if q in (67188, 67692):
        # Generic room layers need the matching Warp table, not proximity.
        data = batch.read(ctx["root"], "data/original-client/travel/warps.json")
        _check(data["schema"] == 1)
        for warp, pop, place in (((131121, 3877982, "芙蓉圓桌"),) if q == 67188 else
                                 ((131195, 5827750, "福爾唐伯爵府"), (131194, 5827491, "神殿騎士團總騎士長室"))):
            row = _one(v for v in data["warps"] if v["warpRow"] == warp)
            _check(row["popRange"] == pop and row["destTerritory"] == moves[pop]["territory"]
                   and place in row["question"])
            if warp == 131194:
                continue
            source = _one(row["holders"])
            inst = _one(source["placements"])
            _check(source["destPopRangeId"] == pop and source["destPosition"] == moves[pop]["position"]
                   and (source["sourceId"], source["territory"], inst["instanceId"]) ==
                   ((1000460, 133, 3854439) if warp == 131121 else (2005334, 433, 5822002)))
    if q == 70494:
        _check(markers[10406920]["terrain"][-1] ==
               "c590bd8f6bc026fadd6f8ac9115bf1ae5e76723cdf6a0677ae086ae66693c1ab")
    return moves


def _target(ctx, seq, identity):
    import msq_steps as st

    raw, dispatch = ctx["raw"], ctx["dispatch"]
    step = ctx["definition"]["steps"][seq]
    st._qualification(ctx, seq)
    target = st._target(ctx, step, "npc")
    _check(target[:3] == identity and step["seq"] == seq and step["type"] == "talk")
    rows = _one(v for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == seq)["listeners"]
    _check([(v["id"], v["todoIndex"], v["uint8A"]) for v in rows if v["role"] == "target"]
           == [(target[0], seq-1, 1)] and rows[0]["id"] == target[0])
    if dispatch:
        group = [v for v in dispatch["interactions"] if v["sequence"] == seq]
        keys = [v["actor"]["define"] for v in group]
        owner = _one(v for v in group if v["completesStep"])
        link = _one(v for v in step["interactions"] if v["completesStep"])
        _check(group[0] is owner and owner["actor"]["id"] == link["actorId"] == target[0]
               and owner["actor"]["condition"] == [0, 0] and owner["trigger"] == link["trigger"] == "talk"
               and owner["headScene"] == link["headScene"] in _ROUTES[ctx["id"]][seq][3]
               and owner["nextSequenceOnComplete"] == ctx["definition"]["steps"][seq+1]["seq"])
    else:
        keys = [name for n, name in st._hw_order(raw) if n == seq]
        link = _one(v for v in step["interactions"] if v["role"] == "target")
        _check(link["actorId"] == target[0] and link["todoIndex"] == seq-1)
    _check([raw["defines"][k]["value"] for k in keys] == [v["id"] for v in rows])
    if ctx["id"] == 67889:
        # Only OFFER and FINISH have hooks here. The two sole Quest listeners
        # are bounded by the honor guard at 3 and the named report at 7.
        _check(len(rows) == 1 and not any(v["sequence"] == seq
               for v in dispatch["e28"]["crossCheck"]["listenerOrder"]))
        st._objective_listeners(ctx, seq, owner)
        _check([raw["defines"][k]["name"] for k in ("ACTOR2", "ACTOR3", "ACTOR4")] ==
               ["雙蛇黨儀仗兵", "寂靜的魔道士", "阿爾菲諾"])
    else:
        st._verify_hook(raw, seq, keys)
        if ctx["id"] == 67139 and seq == 2:
            # The journal argument uses UI8AH. The interaction guard above
            # independently uses UI8AL. Neither hook grants server progress.
            arg = _one(v for v in raw["hooks"]["GetTodoArgs"]["steps"]
                       if v.get("condition") == "not (p2 == 0) and p2 == 1")
            _check(_one(step["counters"])["var"] == "UI8AH"
                   and arg["args"] == [{"expr": "p1:GetQuestUI8AH(p0:GetQuestId())"}, 0])
    return target


def _question(ctx, calls, n, *, departure=False):
    ops = calls[n]
    ask = _one(v for v in ops if v["method"] == "YesNo")
    modern = ctx["id"] == 70494
    _check(_line(ctx, ops, ask["textKey"].split("_", 3)[-1], "system" if modern else "other") is ask
           and not ask.get("condition") and (len(ask["args"]) == 1 if modern else
               ask["args"][-1] == {"define": "DEFAULT_NO"}))
    returns = [v["args"] for v in ops if v["method"] == "return"]
    if departure:
        _check(returns == [[{"result": ask["id"]}], []] and not any(v.get("condition") for v in ops))
    else:
        cancel = _one(v for v in ops if v["method"] == "CancelEventScene")
        _check(returns == [[]] and cancel["condition"] == f"ret#{ask['id']} == false"
               and not any(v.get("condition") for v in ops if v is not cancel))


def _lotus(ctx, calls, moves):
    # The quest-specific invitation is separate from the conversation inside.
    _question(ctx, calls, 5, departure=True)
    todo = _one(t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == 1)
    person = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == 1000460)
    point = _one(person["placementCandidates"])
    _check(_one(todo["standingBy"])["id"] == person["id"] == point["object"]
           and (point["levelId"], point["territoryId"]) == (3854439, 133))
    # Y'mhitra's introduction changes only animation and dialogue. Preserve
    # both native replies, never select a quest history on the player's behalf.
    _check(ctx["raw"]["defines"]["QST_COMP_CHECK_01"]["value"] == 66627
           and [p["value"] for p in ctx["story"]["questParams"] if p["instruction"] == "QST_COMP_CHECK_01"] == [66627])
    for n in (8, 12):
        test = "p1:IsQuestCompleted(QST_COMP_CHECK_01) == true"
        _check([v["condition"] for v in calls[n] if v["method"] == "Talk" and v.get("condition")]
               == [test, f"not ({test})"])
    gate = sites.validate_site(ctx, "npc", 1000460, 3854439, 133, point["position"], [5])
    _check(not gate["fade"] and not gate["clips"])
    return dict(gate, move=moves[3877982])


def _flight(ctx, calls):
    # Scene 5 animates the player and both temporary actors. Scene 6 dismounts
    # the player. The server landing is committed only after the entire chain.
    params = {"LOC_MOUNT_01": 348, "LOC_PATH_PC_01": 10404499, "LOC_PATH_PC_02": 10404501,
              "LOC_PATH_CAHC_01": 10404375, "LOC_PATH_EREN_01": 10404498,
              "LOC_PATH_ACTOR_01": 1049673, "LOC_PATH_ACTOR_02": 1036997}
    for name, value in params.items():
        _check(ctx["raw"]["defines"][name]["value"] == value and
               [v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == name] == [value])
    companions = [(v["id"], v["args"][0]["define"]) for v in calls[5]
                  if v["method"] == "CreateCharacterWithSub"]
    _check(companions == [(0, "LOC_PATH_ACTOR_01"), (10, "LOC_PATH_ACTOR_02")])
    actors = [f"${i} ({key})" for i, key in companions] + ["player"]
    # Erenville has a separately declared path. The handler actually gives
    # both companions the same CAHC path, with an offset on the second call.
    _check([(v["actor"], v["args"][0]["define"]) for v in calls[5] if v["method"] == "PathMove"] ==
           list(zip(actors + ["player"], ["LOC_PATH_CAHC_01", "LOC_PATH_CAHC_01",
                                          "LOC_PATH_PC_01", "LOC_PATH_PC_02"]))
           and all([v["actor"] for v in calls[5] if v["method"] == method] == actors
                   for method in ("SetMount", "SetFlying"))
           and [v["args"] for v in calls[5] if v["method"] == "SetMount"] == [[{"define": "LOC_MOUNT_01"}]] * 3
           and [v["args"] for v in calls[5] if v["method"] == "SetFlying"] == [[True]] * 3
           and sum(v["method"] == "ShortTalk" for v in calls[5]) == 12
           and [(v["actor"], v["args"]) for v in calls[6] if v["method"] == "SetMount"] == [("player", [0])])
    warning = _line(ctx, calls[17], "SYSTEM_000_123", "system")
    _check(warning["method"] == "SystemTalk" and "無法復原" in warning["text"]
           and [v["method"] for v in calls[18]][1:4] == ["ContinueEventBGMUntilWarp", "BeginCutScene", "PlayCutScene"])


def _bind(ctx, stages):
    import msq_steps as st

    q = ctx["id"]
    lane, reason, digest = _REVIEW[q]
    _check(ctx["root"] == batch.ROOT and ctx["lane"] == lane and
           land._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == digest)
    source = [sites.make_offer(ctx), *st.make_steps(ctx), sites.make_report(ctx)]
    _check(_stages_match(source, stages) and {v["seq"]: v["block"] for v in source if v["block"]}
           == dict.fromkeys(_ROUTES[q], reason))
    calls = sites._script(ctx)
    _check(all(v["handler"] == f"OnScene{v['scene']:05d}" and v["params"] == ["quest", "player", "target"]
               for v in ctx["raw"]["scenes"]))
    _check([(n, _one(v["cutsceneIds"])) for n, ops in calls.items() for v in ops
            if v["method"] == "PlayCutScene"] == _MOVIES[q])
    for n, key in _LINES[q]:
        op = _line(ctx, calls[n], key)
        _check(op["actor"] == "target" and op["method"] == "Talk")
    moves = _moves(ctx)
    if q == 70494:
        _flight(ctx, calls)
    if q == 67692:
        offer = _one(source[0]["sites"])
        _check(offer["territory"] == 433 and offer["fade"] and not offer["clips"])
        source[0] = dict(source[0], sites=[dict(offer, move=moves[5827750])])
    for seq, (actor, instance, zone, order, pop) in _ROUTES[q].items():
        target = _target(ctx, seq, (actor, instance, zone))
        prompt = any(v["method"] == "YesNo" for v in calls[order[0]])
        for n in order:
            if n == order[0] and prompt:
                _question(ctx, calls, n)
            elif q != 70494:
                st._script(ctx, [n])
            else:
                _check([v["args"] for v in calls[n] if v["method"] == "return"] == [[]]
                       and not any(v.get("condition") for v in calls[n]))
        site = sites.validate_site(ctx, "npc", *target, order)
        _check(site["scenes"] == order and site["clips"] == [n for n in order if n in batch.movie_scenes(ctx)])
        if prompt:
            site["prompt"] = "normal"
        if pop is not None:
            site["move"] = moves[pop]
        source[seq] = dict(seq=seq, op="talk", block="", sites=[site])
    if q == 67188:
        source[1]["departure"] = _lotus(ctx, calls, moves)
    played = [n for v in source for site in v["sites"] + ([v["departure"]] if "departure" in v else [])
              for n in site["scenes"]]
    _check(len(played) == len(set(played)) and not batch.unbound_content(ctx, source)
           and {n for n, ops in calls.items() if any(v["kind"] not in st._PRESENTATION for v in ops)} <= set(played))
    for seq in _ROUTES[q]:
        move = source[seq]["sites"][0].get("move")
        if move:
            following = _one(source[seq+1]["sites"])
            _check(following["territory"] == move["territory"]
                   and math.dist(following["position"], move["position"]) < 10)
    return source


def _stages_match(source, stages):
    # Python considers False equal to 0. Do not accept a changed stage flag.
    return source == stages and land._digest(source) == land._digest(stages)


def bind(ctx, stages):
    """Require all original gaps, targets, neighboring sites and returns together."""
    try:
        if type(ctx["id"]) is int and ctx["id"] in _REVIEW:
            return _bind(ctx, stages)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError):
        return None
    return None
