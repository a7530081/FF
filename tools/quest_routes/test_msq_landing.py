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
                row = c["definition"]["zone"]["popRanges"][0]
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
        for q, (_, zone, bg, layer, filename, checksum, rows) in moves._MARKERS.items():
            with self.subTest(quest=q):
                manifest = Path("work/codex/integration/terrain-runtime") / (filename + ".json")
                pack, = (p for p in batch.read(batch.ROOT, manifest)["packs"] if p["territoryId"] == zone)
                self.assertEqual((pack["bgName"], pack["markerSha256"]), (bg, checksum))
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
                self.assertEqual(doc["bg"], pack["bgPath"])
                for pop, pos, yaw in rows:
                    point, = (v for v in doc["markers"]["popRanges"] if v["InstanceId"] == pop)
                    self.assertEqual((point["type"], point["layerFile"], point["layer"]),
                                     ("PopRange", "planevent", layer))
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
        for q, seq in ((68054, 2), (69600, 2), (70134, 2), (70207, 3), (70454, 2)):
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


if __name__ == "__main__":
    unittest.main()
