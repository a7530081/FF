"""Offline TC appearance projection. No routes, tables or user state are written."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_actor_appearance as projection
import msq_batch as batch
import msq_contact_hunt
import msq_patrol_hunt
import msq_spring_hunt
from msq_hunt import _bindings
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def encounter(q, provider):
    ctx = batch.context(batch.ROOT, q)
    route = provider.bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
    return next(v for v in route if v["op"] == "kill")


def type_two():
    # Exercise all eight reviewed placements of the three 67147 bases without
    # implying that this projection itself authorizes a playable route.
    records = _bindings(batch.ROOT)["67147"]["enemies"].values()
    return dict(op="kill", sites=[
        dict(kind="enemy", actor=v["bNpcBaseId"], instance=v["layoutInstanceId"],
             enemy=dict(model=v["identityEvidence"]["modelCharaId"], scale=v["identityEvidence"]["scale"]))
        for v in records])


class Projection(unittest.TestCase):
    def setUp(self):
        cache = patch.object(projection, "_LOOKS", {})
        cache.start()
        self.addCleanup(cache.stop)

    def test_legacy_aliases_monster_and_other_ops_unchanged_without_sheet_reads(self):
        old = [encounter(q, msq_patrol_hunt) for q in (67123, 67987)]
        monster = encounter(69929, msq_spring_hunt)["sites"][0]
        old.extend([dict(op="kill", sites=[monster]), dict(op="talk", sites=[])])
        with patch.object(projection, "_read", side_effect=AssertionError("unnecessary TC read")):
            for stage in old:
                before = batch.data_bytes(stage)
                self.assertEqual(batch.data_bytes(projection.project(stage)), before)

    def test_reject_wrong_model_scale_flag_and_unknown_base_before_read(self):
        stage = encounter(69909, msq_contact_hunt)
        with patch.object(projection, "_read", side_effect=AssertionError("read before validation")):
            for key, bad in (("model", 832), ("model", False), ("scale", True), ("scale", 1.0001),
                             ("scale", float("nan")), ("human", 1), ("human", False)):
                supplied = deepcopy(stage)
                supplied["sites"][-1]["enemy"][key] = bad
                with self.assertRaises(ValueError):
                    projection.project(supplied)
            for key in ("model", "human", "scale"):
                supplied = deepcopy(stage)
                del supplied["sites"][0]["enemy"][key]
                with self.assertRaises(ValueError):
                    projection.project(supplied)
            stage["sites"][0]["actor"] = -1
            with self.assertRaises(ValueError):
                projection.project(stage)

    @unittest.skipUnless((batch.ROOT.parent / "素材提取/named_tables/exd/BNpcBase.exh").is_file(),
                         "Optional local TC sheet export unavailable")
    def test_five_humans_and_three_type_two_bases_read_once_and_isolated(self):
        import ambient_expansion as a

        equipment = {14004: 941, 14005: 942, 14003: 2059, 14079: 942, 14080: 941,
                     4364: 927, 4366: 929, 4369: 928}
        sources = [encounter(69909, msq_contact_hunt), encounter(69929, msq_spring_hunt), type_two()]
        before = deepcopy(sources)
        extracted, original = {}, a.appearances

        def record(rows):
            self.assertFalse(extracted.keys() & rows.keys())
            looks = original(rows)
            extracted.update(deepcopy(looks))
            return looks

        with (patch.object(a, "appearances", side_effect=record),
              patch.object(a, "check_headers", wraps=a.check_headers) as headers,
              patch.object(a.tc, "read", wraps=a.tc.read) as reader):
            results = [projection.project(s) for s in sources]
            self.assertEqual(sources, before)
            for source, result in zip(sources, results, strict=True):
                self.assertEqual(projection.project(result), result)
                self.assertEqual(projection.project(source), result)
                for site in result["sites"]:
                    base, enemy = site["actor"], site["enemy"]
                    if base == 14078:
                        self.assertNotIn("appearance", enemy)
                        continue
                    look = enemy["appearance"]
                    self.assertEqual(look, extracted[base])
                    self.assertEqual(look["npcEquip"], equipment[base])
                    self.assertEqual(len(look["gear"]), 10)
                    if enemy["model"] == 0:
                        self.assertEqual((look["modelType"], look["bnpcCustomize"], len(look["customize26"])),
                                         (1, 213, 26))
                    else:
                        self.assertEqual((look["modelType"], look["modelChara"]), (2, 832))
            headers.assert_called_once()
            reads = [i for call in reader.call_args_list if call.args[1] == "BNpcBase" for i in call.kwargs["rows"]]
            self.assertCountEqual(reads, list(equipment))
            first, *_, other = [v for v in results[2]["sites"] if v["actor"] == 4369]
            first["enemy"]["appearance"]["gear"][0] = -1
            self.assertEqual(other["enemy"]["appearance"], extracted[4369])
            with self.assertRaises(ValueError):
                projection.project(results[2])
            self.assertEqual(projection.project(sources[2])["sites"][2]["enemy"]["appearance"], extracted[4369])

    def test_untrusted_native_prototype_never_partly_cached(self):
        import ambient_expansion as a

        stage = type_two()
        bases = {n: dict(Column4=1.0, Column5=832, Column6=0, Column7=0) for n in (4364, 4366, 4369)}
        for key, bad in (("scale", 1.125), ("modelChara", 833), ("modelType", 3)):
            looks = {n: dict(modelChara=832, scale=1.0, modelType=2) for n in bases}
            looks[4369][key] = bad
            with (patch.object(a, "check_headers"), patch.object(a.tc, "read", return_value=bases),
                  patch.object(a, "appearances", return_value=looks), self.assertRaises(ValueError)):
                projection.project(stage)
            self.assertFalse(projection._LOOKS)


if __name__ == "__main__":
    unittest.main()
