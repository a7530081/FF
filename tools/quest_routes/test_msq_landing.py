"""Local, read-only evidence checks for the reviewed MSQ landings."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_landing as moves


def source(q):
    return {k: v for k, v in batch.context(batch.ROOT, q).items() if k != "items"}


def hints(c):
    if c["id"] == 69951:
        return dict(target=c["definition"]["steps"][2]["targetEnpc"][0]["position"])
    if c["id"] in (68501, 68608, 68717, 68826):
        return dict(target=c["definition"]["steps"][2]["targetEnpc"][0]["position"])
    if c["id"] == 70207:
        return dict(target=c["definition"]["steps"][4]["targetEnpc"][0]["position"])
    if c["id"] not in (68860, 70407, 70469):
        return {}
    todo, = (t for t in c["story"]["objectives"]["todos"] if t["completesSeq"] == 2)
    return dict(target=c["definition"]["steps"][3]["targetEnpc"][0]["position"],
                marker=todo["levelDetails"][0])


CASES = (
    (69595, 3, 255, 15, "talk", 8658775, 402, 8659079),
    (70432, 2, 3, 17, "talk", 10306226, 1185, 10306272),
    (70464, 2, 255, 8, "talk", 10412211, 1191, 10412218),
    (70838, 3, 255, 11, "interact", 11546853, 1186, 11546905),
)


class LandingTests(unittest.TestCase):
    def test_preserves_play_and_target(self):
        for q, seq, nxt, film, op, instance, zone, pop in CASES:
            with self.subTest(quest=q):
                c = source(q)
                before = deepcopy(c)
                step = c["definition"]["steps"][seq]
                result = moves.resolve(c, step, nxt, "scene-movement")
                self.assertEqual(before, c)
                self.assertEqual((result["seq"], result["op"], result["block"]), (seq, op, ""))
                site, = result["sites"]
                self.assertEqual((site["scenes"], site["clips"], site["instance"]), ([film], [film], instance))
                self.assertEqual(site["move"], moves.landing(c, zone))
                self.assertEqual(site["move"]["pop"], pop)
                self.assertNotEqual(site["position"], site["move"]["position"])
                self.assertIsNone(moves.resolve(c, step, seq, "scene-movement"))
                self.assertIsNone(moves.resolve(c, step, nxt, "scene-action"))
                self.assertIsNone(moves.resolve(c, deepcopy(step), nxt, "scene-movement"))
                self.assertEqual(batch.movie_scenes(c) - {film}, {22} if q == 70432 else set())

    def test_all_landings_reproduce_level_rows(self):
        for q, (_, zone, *_) in moves._MARKERS.items():
            with self.subTest(quest=q):
                c = source(q)
                table = c["definition"] if q == 67169 else c["definition"]["zone"]
                row = table["popRanges"][1 if q in (68717, 70207) else 0]
                move = moves.landing(c, zone, **hints(c))
                self.assertEqual(set(move), {"territory", "pop", "position", "yaw"})
                self.assertEqual((move["territory"], move["pop"], move["position"]),
                                 (row["territoryId"], row["levelRow"], row["position"]))
                self.assertLessEqual(abs(move["yaw"]), math.pi)
                move["position"][0] = None
                self.assertIsNotNone(moves.landing(c, zone, **hints(c))["position"][0])
                with self.assertRaises(ValueError):
                    moves.landing(c, zone + 1, **hints(c))

    def test_reviewed_local_markers_when_available(self):
        # Read only the exact conversion artifacts used for the pins. They are
        # deliberately absent on a clean checkout and never required to compile.
        verified = 0
        cases = []
        for q, (_, zone, bg, layer, filename, checksum, rows) in moves._MARKERS.items():
            cases.append((q, zone, bg, layer, filename, checksum, rows))
            for tid, name, table, sha, point in moves._OTHER_MAPS.get(q, ()):
                cases.append((q, tid, name, layer, table, sha, (point,)))
        for q, zone, bg, layer, filename, checksum, rows in cases:
            with self.subTest(quest=q, zone=zone):
                if filename == "served-index":
                    city = batch.read(batch.ROOT, "data/territories/served-index.json")["territories"][bg]
                    self.assertEqual((city["territoryId"], city["served"]), (zone, "town"))
                    bg_path = "bg/" + city["bgPath"]
                    folder = "state/conversion-cache/territories"
                else:
                    manifest = Path("work/codex/integration/terrain-runtime") / (filename + ".json")
                    pack, = (p for p in batch.read(batch.ROOT, manifest)["packs"] if p["territoryId"] == zone)
                    self.assertEqual((pack["bgName"], pack["markerSha256"]), (bg, checksum))
                    bg_path = pack["bgPath"]
                    folder = ("state/conversion-cache/territories" if pack.get("cache") == "existing"
                              else "work/codex/cache/territories")
                path = batch.ROOT / folder / bg / "scene/markers.json"
                if not path.exists():
                    continue
                self.assertEqual(path.resolve(strict=True), path)
                self.assertLessEqual(path.stat().st_size, 32 << 20)
                data = path.read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), checksum)
                doc = json.loads(data)
                self.assertIn(zone, doc["territoryTypes"])
                self.assertEqual(doc["bg"], bg_path)
                for pop, pos, yaw in rows:
                    point, = (v for v in doc["markers"]["popRanges"] if v["InstanceId"] == pop)
                    self.assertEqual((point["type"], point["layerFile"], point["layer"]),
                                     ("PopRange", "planevent", "QST_WARP" if pop == 7226900 else layer))
                    self.assertFalse(point["effectiveTemporary"])
                    self.assertEqual(point["effectiveFestivalId"], 0)
                    matrix = point["matrix"]
                    self.assertLess(math.dist(matrix[12:15], pos), .001)
                    self.assertLess(math.dist(point["position"], pos), .001)
                    self.assertAlmostEqual(math.atan2(matrix[8], matrix[10]), yaw, places=7)
                    verified += 1
        if not verified:
            self.skipTest("Local conversion markers not provided")

    def test_ambiguous_requires_next_npc_area_and_tail(self):
        for q, zone, pop, film in ((68860, 817, 7926739, 29), (70407, 1187, 10265410, 15),
                                   (70469, 1186, 10413042, 11)):
            with self.subTest(quest=q):
                c = source(q)
                kwargs = hints(c)
                self.assertEqual(moves.landing(c, zone, **kwargs)["pop"], pop)
                for bad in ({}, dict(kwargs, marker=None), dict(kwargs, target=[0, 0, 0]),
                            dict(kwargs, marker=dict(kwargs["marker"], levelType=45))):
                    with self.assertRaises(ValueError):
                        moves.landing(c, zone, **bad)
                c["raw"]["scenes"][film]["steps"].pop()
                with self.assertRaises(ValueError):
                    moves.landing(c, zone, **kwargs)

    def test_closing_point_needs_distinct_next_issuer(self):
        for q, zone, pop, following in ((68860, 817, 7926696, 68861), (70407, 1187, 10265411, 70408),
                                        (70469, 1186, 10465686, 70470)):
            with self.subTest(quest=q):
                c = source(q)
                first = moves.landing(c, zone, **hints(c))
                last = moves.exit_landing(c, zone)
                self.assertEqual(last["pop"], pop)
                issuer = source(following)["definition"]["issuer"]
                self.assertGreater(math.dist(first["position"], issuer["position"]), 6)
                self.assertLess(math.dist(last["position"], issuer["position"]), 6)
                read = batch.read

                def altered(root, path):
                    result = read(root, path)
                    if path.name == f"{following}.json" and "issuer" in result and "questId" in result:
                        result["issuer"]["position"] = first["position"]
                    return result

                with patch.object(batch, "read", side_effect=altered):
                    with self.assertRaises(ValueError):
                        moves.exit_landing(c, zone)
                    with self.assertRaises(ValueError):
                        moves.landing(c, zone, **hints(c))
                c["definition"]["steps"][-1]["interactions"][0]["headScene"] += 1
                with self.assertRaises(ValueError):
                    moves.exit_landing(c, zone)
        with self.assertRaises(ValueError):
            moves.exit_landing(source(70401), 1188)

    def test_reject_changed_layout_and_missing_evidence(self):
        for q in (68008, 70401, 69904, 69944, 70212, 70469, 68860, 70407):
            original = source(q)
            zone = moves._MARKERS[q][1]
            for fault in ("param", "raw", "position", "extra", "identity", "zone", "level_type", "sheet"):
                with self.subTest(quest=q, fault=fault):
                    c = deepcopy(original)
                    pops = c["definition"]["zone"]["popRanges"]
                    if fault == "param":
                        next(v for v in c["story"]["questParams"] if v["instruction"] == "POPRANGE0")["value"] += 1
                    elif fault == "raw":
                        c["raw"]["defines"]["POPRANGE0"]["value"] += 1
                    elif fault == "position":
                        pops[-1]["position"][2] += .001
                    elif fault == "level_type":
                        c["story"]["content"]["popRanges"][0]["levelRow"]["levelType"] = 51
                    elif fault == "sheet":
                        c["story"]["content"]["popRanges"][0]["levelRow"]["position"][0] += 1
                    elif fault == "extra":
                        pops.append(dict(pops[0]))
                    elif fault == "identity":
                        c["definition"]["nativeId"] += "x"
                    else:
                        pops[0]["territoryId"] += 1
                    with self.assertRaises(ValueError):
                        moves.landing(c, zone, **hints(c))
        c = source(70401)
        with patch.object(batch, "read", return_value={"packs": [
                dict(territoryId=1188, bgName="y6f2", markerSha256="0"*64, kind="field")]}):
            with self.assertRaises(ValueError):
                moves.landing(c, 1188)

    def test_no_blanket_warp_permission(self):
        # 69600 has two possible phases for one point. 70134 has two
        # territories and a second movie assigned to another listener.
        for q, seq in ((69600, 2), (70134, 2)):
            with self.subTest(quest=q):
                c = source(q)
                steps = c["definition"]["steps"]
                self.assertIsNone(moves.resolve(c, steps[seq], steps[seq+1]["seq"], "scene-movement"))

    def test_reject_changed_scene_evidence(self):
        for q, seq, nxt, film, *_ in CASES:
            original = source(q)
            for fault in ("condition", "actor", "reply", "hook", "clip", "quantity", "trade",
                          "pin", "extra", "sequence", "destination", "target", "warp"):
                with self.subTest(quest=q, fault=fault):
                    c = deepcopy(original)
                    steps = c["definition"]["steps"]
                    step = steps[seq]
                    calls = c["raw"]["scenes"][film]["steps"]
                    link = next(i for i in step["interactions"] if i["completesStep"])
                    if fault == "condition":
                        calls[0]["condition"] = "ret#1"
                    elif fault == "actor":
                        link["actorId"] += 1
                    elif fault == "reply":
                        calls[-1]["args"] = [1]
                    elif fault == "hook":
                        c["raw"]["hooks"]["IsAcceptEvent"]["steps"] = []
                    elif fault == "clip":
                        next(a for a in calls if a["method"] == "PlayCutScene")["cutsceneIds"] = []
                    elif fault == "quantity":
                        step["todos"][0]["qty"] = 2
                    elif fault == "trade":
                        step["tradeItems"] = [1]
                    elif fault == "pin":
                        link["pinned"] = not link["pinned"]
                    elif fault == "extra":
                        calls.insert(-1, dict(method="Menu", kind="menu"))
                    elif fault == "sequence":
                        link["nextSequenceOnComplete"] = 0
                    elif fault == "destination":
                        steps[seq+1]["targetEnpc"][0]["territoryId"] += 1
                    elif fault == "target":
                        step["targetEnpc"] = [dict(enpcBaseId=1)]
                    else:
                        next(a for a in calls if a["method"] == "ContinueEventBGMUntilWarp")["args"] = [1]
                    self.assertIsNone(moves.resolve(c, step, nxt, "scene-movement"))


# Quest, sequence, next sequence, original handlers, movie replies, territory, PopRange.
EXTENDED = (
    (68054, 2, 255, [7, 8], [8], 614, 6903562),
    (70207, 3, 4, [16], [16], 958, 9723274),
    (70454, 2, 3, [5, 6], [], 1190, 10501579),
)


class ExtendedLandingTests(unittest.TestCase):
    def test_full_route_preserves_scenes_and_single_move(self):
        for q, seq, nxt, scenes, clips, zone, pop in EXTENDED:
            with self.subTest(quest=q):
                ctx = batch.context(batch.ROOT, q)
                row = batch.compile_row(ctx, batch.providers())
                self.assertEqual(row["previous"], [{68054: 68053, 70207: 70206, 70454: 70453}[q]])
                self.assertFalse(row["rewards"]["block"])
                self.assertFalse(any(s["block"] for s in row["steps"]))
                self.assertFalse(batch.unbound_content(ctx, row["steps"]))
                stage = row["steps"][seq]
                self.assertEqual((stage["op"], row["steps"][seq+1]["seq"]), ("talk", nxt))
                site, = stage["sites"]
                self.assertEqual([s["seq"] for s in row["steps"] for v in s["sites"] if "move" in v], [seq])
                self.assertEqual((site["scenes"], site["clips"], site["fade"]), (scenes, clips, q == 70454))
                self.assertEqual(site["move"], moves.landing(ctx, zone, **hints(ctx)))
                self.assertEqual((site["move"]["territory"], site["move"]["pop"]), (zone, pop))
                self.assertEqual(row["steps"][seq+1]["sites"][0]["territory"], zone)
                self.assertEqual(row["steps"][-1]["op"], "complete")
                if q == 70454:
                    menu, = (v for v in ctx["raw"]["scenes"][6]["steps"] if v["kind"] == "menu")
                    self.assertEqual(len(menu["texts"]), 3)

    def test_reject_incomplete_evidence(self):
        for q, seq, nxt, scenes, *_ in EXTENDED:
            original = source(q)
            step = original["definition"]["steps"][seq]
            self.assertIsNone(moves.resolve(original, step, nxt, "scene-action"))
            self.assertIsNone(moves.resolve(original, step, seq, "scene-movement"))
            self.assertIsNone(moves.resolve(original, deepcopy(step), nxt, "scene-movement"))
            for fault in ("previous", "hook", "extra", "counter", "pin", "trade", "actor", "next",
                          "territory", "pop", "position", "condition", "reply", "conflict", "role"):
                with self.subTest(quest=q, fault=fault):
                    c = deepcopy(original)
                    d, raw = c["definition"], c["raw"]
                    step = d["steps"][seq]
                    link = step["interactions"][0]
                    calls = raw["scenes"][scenes[-1]]["steps"]
                    if fault == "previous":
                        d["requirements"]["previous"] = []
                    elif fault == "hook":
                        raw["hooks"]["IsAcceptEvent"]["steps"] = []
                    elif fault == "extra":
                        d["zone"]["popRanges"].append(dict(d["zone"]["popRanges"][0]))
                    elif fault == "counter":
                        step["todos"][0]["qty"] = 2
                    elif fault == "pin":
                        link["pinned"] = False
                    elif fault == "trade":
                        step["tradeItems"] = [1]
                    elif fault == "actor":
                        link["actorId"] += 1
                    elif fault == "next":
                        link["nextSequenceOnComplete"] = seq
                    elif fault == "territory":
                        d["steps"][seq+1]["targetEnpc"][0]["territoryId"] += 1
                    elif fault == "pop":
                        d["zone"]["popRanges"][-1]["levelRow"] += 1
                    elif fault == "position":
                        c["story"]["content"]["popRanges"][-1]["levelRow"]["position"][0] += 1
                    elif fault == "condition":
                        calls[0]["condition"] = "ret#1"
                    elif fault == "reply":
                        calls[-1]["args"] = [1]
                    elif fault == "conflict":
                        c["dispatch"]["e28"]["crossCheck"]["conflicts"] = [1]
                    else:
                        raw["scenes"][scenes[0]]["steps"][0]["kind"] = "quest_progress"
                    self.assertIsNone(moves.resolve(c, step, nxt, "scene-movement"))

    def test_tail_must_be_unused_and_preserve_movie_or_menu(self):
        for q, seq, nxt, scenes, *_ in (EXTENDED[0], EXTENDED[2]):
            original = source(q)
            for fault in ("claimed", "unused", "role", "content", "define"):
                with self.subTest(quest=q, fault=fault):
                    c = deepcopy(original)
                    d, raw = c["definition"], c["raw"]
                    step = d["steps"][seq]
                    if fault == "claimed":
                        step["interactions"][1]["scenes"].append(scenes[1])
                    elif fault == "unused":
                        c["dispatch"]["unusedScenes"].clear()
                    elif fault == "role":
                        d["sceneDispatch"]["unusedScenes"][0]["role"] = "unknown"
                    elif fault == "define":
                        key = "NCUT_EVENT_04130" if q == 68054 else "BIND_ACTOR_00496"
                        raw["defines"][key]["value"] += 1
                    elif q == 68054:
                        c["story"]["cutscenes"].pop()
                    else:
                        calls = raw["scenes"][6]["steps"]
                        calls.remove(next(v for v in calls if v["kind"] == "menu"))
                    self.assertIsNone(moves.resolve(c, step, nxt, "scene-movement"))

    def test_location_does_not_authorize_branch_or_movie(self):
        # Other providers must prove the actual trigger and all scene results.
        for q, seq, zone, pop in ((68835, 1, 819, 7926816), (70413, 1, 1187, 10273297),
                                  (70786, 4, 1207, 11041791), (70901, 4, 1186, 11859478),
                                  (70906, 2, 1186, 12084590), (69902, 2, 962, 8912364),
                                  (70453, 2, 1190, 10439793)):
            with self.subTest(quest=q):
                c = source(q)
                steps = c["definition"]["steps"]
                self.assertEqual(moves.landing(c, zone)["pop"], pop)
                self.assertIsNone(moves.resolve(c, steps[seq], steps[seq+1]["seq"], "scene-movement"))
                with self.assertRaises(ValueError):
                    moves.exit_landing(c, zone)
                c["raw"]["defines"]["POPRANGE0"]["value"] += 1
                with self.assertRaises(ValueError):
                    moves.landing(c, zone)

    def test_shared_background_keeps_the_exact_indoor_map(self):
        c = source(70070)
        self.assertEqual(moves.landing(c, 1056)["pop"], 9159691)
        with self.assertRaises(ValueError):
            moves.landing(c, 1050)
        for fault in ("actor", "source", "zone", "territory", "kind", "missing"):
            with self.subTest(fault=fault):
                data = deepcopy(c)
                d = data["definition"]
                if fault == "actor":
                    d["steps"][2]["targetEnpc"][0]["enpcBaseId"] += 1
                elif fault == "source":
                    d["steps"][1]["targetEnpc"][0]["territoryId"] += 1
                elif fault == "zone":
                    d["zone"]["popRanges"][0]["territoryId"] = 1050
                elif fault == "territory":
                    data["raw"]["defines"]["TERRITORYTYPE0"]["value"] = 1050
                table = batch.read(batch.ROOT, "work/codex/integration/terrain-runtime/msq-packs.json")
                pack, = (p for p in table["packs"] if p["territoryId"] == 1056)
                if fault == "kind":
                    pack["kind"] = "field"
                if fault == "missing":
                    pack["pops"].remove(9159691)
                with patch.object(batch, "read", return_value=table), self.assertRaises(ValueError):
                    moves.landing(data, 1056)

    def test_shared_and_multi_map_points_only_with_source_evidence(self):
        for q, seq, zone, pop in ((67169, 3, 418, 5827491), (67769, 1, 418, 5827491),
                                  (68717, 1, 744, 7737246), (68826, 1, 820, 7929719),
                                  (70214, 1, 963, 9438295)):
            with self.subTest(quest=q):
                c = source(q)
                kw = hints(c)
                self.assertEqual(moves.landing(c, zone, **kw)["pop"], pop)
                if kw:
                    for bad in ({}, dict(target=[0, 0, 0])):
                        with self.assertRaises(ValueError):
                            moves.landing(c, zone, **bad)
                if q == 68826:
                    for other in (814, 819):
                        with self.assertRaises(ValueError):
                            moves.landing(c, other, **kw)
                    wrong = deepcopy(c)
                    wrong["definition"]["zone"]["popRanges"][2]["territoryId"] = zone
                    with self.assertRaises(ValueError):
                        moves.landing(wrong, zone, **kw)
                if zone == 418:
                    index = batch.read(batch.ROOT, "data/territories/served-index.json")
                    index["territories"]["r2t1"]["territoryId"] = 458
                    with patch.object(batch, "read", return_value=index), self.assertRaises(ValueError):
                        moves.landing(c, zone)
                if q == 67169:
                    old = deepcopy(c)
                    old["definition"]["popRanges"][0]["levelType"] = 51
                    with self.assertRaises(ValueError):
                        moves.landing(old, zone)
                c["definition"]["steps"][seq]["targetEnpc"][0]["levelRow"] += 1
                with self.assertRaises(ValueError):
                    moves.landing(c, zone, **kw)

    def test_nearby_pair_and_shared_room_entrance(self):
        for q, zone, pop in ((68501, 621, 7074648), (68608, 744, 7244810)):
            with self.subTest(quest=q):
                c = source(q)
                self.assertEqual(moves.landing(c, zone, **hints(c))["pop"], pop)
                with self.assertRaises(ValueError):
                    moves.landing(c, zone)
                if q == 68501:
                    self.assertEqual(moves.exit_landing(c, zone)["pop"], 7074650)
                    row = moves._MARKERS[q]
                    flipped = tuple((n, pos, yaw + math.pi) for n, pos, yaw in row[-1])
                    with patch.dict(moves._MARKERS, {q: (*row[:-1], flipped)}):
                        with self.assertRaises(ValueError):
                            moves.exit_landing(c, zone)
                else:
                    with self.assertRaises(ValueError):
                        moves.exit_landing(c, zone)
                c["definition"]["steps"][-1]["targetEnpc"][0]["levelRow"] += 1
                with self.assertRaises(ValueError):
                    moves.landing(c, zone, **hints(c))

    def test_two_intermediate_points_need_both_objectives(self):
        c = source(70207)
        first = c["definition"]["steps"][1]["targetEnpc"][0]
        for bad in ({}, dict(target=first["position"])):
            with self.assertRaises(ValueError):
                moves.landing(c, 958, **bad)
        with self.assertRaises(ValueError):
            moves.exit_landing(c, 958)
        first["levelRow"] += 1
        self.assertIsNone(moves.resolve(c, c["definition"]["steps"][3], 4, "scene-movement"))


class StoryFilmLocationTests(unittest.TestCase):
    def test_reviewed_points_are_not_scene_grants(self):
        for q, zone, seq, pop in ((68050, 622, 1, 6997740), (68720, 621, 1, 7733734),
                                  (69951, 957, 1, 8952282), (69951, 957, 4, 8952295)):
            with self.subTest(quest=q, seq=seq):
                ctx = source(q)
                steps = ctx["definition"]["steps"]
                target = steps[seq+1]["targetEnpc"][0]["position"]
                kw = dict(target=target) if q == 69951 else {}
                result = moves.landing(ctx, zone, **kw)
                self.assertEqual(result["pop"], pop)
                self.assertNotEqual(result["position"], target)
                self.assertIsNone(moves.resolve(ctx, steps[seq], steps[seq+1]["seq"], "scene-movement"))
                with self.assertRaises(ValueError):
                    moves.exit_landing(ctx, zone)
                with self.assertRaises(ValueError):
                    moves.landing(ctx, zone+1, **kw)
                ctx["definition"]["zone"]["popRanges"][0]["levelRow"] = 7021939
                with self.assertRaises(ValueError):
                    moves.landing(ctx, zone, **kw)

    def test_rescue_needs_both_npcs_and_search_circle(self):
        c = source(69951)
        for bad in (None, [0, 0, 0], [155.279, 11.665, 217.865]):
            with self.assertRaises(ValueError):
                moves.landing(c, 957, target=bad)
        for seq in (1, 2, 4, 5):
            with self.subTest(step=seq):
                data = deepcopy(c)
                row = data["definition"]["steps"][seq]
                if seq == 1:
                    row["areaRows"][0]["radius"] += 1
                else:
                    row["targetEnpc"][0]["levelRow"] += 1
                with self.assertRaises(ValueError):
                    moves.landing(data, 957, **hints(c))


class PassageLocationTests(unittest.TestCase):
    cases = ((67135, 1, 198, 5866506), (69917, 2, 198, 4081378), (69893, 2, 962, 8927135))

    @staticmethod
    def marker(c, seq):
        todo, = (t for t in c["story"]["objectives"]["todos"] if t["completesSeq"] == seq)
        detail, = (v for v in todo["levelDetails"] if v["levelType"] == 51)
        return detail

    def test_entry_and_return_are_not_interchangeable(self):
        for q, seq, zone, pop in self.cases:
            with self.subTest(quest=q):
                c = source(q)
                marker = self.marker(c, seq)
                move = moves.landing(c, zone, marker=marker)
                self.assertEqual((move["territory"], move["pop"]), (zone, pop))
                self.assertNotEqual(move["position"], marker["position"])
                with self.assertRaises(ValueError):
                    moves.landing(c, zone)
                with self.assertRaises(ValueError):
                    moves.landing(c, 129, marker=marker)
                with self.assertRaises(ValueError):
                    moves.exit_landing(c, zone)
                if q == 69917:
                    self.assertEqual(moves.exit_landing(c, 129)["pop"], 8538503)
                else:
                    with self.assertRaises(ValueError):
                        moves.exit_landing(c, 129)
                if q == 69893:
                    with self.assertRaises(ValueError):
                        moves.landing(c, 351, marker=marker)

    def test_reject_inconsistent_sources(self):
        for q, seq, zone, _ in self.cases:
            original = source(q)
            for fault in ("actor", "layout", "hint", "territory", "level", "position", "raw", "extra", "param"):
                with self.subTest(quest=q, fault=fault):
                    c = deepcopy(original)
                    step = c["definition"]["steps"][seq]
                    rows = c["definition"]["zone"]["popRanges"]
                    if fault == "actor":
                        step["targetEnpc"][0]["enpcBaseId"] += 1
                    elif fault == "layout":
                        step["targetEnpc"][0]["levelRow"] += 1
                    elif fault == "hint":
                        step["areaRows"][0]["levelRow"] += 1
                    elif fault == "territory":
                        rows[-1]["territoryId"] += 1
                    elif fault == "level":
                        c["story"]["content"]["popRanges"][0]["levelRow"]["levelType"] = 51
                    elif fault == "position":
                        rows[-1]["position"][0] += .1
                    elif fault == "raw":
                        c["raw"]["defines"]["POPRANGE0"]["value"] += 1
                    elif fault == "extra":
                        rows.append(dict(rows[0]))
                    else:
                        c["raw"]["defines"]["TERRITORYTYPE0"]["value"] += 1
                    with self.assertRaises(ValueError):
                        moves.landing(c, zone, marker=self.marker(c, seq))
                    if q == 69917:
                        with self.assertRaises(ValueError):
                            moves.exit_landing(c, 129)

    def test_known_pop_lookup_and_manifest_pins(self):
        for q, _, _, pop in self.cases:
            with self.subTest(quest=q):
                c = source(q)
                with self.assertRaises(ValueError):
                    moves.review_pops(c, pop + 999)
                try:
                    rows = moves.review_pops(c)
                except FileNotFoundError:
                    self.skipTest("local conversion not provided")
                self.assertEqual(tuple(v["pin"] for v in rows.values()), moves._PORTS[q][-1])
                for number, result in rows.items():
                    self.assertEqual(result["marker"]["InstanceId"], number)
                    self.assertEqual(result["terrain"], moves._PORT_MAPS[result["pin"][0]])
                one = moves.review_pops(c, pop)
                self.assertEqual(list(one), [pop])
                self.assertEqual(one[pop], rows[pop])
                one[pop]["level"]["position"][0] = None
                self.assertTrue(all(v["levelRow"]["position"][0] is not None
                                    for v in c["story"]["content"]["popRanges"]))


if __name__ == "__main__":
    unittest.main()
