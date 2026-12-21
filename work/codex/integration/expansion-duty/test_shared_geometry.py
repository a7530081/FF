"""Offline shared dungeon surface checks. No game, host, files or saves are written."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_geometry as g


def triangle(material=0x7006, source=0, winding=1):
    header = struct.pack("<4sIII32x", b"RCOL", 1, 1, 1)
    return header + struct.pack("<9fQI", 0, 5, 0, 0, 5, 1, winding, 5, 0, material, source)


class Surfaces(unittest.TestCase):
    def test_accepted_face_does_not_require_a_mesh_scan(self):
        self.assertEqual(g.witness(triangle(), 1, 0, [.25, 5.1, .25]),
                         dict(face=0, floor=5.0, offset=-.1))

    def test_reject_unsupported_surfaces(self):
        for data in (triangle(0x2000000), triangle(0x7011), triangle(source=1),
                     triangle(winding=-1), triangle(winding=0), triangle()[:-1], b"X" + triangle()[1:]):
            with self.assertRaises(ValueError):
                g.witness(data, 1, 0, [.25, 5, .25])
        for point in ([1, 5, 1], [.1, 7, .1], [float("nan"), 5, .25]):
            with self.assertRaises(ValueError):
                g.witness(triangle(), 1, 0, point)

    def test_full_pair_fingerprint_required_before_opening_collision(self):
        case = g.CASES[896]
        pack = dict(territoryId=1119, bgName="m5d5", kind="indoor", cache="expansion",
                    markerSha256="00"*32, collisionSha256="00"*32)
        with self.assertRaisesRegex(ValueError, "pack change"):
            g.check_pack(case, pack)
        with self.assertRaisesRegex(ValueError, "public room"):
            g.check_pack(case, dict(pack, territoryId=1097))

    def test_callback_identity_and_public_hand_in(self):
        case = g.CASES[896]
        gate = dict(seq=3, clearLevel=9564106, returnLevel=9564110)
        duty = g.document(g.DATA / "duties/e27-ew/cfc-896.json")
        quest = g.one(q for q in g.document(g.DATA / "quests/msq-batch/6x.json")["quests"] if q["id"] == 70210)
        self.assertEqual(g.callbacks(case, gate, duty, quest)["instance"], 9563513)
        for key, val in (("seq", 4), ("clearLevel", 9564110), ("returnLevel", 9564106)):
            with self.assertRaises(ValueError):
                g.callbacks(case, {**gate, key: val}, duty, quest)
        quest["steps"][-1]["sites"][0]["territory"] = case.zone
        with self.assertRaises(ValueError):
            g.callbacks(case, gate, duty, quest)

    def test_local_witnesses_do_not_certify_arrival_or_completion(self):
        for cfc, case in g.CASES.items():
            with self.subTest(cfc=cfc):
                if not (g.CACHE / case.bg / "collision/collision.rcol").is_file():
                    self.skipTest("local terrain pack not present")
                result = g.inspect(cfc)
                self.assertEqual(len(result["surfaces"]), 6)
                self.assertNotEqual(result["zone"], result["returnZone"])
                self.assertIsNone(result["arrivalPopRange"])
                self.assertFalse(any(result[k] for k in ("arrivalConfirmed", "enemyPlacementVerified",
                                                         "questAdvanced", "liveClient")))
                if cfc == 896:
                    points = result["surfaces"]
                    self.assertEqual((points["object"]["instance"], points["exit"]["instance"]), (9450506, 9450564))
                    self.assertEqual((points["object"]["floor"], points["exit"]["floor"]), (366, -173))
                    self.assertAlmostEqual(result["objectToRing"], 3.5622, places=4)


if __name__ == "__main__":
    unittest.main()
