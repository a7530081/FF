"""Offline checks for the TC batch compiler. Never launches a host or reads saves."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
sys.path.pop(0)


class CompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adapters = batch.providers()

    def load(self, q=65899):
        return batch.context(batch.ROOT, q)

    def test_exact_gap_partition(self):
        gaps = batch.inventory(batch.ROOT)
        self.assertEqual(Counter(batch.VERSIONS[lane.split("-")[0]] for lane, _ in gaps.values()),
                         batch.COUNTS)
        self.assertEqual(hashlib.sha256(",".join(map(str, gaps)).encode()).hexdigest(),
                         "742a1c659d8b3c56f438b0ba5b1dc0188ff70b8867e625132d60d8d4eca085ba")
        # Independently subtract the pre-existing 311, including the special ARR sources.
        qdir = batch.QUESTS
        rows = batch.read(batch.ROOT, batch.STORY / "msq/chain.json")["quests"]
        all_ids = {r["id"] for r in rows}
        old = batch.read(batch.ROOT, batch.REVIEW / "story-coverage/counts.json")["ids"]
        catalog = batch.read(batch.ROOT, qdir / "playable.json")["quests"]
        compiled = batch.read(batch.ROOT, qdir / "expansion-routes.json")["quests"]
        trial = {int(p.stem) for p in (batch.ROOT / qdir / "trial").glob("*.json") if p.stem.isdigit()}
        # Trial fixtures for the escort and CFC 72 were added after the frozen
        # partition. Neither changes the original 311, nor proves a duty clear.
        previous = ({d["questId"] for d in catalog + compiled} | (trial - {66726, 66897}) |
                    set(old["special_source"]) | set(old["expansion_trial"])) - set(old["host_deny"])
        self.assertEqual(len(previous & all_ids), 311)
        self.assertEqual(all_ids - previous, set(gaps))
        self.assertTrue(all(r["branch"] == "shared" for _, r in gaps.values()))

    def test_unknown_and_previously_registered_ids(self):
        for q in (0, 66725, 70057, 69421, 67121, 67985, "66726", True, "../66726"):
            with self.subTest(q=q), self.assertRaises(ValueError):
                self.load(q)

    def test_source_selection(self):
        trial = self.load(65963)
        self.assertEqual(trial["definition"]["sceneMapFile"], "trial/scenes/65963.json")
        issuer = next(a for a in trial["dispatch"]["interactions"]
                      if a["sequence"] == 0 and a["completesStep"])
        self.assertEqual([r["scene"] for r in issuer["playPlan"]], [0, 1, 2])
        self.assertEqual(self.load(66992)["definition"]["sceneMapFile"], "scenes/66992.json")
        missing = self.load(67189)
        self.assertEqual(missing["lane"], "hw-3")
        self.assertEqual(missing["dispatch"], {})
        self.assertEqual(missing["raw"]["questId"], 67189)

    def test_exclusions_clears_and_multi_prerequisites(self):
        self.assertEqual(batch.criteria(self.load(66992))["checks"], [66990, 66991])
        self.assertEqual(batch.criteria(self.load(70127))["checks"], [65955])
        self.assertEqual(batch.criteria(self.load())["clears"], [59, 60, 61])
        self.assertEqual(batch.criteria(self.load(67133))["previous"], [67125, 67132])
        self.assertEqual(batch.criteria(self.load(66897))["clears"], [])

    def test_reject_unrepresented_eligibility(self):
        for key, val in [("previousQuestJoinMeaning", "any"), ("questLock", [65955]),
                         ("classJobLevel2", 50), ("grandCompany", 1), ("other", 1),
                         ("acceptChecks", []), ("classJobCategory", {"id": 0})]:
            ctx = self.load(66992)
            ctx["story"]["requirements"][key] = val
            with self.subTest(key=key), self.assertRaises(ValueError):
                batch.criteria(ctx)
        ctx = self.load()
        ctx["story"]["content"]["instanceContent"].pop()
        with self.assertRaises(ValueError):
            batch.criteria(ctx)

    def test_reserved_escort_never_dispatches(self):
        sites, middle = Mock(), Mock()
        entry = batch.compile_row(self.load(66726), (sites, middle, self.adapters[2]))
        self.assertEqual(entry["steps"], [batch.blocked(n, "reserved-escort")
                                         for n in [*range(9), 255]])
        self.assertFalse(sites.mock_calls or middle.mock_calls)

    def test_source_and_adapter_cannot_skip_stages(self):
        ctx = self.load()
        for n in (0, 2, 255, True):
            ctx["definition"]["steps"][1]["seq"] = n
            with self.subTest(seq=n), self.assertRaises(ValueError):
                batch.compile_row(ctx, self.adapters)
        middle = Mock()
        middle.make_steps.return_value = []
        with self.assertRaises(ValueError):
            batch.compile_row(self.load(), (self.adapters[0], middle, self.adapters[2]))

    def test_non_talk_and_closed_operations_remain_closed(self):
        ctx = self.load()
        row = batch.compile_row(ctx, self.adapters)
        step = row["steps"][1]
        self.assertEqual(step["op"], "talk")
        script = Counter(s["scene"] for s in ctx["raw"]["scenes"])
        for kind in ("kill", "quest-battle", "deliver-item", "interact-eobj", "unknown"):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                batch.validate_stage(dict(seq=1, type=kind), step, script)
        for bad in (dict(step, block="closed"), dict(step, op="blocked", block="reason"),
                    dict(step, sites=[]), dict(step, sites=step["sites"] * 2),
                    dict(step, seq=True), batch.blocked(1, "")):
            with self.assertRaises(ValueError):
                batch.validate_stage(ctx["definition"]["steps"][1], bad, script)

    def test_reject_bad_site(self):
        ctx = self.load()
        stage = batch.compile_row(ctx, self.adapters)["steps"][0]
        script = Counter(s["scene"] for s in ctx["raw"]["scenes"])
        for key, val in [("actor", 2000001), ("actor", True), ("instance", 0), ("territory", -1),
                         ("position", [0, float("nan"), 0]), ("position", [1, 2]),
                         ("scenes", [1]), ("scenes", [0, 0]), ("scenes", [0, 65535]),
                         ("clips", [1, 0]), ("clips", [8]), ("fade", 1), ("extra", 1)]:
            bad = deepcopy(stage)
            bad["sites"][0][key] = val
            with self.subTest(key=key, val=val), self.assertRaises(ValueError):
                batch.validate_stage(ctx["definition"]["steps"][0], bad, script)

    def test_unbound_outcomes(self):
        ctx = self.load()
        stages = batch.compile_row(ctx, self.adapters)["steps"]
        self.assertEqual(batch.unbound_content(ctx, stages), "")
        stages[0]["sites"][0]["clips"] = []
        self.assertEqual(batch.unbound_content(ctx, stages), "unbound-clip")
        self.assertEqual(batch.unbound_content(self.load(66897), stages), "unbound-duty")
        self.assertEqual(batch.unbound_content(self.load(66992), stages), "unbound-battle")

    def test_reviewed_sequences_reject_changed_inputs(self):
        sites, middle, _ = self.adapters
        cases = {65965:(1, [6,7]), 67204:(-1, [2,3]), 68828:(2, [4,5,6]), 69156:(2, [5,6]),
                 69600:(2, [12]), 70446:(-1, [3,4])}
        for q, (ix, scenes) in cases.items():
            with self.subTest(q=q):
                ctx = self.load(q)
                original = [sites.make_offer(ctx), *middle.make_steps(ctx), sites.make_report(ctx)]
                if q == 67204:
                    original[-1] = batch.blocked(255, "final-objective")
                prior = deepcopy(original)
                route = middle.msq_scene_routes.bind(ctx, original)
                self.assertEqual(original, prior)
                self.assertEqual(route[ix]["sites"][0]["scenes"], scenes)
                self.assertEqual(batch.compile_row(ctx, self.adapters)["steps"], route)
                self.assertFalse(batch.unbound_content(ctx, route))
                if q == 67204:
                    self.assertEqual(route[ix]["sites"][0]["kind"], "eobj")
                    self.assertEqual(route[ix]["sites"][0]["clips"], [3])
                    self.assertNotIn("move", route[ix]["sites"][0])
                if q == 68828:
                    self.assertEqual(route[ix]["sites"][0]["consumeItem"], 2002543)
                if q == 69156:
                    self.assertEqual([s["sites"][0]["eventAction"] for s in route[1:3]], [50,35])
                invalid = deepcopy(original)
                invalid[0]["sites"][0]["instance"] += 1
                self.assertIsNone(middle.msq_scene_routes.bind(ctx, invalid))
                raw = deepcopy(ctx["raw"])
                sc = next(s for s in raw["scenes"] if s["scene"] == scenes[-1])
                sc["steps"].pop()
                self.assertIsNone(middle.msq_scene_routes.bind(dict(ctx, raw=raw), original))

    def test_non_report_and_incomplete_reward(self):
        for q in (67151, 67156, 67158, 67189, 67196, 67202, 67529, 67695):
            ctx = self.load(q)
            self.assertNotEqual(ctx["definition"]["steps"][-1]["type"], "report")
            self.assertEqual(batch.compile_row(ctx, self.adapters)["steps"][-1]["op"], "blocked")
        ctx = self.load(70493)
        row = batch.compile_row(ctx, self.adapters)
        reason = row["rewards"]["block"]
        self.assertEqual(reason, "reward-item-count")
        self.assertEqual(row["steps"][-1], batch.blocked(255, reason))
        with self.assertRaises(ValueError):
            batch.validate_rewards(ctx, dict(row["rewards"], gil=1))

    def test_runtime_reward_limits(self):
        ctx = self.load()
        valid = self.adapters[2].make_rewards(ctx)
        self.assertFalse(valid["block"])
        for key, value in [("gil", 10001), ("expFactor", 401), ("gil", True),
                           ("items", [{"id": 2, "count": 1, "hq": False}] * 2)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                batch.validate_rewards(ctx, dict(valid, **{key: value}))

    def test_object_issuer_is_not_an_npc(self):
        row = batch.compile_row(self.load(69312), self.adapters)
        site, = row["steps"][0]["sites"]
        self.assertEqual((site["kind"], site["actor"], site["instance"], site["territory"]),
                         ("eobj", 2011087, 8371033, 818))


class ManifestTests(unittest.TestCase):
    def test_published_files(self):
        folder = batch.ROOT / batch.OUTPUT
        index = json.loads((folder / "index.json").read_bytes())
        self.assertEqual((index["schema"], index["count"]), (1, 724))
        self.assertEqual([e["version"] for e in index["versions"]], list(batch.COUNTS))
        rows = []
        for part in index["versions"]:
            version = part["version"]
            raw = (folder / f"{version}.json").read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(raw).hexdigest(), part["sha256"])
            volume = json.loads(raw)
            self.assertEqual(batch.data_bytes(volume) + b"\n", raw)
            self.assertEqual((volume["schema"], volume["version"]), (1, version))
            self.assertEqual(len(volume["quests"]), batch.COUNTS[version])
            self.assertEqual(part["count"], len(volume["quests"]))
            rows.extend(volume["quests"])
        baseline = batch.inventory(batch.ROOT)
        self.assertEqual([r["id"] for r in rows], list(baseline))
        self.assertEqual(sum(len(r["steps"]) for r in rows), 4066)
        for r in rows:
            q = r["id"]
            self.assertEqual(r["previous"], sorted(baseline[q][1]["prev"]))
            self.assertEqual(r["checks"], batch.CHECKS.get(q, []))
            self.assertEqual(r["clears"], batch.CLEARS.get(q, []))
            self.assertEqual([s["seq"] for s in r["steps"]], [*range(len(r["steps"]) - 1), 255])
            if q == 66726:
                self.assertTrue(all(s == batch.blocked(s["seq"], "reserved-escort") for s in r["steps"]))
            if r["rewards"]["block"]:
                self.assertEqual(r["steps"][-1]["op"], "blocked")
            landings = {68054: 6903562, 70413: 10273297, 70454: 10501579}
            if q in landings:
                self.assertFalse(any(s["block"] for s in r["steps"]), q)
                self.assertEqual([site["move"]["pop"] for s in r["steps"]
                                  for site in s["sites"] if "move" in site], [landings[q]])
            if q in (69600, 70446):
                self.assertFalse(any(s["block"] for s in r["steps"]), q)
                expected = {69600:8777044, 70446:10306541}
                self.assertEqual([t["move"]["pop"] for s in r["steps"] for t in s["sites"] if "move" in t], [expected[q]])
            if q == 70134:
                self.assertEqual([s["sites"][0]["move"]["pop"] for s in r["steps"][-2:]], [9441908, 9332328])
            if q in (69158, 70446) and not any(s["block"] for s in r["steps"]):
                # A single reward scene would omit a known follow-up cutscene.
                site, = r["steps"][-1]["sites"]
                self.assertEqual(site["scenes"], [9, 10] if q == 69158 else [3, 4])
                self.assertIn(site["scenes"][-1], site["clips"])
                if q == 70446:
                    self.assertIn(2, r["steps"][0]["sites"][0]["clips"])


if __name__ == "__main__":
    unittest.main()
