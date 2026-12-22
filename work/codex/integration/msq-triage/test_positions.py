"""Focused offline regression for the two placement encodings."""
import unittest
from unittest.mock import patch
import positions
import hunt_check


class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.raw={"Column5":9,"Column6":42,"Column9":6,"Column0":1,"Column1":2,"Column2":3}
        self.pos=dict(position=[1,2,3],levelRow=100,territoryId=6,bnpcBaseId=42,todoIndex=0)

    def test_direct_sites(self):
        step=dict(todos=[dict(qty=2,index=0)],kills=[self.pos,dict(self.pos,levelRow=101)])
        levels={100:self.raw,101:self.raw}
        check=lambda:hunt_check.classify(step,levels)["flags"]
        self.assertEqual(check(),["unverified-name"])
        step["kills"][1]["levelRow"]=100
        self.assertIn("shared-site",check())
        self.assertIn("placement-count",check())

    def test_macro_and_drop(self):
        mob=dict(bnpcBaseId=42,todoIndex=0,names=[dict(bnpcNameId=77)],
                 nameStatus="bound-text-macro",placement=dict(levelRows=[self.pos]))
        macro=dict(sheet="BNpcName",id=77)
        step=dict(todos=[dict(index=0,qty=1,textMacros=[macro])],kills=[mob])
        check=lambda:hunt_check.classify(step,{100:self.raw})["flags"]
        self.assertEqual(check(),[])
        macro["id"]=42
        self.assertIn("unverified-name",check())
        macro["sheet"]="EventItem"
        self.assertIn("item-outcome",check())

    def test_native_identity(self):
        for column,value in (("Column5",51),("Column6",43),("Column9",7),("Column1",2.01)):
            raw=dict(self.raw,**{column:value})
            self.assertFalse(hunt_check.site_match(self.pos,42,raw))
            self.assertNotEqual(positions.classify("enemy",42,self.pos,raw),"exact")

    def test_layer(self):
        row=dict(layer="QST_A_001",position=[1,2,3])
        hint=dict(layer=row["layer"],territory=6,instanceId=100)
        with patch.object(positions,"layout",return_value={("npc",42,100):[row]}):
            candidates=lambda name:list(positions.from_layout(name,"npc",42,[hint]))
            self.assertEqual(candidates("A_001")[0]["levelRow"],100)
            self.assertFalse(candidates("AA_001"))
            hint["position"]=[4,5,6]
            self.assertFalse(candidates("A_001"))


if __name__=="__main__":
    unittest.main()
