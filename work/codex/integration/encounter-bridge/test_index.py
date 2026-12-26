"""Small index checks without re-reading the extraction or R10 reference."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit


class IndexChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = json.loads((HERE / "encounters.json").read_bytes())

    def test_configured_and_candidates_stay_disjoint(self):
        live = self.index["optIn"]
        candidates = self.index["candidatesOnly"]
        harder = self.index["highEnd"]
        all_ids = [d["cfc"] for d in live + candidates + harder]
        self.assertEqual(len(all_ids),len(set(all_ids)))
        self.assertEqual(len(candidates),72)
        self.assertEqual(len(harder),112)
        self.assertTrue(all(not d["victoryBound"] and not d["encounterGroups"] for d in candidates))
        by_id = {d["cfc"]:d for d in live}
        self.assertEqual(by_id[56]["actors"][0]["casts"],[453,454])
        self.assertEqual(by_id[57]["actors"][0]["casts"],[651,651,650,641,642])

    def test_ambiguous_bodies_and_helpers(self):
        rows = self.index["candidatesOnly"]
        shared = [a for d in rows if d["cfc"] == 714 for a in d["bodies"] if a["base"] == 11481]
        self.assertEqual({a["name"] for a in shared},{9260,9261})
        self.assertTrue(all(a["open"] == "ambiguous-body" and not a["moves"] for a in shared))
        active = [(d,a) for d in rows for a in d["bodies"] if a["moves"]]
        self.assertEqual(len(active),self.index["summary"]["candidateBodies"])
        for room, body in active:
            self.assertEqual(room["state"],"registered-inert")
            self.assertNotEqual(body["model"],480)
            self.assertEqual(len(body["modules"]),1)
            self.assertNotIn("open",body)
            for move in body["moves"]:
                self.assertGreater(move["omen"],0)
                self.assertGreater(move["seconds"],0)
                self.assertLess(move["inner"],move["range"])

    def test_reject_cross_duty_and_disputed_declarations(self):
        body = {"modules":["one"]}
        same = dict(group_type="CFC",group_id=56,cfc_id=56,class_qualified="test.one")
        self.assertTrue(audit.linked_sources([same],body,56))
        self.assertFalse(audit.linked_sources([same,dict(same,group_id=63,cfc_id=63)],body,56))
        self.assertFalse(audit.linked_sources([dict(same,class_qualified="test.other")],body,56))
        links = {"bossmod_global73":{(3,"self")}}
        self.assertEqual(audit.corroborated(links,None),"one-source")
        links["reborn_global73"]={(3,"player")}
        self.assertEqual(audit.corroborated(links,None),"conflicting-declarations")


if __name__ == "__main__":
    unittest.main()
