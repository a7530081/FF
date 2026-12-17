"""Offline rule/encounter joins and mutation checks."""
import copy
import unittest

import cast_coverage as cc


class CastCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = cc.audit.read(cc.RULES)

    def test_current(self):
        report = cc.report()
        print(report["counts"])
        duties = {r["cfc"]: r for r in report["duties"]}
        self.assertEqual(duties[4]["globalCast"], [(1204,351),(1206,556)])
        self.assertEqual(len(duties[58]["phaseReuse"]), 1)
        self.assertIn((1644,664), duties[58]["nonBossCast"])
        self.assertNotIn((1644,664), duties[58]["covered"])
        self.assertIn((1644,661), duties[58]["unbound"])
        self.assertEqual(duties[58]["ruleAuto"], [(1644,870)])
        self.assertEqual(len(duties[58]["additional"]), 4)
        for d in duties.values():
            self.assertEqual(set(d["sheetCastIds"]), {a for _,a in d["bossCast"] + d["nonBossCast"]})
            self.assertFalse(set(d["bossAuto"]) & set(d["covered"]))
            self.assertEqual(len(d["covered"])+len(d["unbound"]),len(d["bossCast"]))

    def test_duplicate_boss_and_missing_encounter(self):
        rule = next(r for r in self.profile["duties"] if r["cfc"] == 2)
        doc = cc.audit.read(cc.audit.DATA/"encounters/e28-arr-d1/cfc2-tam-tara.json")
        row = dict(cfc=2,territory=1037)
        spawn = cc.audit.read(cc.RULES.parent/"1037.json")
        d = cc.audit.read(cc.audit.DATA/"duties/cfc-2.json")["duty"]
        with self.assertRaises(ValueError):
            cc.duty(row,None,None,spawn,d,rule,{})
        with self.assertRaises(ValueError):
            cc.duty(row,doc,"d1",None,d,rule,{})
        doc["bosses"].append(dict(doc["bosses"][-1],order=3))
        with self.assertRaises(ValueError):
            cc.duty(row,doc,"d1",spawn,d,rule,{})

    def test_phase_guards(self):
        rule = next(r for r in self.profile["duties"] if r["cfc"] == 58)
        wind = rule["actors"][0]
        doc = cc.audit.read(cc.audit.DATA/"encounters/e28-arr-d3/cfc-58.json")
        spawn = cc.audit.read(cc.RULES.parent/"1047.json")

        def resolve(actor):
            return cc.check_actor(rule,actor,doc["bosses"],spawn,[])

        current = resolve(wind)
        self.assertEqual(current[2], [[1644,667,"wind-cover-2"]])
        for i, patch in [
            (0, {"once":False}), (0, {"once":1}), (1, {"once":False}),
            (1, {"below":.8}), (1, {"below":0}), (0, {"below":1}),
            (1, {"below":True}), (2, {"below":-1}), (2, {"after":"wind-late"}),
            (3, {"after":"wind-late"}), (4, {"after":""}),
            (4, {"key":"wind-cover-1"}), (4, {"key":" "}), (4, {"key":"x"*81}),
            (4, {"key":f"duty-{wind['instance']}-auto"}),
        ]:
            actor = copy.deepcopy(wind)
            actor["casts"][i].update(patch)
            with self.subTest(index=i, patch=patch), self.assertRaises(ValueError):
                resolve(actor)
        # The compiler gives an unnamed cast a usable default key. It also
        # permits an unconditional opener to precede an HP-gated phase.
        implicit = copy.deepcopy(wind)
        implicit["casts"][0].pop("key")
        implicit["casts"][0]["below"] = 0
        implicit["casts"][1]["after"] = f"duty-{wind['instance']}-667"
        self.assertEqual(resolve(implicit), current)
        implicit["casts"][1]["key"] = implicit["casts"][1]["after"]
        with self.assertRaises(ValueError):
            resolve(implicit)

    def test_copperbell(self):
        rule = next(r for r in self.profile["duties"] if r["cfc"] == 3)
        doc = cc.audit.read(cc.audit.DATA/"encounters/e28-arr-d1/cfc3-copperbell.json")
        catalog = cc.audit.read(cc.audit.DATA/"duties/cfc-3.json")
        spawn = cc.audit.read(cc.RULES.parent/"1038.json")
        row = dict(cfc=3,territory=1038)
        out = cc.duty(row,doc,"d1",spawn,catalog["duty"],rule,{},catalog["bosses"])
        self.assertEqual(sorted(out["dualBaseActors"]),[(101,2790304,112,14537),(548,2790179,107,14460)])
        self.assertTrue({(101,28762),(101,28763),(548,28546)} <= set(out["additional"]))
        self.assertEqual(out["ruleAuto"], [(101,6499),(548,870)])
        self.assertIn((554,28462), out["unbound"])
        for mutate in [
            lambda a,b,c: a.pop("casterBase"),
            lambda a,b,c: a.update(casterBase=9020),
            lambda a,b,c: b.update(creditBases=[107]),
            lambda a,b,c: b["autoAttack"].pop("casterBase"),
            lambda a,b,c: next(x for x in b["abilities"] if x["actionId"]==28546).update(casterBase=107),
            lambda a,b,c: b["placement"].append(dict(b["placement"][0])),
            lambda a,b,c: c.update(placementBaseCandidates=[107,14460]),
            lambda a,b,c: c.update(observedBases={"9020":8}),
            lambda a,b,c: c.update(role="final"),
            lambda a,b,c: c.update(bnpcNameId=101),
        ]:
            a = copy.deepcopy(next(x for x in rule["actors"] if x["name"]==548))
            b = copy.deepcopy(doc["bosses"][0])
            c = copy.deepcopy(catalog["bosses"][0])
            mutate(a,b,c)
            with self.assertRaises(ValueError):
                cc.check_actor(rule,a,[b],spawn,[c])

    def test_d4(self):
        for cfc, n, aid in [(15,2116,29146),(16,2135,28478)]:
            available = [r for r in self.profile["duties"] if r["cfc"]==cfc]
            self.assertEqual(len(available),1, f"missing or duplicate CFC {cfc}")
            rule = available[0]
            actor = next(a for a in rule["actors"] if a["name"]==n)
            catalog = cc.audit.read(cc.audit.DATA/f"duties/cfc-{cfc}.json")
            doc = cc.audit.read(cc.audit.DATA/f"encounters/e28-arr-d4/{cfc}.json")
            spawn = cc.audit.read(cc.RULES.parent/f"{rule['territory']}.json")
            args = (dict(cfc=cfc,territory=rule["territory"]),doc,"d4",spawn,catalog["duty"],
                    rule,{},catalog["bosses"],catalog["monsterGroups"])
            self.assertIn((n,aid), cc.duty(*args)["additional"])
            for index in (1,3,4):
                incomplete = list(args)
                incomplete[index] = None
                with self.assertRaises(ValueError):
                    cc.duty(*incomplete)
            with self.assertRaises(ValueError):
                cc.duty(*args[:-1])
            for mutate in [
                lambda b,a: b["placements"][0]["points"][0]["position"].__setitem__(1,23),
                lambda b,a: b["placements"][0].update(legacyBnpcBase=a["casterBase"]),
                lambda b,a: b.update(creditBases=[{"bnpcBase":9020}]),
                lambda b,a: a.pop("casterBase"),
                lambda b,a: a.update(instance=1),
                lambda b,a: next(v for v in b["abilities"] if v["actionId"]==aid).update(casterOids=[9020]),
                lambda b,a: next(v for v in b["abilities"] if v["actionId"]==a["auto"]).update(casterIsHelper=True),
            ]:
                b = copy.deepcopy(next(b for b in doc["bosses"] if b["bnpcNameId"]==n))
                a = copy.deepcopy(actor)
                mutate(b,a)
                with self.assertRaises(ValueError):
                    cc.check_actor(rule,a,[b],spawn,[],catalog["monsterGroups"])

    def test_bad_data(self):
        for mutate in [
            lambda r: r.update(territory=999),
            lambda r: r["actors"].append(copy.deepcopy(r["actors"][0])),
            lambda r: r["actors"][0].update(base=999),
            lambda r: r["actors"][0].update(instance=999),
            lambda r: r["actors"][0].update(name=999),
            lambda r: r["actors"][0].update(auto=987),
            lambda r: r["actors"][0].update(casts=[]),
            lambda r: r["actors"][0]["casts"][0].update(seconds=999),
            lambda r: r["actors"][0]["casts"].append(r["actors"][0]["casts"][0]),
        ]:
            profile = copy.deepcopy(self.profile)
            mutate(next(d for d in profile["duties"] if d["cfc"]==2))
            with self.assertRaises(ValueError):
                cc.report(profile)

    def test_missing_rule_does_not_invent_coverage(self):
        profile = copy.deepcopy(self.profile)
        profile["duties"] = [r for r in profile["duties"] if r["cfc"]!=2]
        row = next(r for r in cc.report(profile)["duties"] if r["cfc"]==2)
        self.assertIn((73,987),row["unbound"])


if __name__=="__main__":
    unittest.main()
