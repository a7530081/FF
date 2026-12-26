"""Offline data integrity for the existing host adapter's newly covered normal trials."""
from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / "data/original-client"
SPAWNS = DATA / "spawns/encounters"


def read(p):
    return json.loads(p.read_bytes())


def only(iterator):
    row, = iterator
    return row


class TrialData(unittest.TestCase):
    def test_titan(self):
        rules = read(SPAWNS / "duty-cast-rules.json")
        room = only(r for r in rules["duties"] if r["cfc"] == 57)
        self.assertEqual([room[k] for k in ("territory","bg","kind","groupSize","level","sync","adapter")],
                         [1046,"s1fa","trial",4,34,36,"d2"])
        cat = read(DATA / "duties/cfc-57.json")["duty"]
        self.assertEqual([cat[k] for k in ("territoryType","bg","dutyClass","totalPlayers","levelRequired",
                                           "levelSync","parties")], [1046,"s1fa","trial",4,34,36,1])
        actor = only(room["actors"])
        self.assertEqual([actor[k] for k in ("instance","name","base","level","role","auto")],
                         [4039257,1801,246,34,"final",872])
        self.assertEqual(actor["position"], [0,0,-16])
        data = read(DATA / "encounters/e28-arr-d2/enc-57.json")
        boss = only(b for b in data["bosses"] if b["bnpcName"] == actor["name"] and b["role"] == "final")
        self.assertEqual(boss["placement"]["group"], "1046.ambient.1801.246")
        self.assertEqual(boss["placement"]["instanceIds"], [actor["instance"]])
        self.assertEqual(boss["creditBases"], [actor["base"]])
        self.assertIn(434, [r["base"] for r in boss["rejectedForDeathCredit"]])
        auto = only(a for a in boss["abilities"] if a["actionId"] == actor["auto"] and a["caster"] == "Boss")
        self.assertTrue(auto["isAuto"] and auto["castType"] == 1)
        cast = only(x for x in actor["casts"] if x["action"] == 650)
        ability = only(a for a in boss["abilities"] if a["actionId"] == 650 and a["caster"] == "Boss")
        self.assertEqual([cast[k] for k in ("type","seconds","range","radius","width")], [4,3,35,35,6])
        self.assertEqual([ability[k] for k in ("castType","castSeconds","effectRange","radius","width",
                                               "xAxisModifier","shape","origin")], [4,3,35,35,6,6,"line","self"])
        self.assertFalse(ability["isAuto"] or ability.get("hitboxAdd",False))



    def test_source_and_instance_scope(self):
        cases = [(56,1045,"w1fa",20,22,1185,207,4126276,"d1"),
                 (57,1046,"s1fa",34,36,1801,246,4039257,"d2")]
        rules = read(SPAWNS / "duty-cast-rules.json")["duties"]
        for cfc, zone, bg, level, sync, name, base, iid, adapter in cases:
            with self.subTest(cfc=cfc):
                room = only(r for r in rules if r["cfc"] == cfc)
                self.assertEqual(only(r for r in rules if r["territory"] == zone), room)
                self.assertEqual([room[k] for k in ("bg","kind","groupSize","level","sync","adapter")],
                                 [bg,"trial",4,level,sync,adapter])
                actor = only(room["actors"])
                self.assertEqual([actor[k] for k in ("name","base","instance","level","auto","role")],
                                 [name,base,iid,level,872,"final"])
                layout = read(SPAWNS / f"{zone}.json")
                group = only(g for g in layout["ambient"] if g["groupKey"] == f"{zone}.ambient.{name}.{base}")
                self.assertEqual(group["x_arr"]["bnpcBaseSheet"]["value"]["rank"], 2)
                point = only(group["points"])
                self.assertEqual((point["instanceId"],point["level"],point["position"]),
                                 (iid,level,actor["position"]))
                self.assertNotIn(str(name), read(DATA / "monster-skills.json")["mobs"])
                if cfc == 56:
                    source = read(DATA / "encounters/e28-arr-d1/cfc56-ifrit.json")
                    boss = only(source["bosses"])
                    self.assertEqual((boss["mainBodyInstanceId"]["value"],boss["creditBases"]), (iid,[base]))
                    self.assertEqual(boss["autoAttack"]["casterBase"], base)
                    self.assertEqual(boss["autoAttack"]["actionId"],872)
                    self.assertEqual({a["action"] for a in actor["casts"]}, {453,454})
                    self.assertEqual({p["instanceId"] for g in layout["ambient"] for p in g["points"]} - {iid},
                                     {4126284,4126281})
                else:
                    source = read(DATA / "encounters/e28-arr-d2/enc-57.json")
                    boss = only(source["bosses"])
                    self.assertEqual([a["action"] for a in actor["casts"]], [651,651,650,641,642])
                for move in actor["casts"]:
                    a = only(a for a in boss["abilities"] if
                             a["actionId"] == move["action"] and a["caster"] == "Boss")
                    true_seconds = a["castSec" if cfc == 56 else "castSeconds"]
                    self.assertEqual((a["castType"],a["effectRange"],true_seconds),
                                     (move["type"],move["range"],move["seconds"]))
                    self.assertEqual(move.get("instant",False),true_seconds == 0)
                    if true_seconds == 0:
                        self.assertIs(move.get("interruptible"),False)
                        self.assertIs(move.get("avoidable"),False)
                    if cfc == 56:
                        self.assertEqual((a["casterBase"],a["target"]), (207,"self"))
                        if a["actionId"] == 453:
                            shape = only(a["shape"])
                            self.assertEqual((shape["shape"],shape["parameters"]["radius"],
                                              shape["parameters"]["full_angle_degrees"]),
                                             ("cone",move["radius"],move["angle"]))
                        else:
                            self.assertIsNone(a["shape"])
                            self.assertEqual((move["radius"],move["push"]), (16,4))
                    else:
                        self.assertEqual((a["radius"],a["origin"]), (move["radius"],"self"))
                        self.assertFalse(a.get("hitboxAdd",False))
                        if move["type"] == 3:
                            self.assertEqual(a["angle"],move["angle"])

    def test_phase_guards(self):
        room = only(v for v in read(SPAWNS / "duty-cast-rules.json")["duties"] if v["cfc"] == 57)
        one, two, line, *rest = only(room["actors"])["casts"]
        self.assertEqual([(a["seconds"],a["below"],a["once"],a["avoidable"]) for a in (one,two)],
                         [(4.5,.8,True,False),(4.5,.5,True,False)])
        self.assertNotEqual(one["key"],two["key"])
        self.assertEqual(two["after"],one["key"])
        self.assertEqual(line["after"],one["key"])
        self.assertEqual((line["below"],line["push"]), (.8,8))
        self.assertEqual([a["action"] for a in rest], [641,642])


if __name__ == "__main__":
    unittest.main()
