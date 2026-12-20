"""Run with python -B test_verify.py. No game imports, temporary files or writes."""

import ast
from contextlib import contextmanager, redirect_stdout, redirect_stderr
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
from types import SimpleNamespace
import stat
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("candidate_verify", Path(__file__).with_name("verify.py"))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


RELEASE = "v2-0123456789abcdef"
SAMPLE = next(iter(v.FILES))


def info(size=41, mode=stat.S_IFREG, links=1, attrs=0, mtime=10):
    return SimpleNamespace(st_size=size, st_mode=mode, st_nlink=links, st_file_attributes=attrs,
                           st_dev=14, st_ino=55, st_mtime_ns=mtime)


def index(profile=v.PROFILE):
    return {
        "profile": profile, "release": RELEASE, "absent": list(v.absent(profile)),
        "files": {p: {"bytes": 41, "sha256": "f" * 64, "group": g} for p, g in v.selection(profile).items()},
    }


def cli(args, stdin=b""):
    out, err = io.StringIO(), io.StringIO()
    with patch.object(v.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(stdin))), \
            redirect_stdout(out), redirect_stderr(err):
        rc = v.main(args)
    return rc, out.getvalue(), err.getvalue()


class Paths(unittest.TestCase):
    def test_exact_scope(self):
        self.assertEqual(len(v.V7_FILES), 1123)
        self.assertEqual(len(v.V8_FILES), 1126)
        self.assertEqual(len(v.V9_FILES), 1133)
        self.assertEqual(len(v.V10_FILES), 1154)
        self.assertEqual(len(v.V11_FILES), 1182)
        self.assertEqual(len(v.V12_FILES), 1192)
        self.assertEqual(len(v.V13_FILES), 1215)
        self.assertEqual(len(v.V14_FILES), 1243)
        self.assertEqual(len(v.V15_FILES), 1250)
        self.assertEqual(len(v.V16_FILES), 1314)
        self.assertEqual(len(v.V17_FILES), 1316)
        self.assertEqual(len(v.V18_FILES), 1348)
        self.assertEqual(len(v.V19_FILES), 1361)
        self.assertEqual(len(v.V20_FILES), 1367)
        self.assertEqual(len(v.FILES), 1396)
        self.assertEqual(len(v.V7_ABSENT), 81)
        self.assertEqual(len(v.V8_ABSENT), 83)
        self.assertEqual(len(v.V9_ABSENT), 88)
        self.assertEqual(len(v.V10_ABSENT), 97)
        self.assertEqual(len(v.V11_ABSENT), 107)
        self.assertEqual(len(v.V12_ABSENT), 121)
        self.assertEqual(len(v.V13_ABSENT), 129)
        self.assertEqual(len(v.V14_ABSENT), 139)
        self.assertEqual(len(v.V15_ABSENT), 147)
        self.assertEqual(len(v.V16_ABSENT), 147)
        self.assertEqual(len(v.V17_ABSENT), 151)
        self.assertEqual(len(v.ABSENT), 155)
        self.assertEqual(len(v.V6_ABSENT), 56)
        self.assertEqual(len(v.V4_ABSENT), 55)
        self.assertEqual(len(v.LEGACY_ABSENT), 45)
        self.assertEqual(len(v.ARTISAN_INTROS), 22)
        self.assertEqual(len(v.ARTISAN_HANDINS), 32)
        self.assertNotIn("data/story/scenes/66149.json", v.FILES)
        self.assertEqual(len(v.ARR_TRIALS), 37)
        self.assertEqual(len(v.EXPANSION_TRIALS), 16)
        self.assertEqual(len(v.UNLOCK_TRIALS), 3)
        self.assertEqual(len(v.DUTIES), 23)
        self.assertEqual(sum(map(len, v.EXPANSION_DUTIES.values())), 55)
        self.assertEqual(len(v.ACTION_JOBS), 31)
        self.assertEqual(len(v.ROLES), 19)
        self.assertFalse(set(v.ABSENT) & set(v.FILES))
        self.assertIn("data/original-client/quests/e27-gap-order-4/scenes/65665.json", v.FILES)
        self.assertIn("data/original-client/quests/trial/scenes/66207.json", v.ABSENT)
        self.assertIn("data/original-client/duties/e27-2x-b/28.json", v.FILES)
        self.assertNotIn("data/original-client/duties/e27-2x-b/865.json", v.V13_FILES)
        self.assertEqual(v.FILES["data/original-client/duties/e27-2x-b/865.json"], "archon-evidence")
        self.assertIn("data/original-client/spawns/1036.json", v.ABSENT)
        for path in (*v.FILES, *v.ABSENT):
            v.validate_name(path)
            self.assertFalse(Path(path).is_absolute())
            if path not in v.STARTUP_FILES:
                self.assertIn(Path(path).suffix, (".py", ".json"))

    def test_malformed_paths(self):
        for name in ("", "../x.json", "C:/x.json", "file://x", "//machine/x.json",
                     "state/x.json", "data/jobs/../x.json", "data/jobs/./x.json", "data/jobs//x.json",
                     "data/jobs/abc./x.json", "data/jobs/AUX.json", "data/jobs/com1.json",
                     "data/jobs/nul.txt.json", "data/jobs/lPt4.json", "data/jobs/hidden.json:stream.json",
                     "data/jobs/x.py", "data/jobs/x.dll", "data/jobs/*.json", "data/jobs/?.json",
                     "Play-Trial.ps1", "work/original-client-run/other.ps1", "play-original.ps1",
                     "data/jobs/x\n.json", "data/jobs/xxx\\x.json", "data/jobs/credentials.json",
                     "config/secret.json", "config/travel/other.json", "tools/gold_saucer/other.json",
                     "work/codex/systems/gold-saucer/round25-challenge/other.json",
                     "work/codex/integration/arr-continuation/other.py", "data/story/msq/other.json",
                     "data/jobs/α.json", "work/original-client-run/nested/test.py", None, 123):
            with self.subTest(name=name), self.assertRaises(v.CheckError):
                v.validate_name(name)

    def test_unlisted_never_touches_filesystem(self):
        with patch.object(Path, "lstat", side_effect=AssertionError), \
                patch.object(Path, "open", side_effect=AssertionError):
            for name in ("data/jobs/unlisted.json", "work/original-client-run/unlisted.py", v.ABSENT[0]):
                with self.assertRaises(v.CheckError):
                    v.inspect(name)
                with self.assertRaises(v.CheckError):
                    v.file_hash(name, info())

    def test_case_collisions_and_shadow_inputs(self):
        with patch.object(v, "table", return_value={"sample": ["data/jobs/test.json", "data/jobs/Test.json"]}):
            with self.assertRaises(v.CheckError):
                v.inventory()
        with patch.object(v, "table", return_value={"sample": [v.ABSENT[0]]}), self.assertRaises(v.CheckError):
            v.inventory()

    def test_links_devices_and_budget(self):
        for entry in (info(size=0), info(size=v.FILE_LIMIT + 1), info(links=2),
                      info(mode=stat.S_IFLNK), info(mode=stat.S_IFDIR), info(mode=stat.S_IFIFO),
                      info(attrs=stat.FILE_ATTRIBUTE_REPARSE_POINT)):
            with self.assertRaises(v.CheckError):
                v.check_component(entry, False)
        with self.assertRaises(v.CheckError):
            v.check_component(info(mode=stat.S_IFDIR, attrs=stat.FILE_ATTRIBUTE_REPARSE_POINT), True)

    def test_missing_and_shadowed(self):
        with patch.object(Path, "lstat", side_effect=FileNotFoundError):
            self.assertIsNone(v.inspect(v.ABSENT[0], probe=True))
            with self.assertRaisesRegex(v.CheckError, "Missing input"):
                v.inspect(SAMPLE)
        with patch.object(Path, "lstat", return_value=info(mode=stat.S_IFDIR)), \
                self.assertRaisesRegex(v.CheckError, "Unexpected override"):
            v.inspect(v.ABSENT[0], probe=True)

    def test_component_redirection_fails_before_open(self):
        with patch.object(Path, "lstat", return_value=info(mode=stat.S_IFLNK)) as fake, \
                patch.object(Path, "open", side_effect=AssertionError), self.assertRaises(v.CheckError):
            v.inspect(SAMPLE)
        fake.assert_called_once()

    def test_scan_limit(self):
        with patch.object(v, "inspect", return_value=info(size=1024*1024)), \
                patch.object(v, "check_job_directories"), \
                patch.object(v, "file_hash", side_effect=AssertionError), self.assertRaisesRegex(v.CheckError, "Total"):
            v.snapshot()

    def test_unlisted_job_directory(self):
        with patch.object(v.os, "scandir") as scan, self.assertRaisesRegex(v.CheckError, "generated job"):
            sample = SimpleNamespace(name="unknown", stat=lambda **kwargs: info(mode=stat.S_IFDIR))
            scan.return_value.__enter__.return_value = [sample]
            v.check_job_directories()

    def test_changed_during_scan(self):
        reads = []

        def observe(name, probe=False):
            if name == SAMPLE:
                reads.append(name)
            return info(mtime=12 if len(reads) > 1 else 10)

        with patch.object(v, "inspect", side_effect=observe), \
                patch.object(v, "check_job_directories"), \
                patch.object(v, "file_hash", return_value="f" * 64), \
                self.assertRaisesRegex(v.CheckError, "changed during scan"):
            v.snapshot()

    def test_changed_during_read(self):
        for data in (b"short", b"x" * 42):
            raw = io.BytesIO(data)
            with patch.object(raw, "fileno", return_value=42), patch.object(Path, "open", return_value=raw), \
                    patch.object(v.os, "fstat", return_value=info()), self.assertRaises(v.CheckError):
                v.file_hash(SAMPLE, info())


class BindingChecks(unittest.TestCase):
    """Compare supplied static inputs without importing a game module or following data paths."""

    def read(self, name):
        before = v.inspect(name)
        with (v.ROOT / name).open("rb") as stream:
            self.assertTrue(v.unchanged(before, v.os.fstat(stream.fileno())))
            raw = stream.read(before.st_size + 1)
        self.assertEqual(len(raw), before.st_size)
        self.assertTrue(v.unchanged(before, v.inspect(name)))
        return raw

    def table(self, name):
        return json.loads(self.read(name), object_pairs_hook=v.unique)

    def host_digest(self, *names):
        chunks = [self.read(n).removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n") for n in names]
        return hashlib.sha256(b"\0".join(chunks)).hexdigest()

    @staticmethod
    def digest(value):
        payload = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def test_front_modules_are_pinned(self):
        for parent, required in [("bridge_front", ("local_services", "service_queries",
                                                   "e27_housing_front", "field_model_lookup")),
                                 ("field_model_lookup", ("expansion_quests",)),
                                 ("expansion_quests", ("expansion_fields", "expansion_scene_proof")),
                                 ("expansion_fields", ("expansion_quests",)),
                                 ("artisan_routes", ("artisan_handins",))]:
            tree = ast.parse(self.read(f"{v.FRONT}/{parent}.py"))
            imports = {item.name for node in ast.walk(tree) if isinstance(node, ast.Import)
                       for item in node.names}
            imports.update(node.module for node in ast.walk(tree)
                           if isinstance(node, ast.ImportFrom) and not node.level)
            for module in required:
                self.assertIn(module, imports)
                path = f"{v.FRONT}/{module}.py"
                self.assertEqual(v.FILES[path], "bridge")
                if module == "expansion_scene_proof":
                    self.assertNotIn(path, v.V5_FILES)
                elif module in ("field_model_lookup", "expansion_fields"):
                    self.assertNotIn(path, v.V4_FILES)
                elif module not in ("e27_housing_front", "expansion_quests"):
                    self.assertNotIn(path, v.V2_FILES)
                ast.parse(self.read(path))

    def test_expansion_inputs(self):
        plans = f"{v.INTEGRATION}/expansion-quest/plans.json"
        self.assertEqual(self.host_digest(plans), "d2da314ddb916f71af3de92893fcab611a31f4122f23da0bd7030967dbf1d653")
        front = ast.parse(self.read(f"{v.FRONT}/expansion_quests.py"))
        constants = {n.targets[0].id: ast.literal_eval(n.value) for n in front.body
                     if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                     and n.targets[0].id in ("ALLOWED", "_DIGEST")}
        self.assertEqual(constants["_DIGEST"], self.host_digest(plans))
        self.assertCountEqual(constants["ALLOWED"], [qid for _, qid in v.EXPANSION_TRIALS])
        plan = self.table(plans)
        self.assertEqual(plan["schema"], 1)
        rows = plan["quests"]
        self.assertCountEqual([(q["lane"], q["questId"]) for q in rows], v.EXPANSION_TRIALS)
        steps = [s for row in rows for s in row["steps"]]
        stages = {(q["questId"], s["seq"]) for q in rows for s in q["steps"]}
        self.assertEqual((len(stages), len(steps), sum(len(s["scenes"]) for s in steps)), (50, 54, 69))
        self.assertCountEqual(
            [(q["lane"], q["questId"]) for q in rows
             if any(s["territory"] in {397, 398, 401, 419, 433} for s in q["steps"])],
            (*v.PLACEMENT_TRIALS, *v.TERRAIN_TRIALS, *v.INTERACTION_TRIALS, *v.FIELD_TRIALS),
        )
        for step in steps:
            self.assertIn(f"{v.CLIENT}/npcs/{step['territory']}.json", v.FILES)
        for lane, qid in v.EXPANSION_TRIALS:
            main = self.table(f"data/story/msq/quests/{qid}.json")
            self.assertEqual(main["id"], qid)
            base = f"{v.CLIENT}/quests/{lane}"
            inputs = [f"{base}/{qid}.json", f"{base}/scenes/{qid}.json"]
            if qid in (67121, 67122, 67128, 67129, 67149, 67778):
                inputs.append(f"data/story/scenes/{qid}.json")
            for name in inputs:
                row = self.table(name)
                self.assertEqual((row["questId"], row["nativeId"]), (qid, main["nativeId"]), name)

    def test_selected_5x_clip_inputs(self):
        self.assertEqual(v.SCENE_PROOF_IDS, (69546, 69550))
        self.assertEqual({p for p, group in v.FILES.items() if group == "scene-proof"},
                         {v.SCENE_PROOF, "data/story/scenes/69546.json", "data/story/scenes/69550.json"})
        self.assertNotIn("data/story/scenes/69549.json", v.FILES)
        self.assertEqual(self.host_digest(v.SCENE_PROOF),
                         "c644cc1c8cb3503f550fe174daab74201701d0d27b6abb55d5834f3a2814a404")
        front = ast.parse(self.read(f"{v.FRONT}/expansion_scene_proof.py"))
        spec = {n.targets[0].id: ast.literal_eval(n.value) for n in front.body
                if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id in ("QUESTS", "DIGEST", "CHAINS", "SWITCH")}
        self.assertEqual((spec["QUESTS"], spec["DIGEST"], spec["SWITCH"]),
                         (v.SCENE_PROOF_IDS, self.host_digest(v.SCENE_PROOF), "OF_EXPANSION_SCENE_PROOF"))
        self.assertIn(v.SCENE_PROOF, [n.value for n in ast.walk(front) if isinstance(n, ast.Constant)])
        doc = self.table(v.SCENE_PROOF)
        self.assertEqual((doc["schema"], [q["questId"] for q in doc["quests"]]), (1, list(v.SCENE_PROOF_IDS)))
        base = f"{v.CLIENT}/quests/e28-xdef-shb-4"
        plans = self.table(f"{v.INTEGRATION}/expansion-quest/plans.json")["quests"]
        # Keep dispatch evidence separate from the optional ordering hypothesis.
        gates = {69546: [(1, 3, [3, 4], [2430]), (255, 9, [8, 9], [2431])],
                 69550: [(1, 4, [4, 5], [2436]), (255, 11, [11], [])]}
        self.assertEqual(set(spec["CHAINS"]), {(q, s) for q in gates for s in (1, 255)})
        for qid, q in zip(v.SCENE_PROOF_IDS, doc["quests"], strict=True):
            self.assertEqual(q["lane"], "e28-xdef-shb-4")
            script_path = f"data/story/scenes/{qid}.json"
            self.assertEqual(q["sourceSha256"], self.host_digest(f"{base}/{qid}.json", f"{base}/scenes/{qid}.json",
                                                                  f"data/story/msq/quests/{qid}.json"))
            self.assertEqual(q["storySceneSha256"], self.host_digest(script_path))
            script = self.table(script_path)
            self.assertEqual(script["questId"], qid)
            calls = [(s["scene"], op["cutsceneIds"]) for s in script["scenes"]
                     for op in s["steps"] if op["method"] == "PlayCutScene"]
            self.assertEqual(calls, [(scenes[-1], ids) for _, _, scenes, ids in gates[qid] if ids])
            plan, = [r for r in plans if r["questId"] == qid]
            for s, (seq, original, scenes, ids) in zip(q["steps"], gates[qid], strict=True):
                current, = [r for r in plan["steps"] if r["seq"] == seq]
                original_ids, new_ids, clip_id, role = spec["CHAINS"][qid, seq]
                self.assertEqual((original_ids, new_ids, clip_id), ([original], scenes, ids[0] if ids else None))
                self.assertEqual(current["scenes"], [original])
                self.assertEqual((s["seq"], s["scenes"], s["cutscenes"], s["clipIds"]),
                                 (seq, scenes, scenes[-1:] if ids else [], ids))
                self.assertEqual(s["playPlan"], [dict(scene=n, playAfter=scenes[i - 1] if i else None, when=None)
                                                 for i, n in enumerate(scenes)])
                for key in ("op", "npc", "instance", "territory", "position"):
                    self.assertEqual(s[key], current[key])
                self.assertIn(s["territory"], (128, 198))
                actors = self.table(f"{v.CLIENT}/npcs/{s['territory']}.json")["npcs"]
                actor, = [a for a in actors if a["instanceId"] == s["instance"]]
                self.assertEqual(actor["enpcBaseId"], s["npc"])
                self.assertLess(math.dist(actor["position"], s["position"]), 0.02)
                link, = [h for h in actor["handlers"] if h.get("questId") == qid]
                self.assertEqual((link["kind"], link["handlerId"], link["role"], link["level"]),
                                 ("Quest", qid, role, plan["level"]))

    def test_v6_only_adds_5x_proof(self):
        self.assertEqual(set(v.V6_FILES) - set(v.V5_FILES), {
            "work/original-client-run/expansion_scene_proof.py",
            "work/codex/integration/scene-review-5x/clips.json",
            "data/story/scenes/69546.json", "data/story/scenes/69550.json",
        })
        self.assertEqual(v.V6_ABSENT, v.V5_ABSENT)

    def test_profile_entry_and_contest_gate(self):
        self.assertEqual({p for p in v.FILES if p.endswith(".ps1")},
                         {"Play-Original.ps1", f"{v.FRONT}/content_profile.ps1"})
        launch = self.read("Play-Original.ps1").decode("utf-8-sig")
        self.assertIn("content_profile.ps1", launch)
        self.assertLess(launch.index("Get-ProjectContentOverlay"), launch.index("Invoke-WithProjectContent"))
        self.assertIn(b"content_profiles.py", self.read(f"{v.FRONT}/content_profile.ps1"))
        profile = ast.parse(self.read(f"{v.FRONT}/content_profiles.py"))
        imports = {item.name for node in ast.walk(profile) if isinstance(node, ast.Import)
                   for item in node.names}
        self.assertTrue({"arr_profile", "continuation", "local_services", "expansion_quests"} <= imports)
        values = {node.value for node in ast.walk(profile) if isinstance(node, ast.Constant)}
        self.assertIn("OF_QB59_CONTEST", values)
        for name in ("content_profiles", "arr_profile", "local_services", "event_flow",
                     "scene_flow", "station_flow", "qb_prompt"):
            self.assertEqual(v.FILES[f"{v.FRONT}/{name}.py"], "bridge")
        for fixed in ("quest-battles/instance-qb59.json", "quests/scenes/66347.json"):
            self.assertIn(fixed, values)
            self.assertIn(self.host_digest(f"{v.CLIENT}/{fixed}"), values)
        for fixed in ("quests/trial/66347.json", "quests/trial/scenes/66347.json"):
            self.assertIn(fixed, values)
            self.assertIn(f"{v.CLIENT}/{fixed}", v.ABSENT)

    def test_contest_sources_and_distinct_placements(self):
        # All paths here are constants. Never open an entry from 'sources'.
        base = f"{v.CLIENT}/quest-battles"
        binding, = self.table(f"{base}/instance-qb59.json")["battles"]
        battle = self.table(f"{base}/59.json")
        layout = self.table(f"{base}/e27-3/qb-59.json")
        enemies = self.table(f"{base}/blk-qb-enemies/enemy-bindings.json")["rows"]
        main = self.table("data/story/msq/quests/66347.json")
        script = self.table("data/story/scenes/66347.json")
        scenes = self.table(f"{v.CLIENT}/quests/scenes/66347.json")
        self.assertEqual((main["id"], script["questId"], scenes["questId"]), (66347,)*3)
        self.assertEqual((main["nativeId"], script["nativeId"]), (scenes["nativeId"],)*2)
        self.assertEqual([r["id"] for r in main["requirements"]["previousQuests"]], [66346])
        self.assertEqual((binding["questBattleId"], battle["questBattleId"], layout["questBattleId"],
                          script["defines"]["QUESTBATTLE0"]["value"]), (59,)*4)
        self.assertEqual((binding["questId"], binding["territoryTypeId"], binding["hostTerritoryId"],
                          binding["cfc"], binding["levelSync"]), (66347, 307, 135, 354, 34))
        self.assertEqual((binding["promptSeq"], binding["battleSeq"], binding["promptScene"]), (1, 1, 2))
        self.assertEqual(scenes["sequences"], [0, 1, 255])
        prompt, = [r for r in scenes["interactions"] if r.get("startsQuestBattle")]
        self.assertEqual((prompt["actor"]["id"], prompt["headScene"], prompt["startsQuestBattle"]["questBattleId"]),
                         (1006265, 2, 59))
        self.assertIsNone(battle["resultSequence"])  # No automatic victory from the prompt.
        report, = [r for r in scenes["interactions"] if r["sequence"] == 255]
        self.assertEqual((report["actor"]["id"], report["headScene"]), (1006266, 5))
        observed = [r for r in enemies if r["questBattleId"] == 59 and r["role"] == "enemy"]
        self.assertCountEqual([row["levelRow"] for row in binding["enemies"]],
                              [4295469, 4295470, 4295472, 4295473])
        fields = ("levelRow", "bnpcBaseId", "bnpcNameId", "name", "status", "matchLevel")
        self.assertCountEqual([tuple(r[k] for k in fields) for r in binding["enemies"]],
                              [tuple(r[k] for k in fields) for r in observed])
        self.assertCountEqual([(r["levelRow"], r["position"]) for r in binding["enemies"]],
                              [(r["levelRow"], r["position"]) for r in layout["enemies"]])

    def test_aftermath_sources(self):
        self.check_segment(v.V8, v.V9, 66393, (66053, 69403, 66412, 66414),
                           (66053, 66412), (66412,))

    def test_highlands_sources(self):
        self.check_segment(v.V9, v.V10, 66414,
                           (66054, 66419, 66420, 66422, 66423, 66425, 66426, 66433, 66446, 66447),
                           (66054, 66422, 66425, 66426, 66446, 66447),
                           (66054, 66422, 66425, 66426, 66447))

    def test_vigil_sources(self):
        extra = {"spawns/encounters/1042", "npcs/155", "spawns/155"}
        for qb, qid, zone in ((60, 66448, 301), (61, 66477, 302)):
            folder = f"{v.CLIENT}/quest-battles"
            binding, = self.table(f"{folder}/instance-qb{qb}.json")["battles"]
            self.assertEqual((binding["questBattleId"], binding["questId"], binding["territoryTypeId"],
                              binding["hostTerritoryId"]), (qb, qid, zone, 155))
            waves = self.table(f"{folder}/{qb}.json")
            self.assertEqual((waves["questBattleId"], waves["quest"]["id"]), (qb, qid))
            evidence = self.table(f"{folder}/e27-3/qb-{qb}.json")
            self.assertEqual((evidence["questBattleId"], evidence["status"]), (qb, "closed"))
            extra.update((f"quest-battles/{qb}", f"quest-battles/e27-3/qb-{qb}"))
        duty = self.table(f"{v.CLIENT}/duties/cfc-11.json")["duty"]
        self.assertEqual((duty["cfc"], duty["territoryType"], duty["unlock"]["msqQuest"]["id"]), (11, 1042, 66488))
        field = self.table(f"{v.CLIENT}/spawns/encounters/1042.json")["territory"]
        self.assertEqual((field["territoryType"], field["bg"]), (1042, duty["bg"]))
        self.assertIn(f"{v.CLIENT}/spawns/1042.json", v.ABSENT)
        self.check_segment(v.V10, v.V11, 66447,
                           (66448, 69404, 66460, 66463, 69405, 66474, 66475, 66476, 66477, 66488),
                           (66448, 66463, 66475, 66476, 66477, 66488),
                           (66448, 66475, 66476, 66477, 66488), extra, ("spawns/encounters/1042.hp",))

    def test_return_sources(self):
        self.check_segment(v.V11, v.V12, 66488, (66489, 66491, 66492, 66495, 66496, 66497, 66498, 66499), (66492,), (66492,))

    def test_garuda_sources(self):
        extra = {"spawns/encounters/1047", "spawns/156"}
        for qb, qid, zone, host in ((86, 66503, 330, 138), (62, 66519, 304, 155),
                                     (63, 66540, 308, 156), (64, 66541, 309, 156), (65, 66057, 305, 156)):
            folder = f"{v.CLIENT}/quest-battles"
            binding, = self.table(f"{folder}/instance-qb{qb}.json")["battles"]
            self.assertEqual((binding["questBattleId"], binding["questId"], binding["territoryTypeId"],
                              binding["hostTerritoryId"]), (qb, qid, zone, host))
            waves = self.table(f"{folder}/{qb}.json")
            self.assertEqual((waves["questBattleId"], waves["quest"]["id"]), (qb, qid))
            history = f"e27-{4 if qb == 86 else 3}/qb-{qb}"
            evidence = self.table(f"{folder}/{history}.json")
            self.assertEqual((evidence["questBattleId"], evidence["status"]), (qb, "closed"))
            extra.update((f"quest-battles/{qb}", f"quest-battles/{history}"))
            steps = self.table(f"{v.CLIENT}/quests/trial/{qid}.json")["steps"]
            self.assertEqual([s["questBattleId"] for s in steps if s.get("questBattleId")], [qb])
        duty = self.table(f"{v.CLIENT}/duties/cfc-58.json")["duty"]
        self.assertEqual((duty["cfc"], duty["territoryType"], duty["unlock"]["msqQuest"]["id"]), (58, 1047, 66055))
        field = self.table(f"{v.CLIENT}/spawns/encounters/1047.json")["territory"]
        self.assertEqual((field["territoryType"], field["bg"]), (1047, duty["bg"]))
        self.assertIn(f"{v.CLIENT}/spawns/1047.json", v.ABSENT)
        overrides = (66503, 69406, 66055)
        self.check_segment(v.V12, v.V13, 66499, (66503, 69406, 66511, 66055, 66056), overrides,
                           overrides, extra, ("spawns/encounters/1047.hp", "quests/trial/66514",
                                              "quests/trial/66516", "quests/trial/66520"))
        previous = 66056
        folder = f"{v.CLIENT}/quests"
        base = self.table(f"{folder}/playable.json")["quests"]
        for qid in (66514, 66516, 66517, 66518, 66519, 66520, 66522, 66537, 66538, 69407, 66540, 66541, 66057, 66058):
            trial = f"{folder}/trial/{qid}.json"
            if qid in (66514, 66516, 66520):
                self.assertIn(trial, v.ABSENT)
                row, = [q for q in base if q["questId"] == qid]
            else:
                row = self.table(trial)
            req = row["requirements"]
            expected = {66538: [66522], 66540: [66537, 69407]}.get(qid, [previous])
            self.assertEqual((req["previous"], req["previousJoin"]), (expected, "all"))
            override = f"{folder}/trial/scenes/{qid}.json"
            scene = f"scenes/{qid}.json"
            use_override = qid in (66519, 66540, 66541, 66057, 66058)
            self.assertEqual(row["sceneMapFile"], override if use_override else scene)
            self.assertIn(override, v.FILES if use_override else v.ABSENT)
            for path in [f"{folder}/{scene}"] + ([override] if use_override else []):
                doc = self.table(path)
                self.assertEqual((doc["questId"], doc["nativeId"]), (qid, row["nativeId"]))
                self.assertTrue(doc["interactions"])
            previous = qid

    def test_escort_uses_selected_scenes_and_stops_before_the_duty(self):
        folder = v.CLIENT + "/quests"
        quest = self.table(folder + "/trial/66726.json")
        trial = quest["trial"]
        self.assertEqual((quest["questId"], quest["nativeId"], quest["level"]), (66726, "GaiUse116_01190", 50))
        self.assertEqual((quest["requirements"]["previous"], quest["requirements"]["previousJoin"]), ([66725], "all"))
        self.assertEqual(trial["stopAt"], 7)
        self.assertIn("OF_MOOGLE_ESCORT=1", trial["requires"])
        self.assertIn("OF_QUEST_TRIAL=66726", trial["requires"])
        self.assertEqual(quest["sceneMapFile"], folder + "/trial/scenes/66726.json")
        base = self.table(folder + "/playable.json")["quests"]
        self.assertEqual([r["questId"] for r in base if r["questId"] in (66725, 66726)], [66725])
        self.assertNotIn(folder + "/e27-gap-data-1/66726.json", v.FILES)
        original = self.table(folder + "/scenes/66726.json")
        selected = self.table(folder + "/trial/scenes/66726.json")
        for scene in (original, selected):
            self.assertEqual((scene["questId"], scene["nativeId"]), (66726, quest["nativeId"]))
        self.assertTrue(any(r["sequence"] == 255 for r in original["interactions"]))
        expected = [(0, 1000692, [0, 1], True), (1, 1008275, [2], True),
                    (2, 5000000, [3], True), (3, 1008276, [8], True),
                    (4, 2003347, [9], False), (4, 2003347, [10], False), (4, 1008276, [17], False),
                    (5, 1008277, [20], True), (6, 2003046, [24, 25], True)]
        gated = [(8, 5020000, [32], False), (255, 1007862, [35], True)]
        self.assertEqual([r["sequence"] for r in selected["interactions"] if r["sequence"] >= 7], [8, 255])
        self.assertEqual([(r["sequence"], r["actor"]["id"], [s["scene"] for s in r["scenes"]], r["completesStep"])
                          for r in selected["interactions"]], expected + gated)
        self.assertEqual([(s["seq"], i["actorId"], i["headScene"], i["completesStep"])
                          for s in quest["steps"] for i in s["interactions"]],
                         [(seq, actor, scenes[0], done) for seq, actor, scenes, done in expected + gated])
        self.assertEqual([s["seq"] for s in quest["steps"]], [*range(9), 255])
        self.assertEqual(trial["switch"], "OF_QUEST_TRIAL + OF_MOOGLE_ESCORT")
        self.assertEqual(trial["blocked"], ["CFC 66", "report", "reward"])
        self.assertEqual(trial["continuation"], {
            "switch": "OF_DUTY_MOOGLE_TRIAL", "fromSequence": 7, "cfcId": 66, "territoryId": 1067,
            "arrivalTerritory": 152, "reportSequence": 255})
        steps = {s["seq"]: s for s in quest["steps"]}
        self.assertEqual([(n, s["dutyClearCfcId"]) for n, s in steps.items() if s.get("dutyClearCfcId") is not None],
                         [(7, 66)])
        self.assertEqual([(n, s["arrivalTerritory"]) for n, s in steps.items() if s.get("arrivalTerritory") is not None],
                         [(8, 152)])
        entry = steps[7]
        self.assertEqual((entry["listener"], entry["territoryId"], entry["instanceContentRow"], steps[8]["listener"]),
                         (5010000, 1067, 20011, 5020000))
        self.assertFalse(entry["scenes"] or entry["interactions"] or entry["targetEnpc"] or steps[8]["targetEnpc"])
        for seq, trigger, head in ((8, "duty-entry", 32), (255, "talk", 35)):
            op, = steps[seq]["interactions"]
            scene, = steps[seq]["scenes"]
            self.assertEqual((op["trigger"], scene["scene"], scene["completed"], scene["reward"]),
                             (trigger, head, seq == 255, seq == 255))
        receiver, = steps[255]["targetEnpc"]
        for person in (receiver, quest["receiver"]):
            self.assertEqual((person["enpcBaseId"], person["territoryId"], person["levelRow"]),
                             (1007862, 153, 4307834))
        position, = [row["position"] for row in self.table(v.CLIENT + "/npcs/153.json")["npcs"]
                     if (row["enpcBaseId"], row["instanceId"]) == (1007862, 4307834)]
        self.assertLess(math.dist(receiver["position"], position), 0.01)
        self.assertEqual([(i["cfcId"], i["territoryId"]) for i in quest["instances"]], [(66, 1067)])

    def test_crown_requires_exact_contract_and_dedicated_models(self):
        c = v.CLIENT + "/duties"
        self.assertEqual([(r["territoryType"], r["totalPlayers"], r["file"])
                          for r in self.table(c + "/index.json")["duties"] if r["cfc"] == 66],
                         [(1067, 8, "cfc-66.json")])
        doc = self.table(c + "/cfc-66.json")
        duty = doc["duty"]
        self.assertEqual((duty["cfc"], duty["territoryType"], duty["instanceContentRow"], duty["bg"],
                          duty["unlock"]["msqQuest"]["id"], duty["totalPlayers"], duty["levelRequired"],
                          duty["levelSync"], duty["timeLimitMin"]), (66, 1067, 20011, "f1fa", 66726, 8, 50, 50, 60))
        contract = self.table(c + "/result-contracts/66.json")
        self.assertEqual((contract["cfc"], contract["territory"], contract["quest"],
                          contract["partySize"], contract["clearSequence"]), (66, 1067, 66726, 8, [7]))
        self.assertIs(contract["registered"], False)
        self.assertIsNone(contract["finalDeathBinding"])
        self.assertEqual(contract["objectives"], [
            {"seq": 7, "result": 5010000, "territories": [1067], "acceptsClear": True},
            {"seq": 8, "result": 5020000, "territories": [152], "acceptsClear": False}])
        self.assertIn(v.CLIENT + "/monster-hp-v3.json", v.FILES)
        bases = self.table(v.CLIENT + "/bnpc-models-moogle.json")["bases"]
        self.assertEqual(set(bases), {str(i) for i in range(14620, 14628)})
        for source in ("bnpc-models", "bnpc-models-trials"):
            self.assertTrue(set(bases).isdisjoint(self.table(f"{v.CLIENT}/{source}.json")["bases"]))
        actors = {a["base"] for boss in doc["bosses"] for a in boss["bossMod"]["actors"].values()}
        observed = {(r["bnpcBase"], r["bnpcNameId"]) for r in doc["observedOnlyNames"] if r["rows"] > 0}
        for i in range(8):
            self.assertIn(14620 + i, actors)
            self.assertIn((14620 + i, 718 + i), observed)
            row = bases[str(14620 + i)]
            self.assertEqual((row["modelChara"], row["modelType"], row["npcEquip"], row["scale"]),
                             (8, 2, 328 + i, 10.0 if i == 7 else 3.0))
        self.assertEqual(v.token(bases), "327e928deeb7dce5e6fd41c1e7ba36e061ab3fcabe308a4f9ef6351071e7b400")
        for selector in ("content_profiles.py", "content_profile.ps1"):
            text = self.read(f"{v.FRONT}/{selector}")
            for flag in (b"crown", b"OF_MOOGLE_ESCORT", b"OF_DUTY_MOOGLE_TRIAL", b"OF_EXPANSION_TERRAIN"):
                self.assertIn(flag, text, selector)

    def test_handoff_source_order_and_runtime_scenes(self):
        def assignments(module):
            tree = ast.parse(self.read(f"{v.FRONT}/{module}.py"))
            return {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign)
                    and isinstance(n.targets[0], ast.Name)}

        loader, events = assignments("arr_handoff"), assignments("arr_events")
        self.assertEqual(ast.literal_eval(loader["PROFILE"]), "arr-handoff")
        route = ast.literal_eval(loader["_ROUTE"])
        self.assertEqual(tuple(q for q, _, _ in route), v.HANDOFF_IDS)
        # Two sibling quests depend on 65956. The remaining external gates
        # must not be silently replaced by source ordering or seeded credit.
        self.assertEqual([p for _, p, _ in route], [65899, 65900, 69424, 65905, 65927, 70127,
                                                    65956, 65957, 65956, 65959, 65961, 65962])
        self.assertEqual(v.HANDOFF_TABLES, tuple(f"{v.CLIENT}/quests/{folder}/{qid}.json"
                                               for qid in v.HANDOFF_IDS for folder in ("trial", "trial/scenes")))
        self.assertEqual(len(v.HANDOFF_TABLES), 24)
        sha = hashlib.sha256()
        for name in v.HANDOFF_TABLES:
            payload = self.read(name).decode("utf-8-sig").replace("\r\n", "\n").encode("utf8")
            sha.update(payload)
        self.assertEqual(sha.hexdigest(), ast.literal_eval(loader["_DIGEST"]))
        self.assertEqual(sha.hexdigest(), v.HANDOFF_DIGEST)
        playable = {r["questId"] for r in self.table(v.CLIENT + "/quests/playable.json")["quests"]}
        self.assertFalse(playable.intersection(v.HANDOFF_IDS))
        selections = ast.literal_eval(events["SCENES"])
        self.assertEqual(set(selections), set(v.HANDOFF_IDS))
        zones = ast.literal_eval(loader["_ZONES"])
        self.assertEqual(sorted(zones), [129, 130, 131, 134, 137, 141, 145, 147, 153, 155, 156, 351])
        tables = {z: self.table(f"{v.CLIENT}/npcs/{z}.json") for z in zones}
        self.assertEqual({r["territory"]: r["bg"] for r in tables.values()}, zones)
        counts = dict(steps=0, plans=0, scenes=0, npcs=0, eobjs=0)
        for i, (qid, parent, switch) in enumerate(route):
            q, scene = [self.table(n) for n in v.HANDOFF_TABLES[2*i:2*i+2]]
            self.assertEqual((q["questId"], scene["questId"], scene["nativeId"], q["level"], q["trial"]["switch"]),
                             (qid, qid, q["nativeId"], 50, switch))
            self.assertEqual((q["requirements"]["previous"], q["requirements"]["previousJoin"]), ([parent], "all"))
            self.assertEqual(q["sceneMapFile"], f"trial/scenes/{qid}.json")
            self.assertFalse(q["instances"] or q["questBattles"])
            self.assertEqual([s["seq"] for s in q["steps"]], [*range(len(q["steps"])-1), 255])
            self.assertEqual(tuple(tuple(p["scene"] for p in s["scenes"]) for s in q["steps"]), selections[qid])
            expected = []
            for step in q["steps"]:
                actors = []
                for label, field, actor, base in (("targetEnpc", "npcs", "enpcBaseId", "enpcBaseId"),
                                                  ("targetEobj", "eobjs", "eobjId", "eobjBaseId")):
                    for obj in step[label]:
                        actors.append(obj[actor])
                        matched, = [n for n in tables[obj["territoryId"]][field] if n["instanceId"] == obj["levelRow"]]
                        self.assertEqual(matched[base], obj[actor], qid)
                        self.assertLessEqual(math.dist(matched["position"], obj["position"]), 0.02, qid)
                        counts[field] += 1
                if step["scenes"]:
                    expected.append((step["seq"], actors, [s["scene"] for s in step["scenes"]]))
                counts["steps"] += 1
                counts["scenes"] += len(step["scenes"])
            self.assertEqual([(s["sequence"], [s["actor"]["id"]], [r["scene"] for r in s["playPlan"]])
                              for s in scene["interactions"]], expected, qid)
            counts["plans"] += len(expected)
        self.assertEqual(counts, dict(steps=71, plans=63, scenes=83, npcs=54, eobjs=13))

    def test_handoff_battle_sources_and_confirmed_ranges(self):
        names = self.table(v.CLIENT + "/bnpc-models.json")["bases"]
        groups, placements = {}, set()
        for name in v.HANDOFF_TABLES[::2]:
            q = self.table(name)
            for row in q["trial"].get("eventEnemies", ()):
                enemy = row["eventEnemy"]
                pos = enemy["placement"]
                key = (q["questId"], row["seq"])
                groups[key] = groups.get(key, 0) + 1
                self.assertEqual((pos["levelId"], pos["object"]), (enemy["levelRow"], row["bnpcBaseId"]))
                self.assertEqual((pos["levelType"], len(pos["position"])), (9, 3))
                self.assertTrue(all(math.isfinite(x) for x in (*pos["position"], pos["yaw"])))
                # The rules host consumes the event placement. Two trial-only
                # placements have no general spawn territory for this name.
                if pos["levelId"] in (5607530, 5607531):
                    self.assertEqual((key, pos["territoryId"], row["bnpcBaseId"], row["bnpcNameId"],
                                      row["spawnTerritories"]), ((65959, 7), 153, 130, 3342, []))
                    trigger, = [s for s in q["steps"] if s["seq"] == 7]
                    point, = trigger["targetEobj"]
                    self.assertEqual((point["territoryId"], point["levelRow"]), (153, 5607529))
                else:
                    self.assertIn(pos["territoryId"], row["spawnTerritories"])
                self.assertIn(str(row["bnpcBaseId"]), names)
                self.assertNotIn(pos["levelId"], placements)
                placements.add(pos["levelId"])
        self.assertEqual(groups, {(65900, 2): 4, (65904, 3): 3, (65904, 4): 3, (65954, 4): 6, (65954, 5): 6,
                                  (65958, 3): 1, (65959, 4): 3, (65959, 7): 3, (65959, 10): 5})
        self.assertEqual(len(placements), 34)
        checks = sorted((r["questId"], r["seq"], r["territory"], r["levelRow"], r["shape"])
                        for r in self.table(v.CLIENT + "/quests/range-triggers.json")["rows"]
                        if r["questId"] in v.HANDOFF_IDS)
        self.assertEqual(checks, [(65904, 3, 147, 5584274, "cylinder"), (65904, 4, 147, 5584276, "cylinder"),
                                  (65954, 4, 155, 5607357, "cylinder"), (65954, 5, 155, 5607356, "cylinder")])

    def test_tidal_source_sequences_and_room(self):
        self.assertEqual(self.host_digest(*v.TIDAL_TABLES), v.TIDAL_DIGEST)
        q, selected, original = [self.table(p) for p in v.TIDAL_TABLES[:3]]
        self.assertEqual((q["questId"], q["nativeId"], q["level"], q["sceneMapFile"]),
                         (66897, "GaiUse217_01361", 50, "trial/scenes/66897.json"))
        self.assertEqual((q["requirements"]["previous"], q["requirements"]["previousJoin"],
                          q["requirements"]["categoryId"]), ([66896], "all", 142))
        self.assertEqual((q["trial"]["switch"], q["trial"]["requires"]),
                         ("OF_DUTY_LEVIATHAN_TRIAL", "OF_QUEST_TRIAL=66897"))
        self.assertEqual([(s["seq"], s["type"]) for s in q["steps"]],
                         [(0, "accept"), (1, "instance-entry"), (255, "report")])
        self.assertFalse(any(s.get("dutyClearCfcId") is not None or s.get("arrivalTerritory") is not None
                             for s in q["steps"]))
        self.assertEqual([(d["cfcId"], d["territoryId"], d["levelRequired"]) for d in q["instances"]],
                         [(72, 281, 50)])
        entry = q["steps"][1]
        self.assertEqual((entry["listener"], entry["territoryId"], entry["instanceContentRow"]), (5010000, 281, 20017))
        self.assertFalse(any(entry[k] for k in ("targetEnpc", "targetEobj", "scenes", "interactions", "kills")))
        for doc in (original, selected):
            self.assertEqual((doc["questId"], doc["nativeId"]), (66897, q["nativeId"]))
        expected = [(0, 1008693, [0, 1], True), (255, 1002694, [15], True), (255, 1001029, [17], False)]
        self.assertEqual([(s["seq"], r["actorId"], [p["scene"] for p in r["playPlan"]], r["completesStep"])
                          for s in q["steps"] for r in s["interactions"]], expected)
        self.assertEqual([(r["sequence"], r["actor"]["id"], [s["scene"] for s in r["scenes"]], r["completesStep"])
                          for r in selected["interactions"]], expected)
        originals = [(r["sequence"], r["actor"]["id"], [s["scene"] for s in r["scenes"]])
                     for r in original["interactions"]]
        for seq, actor, plan, _ in expected:
            self.assertIn((seq, actor, plan), originals)
        # 129 is the player-confirmed guard interaction, not a report or
        # a second duty result. The return record is for the exit only.
        for zone, actor, instance, role in ((135, 1008693, 4629181, "issuer"),
                                            (129, 1001029, 4054953, "involved"),
                                            (198, 1002694, 4087076, "target")):
            row, = [n for n in self.table(f"{v.CLIENT}/npcs/{zone}.json")["npcs"]
                    if (n["enpcBaseId"], n["instanceId"]) == (actor, instance)]
            self.assertEqual([h.get("role") for h in row["handlers"] if h.get("questId") == 66897], [role])
            if role != "involved":
                person = q["issuer" if role == "issuer" else "receiver"]
                self.assertEqual((person["territoryId"], person["enpcBaseId"], person["levelRow"]), (zone, actor, instance))
                self.assertLessEqual(math.dist(person["position"], row["position"]), 0.02)
        exits = self.table(v.CLIENT + "/travel/room-warps.json")["records"]
        self.assertEqual([(r["instanceId"], r["baseId"], r["territory"], r["destTerritory"], r["popRange"])
                          for r in exits if r["warpRow"] == 131123], [(4179320, 2001835, 198, 129, 4169071)])
        pay = q["rewards"]
        self.assertEqual((pay["gil"], pay["expFactor"], pay["optionalItems"]), (2908, 20, []))
        self.assertEqual([(r["itemId"], r["count"]) for r in pay["items"]], [(7060, 5)])

    def test_tidal_two_models_single_clear_result(self):
        boss, contract, models = [self.table(p) for p in v.TIDAL_TABLES[3:]]
        index = self.table(v.CLIENT + "/duties/index.json")
        # CFC 72 is supplied independently. An ordinary catalogue entry
        # would make the standalone trial ambiguous, unlike CFC 66.
        self.assertNotIn(72, {r["cfc"] for r in index["duties"]})
        sheet = self.table(v.CLIENT + "/duties/cfc-72.json")
        duty = sheet["duty"]
        self.assertEqual((duty["cfc"], duty["territoryType"], duty["instanceContentRow"], duty["bg"],
                          duty["unlock"]["msqQuest"]["id"], duty["totalPlayers"], duty["levelRequired"],
                          duty["levelSync"], duty["timeLimitMin"]), (72, 281, 20017, "o1fa", 66897, 8, 50, 50, 60))
        self.assertEqual(sheet["entrance"]["marker"]["instanceId"], 4600249)
        self.assertIn((4600461, 2000139), {(s["instanceId"], s["eobjBase"]) for s in sheet["eventObjects"]})
        self.assertEqual((contract["cfc"], contract["territory"], contract["quest"],
                          contract["partySize"], contract["clearSequence"]), (72, 281, 66897, 8, [1]))
        self.assertIs(contract["registered"], False)
        self.assertIsNone(contract["finalDeathBinding"])
        self.assertEqual(contract["objectives"],
                         [{"seq": 1, "result": 5010000, "territories": [281], "acceptsClear": True}])
        self.assertEqual([(r["role"], r["bnpcNameId"]) for r in boss["bosses"]], [("final", 2550)])
        self.assertIn(2551, {r["bnpcNameId"] for r in boss["notSequenced"]})
        self.assertIn((4600253, 2663, 2550), {(r["layoutInstanceId"], r["bnpcBase"], r["bnpcNameId"])
                                             for r in boss["bosses"][0]["legacyLayoutRows"]})
        self.assertEqual(models["bases"], {
            "2663": {"modelChara": 305, "scale": 4.5, "modelType": 3},
            "2694": {"modelChara": 642, "scale": 4.5, "modelType": 3}})
        observed = {(r["bnpcBase"], r["bnpcNameId"], r["rows"]) for r in sheet["observedOnlyNames"]}
        self.assertLessEqual({(2663, 2550, 9), (2694, 2551, 9)}, observed)
        for source in ("bnpc-models", "bnpc-models-trials", "bnpc-models-moogle"):
            self.assertTrue(set(models["bases"]).isdisjoint(self.table(f"{v.CLIENT}/{source}.json")["bases"]))

    def test_v18_opt_in_bindings(self):
        # Check both sides of the merged front without importing a runtime.
        # A single pre-merge bridge or event handler would drop the other route.
        def script(name):
            return ast.parse(self.read(f"{v.FRONT}/{name}.py"))

        def constants(tree):
            return {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)}

        def names(tree):
            return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}

        def attributes(tree):
            return {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}

        ps = self.read(f"{v.FRONT}/content_profile.ps1")
        for word in (b"arr-handoff", b"tidal-check", b"OF_DUTY_LEVIATHAN_TRIAL"):
            self.assertIn(word, ps)
        self.assertNotIn(b"OF_DIVE", ps)
        profile = script("content_profiles")
        self.assertLessEqual({"_tidal", "_handoff", "arr_handoff"}, names(profile))
        self.assertLessEqual({"tidal-check", "OF_DUTY_LEVIATHAN_TRIAL", 66897, 72}, constants(profile))
        self.assertNotIn("OF_DIVE", constants(profile))
        bridge, events = script("bridge_front"), script("event_flow")
        for tree in (bridge, events, script("range_flow"), script("station_flow")):
            self.assertIn("arr_events", constants(tree))
        self.assertIn("arr_events", names(events))
        self.assertLessEqual({"leviathan_enabled", "leviathan_models"}, attributes(bridge))
        self.assertIn("leviathan_enabled", attributes(events))
        self.assertLessEqual({66897, 72, "OF_DUTY_LEVIATHAN_TRIAL"}, constants(script("quest_trial")))
        self.assertLessEqual({72, "OF_DUTY_LEVIATHAN_TRIAL", "leviathan_registration"}, constants(script("duty_finder")))

    def test_escort_ranges_actor_and_existing_model(self):
        folder = v.CLIENT + "/quests"
        quest = self.table(folder + "/trial/66726.json")
        escort = quest["trial"]["escort"]
        ranges = [r for r in self.table(folder + "/range-triggers.json")["rows"] if r["questId"] == 66726]
        self.assertEqual([(r["seq"], r["territory"], r["levelRow"], r["counter"], r["serverEffect"])
                          for r in ranges if r["serverEffect"] != "none"], [(2, 152, 4500856, "UI8AL", "set-counter")])
        hints = [r["levelRow"] for r in ranges if r["seq"] == 4 and r["territory"] == 152]
        self.assertEqual(hints, [4500863, 4500869, 4500872, 4500873, 4500875, 4500877])
        self.assertEqual(escort["rangeLevelRows"], hints)
        self.assertIs(escort["rangeProgress"], False)
        variables, = [r for r in self.table(folder + "/quest-vars.json")["quests"] if r["questId"] == 66726]
        self.assertEqual([(s["seq"], t["id"], t["var"]) for s in variables["seqs"] for t in s.get("targets", [])],
                         [(2, 4500856, "UI8AL"), (4, 2003347, "UI8AL"), (5, 1008277, "UI8AL"), (6, 2003046, "UI8AL")])
        self.assertEqual((escort["territoryId"], escort["guardLevelRow"], escort["arrivalLevelRow"],
                          escort["wardLevelRow"]), (152, 4515258, 4550125, 4516242))
        maps = {z: self.table(f"{v.CLIENT}/npcs/{z}.json") for z in (133, 152)}
        for step in quest["steps"]:
            if step["seq"] >= 7:
                continue
            for kind, field, key in (("targetEnpc", "npcs", "enpcBaseId"), ("targetEobj", "eobjs", "eobjBaseId")):
                for target in step[kind]:
                    row, = [r for r in maps[target["territoryId"]][field] if r["instanceId"] == target["levelRow"]]
                    self.assertEqual(row[key], target["enpcBaseId" if field == "npcs" else "eobjId"])
        # Legacy layout name 2359 identifies the input row, not the runtime display name.
        rows = self.table(v.CLIENT + "/spawns/152.json")["separate"]["legacyQuest"]
        row, = [g for g in rows for p in g["points"] if p["instanceId"] == escort["guardLevelRow"]]
        self.assertEqual((row["bnpcBase"]["value"], row["bnpcName"]["id"]["value"]), (2482, 2359))
        model = self.table(v.CLIENT + "/bnpc-models.json")["bases"]["2482"]
        self.assertEqual((model["modelChara"], model["npcEquip"]), (8, 466))

    def test_dawn_inputs_match_selected_route(self):
        folder = v.CLIENT + "/quests"
        tree = ast.parse(self.read(f"{v.FRONT}/content_profiles.py"))
        targets, = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                    and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "_DAWN_TARGETS"]
        self.assertEqual(tuple(targets), (69410, 69411, 69412, 69413, 66725))
        self.assertEqual(v.DAWN_BASE, tuple(targets)[1:])
        self.assertEqual(set(v.V15_FILES) - set(v.V14_FILES),
                         {f"{folder}/trial/69410.json", f"{folder}/trial/scenes/69410.json",
                          *(f"{folder}/scenes/{qid}.json" for qid in targets)})
        self.assertEqual(set(v.V15_ABSENT) - set(v.V14_ABSENT),
                         {f"{folder}/trial/{prefix}{qid}.json" for qid in v.DAWN_BASE for prefix in ("", "scenes/")})
        self.assertNotIn(f"{folder}/e27-gap-cap-3/69410.json", v.FILES)
        base = self.table(folder + "/playable.json")["quests"]
        zones = {zone for group in targets.values() for _, zone, _, _, _ in group}
        self.assertEqual(zones, {212, 137, 156, 140, 132, 205, 133})
        npc = {zone: self.table(f"{v.CLIENT}/npcs/{zone}.json") for zone in zones}
        previous = 66711
        for qid, sites in targets.items():
            rows = [r for r in base if r["questId"] == qid]
            if qid == 69410:
                self.assertFalse(rows)
                quest = self.table(f"{folder}/trial/69410.json")
            else:
                quest, = rows
            scene = f"scenes/{qid}.json"
            selected = "trial/" + scene if qid == 69410 else scene
            self.assertEqual(quest["sceneMapFile"], selected)
            req = quest["requirements"]
            self.assertEqual((quest["level"], req["previous"], req["previousJoin"]), (50, [previous], "all"))
            doc = self.table(f"{folder}/{selected}")
            for source in (doc, self.table(f"{folder}/{scene}")):
                self.assertEqual((source["questId"], source["nativeId"]), (qid, quest["nativeId"]))
            resolved = [(i["sequence"], i["actor"]["id"], i["headScene"])
                        for i in doc["interactions"] if i["completesStep"]]
            self.assertEqual(resolved, [(seq, actor, head) for seq, _, actor, _, head in sites])
            for _, zone, actor, row, _ in sites:
                self.assertEqual([(r["enpcBaseId"], r["instanceId"]) for r in npc[zone]["npcs"]
                                  if r["instanceId"] == row], [(actor, row)])
            previous = qid
        self.assertEqual([(r["eobjBaseId"], r["instanceId"]) for r in npc[137]["eobjs"]
                          if r["instanceId"] == 4500970], [(2002841, 4500970)])

    def test_chase_and_handover_inputs(self):
        folder = f"{v.CLIENT}/quests"
        trial = self.table(f"{folder}/trial/69410.json")
        self.assertEqual(trial["trial"]["switch"], "OF_CHASE")
        enemy, = trial["trial"]["eventEnemies"]
        point = enemy["eventEnemy"]["placement"]
        self.assertEqual((enemy["bnpcBaseId"], enemy["bnpcNameId"], point["levelId"], point["territoryId"],
                          point["object"]), (320, 687, 4500980, 137, 320))
        self.assertEqual(self.table(f"{v.CLIENT}/bnpc-models.json")["bases"]["320"]["modelChara"], 198)
        trigger, = [r for r in self.table(f"{folder}/range-triggers.json")["rows"] if r["questId"] == 69410]
        self.assertEqual((trigger["seq"], trigger["levelRow"], trigger["serverEffect"]), (5, 8308399, "none"))
        self.assertEqual(trial["steps"][5]["eventRange"], trigger)
        exchange, = [r for r in self.table(f"{folder}/quest-vars.json")["quests"] if r["questId"] == 69412]
        items = [(s["seq"], r["eventItemId"], r["var"], r["seed"]) for s in exchange["seqs"] for r in s["items"]]
        self.assertEqual(items, [(1, 2002997, "UI8BH", None), (255, 2002997, "UI8BH", 1)])
        scenes = self.table(f"{folder}/scenes/69412.json")["interactions"]
        self.assertEqual([(s["sequence"], s["headScene"], t["eventItemId"]) for s in scenes if s["handsOverItems"]
                          for t in s["tradeItems"]], [(255, 4, 2002997)])

    def test_scholar_existing_action_and_duty_add(self):
        starter = self.table(v.SCH_STARTER)
        scholar, = [r for r in starter["jobs"] if r["id"] == "SCH"]
        self.assertEqual((scholar["sourceClassJobId"], scholar["requiredUnlocks"]), (28, ["jobquest.66633"]))
        self.assertEqual(scholar["requiredRoleAbilityIds"][1:4], ["sch.physick", "sch.adloquium", "sch.succor"])
        self.assertEqual(scholar["requiredRoleAbilityIds"].count("sch.adloquium"), 1)
        self.assertIn("sch.adloquium", scholar["allowedSkillIds"])
        entry, = [a for a in starter["abilities"] if a["id"] == "sch.adloquium"]
        self.assertEqual((entry["sourceActionIds"], entry["jobIds"], entry["minPermanentLevel"]), ([185], ["SCH"], 30))
        skill, = [a for a in self.table(f"{v.JOBS}/generated/sch/actions.json")["actions"] if a["id"] == 185]
        self.assertEqual((skill["owner"]["classJobId"], skill["sheet"]["unlockLevel"],
                          skill["sheet"]["unlockLink"]), (28, 30, 66633))
        kit = self.table(f"{v.JOBS}/curated/sch.kit.json")["levelBindings"]
        self.assertEqual([b["actionId"] for b in kit if b["abilityId"] == "sch.adloquium"], [185])
        skills = self.table(f"{v.JOBS}/curated/sch.json")["dispositions"]
        self.assertEqual([r["disposition"] for r in skills if r["actionId"] == 185], ["tactical"])
        model = self.table(v.TRIAL_MODELS)["bases"]["2989"]
        self.assertEqual(model, {"modelChara": 418, "scale": 1.0, "modelType": 3})

    def test_late_profile_reads_are_pinned(self):
        # Parse constants only. Never import a profile or open an unlisted path.
        tree = ast.parse(self.read(f"{v.FRONT}/content_profiles.py"))
        for call in ast.walk(tree):
            if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name)
                    or call.func.id not in ("_dependency", "_exists") or not isinstance(call.args[0], ast.Constant)):
                continue
            name = f"{v.CLIENT}/{call.args[0].value}"
            if call.func.id == "_dependency":
                self.assertIn(name, v.FILES)
            else:
                self.assertTrue(name in v.FILES or name in v.ABSENT, name)
        values = {node.targets[0].id: ast.literal_eval(node.value) for node in tree.body
                  if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                  and node.targets[0].id in ("_FINAL_BATTLES", "_LATE_DUTIES")}
        self.assertEqual(set(values["_FINAL_BATTLES"]), {70057, 70058})
        for quest, (_, qb, cfc, zone, level, _, digest) in values["_FINAL_BATTLES"].items():
            path = f"{v.CLIENT}/quest-battles/instance-qb{qb}.json"
            self.assertEqual(hashlib.sha256(self.read(path).replace(b"\r\n", b"\n")).hexdigest(), digest)
            meta = self.table(f"{v.CLIENT}/duties/e27-2x-b/{cfc}.json")
            duty = meta["duty"]
            self.assertEqual((meta["cfc"], meta["registered"], meta["entryRequirements"]["quest"]["id"],
                              duty["instanceContentRow"], duty["territoryType"], duty["party"]["totalPlayers"],
                              duty["levelRequired"], duty["levelSync"]), (cfc, False, quest, qb, zone, 1, level, 50))
        self.assertEqual(set(values["_LATE_DUTIES"]), {15, 16, 72, 77, 830})
        for cfc, (zone, bg, instance, quest, size, minutes) in values["_LATE_DUTIES"].items():
            duty = self.table(f"{v.CLIENT}/duties/cfc-{cfc}.json")["duty"]
            self.assertEqual((duty["territoryType"], duty["bg"], duty["instanceContentRow"],
                              duty["unlock"]["msqQuest"]["id"], duty["totalPlayers"], duty["timeLimitMin"]),
                             (zone, bg, instance, quest, size, minutes))
            self.assertIn(f"{v.CLIENT}/spawns/{zone}.json", v.ABSENT)
            self.assertIn(f"{v.CLIENT}/spawns/encounters/{zone}.json", v.ABSENT if cfc in (72, 77) else v.FILES)

    def test_late_arr_route_and_thunder_sources(self):
        folder = v.CLIENT + "/quests"
        base = self.table(folder + "/playable.json")["quests"]
        previous = 66058
        for qid in (70057, 66573, 69408, 69409, 70058, 66711, 69421):
            if qid == 69421:
                previous = 66984  # Separate 2.x entry, never an automatic follow-up to 66711.
            trial = f"{folder}/trial/{qid}.json"
            rows = [q for q in base if q["questId"] == qid]
            if qid in (66573, 66711):
                self.assertIn(trial, v.ABSENT)
                row, = rows
            else:
                self.assertEqual(rows, [])
                row = self.table(trial)
            req = row["requirements"]
            self.assertEqual((row["questId"], req["previous"], req["previousJoin"]), (qid, [previous], "all"))
            scene = f"scenes/{qid}.json"
            override = f"{folder}/trial/{scene}"
            special = qid in (70057, 69408, 69421)
            self.assertIn(override, v.FILES if special else v.ABSENT)
            path = f"trial/{scene}" if qid == 69421 else override if special else scene
            self.assertEqual(row["sceneMapFile"], path)
            for name in [f"{folder}/{scene}"] + ([override] if special else []):
                doc = self.table(name)
                self.assertEqual((doc["questId"], doc["nativeId"]), (qid, row["nativeId"]))
                self.assertTrue(doc["interactions"])
            if qid in (70057, 69421):
                sheet = self.table(f"data/story/msq/quests/{qid}.json")
                script = self.table(f"data/story/scenes/{qid}.json")
                self.assertEqual((sheet["id"], script["questId"]), (qid, qid))
                self.assertEqual((sheet["nativeId"], script["nativeId"]), (row["nativeId"],) * 2)
                self.assertEqual([r["id"] for r in sheet["requirements"]["previousQuests"]], [previous])
                self.assertEqual(sheet["requirements"]["classJobLevel"], row["level"])
            previous = qid

    def test_archon_object_battle_and_return(self):
        trial = self.table(f"{v.CLIENT}/quests/trial/70057.json")
        self.assertEqual((trial["nativeId"], trial["level"]), ("XxcUsc901_04521", 49))
        self.assertEqual(trial["questBattles"], [{"questBattleId": 5060}])
        route = self.table("data/story/msq/quests/70057.json")["content"]
        self.assertEqual([r["questBattleId"] for r in route["questBattles"]], [5060])
        self.assertFalse(route["instanceContent"])
        steps = {s["seq"]: s for s in trial["steps"]}
        self.assertEqual((steps[3]["questBattleId"], steps[4]["arrivalTerritory"]), (5060, 140))
        obj, = steps[3]["targetEobj"]
        self.assertEqual((obj["eobjId"], obj["levelRow"], obj["territoryId"]), (2002252, 4301817, 140))
        point, = [r for r in self.table(f"{v.CLIENT}/npcs/140.json")["eobjs"] if r["instanceId"] == 4301817]
        self.assertEqual(point["eobjBaseId"], obj["eobjId"])
        self.assertLess(math.dist(point["position"], obj["position"]), 0.002)
        scene = self.table(v.ARCHON_SCENE)
        self.assertEqual([(i["sequence"], i["actor"]["id"], i["headScene"]) for i in scene["interactions"]],
                         [(0, 1006690, 0), (1, 1006578, 2), (2, 1006633, 3), (3, 2002252, 7),
                          (4, 5020000, 11), (255, 1006578, 12)])
        folder = v.CLIENT + "/quest-battles"
        for qb, qid, zone, host, cfc, seq, prompt in ((5060, 70057, 1049, 140, 865, 3, 7),
                                                       (5061, 70058, 1052, 1044, 867, 6, 24)):
            binding, = self.table(f"{folder}/instance-qb{qb}.json")["battles"]
            keys = ("questBattleId", "questId", "territoryTypeId", "hostTerritoryId", "cfc",
                    "promptSeq", "battleSeq", "promptScene", "requestKind")
            self.assertEqual(tuple(binding[k] for k in keys), (qb, qid, zone, host, cfc, seq, seq, prompt, 11))
            self.assertIn(f"{v.CLIENT}/spawns/{zone}.json", v.ABSENT)
            proposal = self.table(f"{folder}/{qb}.json")
            self.assertEqual((proposal["questBattleId"], proposal["quest"]["id"]), (qb, qid))
            self.assertFalse(proposal["adaptedProposal"]["waves"])
            self.assertTrue(binding["enemies"])
        battle, = self.table(f"{folder}/instance-qb5060.json")["battles"]
        self.assertEqual(battle["promptActors"], [dict(kind="eobj", id=2002252, levelRow=4301817)])
        self.assertEqual(battle["scriptWaves"], [["opening"], ["a", "b", "c", "d"], ["return"]])
        self.assertEqual([e["param"] for e in battle["enemies"]], [p for w in battle["scriptWaves"] for p in w])
        self.assertEqual([e["bnpcBaseId"] for e in battle["enemies"]], [1439, 1872, 1872, 1872, 1872, 1439])
        self.assertEqual(battle["victoryReturn"]["territory"], steps[4]["arrivalTerritory"])
        unlock = self.table(f"{v.CLIENT}/e27-open-chocobo/unlock-quests.json")
        self.assertEqual([q["questId"] for q in unlock["quests"] if q["systemRewardOther"] == [17]],
                         [66236, 66237, 66238])

    def test_finale_duties_and_trial_models(self):
        for cfc, zone, bg in ((15, 1043, "w1d4"), (16, 1044, "w1d5"), (830, 1048, "w1d5")):
            duty = self.table(f"{v.CLIENT}/duties/cfc-{cfc}.json")["duty"]
            encounter = self.table(f"{v.CLIENT}/spawns/encounters/{zone}.json")
            territory = encounter["territory"]
            self.assertEqual((duty["cfc"], duty["territoryType"], duty["bg"]), (cfc, zone, bg))
            self.assertEqual((territory["territoryType"], territory["bg"]), (zone, bg))
            self.assertEqual(encounter["x_arr"]["contentFinderCondition"]["contentFinderConditionId"], cfc)
            self.assertIn(f"{v.CLIENT}/spawns/encounters/{zone}.hp.json", v.ABSENT)
        models = self.table(f"{v.CLIENT}/bnpc-models-trials.json")["bases"]
        self.assertEqual({k: r["modelChara"] for k, r in models.items()}, {"1439": 546, "1872": 0, "2987": 345, "2989": 418})
        self.assertGreater(models["1872"]["npcEquip"], 0)
        self.assertEqual(len(models["1872"]["customize26"]), 26)
        levels = self.table(f"{v.CLIENT}/e27-level-cap/level-mods.json")["levels"]
        self.assertEqual([v["level"] for v in levels], list(range(1, 101)))
        self.assertTrue(all(r["sub"] > 0 and r["div"] > 0 for r in levels))

    def test_thunder_result_chain_and_finder(self):
        sheet = self.table("data/story/msq/quests/69421.json")["content"]
        entry, = sheet["instanceContent"]
        self.assertEqual((entry["instanceContentId"], entry["cfcId"], entry["territoryId"]), (20022, 77, 374))
        trial = self.table(f"{v.CLIENT}/quests/trial/69421.json")
        steps = {s["seq"]: s for s in trial["steps"]}
        self.assertEqual((steps[4]["rangeLevelRow"], steps[6]["arrivalTerritory"]), (8361398, 152))
        ranges = self.table(f"{v.CLIENT}/quests/range-triggers.json")["rows"]
        self.assertEqual([(r["seq"], r["territory"], r["levelRow"]) for r in ranges if r["questId"] == 69421],
                         [(4, 152, 8361398)])
        scene = self.table(f"{v.CLIENT}/quests/trial/scenes/69421.json")
        self.assertEqual([(i["sequence"], i["actor"]["id"], i["headScene"])
                          for i in scene["interactions"] if i["sequence"] >= 4],
                         [(4, 5000000, 11), (6, 5020000, 18), (255, 1009097, 20)])
        self.assertIn((5, 5010000), [(i["sequence"], i["actor"]["id"]) for i in scene["noScene"]])
        result = self.table(f"{v.CLIENT}/duties/result-contracts/77.json")
        self.assertEqual((result["quest"], result["territory"], result["cfc"], result["clearSequence"]),
                         (69421, 374, 77, [5]))
        self.assertEqual([(r["seq"], r["result"], r["territories"], r["acceptsClear"]) for r in result["objectives"]],
                         [(5, 5010000, [374], True), (6, 5020000, [152], False)])
        for path in ("duties/cfc-77", "encounters/e28-arr-d4/77"):
            duty = self.table(f"{v.CLIENT}/{path}.json")["duty"]
            self.assertEqual((duty["cfc"], duty["territoryType"], duty["totalPlayers"],
                              duty["unlock"]["msqQuest"]["id"]), (77, 374, 8, 69421))
        boss, = self.table(f"{v.CLIENT}/duties/blk-duty-bosses/boss-77.json")["bosses"]
        self.assertEqual((boss["role"], boss["bnpcNameId"], boss["creditBases"][0]["bnpcBase"],
                          boss["legacyLayoutRows"][0]["layoutInstanceId"]), ("final", 2832, 2987, 4712010))
        for path in ("374", "encounters/374", "encounters/374.hp"):
            self.assertIn(f"{v.CLIENT}/spawns/{path}.json", v.ABSENT)
        finder = f"{v.FRONT}/duty_finder.py"
        self.assertEqual(v.FILES[finder], "bridge")
        ast.parse(self.read(finder))

    def check_segment(self, before, after, previous, ids, trial_ids, overrides, extra=(), excluded=()):
        quests = f"{v.CLIENT}/quests"
        base = self.table(f"{quests}/playable.json")["quests"]
        expected = {f"{v.CLIENT}/{path}.json" for path in extra}
        absent = {f"{v.CLIENT}/{path}.json" for path in excluded}
        for qid in ids:
            trial = f"{quests}/trial/{qid}.json"
            scene = f"{quests}/scenes/{qid}.json"
            override = f"{quests}/trial/scenes/{qid}.json"
            expected.add(scene)
            definitions = [row for row in base if row["questId"] == qid]
            if qid in trial_ids:
                self.assertEqual(definitions, [])
                expected.add(trial)
                row = self.table(trial)
            else:
                absent.add(trial)
                row, = definitions
            self.assertEqual(row["questId"], qid)
            self.assertEqual(row["requirements"]["previous"], [previous])
            self.assertEqual(row["requirements"]["previousJoin"], "all")
            (expected if qid in overrides else absent).add(override)
            self.assertEqual(row["sceneMapFile"], override if qid in overrides else f"scenes/{qid}.json")
            for path in ([scene, override] if qid in overrides else [scene]):
                doc = self.table(path)
                self.assertEqual((doc["questId"], doc["nativeId"]), (qid, row["nativeId"]))
                self.assertTrue(doc["interactions"])
            previous = qid
        self.assertEqual(set(v.selection(after)) - set(v.selection(before)), expected)
        self.assertEqual(set(v.absent(after)) - set(v.absent(before)), absent)

    def test_titan_sources(self):
        self.assertEqual(set(v.V8_FILES) - set(v.V7_FILES), {
            f"{v.CLIENT}/{path}.json" for path in
            ("quests/trial/66393", "quests/scenes/66393", "spawns/encounters/1046")})
        self.assertEqual(set(v.V8_ABSENT) - set(v.V7_ABSENT), {
            f"{v.CLIENT}/quests/trial/scenes/66393.json", f"{v.CLIENT}/spawns/encounters/1046.hp.json"})
        self.assertIn(f"{v.CLIENT}/spawns/1046.json", v.ABSENT)

    def test_banquet_sources(self):
        self.assertEqual((len(v.BANQUET_BASE), len(v.BANQUET_TRIALS)), (7, 9))
        profile = ast.parse(self.read(f"{v.FRONT}/content_profiles.py"))
        progression, = [ast.literal_eval(n.value) for n in profile.body if isinstance(n, ast.Assign)
                        and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "BANQUET"]
        self.assertEqual(tuple(q for q, kind in progression if kind == "base"), v.BANQUET_BASE)
        self.assertEqual(tuple(q for q, kind in progression if kind in ("trial", "trial-scene")), v.BANQUET_TRIALS)
        self.assertEqual([q for q, kind in progression if kind == "trial-scene"], [66391])
        self.assertEqual(len(progression), 16)
        quests = f"{v.CLIENT}/quests"
        base = self.table(f"{quests}/playable.json")["quests"]
        previous = 66347
        for qid, kind in progression:
            trial = f"{quests}/trial/{qid}.json"
            scene = f"{quests}/trial/scenes/{qid}.json"
            self.assertEqual(self.table(f"{quests}/scenes/{qid}.json")["questId"], qid)
            definitions = [q for q in base if q["questId"] == qid]
            if qid in v.BANQUET_TRIALS:
                self.assertFalse(definitions)
                quest = self.table(trial)
                self.assertEqual(quest["questId"], qid)
            else:
                self.assertIn(trial, v.ABSENT)
                quest, = definitions
            req = quest["requirements"]
            self.assertEqual((req["previous"], req["previousJoin"]), ([previous], "all"))
            duties = [(s["seq"], s["dutyClearCfcId"]) for s in quest["steps"] if s.get("dutyClearCfcId")]
            self.assertEqual(duties, [(3, 8)] if qid == 66368 else [])
            self.assertEqual(quest["sceneMapFile"], scene if kind == "trial-scene" else f"scenes/{qid}.json")
            previous = qid
            if qid == 66391:
                self.assertEqual(self.table(scene)["questId"], qid)
            else:
                self.assertIn(scene, v.ABSENT)
        duty = self.table(f"{v.CLIENT}/duties/cfc-8.json")["duty"]
        field = self.table(f"{v.CLIENT}/spawns/encounters/1041.json")["territory"]
        self.assertEqual((duty["cfc"], duty["territoryType"], duty["unlock"]["msqQuest"]["id"]), (8, 1041, 66368))
        self.assertEqual((field["territoryType"], field["bg"]), (1041, duty["bg"]))
        self.assertIn(f"{v.CLIENT}/spawns/1041.json", v.ABSENT)
        self.assertIn(f"{v.CLIENT}/spawns/encounters/1041.hp.json", v.ABSENT)

    def test_chapter_selections(self):
        # Check both sets without executing a selector or changing the environment.
        profile = ast.parse(self.read(f"{v.FRONT}/content_profiles.py"))
        values = {n.targets[0].id: n.value for n in profile.body
                  if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
        self.assertEqual(ast.literal_eval(values["CONTENT"]), "OF_CONTENT_PROFILE")
        self.assertEqual(ast.literal_eval(values["_BATCH_PROFILE"]), "chapters-batch")
        self.assertEqual(ast.literal_eval(values["_BATCH_SWITCH"]), "OF_MSQ_BATCH")
        names = tuple(ast.literal_eval(values[e.id] if isinstance(e, ast.Name) else e)
                      for e in values["CHAPTER_PROFILES"].elts)
        self.assertEqual(names, ("chapters", "chapters-scenes", "chapters-batch"))
        self.assertIn(b"OF_CONTENT_PROFILE", self.read(f"{v.FRONT}/content_profile.ps1"))
        select, = [n for n in profile.body if isinstance(n, ast.FunctionDef) and n.name == "_chapters"]
        self.assertIn("chapters-scenes", {n.value for n in ast.walk(select) if isinstance(n, ast.Constant)})
        self.assertTrue({"ALLOWED", "QUESTS", "SWITCH"} <= {n.attr for n in ast.walk(select)
                                                             if isinstance(n, ast.Attribute)})
        legacy = {q for _, q in v.EXPANSION_TRIALS}
        routes = self.table(v.ROUTE_INDEX)["quests"]
        self.assertFalse(legacy.intersection(q["questId"] for q in routes))
        # Overlay ownership and a final fade-out are independent reasons
        # to keep a route behind the same scene proof switch.
        overlays = {q["questId"] for q in routes if q["requiresSceneProof"] is True}
        plain = [q for q in routes if q["requiresSceneProof"] is False]
        self.assertEqual((len(plain), sum(len(q["steps"]) for q in plain)), (15, 55))
        self.assertEqual(overlays, {67984, 67988, 69298, 70287})
        fades = {q["questId"] for q in routes if q["terminalFadeSites"]}
        self.assertEqual((len(fades), sum(len(q["terminalFadeSites"]) for q in routes)), (17, 24))
        self.assertEqual(fades & overlays, {67988, 70287})
        gated = fades | overlays
        self.assertEqual(gated, {q for ids in v.ROUTE_LANES.values() for q in ids})
        for mode, counts in zip(names, [(14, 0, 0), (16, 19, 65), (16, 19, 65)], strict=True):
            proof = mode in ("chapters-scenes", "chapters-batch")
            older = legacy if proof else legacy.difference(v.SCENE_PROOF_IDS)
            newer = [q for q in routes if proof or q["questId"] not in gated]
            self.assertEqual((len(older), len(newer), sum(len(q["steps"]) for q in newer)), counts)

    def test_route_scene_gate(self):
        loader = ast.parse(self.read(f"{v.FRONT}/compiled_routes.py"))
        proof, = [ast.literal_eval(n.value) for n in loader.body if isinstance(n, ast.Assign)
                  and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "PROOF"]
        self.assertEqual(proof, "OF_EXPANSION_SCENE_PROOF")
        functions = {n.name: n for n in loader.body if isinstance(n, ast.FunctionDef)}
        check = functions["_requires_proof"]
        self.assertTrue({"requiresSceneProof", "terminalFadeSites"} <=
                        {n.value for n in ast.walk(check) if isinstance(n, ast.Constant)})
        result, = [n.value for n in check.body if isinstance(n, ast.Return)]
        self.assertIsInstance(result, ast.BoolOp)
        self.assertIsInstance(result.op, ast.Or)
        for name in ("_groups", "enabled"):
            self.assertIn("_requires_proof", {n.func.id for n in ast.walk(functions[name])
                                               if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)})
        for name in ("identifiers", "enabled"):
            self.assertIn("PROOF", {n.id for n in ast.walk(functions[name]) if isinstance(n, ast.Name)})

    def test_route_bundle(self):
        catalog = self.table(v.ROUTE_INDEX)
        loader = ast.parse(self.read(f"{v.FRONT}/compiled_routes.py"))
        expected, = [ast.literal_eval(n.value) for n in loader.body if isinstance(n, ast.Assign)
                     and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "MANIFEST_SHA256"]
        self.assertEqual(expected, self.host_digest(v.ROUTE_INDEX))
        self.assertEqual(expected, "0ff0902f76b6546d6ff4359707a718ce404fae55e9d9d475670acb16ac4c0119")
        routes = [(lane, qid) for lane, ids in v.ROUTE_LANES.items() for qid in ids]
        self.assertEqual((catalog["schema"], len(routes), len({q for _, q in routes})), (1, 19, 19))
        self.assertCountEqual([(r["lane"], r["questId"]) for r in catalog["quests"]], routes)
        self.assertFalse(set(v.ROUTE_NPCS).intersection(v.NPC_ZONES))
        indexed = {r["questId"]: r for r in catalog["quests"]}
        actors = {zone: self.table(f"{v.CLIENT}/npcs/{zone}.json")["npcs"]
                  for zone in (*v.ROUTE_NPCS, 129, 628, 635, 962, 963)}
        zones = set()
        # Iterate only the fixed reviewed list even after checking the index.
        for lane, qid in routes:
            folder = f"{v.CLIENT}/quests/{lane}"
            main = self.table(f"data/story/msq/quests/{qid}.json")
            definition = self.table(f"{folder}/{qid}.json")
            dispatch = self.table(f"{folder}/scenes/{qid}.json")
            script = self.table(f"data/story/scenes/{qid}.json")
            self.assertEqual(main["id"], qid)
            for source in (definition, dispatch, script):
                self.assertEqual((source["questId"], source["nativeId"]), (qid, main["nativeId"]))
            route = indexed[qid]
            self.assertEqual(route["sourceSha256"], self.host_digest(
                f"{folder}/{qid}.json", f"{folder}/scenes/{qid}.json", f"data/story/msq/quests/{qid}.json"))
            self.assertEqual(route["storySceneSha256"], self.host_digest(f"data/story/scenes/{qid}.json"))
            self.assertEqual(route["previous"], [p["id"] for p in main["requirements"]["previousQuests"]])
            self.assertEqual([s["seq"] for s in route["steps"]], dispatch["sequences"])
            self.assertIs(route["requiresSceneProof"], any("original" in s for s in route["steps"]))
            sites = route["terminalFadeSites"]
            self.assertIsInstance(sites, list)
            for site in sites:
                self.assertEqual(set(site), {"seq", "scene", "i"})
                self.assertTrue(all(type(value) is int and value >= 0 for value in site.values()))
            # Independently reconstruct the last fade of each interaction in
            # playback order. A later FadeIn in the same click clears the site.
            scripts = {s["scene"]: s["steps"] for s in script["scenes"]}
            self.assertEqual(len(scripts), len(script["scenes"]))
            observed = []
            zones.update(s["territory"] for s in route["steps"])
            for step in route["steps"]:
                fades = [(scene, i, call) for scene in step["scenes"] for i, call in enumerate(scripts[scene])
                         if call["method"] in ("FadeOut", "FadeIn") or call.get("kind") == "fade"]
                for scene, i, call in fades:
                    self.assertIn(call["method"], ("FadeOut", "FadeIn"))
                    self.assertEqual((call["kind"], call["i"], call.get("condition")), ("fade", i, None))
                if fades and fades[-1][2]["method"] == "FadeOut":
                    scene, index, _ = fades[-1]
                    observed.append({"seq": step["seq"], "scene": scene, "i": index})
                npc, = [n for n in actors[step["territory"]] if n["instanceId"] == step["instance"]]
                self.assertEqual(npc["enpcBaseId"], step["npc"])
                self.assertLess(math.dist(npc["position"], step["position"]), 0.02)
                self.assertIn(qid, [h.get("questId") for h in npc["handlers"] if h["kind"] == "Quest"])
            self.assertEqual(sites, observed, qid)
        self.assertEqual(zones, set(actors))
        self.assertEqual(zones - set(v.NPC_ZONES), set(v.ROUTE_NPCS))
        for zone in v.ROUTE_NPCS:
            self.assertEqual(self.table(f"{v.CLIENT}/npcs/{zone}.json")["territory"], zone)

    def test_late_cross_zone_scene_proof(self):
        routes = {q["questId"]: q for q in self.table(v.ROUTE_INDEX)["quests"]}
        for qid, expected in (
                (69298, [(0, 621, [0, 1], []), (255, 844, [2, 3], [2233])]),
                (70287, [(0, 963, [0, 1], []), (1, 962, [2, 3], []), (255, 962, [4, 5, 6], [3180])])):
            rows = routes[qid]["steps"]
            self.assertEqual([(r["seq"], r["territory"], r["scenes"], r.get("clipIds", [])) for r in rows],
                             expected)
            raw = self.table(f"data/story/scenes/{qid}.json")
            scripts = {s["scene"]: s["steps"] for s in raw["scenes"]}
            for row in rows[1:]:
                original, overlay = row["original"], row["interaction"]
                for key in ("seq", "npc", "instance", "territory", "position", "op"):
                    self.assertEqual(row[key], original[key])
                self.assertEqual([s["scene"] for s in overlay["scenes"]], row["scenes"])
                self.assertEqual(overlay["playPlan"], row["playPlan"])
                self.assertEqual([c for n in row["scenes"] for call in scripts[n]
                                  if call["method"] == "PlayCutScene" for c in call["cutsceneIds"]], row["clipIds"])
                self.assertEqual([s["scene"] for s in overlay["scenes"] if s["reward"]],
                                 [row["scenes"][-1]] if row["op"] == "complete" else [])

    def batch_json(self, stem):
        # The caller passes only fixed labels, never manifest-provided paths.
        self.assertIn(stem, ("index", "2x", "3x", "4x", "5x", "6x", "7x"))
        raw = self.read(f"{v.MSQ_BATCH}/{stem}.json")
        self.assertLessEqual(len(raw), 2_000_000)
        data = raw.replace(b"\r\n", b"\n")
        self.assertFalse(data.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", data)
        self.assertTrue(data.endswith(b"\n") and not data.endswith(b"\n\n"))
        return json.loads(data.decode("utf8"), object_pairs_hook=v.unique), hashlib.sha256(data).hexdigest()

    def batch_rows(self):
        catalog, index_digest = self.batch_json("index")
        self.assertEqual(set(catalog), {"schema", "count", "versions"})
        self.assertEqual((catalog["schema"], catalog["count"]), (1, 724))
        expected = (("2x", 22), ("3x", 126), ("4x", 148), ("5x", 152), ("6x", 152), ("7x", 124))
        self.assertEqual(v.MSQ_VERSIONS, expected)
        self.assertEqual([(r["version"], r["count"]) for r in catalog["versions"]], list(expected))
        rows = []
        for (stem, count), ref in zip(expected, catalog["versions"], strict=True):
            segment, digest = self.batch_json(stem)
            self.assertEqual(set(ref), {"version", "count", "sha256"})
            self.assertEqual(digest, ref["sha256"], stem)
            self.assertEqual(set(segment), {"schema", "version", "quests"})
            self.assertEqual((segment["schema"], segment["version"], len(segment["quests"])), (1, stem, count))
            rows.extend(segment["quests"])
        self.assertEqual(len(rows), 724)
        return rows, index_digest

    def test_batch_runtime_and_digests(self):
        rows, digest = self.batch_rows()
        tree = ast.parse(self.read(f"{v.FRONT}/msq_runtime.py"))
        values = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
                  if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                  and n.targets[0].id in ("INDEX_SHA256", "COUNTS", "GATES", "ESCORT")}
        self.assertEqual(values["INDEX_SHA256"], digest)
        self.assertEqual(tuple(values["COUNTS"].items()), v.MSQ_VERSIONS)
        self.assertEqual(values["ESCORT"], 66726)
        self.assertCountEqual(values["GATES"], ("OF_MSQ_BATCH", "OF_EXPANSION_TERRAIN",
                                               "OF_SCENES_NEW", "OF_E27_EXPANSION_NPCS"))
        escort, = [q for q in rows if q["id"] == 66726]
        self.assertEqual([s["seq"] for s in escort["steps"]], [*range(9), 255])
        for stage in escort["steps"]:
            self.assertEqual((stage["op"], stage["sites"], stage["block"]), ("blocked", [], "reserved-escort"))

    def test_batch_disjoint_coverage_prerequisites_and_rewards(self):
        rows, _ = self.batch_rows()
        chapters = self.table(f"{v.INTEGRATION}/chapters/index.json")["rows"]
        older = {qid for _, qid in v.EXPANSION_TRIALS} | {q["questId"] for q in self.table(v.ROUTE_INDEX)["quests"]}
        # The 22 baseline 2.x omissions, including the independently gated escort.
        arr = {65611, 65620, 65624, 65899, 65900, 65901, 65902, 65904, 65905, 65954, 65956,
               65957, 65958, 65959, 65960, 65962, 65963, 65965, 66726, 66897, 66992, 70127}
        expected = [(i, r) for i, r in enumerate(chapters)
                    if r["id"] in arr or (r["v"] >= 2 and r["id"] not in older)]
        self.assertEqual((len(chapters), len(expected), len(chapters) - len(expected)), (1035, 724, 311))
        self.assertEqual(len({q["id"] for q in rows}), 724)
        self.assertEqual(sum(len(q["steps"]) for q in rows), 4066)
        exp = self.table(v.CLIENT + "/e27-level-cap/quest-exp-1-100.json")
        self.assertEqual(len(exp["scaledQuestXp"]), 100)
        items = {i["id"] for i in self.table(v.CLIENT + "/items/items.json")["rows"]}
        for q, (order, chapter) in zip(rows, expected, strict=True):
            qid = chapter["id"]
            self.assertEqual((q["id"], q["order"], q["level"]), (qid, order, chapter["level"]))
            self.assertCountEqual(q["previous"], chapter["prev"], qid)
            self.assertEqual(q["checks"], {66992: [66990, 66991], 70127: [65955]}.get(qid, []), qid)
            self.assertEqual(q["clears"], [59, 60, 61] if qid == 65899 else [], qid)
            seqs = [s["seq"] for s in q["steps"]]
            self.assertEqual((seqs[0], seqs[-1], seqs), (0, 255, sorted(set(seqs))), qid)
            pay = q["rewards"]
            if pay["block"]:
                self.assertEqual(q["steps"][-1]["op"], "blocked", qid)
            else:
                self.assertTrue(all(type(pay[k]) is int and pay[k] >= 0 for k in ("gil", "expFactor")), qid)
                for item in pay["items"] + pay["optional"]:
                    self.assertIn(item["id"], items, qid)
                    self.assertIs(type(item["hq"]), bool)
                    self.assertGreater(item["count"], 0)

    def test_batch_gates_for_flight_and_unbound_clips(self):
        rows, _ = self.batch_rows()
        by_id = {r["id"]: r for r in rows}
        # Existing FlightDocument validates the actual current/quest/area triples.
        # The MSQ batch may only expose the quest reward, never ground currents.
        routes = self.table(v.INTEGRATION + "/flight-progress/main.json")["routes"]
        flight = {r["quest"] for r in routes}
        self.assertEqual(len(flight), 34)
        self.assertLessEqual(flight, by_id.keys())
        self.assertEqual({q for q in flight if by_id[q]["rewards"]["block"]}, {67183, 67196})
        for qid in (67183, 67196):
            self.assertEqual(by_id[qid]["rewards"]["block"], "reward-unlocks")
        self.assertEqual(by_id[67133]["rewards"]["block"], "reward-otherReward")
        self.assertEqual({q for q in flight if by_id[q]["steps"][-1]["op"] == "blocked"},
                         {67144, 67183, 67196, 67202, 67204, 68035, 69179, 69189, 70424, 70431, 70480})
        for qid in (67184, 68501, 68608, 69601, 70441):
            self.assertEqual(by_id[qid]["steps"][-1],
                             {"seq": 255, "op": "blocked", "sites": [], "block": "unbound-clip"})
        self.assertEqual(sum(all(s["op"] != "blocked" for s in q["steps"]) for q in rows), 31)
        counts = {}
        for row in rows:
            for step in row["steps"]:
                counts[step["op"]] = counts.get(step["op"], 0) + 1
        self.assertEqual(counts, {"accept": 723, "talk": 900, "interact": 32, "complete": 576, "blocked": 1835})

    def test_batch_sites_match_pinned_npc_tables(self):
        rows, _ = self.batch_rows()
        by_zone = {}
        # Four non-interact stages legitimately use an event object. The
        # 68498 report remains blocked on its unimplemented emote reward.
        special = {(69312, 0): 2011087, (68607, 255): 2009475, (69991, 255): 2012429, (70070, 255): 2012837}
        seen = {}
        for q in rows:
            for stage in q["steps"]:
                seq, op = stage["seq"], stage["op"]
                where = (q["id"], seq)
                if op == "blocked":
                    self.assertTrue(stage["block"] and not stage["sites"], where)
                    continue
                self.assertEqual((len(stage["sites"]), stage["block"]), (1, ""), where)
                self.assertIn(op, ("accept",) if seq == 0 else ("complete",) if seq == 255 else ("talk", "interact"), where)
                site, = stage["sites"]
                expected = "eobj" if op == "interact" or where in special else "npc"
                if where in special:
                    seen[where] = site["actor"]
                self.assertEqual(site["kind"], expected, where)
                self.assertTrue(site["scenes"] and set(site["clips"]).issubset(site["scenes"]), where)
                self.assertIs(type(site["fade"]), bool)
                self.assertTrue(all(type(n) is int and n >= 0 for n in site["scenes"]), where)
                self.assertTrue(all(type(site[k]) is int and site[k] > 0 for k in ("territory", "actor", "instance")), where)
                by_zone.setdefault(site["territory"], []).append((where, site))
        self.assertEqual(seen, special)
        self.assertEqual(sorted(by_zone), list(v.MSQ_SITE_ZONES))
        for zone in v.MSQ_SITE_ZONES:
            doc = self.table(f"{v.CLIENT}/npcs/{zone}.json")
            self.assertEqual(doc["territory"], zone)
            points = {}
            for kind, rows, id_name in (("npc", doc["npcs"], "enpcBaseId"), ("eobj", doc["eobjs"], "eobjBaseId")):
                for row in rows:
                    key = kind, row[id_name], row["instanceId"]
                    points.setdefault(key, []).append(row["position"])
            for where, site in by_zone[zone]:
                key = site["kind"], site["actor"], site["instance"]
                self.assertEqual(len(points.get(key, [])), 1, (where, zone, key))
                self.assertEqual(len(site["position"]), 3)
                self.assertLess(math.dist(site["position"], points[key][0]), 0.01, (where, zone, key))

    def test_batch_terrain_catalog(self):
        catalog = self.table(v.MSQ_PACKS)
        self.assertEqual(catalog["schema"], 1)
        rows = catalog["packs"]
        self.assertEqual(len(rows), 51)
        zones = {r["territoryId"] for r in rows}
        self.assertEqual(len(zones), len(rows))
        self.assertLessEqual(zones, set(v.MSQ_SITE_ZONES))
        self.assertFalse(zones.intersection(r["territoryId"] for r in self.table(v.TERRAIN_PACKS)["packs"]))
        for source, expected in (("existing", v.MSQ_TERRAIN_EXISTING), ("expansion", v.MSQ_TERRAIN_EXPANSION)):
            self.assertEqual(sorted(r["territoryId"] for r in rows if r["cache"] == source), list(expected))
        for row in rows:
            self.assertRegex(row["bgName"], r"^[a-z0-9]+\Z")
            for key in ("marker", "collision"):
                self.assertRegex(row[key + "Sha256"], r"^[a-fA-F0-9]{64}\Z")
                self.assertGreater(row[key + "Bytes"], 0)
        self.assertEqual(self.host_digest(v.MSQ_PACKS),
                         "66063f20c9da8d1a1c2d9337c2b9ee0e0baaed6ca55137567b6f04a5e8d8b485")
        # These event areas have only explicitly reviewed arrival points. No
        # raw LVD_zone point or additional entrance is an admissible fallback.
        scoped = {
            1056: [9159691, 9206936, 9387141, 9404119],
            1089: [9328435, 9329917, 9387076, 9387083, 9387103, 9387105, 9387114, 9387120, 9391419],
            1119: [9563510, 9564169, 9723276, 9564147, 9564152, 9564162, 9564166],
        }
        self.assertEqual({r["territoryId"]: r["pops"] for r in rows if r["territoryId"] in scoped}, scoped)
        self.assertEqual(sum(len(set(r["pops"])) for r in rows), 421)
        additional = [r for r in rows if r["territoryId"] in v.MSQ_TERRAIN_ADDED]
        self.assertEqual({r["territoryId"]: r["bgName"] for r in additional}, {
            428: "r2e3", 737: "g3d2", 738: "g3e6", 786: "e3ee",
            918: "n4da", 1160: "m5e7", 1206: "y6e3", 1220: "x6fa"})
        self.assertTrue(all(not r["exits"] and r["pops"] and r["sites"] for r in additional))
        self.assertEqual(sum(len(set(r["pops"])) for r in additional), 18)
        self.assertEqual(sum(len(set(r["sites"])) for r in additional), 10)
        existing = self.table(v.TERRAIN_PACKS)["packs"]
        peers = catalog["peers"]
        self.assertCountEqual([r["territoryId"] for r in peers], [614, 622, 628, 815, 817, 819, 963])
        self.assertLessEqual({p["territoryId"] for p in peers}, {r["territoryId"] for r in existing})
        pops = {r["territoryId"]: set(r["pops"]) for r in existing + rows}
        links = {}
        for row in rows + peers:
            source = row["territoryId"]
            for exit_row in row["exits"]:
                key = source, exit_row["exit"]
                self.assertNotIn(key, links)
                self.assertIn(exit_row["pop"], pops[exit_row["destination"]])
                self.assertIn(exit_row["returnPop"], pops[source])
                links[key] = exit_row
        self.assertEqual(len(links), 24)
        for (source, gate), step in links.items():
            back = links[step["destination"], step["symmetricExit"]]
            self.assertEqual((back["destination"], back["symmetricExit"], back["pop"], back["returnPop"]),
                             (source, gate, step["returnPop"], step["pop"]))
        # The first 43 packs cover offers. The eight additions record
        # interactions reached via a known arrival rather than an exit.
        quests, _ = self.batch_rows()
        visits = {(s["territory"], s["instance"]) for q in quests for stage in q["steps"] for s in stage["sites"]}
        extra = {(r["territoryId"], pos) for r in additional for pos in r["sites"]}
        self.assertEqual(extra, {(z, i) for z, i in visits if z in v.MSQ_TERRAIN_ADDED})
        self.assertEqual(sum(s["territory"] in v.MSQ_TERRAIN_ADDED for q in quests
                             for stage in q["steps"] for s in stage["sites"]), 11)
        zones -= v.MSQ_TERRAIN_ADDED.keys()
        sites = {(r["territoryId"], pos) for r in rows if r["territoryId"] in zones for pos in r["sites"]}
        offers = [(q["id"], s["territory"], s["instance"]) for q in quests for s in q["steps"][0]["sites"]
                  if s["territory"] in zones]
        self.assertEqual((len(offers), len(sites)), (322, 309))
        self.assertEqual([(qid, z, i) for qid, z, i in offers if (z, i) not in sites], [(68023, 613, 6830086)])
        self.assertLessEqual(sites, {(z, i) for _, z, i in offers})
        self.assertFalse(any(p.startswith(("work/codex/cache/", "state/")) for p in v.FILES))

    def test_terrain_manifest(self):
        # Geometry is kept outside this profile. Check declared identities,
        # never traverse to data based on a path embedded in the manifest.
        catalog = self.table(v.TERRAIN_PACKS)
        self.assertEqual(self.host_digest(v.TERRAIN_PACKS),
                         "934c88439e996a4eaf73b888d2c4be5115234285ff77d17f54896df7739878ed")
        self.assertEqual(catalog["schema"], 1)
        rows = catalog["packs"]
        self.assertEqual(len(rows), 27)
        self.assertEqual(len({r["territoryId"] for r in rows}), len(rows))
        for entry in rows:
            self.assertGreater(entry["territoryId"], 0)
            self.assertRegex(entry["bgName"], r"^[a-z0-9]+\Z")
            for key in ("marker", "collision"):
                self.assertRegex(entry[key + "Sha256"], r"^[a-fA-F0-9]{64}\Z")
                self.assertGreater(entry[key + "Bytes"], 0)
        self.assertFalse(any(p.startswith("work/codex/cache/") for p in v.FILES))

    def test_field_trial_sources(self):
        field = ast.parse(self.read(f"{v.FRONT}/expansion_fields.py"))
        sources, = [n.value for n in field.body if isinstance(n, ast.Assign) and
                    isinstance(n.targets[0], ast.Name) and n.targets[0].id == "SOURCES"]
        by_trial = {key.id: ast.literal_eval(value) for key, value in zip(sources.keys, sources.values)}
        self.assertEqual(set(by_trial), {"SUPPLY", "PATROL"})
        self.assertNotIn(67120, {qid for _, qid in v.EXPANSION_TRIALS})
        base = f"{v.CLIENT}/quests/e28-xdef-hw-1"
        model = ast.parse(self.read(f"{v.FRONT}/field_model_lookup.py"))
        pins = {s.value for s in ast.walk(model) if isinstance(s, ast.Constant) and isinstance(s.value, str)}
        for qid, key in ((67121, "SUPPLY"), (67128, "PATROL")):
            self.assertEqual(by_trial[key],
                             (self.host_digest(f"{base}/{qid}.json", f"{base}/scenes/{qid}.json",
                                               f"data/story/msq/quests/{qid}.json"),
                              self.host_digest(f"data/story/scenes/{qid}.json")))
        for path in (v.ENEMY_BINDINGS, f"{base}/67121.json", f"{base}/67128.json",
                     f"{v.CLIENT}/e27-xter-hw/spawns/397.json", f"{v.CLIENT}/npcs/401.json"):
            self.assertIn(self.host_digest(path), pins, path)
        rows, = [ast.literal_eval(n.value) for n in model.body if isinstance(n, ast.Assign) and
                 isinstance(n.targets[0], ast.Name) and n.targets[0].id == "_ROWS"]
        self.assertEqual(rows[397, 4803, 3471], (67121, "OF_HW_SUPPLY_397", 841, 3, None))
        actors = self.table(f"{v.CLIENT}/npcs/401.json")["npcs"]
        for base_id, name, gear_id in ((4380, 3896, 934), (4381, 3895, 935), (4382, 3897, 936)):
            self.assertEqual(rows[401, base_id, name], (67128, "OF_HW_PATROL_401", 1101, 2, gear_id))
            appearances = [n["appearance"] for n in actors
                           if (n.get("appearance") or {}).get("equipmentSource") == f"NpcEquip/{gear_id}"]
            self.assertEqual(len({(a["main"], a["off"], tuple(a["gear10"])) for a in appearances}), 1)
            self.assertTrue(all(a["complete"] and a["modelCharaId"] == 1101 and len(a["gear10"]) == 10
                                and a["main"] and any(a["gear10"]) for a in appearances))
        main = self.table("data/territories/served-index.json")["territories"]
        for zone, bg in ((397, "r2f1"), (401, "a2f1")):
            self.assertEqual((main[bg]["territoryId"], main[bg]["served"]), (zone, "field"))
            self.assertIn(f"{v.CLIENT}/spawns/{zone}.json", v.ABSENT)

    def test_supply_397(self):
        source = f"{v.CLIENT}/e27-xter-hw/spawns/397.json"
        # The server hashes the raw (CRLF) file while the Python projection
        # above normalizes newlines. Both checks must pass on the same bytes.
        raw = self.read(source)
        self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()),
                         (667311, "c8d7b971882a97cd011291844c5146c04dc65cad3d092fe6c27ab1db502a8471"))
        area = json.loads(raw, object_pairs_hook=v.unique)
        group, = [g for g in area["ambient"] if g["groupKey"] == "397.ambient.3471.4803"]
        self.assertEqual((area["territory"]["territoryType"], group["bnpcBase"]["value"],
                          group["bnpcName"]["id"]["value"], group["count"]), (397, 4803, 3471, 14))
        self.assertEqual([(p["instanceId"], p["level"], p["layer"]) for p in group["points"]],
                         [(2039700483 + i, 50, "mappy-cluster") for i in range(14)])
        route, = [q for q in self.table(f"{v.INTEGRATION}/expansion-quest/plans.json")["quests"]
                  if q["questId"] == 67121]
        self.assertEqual(route["previous"], [67120])
        goal, = [s for s in route["steps"] if s["seq"] == 2]
        self.assertEqual([goal[k] for k in ("op", "territory", "nameId", "base", "quantity", "item")],
                         ["field-kill", 397, 3471, 4803, 3, 2001572])
        self.assertEqual(route["steps"][-1]["scenes"], [5, 6])
        enemy, = self.table(v.ENEMY_BINDINGS)["quests"]["67121"]["enemies"].values()
        self.assertEqual((enemy["bnpcBaseId"], enemy["identityEvidence"]["modelCharaId"]), (4803, 841))
        self.assertIsNone(enemy.get("layoutInstanceId"))

    def test_patrol_401(self):
        path = f"{v.INTEGRATION}/expansion-sites/sites.json"
        self.assertEqual(self.host_digest(path), "78332c563006fe6e5bdb9252c4fb6a9cffc113c3a490b76df9dc052254eb42e9")
        patrol, = [q for q in self.table(path)["quests"] if q["quest"] == 67128]
        self.assertEqual((patrol["territory"], patrol["seq"], patrol["required"]), (401, 2, 3))
        self.assertEqual([(s["object"], s["instance"], s["scene"], len(s["enemies"])) for s in patrol["sites"]],
                         [(2005409, 5857517, 5, 2), (2005410, 5857520, 11, 2), (2005411, 5857522, 17, 0)])
        route, = [q for q in self.table(f"{v.INTEGRATION}/expansion-quest/plans.json")["quests"]
                  if q["questId"] == 67128]
        self.assertEqual(route["previous"], [67127])
        interactions = [s for s in route["steps"] if s["seq"] == 2]
        objects = self.table(f"{v.CLIENT}/npcs/401.json")["eobjs"]
        layout = self.table(f"{v.CLIENT}/e27-xter-hw/spawns/401.json")["separate"]["levelSheet"]
        bindings = self.table(v.ENEMY_BINDINGS)["quests"]["67128"]["enemies"].values()
        self.assertCountEqual([(e["layoutInstanceId"], e["bnpcBaseId"]) for e in bindings],
                              [(5857532, 4381), (5857533, 4382), (5857535, 4380), (5857536, 4382)])
        for step, site in zip(interactions, patrol["sites"], strict=True):
            self.assertEqual((step["op"], step["eobj"], step["instance"], step["scenes"]),
                             ("interact-eobj", site["object"], site["instance"], [site["scene"]]))
            obj, = [o for o in objects if o["instanceId"] == site["instance"]]
            self.assertEqual((obj["eobjBaseId"], obj["position"]), (site["object"], site["position"]))
            self.assertLess(math.dist(step["position"], obj["position"]), 0.002)
            for enemy in site["enemies"]:
                row, = [r for r in layout if r["levelRowId"] == enemy["instance"]]
                self.assertEqual((row["bnpcBase"]["value"], row["position"], row["yaw"]),
                                 (enemy["base"], enemy["position"], enemy["yaw"]))
                binding, = [e for e in bindings if e["layoutInstanceId"] == enemy["instance"]]
                self.assertEqual((binding["bnpcBaseId"], binding["identityEvidence"]["modelCharaId"]),
                                 (enemy["base"], enemy["model"]))
                self.assertIsNone(binding["bnpcNameId"])  # candidate name only

    def test_mist_ferry_and_separate_walking_entrance(self):
        warps = self.table(f"{v.CLIENT}/travel/warps.json")["warps"]
        warp, = [w for w in warps if w["warpRow"] == 131160]
        holder, = warp["holders"]
        placement, = holder["placements"]
        self.assertEqual((warp["popRange"], warp["destTerritory"], holder["requiredQuests"], holder["gil"]),
                         (4664433, 339, [66750], 0))
        self.assertEqual((holder["territory"], holder["sourceId"], placement["instanceId"]), (129, 1000868, 2470161))
        npc, = [n for n in self.table(f"{v.CLIENT}/npcs/129.json")["npcs"] if n["instanceId"] == placement["instanceId"]]
        self.assertEqual(npc["enpcBaseId"], holder["sourceId"])
        self.assertLess(math.dist(npc["position"], placement["position"]), 0.002)
        self.assertIn(("Warp", warp["warpRow"]), [(h["kind"], h["handlerId"]) for h in npc["handlers"]])
        quest = self.table(f"{v.CLIENT}/quests/e27-side-lanoscea/66750.json")
        self.assertEqual((quest["questId"], quest["e27SideLanoscea"]["hub"]["territoryId"]), (66750, 135))
        for tid, bg, instances in ((135, "s1f2", [3882427, 4505904]), (339, "s1h1", [4575561])):
            layout = self.table(f"{v.CLIENT}/npcs/{tid}.json")
            self.assertEqual((layout["territory"], layout["bg"]), (tid, bg))
            self.assertCountEqual([n["instanceId"] for n in layout["npcs"]
                                   if any(h.get("questId") == 66750 for h in n["handlers"])], instances)
        lines = self.table(f"{v.CLIENT}/travel/zone-lines.json")["zoneLines"]
        pairs = [x for x in lines if {x["territory"], x["destTerritory"]} == {135, 339}]
        self.assertTrue(all(x["paired"] for x in pairs))
        self.assertCountEqual([(x["territory"], x["exitInstanceId"], x["destInstanceId"]) for x in pairs],
                              [(135, 4387469, 4323020), (339, 4323017, 4374794), (339, 6066195, 4374794)])
        walk, = [x for x in pairs if x["territory"] == 135]
        self.assertEqual(walk["returnInstanceId"], 4374794)
        self.assertNotEqual(walk["destInstanceId"], warp["popRange"])

    def test_interaction_trials(self):
        routes = self.table(f"{v.INTEGRATION}/expansion-quest/plans.json")["quests"]
        cases = {
            67122: (397, "hand-over", [(1011903, 5789834)],
                    "d019f9335735cd2b19426ed2cb181bb01bf398ae8985d5e00727a38572c54353",
                    "fcd04cf0a4a4328baca1167c548c69dd45415a9825762462f6c78d04df1eec57"),
            67129: (401, "emote", [(1013498, 5885258), (1012359, 5857497), (1012360, 5857501)],
                    "2f024e2e9ecaed490cfaece7b59f6b639e966847dedc6cc6f9131616c15e83b0",
                    "cdaab3b6e646570db89c5a35bf114e45e436cbf698b3e6eec5f9c5637f454d05"),
        }
        base = f"{v.CLIENT}/quests/e28-xdef-hw-1"
        for qid, (zone, op, targets, digest, native) in cases.items():
            plan, = [q for q in routes if q["questId"] == qid]
            self.assertEqual(self.host_digest(f"{base}/{qid}.json", f"{base}/scenes/{qid}.json",
                                              f"data/story/msq/quests/{qid}.json"), digest)
            self.assertEqual(self.host_digest(f"data/story/scenes/{qid}.json"), native)
            self.assertEqual((plan["level"], plan["previous"], plan["capabilities"]), (50, [qid - 1], [op]))
            self.assertEqual([(s["npc"], s["instance"]) for s in plan["steps"] if s["seq"] == 1], targets)
            actors = self.table(f"{v.CLIENT}/npcs/{zone}.json")["npcs"]
            for step in plan["steps"]:
                self.assertEqual(step["territory"], zone)
                actor, = [a for a in actors if a["instanceId"] == step["instance"]]
                self.assertEqual(actor["enpcBaseId"], step["npc"])
                self.assertLess(math.dist(actor["position"], step["position"]), 0.02)
                self.assertIn(qid, [h.get("questId") for h in actor["handlers"]])
                if step["seq"] == 1:
                    self.assertEqual((step["op"], step["scenes"]), (op, [2, 3] if qid == 67122 else []))
        transfer, = self.table(f"{base}/67122.json")["items"]["trade"]
        item, = transfer["items"]
        self.assertEqual((transfer["sequence"], transfer["scenes"], item["eventItemId"]), (1, [2], 2001573))
        emote, = self.table(f"{base}/67129.json")["steps"][1]["emotes"]
        self.assertEqual((emote["status"], emote["emoteRows"]), ("bound", [30]))
        self.assertEqual([t["enpcBaseId"] for t in emote["targets"]], [t[0] for t in cases[67129][2]])
        action = self.table(f"{v.CLIENT}/e27-sys-emotes/emotes.json")["emotes"]["30"]
        self.assertEqual((emote["name"], action["unlockLink"]), (action["name"], 0))

    def test_terrain_398_static_identity(self):
        main = self.table("data/territories/served-index.json")["territories"]
        pack = self.table(f"{v.CLIENT}/e27-xter-hw/served-expected.json")
        self.assertEqual(pack["schema"], "e27-xter-hw-served-expected/1")
        self.assertEqual((main["r2f1"]["territoryId"], main["r2f1"]["served"]), (397, "field"))
        old, new = main["d2f1"], pack["territories"]["d2f1"]
        for row in (old, new):
            self.assertEqual((row["territoryId"], row["intendedUse"], row["city"], row["bgPath"]),
                             (398, 1, None, "ex1/02_dra_d2/fld/d2f1"))
        self.assertIsNone(old["served"])
        self.assertEqual(old["placeName"], new["placeName"])
        self.assertEqual((new["served"], new["collision"], new["markers"]), ("field", True, True))
        for zone in (397, 398):
            self.assertIn(f"{v.CLIENT}/spawns/{zone}.json", v.ABSENT)
        # No check of physical cache files or in-game landing is made here.

    def test_67149_route(self):
        plans = f"{v.INTEGRATION}/expansion-quest/plans.json"
        base = f"{v.CLIENT}/quests/e28-xdef-hw-1"
        self.assertEqual(self.host_digest(f"{base}/67149.json", f"{base}/scenes/67149.json",
                                          "data/story/msq/quests/67149.json"),
                         "91d27a43241d5f4a9dce9143967154a30a408c97c7bb6e341e1c11d948ae3500")
        self.assertEqual(self.host_digest("data/story/scenes/67149.json"),
                         "8d15dc221bcc86e75aa3ae1aaed13e13e6aeeb9a97fb4e1249114ccef06ca1f0")
        plan, = [q for q in self.table(plans)["quests"] if q["questId"] == 67149]
        self.assertEqual((plan["level"], plan["previous"]), (52, [67148]))
        self.assertEqual(plan["optionalItems"], [10983, 11007, 11031, 11055, 11079])
        self.assertEqual([(s["seq"], s["op"], s["territory"], s["instance"], s["scenes"]) for s in plan["steps"]],
                         [(0, "accept", 398, 5856606, [0, 1]), (1, "talk", 398, 5864394, [4]),
                          (255, "complete", 398, 5802613, [8])])
        npcs = self.table(f"{v.CLIENT}/npcs/398.json")
        self.assertEqual(npcs["territory"], 398)
        for step, role in zip(plan["steps"], ("issuer", "involved", "target")):
            npc, = [n for n in npcs["npcs"] if n["instanceId"] == step["instance"]]
            self.assertEqual(npc["enpcBaseId"], step["npc"])
            self.assertEqual((npc["levelRow"]["row"], npc["levelRow"]["territory"]), (step["instance"], 398))
            self.assertLess(math.dist(npc["position"], step["position"]), 0.02)
            link, = [h for h in npc["handlers"] if h.get("questId") == 67149]
            self.assertEqual((link["kind"], link["handlerId"], link["role"], link["level"]), ("Quest", 67149, role, 52))
            layer = npc["spawn"]
            self.assertTrue(layer["policy"] == "standing" or
                            layer["policy"] == "quest-gated" and 67149 in layer["questIds"])
        selector = ast.parse(self.read(f"{v.FRONT}/expansion_quests.py"))
        literals = {n.value for n in ast.walk(selector) if isinstance(n, ast.Constant)}
        self.assertTrue({"OF_EXPANSION_QUEST_TRIAL", "OF_SCENES_NEW", "OF_E27_EXPANSION_NPCS",
                         "OF_E27_HW_398", 67149} <= literals)

    def test_duty_item_sync_inputs(self):
        for key in ("items/items", "items/stat-caps", "level-health", "thm-progression",
                    "trait-damage", "items/starter-and-progression", "e27-level-cap/duty-sync"):
            self.assertIn(f"{v.CLIENT}/{key}.json", v.FILES)
        sync = self.table(f"{v.CLIENT}/e27-level-cap/duty-sync.json")["duties"]
        limits = {row["cfc"]: (row["itemLevelRequired"], row["itemLevelSync"]) for row in sync}
        for cfc in (15, 16, 830):
            self.assertEqual(limits[cfc], (42, 60))
            self.assertIn(f"{v.CLIENT}/duties/cfc-{cfc}.json", v.FILES)
        self.assertEqual(limits[6], (0, 0))
        caps = self.table(f"{v.CLIENT}/items/stat-caps.json")
        self.assertEqual((len(caps["itemLevel"]), len(caps["percent"])), (130, 12))
        self.assertTrue(all(str(param) in caps["itemLevel"]["60"] for param in (1, 2, 3, 4, 5, 6)))

    def test_double_cutscene_uses_single_scene(self):
        rows = self.table(f"{v.INTEGRATION}/expansion-quest/plans.json")["quests"]
        quest, = [q for q in rows if q["questId"] == 67778]
        step, = [s for s in quest["steps"] if s["seq"] == 2]
        self.assertEqual((step["scenes"], step["cutscenes"]), ([4], [4]))
        scenes = self.table("data/story/scenes/67778.json")["scenes"]
        scene, = [s for s in scenes if s["scene"] == 4]
        self.assertEqual([s["cutsceneIds"] for s in scene["steps"] if s["kind"] == "cutscene"],
                         [[1171], [1172]])

    def test_artisan_inputs(self):
        plan = self.table(f"{v.INTEGRATION}/artisan-front/plans.json")
        self.assertEqual(plan["schema"], 1)
        self.assertCountEqual([q["questId"] for q in plan["quests"]], v.ARTISAN_INTROS)
        rows = {q["questId"]: q for q in plan["quests"]}
        self.assertEqual(sum(len(row["steps"]) for row in rows.values()), 33)
        stage = self.table(f"{v.CLIENT}/systems/doh-stage1/stage1.json")
        intros = {q["quest"]: q for q in stage["quests"] if q["kind"] in ("guild-join", "talk")}
        self.assertEqual(set(rows), set(intros))
        for qid in v.ARTISAN_INTROS:
            row = rows[qid]
            story = self.table(f"data/story/scenes/{qid}.json")
            self.assertEqual((story["questId"], story["nativeId"]), (qid, row["nativeId"]))
            self.assertEqual(self.digest(story), row["sceneHash"], qid)
            self.assertEqual(self.digest(intros[qid]), row["stageHash"], qid)
            for step in row["steps"]:
                self.assertIn(f"{v.CLIENT}/npcs/{step['territory']}.json", v.FILES)

    def test_artisan_handins(self):
        raw = self.read(f"{v.INTEGRATION}/artisan-front/handin-plans.json")
        normalized = raw.removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n")
        self.assertEqual(hashlib.sha256(normalized).hexdigest(),
                         "e113d852c0e9e9867ca942ef19659be11a695d00dba6d2516e2db66df821a326")
        plan = json.loads(normalized, object_pairs_hook=v.unique)
        self.assertEqual(plan["schema"], 1)
        self.assertEqual(tuple(r["questId"] for r in plan["quests"]), v.ARTISAN_HANDINS)
        stage = self.table(f"{v.CLIENT}/systems/doh-stage1/stage1.json")
        exchanges = [q for q in stage["quests"] if q["kind"] == "item-hand-over" and q["quest"] != 66149]
        self.assertEqual(tuple(q["quest"] for q in exchanges), v.ARTISAN_HANDINS)
        wanted = set()
        for qid, row, source in zip(v.ARTISAN_HANDINS, plan["quests"], exchanges):
            story = self.table(f"data/story/scenes/{qid}.json")
            self.assertEqual((story["questId"], story["nativeId"]), (qid, row["nativeId"]))
            self.assertEqual(self.digest(story), row["sceneHash"], qid)
            self.assertEqual(self.digest(source), row["stageHash"], qid)
            self.assertIn(row["tradeKind"], ("direct", "slots-1", "slots-3"))
            self.assertEqual([s["op"] for s in row["steps"]], ["artisan-offer", "artisan-select"])
            for step in row["steps"]:
                self.assertIn(f"{v.CLIENT}/npcs/{step['territory']}.json", v.FILES)
            wanted.add(source["requirements"][0]["item"])
            for key in ("items", "optionalItems"):
                wanted.update(item["itemId"] for item in source["reward"][key])
        props = sorted((item["id"], item["stack"], item.get("canHq", False), item.get("slots", []))
                       for item in self.table(f"{v.CLIENT}/items/items.json")["rows"] if item["id"] in wanted)
        self.assertEqual(len(props), len(wanted))
        self.assertEqual(self.digest(props), "3aa686b7d2432b15db8254a49a07bd735b0d53db7d00fe1ac1bf56ad5be46221")

    def test_optional_jobs(self):
        expected = {
            "DRK": (32, 41), "MCH": (31, 40), "AST": (33, 47), "SGE": (40, 32), "VPR": (41, 44),
            "SGE-B": (40, 39), "VPR-B": (41, 44), "SAM": (34, 39), "GNB": (37, 43), "RPR": (39, 45),
            "DNC": (38, 46), "PCT": (42, 42),
        }
        self.assertEqual(set(v.OPTIONAL_JOBS), set(expected))
        for code, stems in v.OPTIONAL_JOBS.items():
            job = code.removesuffix("-B")
            self.assertEqual(len(stems), 5)
            for stem in stems:
                self.assertEqual(v.FILES[f"{v.JOBS}/e28-kits/{job}/{stem}.json"], "optional-jobs")
            catalog = self.table(f"{v.JOBS}/e28-kits/{job}/{stems[0]}.json")
            entry, = catalog["jobs"]
            self.assertEqual(entry["id"], job)
            self.assertEqual((entry["sourceClassJobId"], len(catalog["abilities"])), expected[code])
            self.assertIn(f"{v.JOBS}/generated/{job.lower()}/actions.json", v.FILES)
        self.assertEqual(v.OPTIONAL_JOBS["VPR-B"][1:], v.OPTIONAL_JOBS["VPR"][1:])
        self.assertNotEqual(v.OPTIONAL_JOBS["VPR-B"][0], v.OPTIONAL_JOBS["VPR"][0])
        self.assertEqual(sum(group == "optional-jobs" for group in v.FILES.values()), 57)
        self.assertIn(f"{v.JOBS}/job-quests.json", v.FILES)
        self.assertIn(f"{v.JOBS}/pugilist-starter.json", v.FILES)
        role = self.table(f"{v.JOBS}/role-actions/catalog-extension.json")
        self.assertEqual((len(role["abilities"]), len(role["grants"])), (8, 14))

    def test_saucer_inputs(self):
        cards = self.table("tools/gold_saucer/catalog.json")
        self.assertEqual([len(cards[k]) for k in ("cards", "rules", "games")], [449, 16, 19])
        table = self.table(f"{v.CLIENT}/items/quest-rewards.json")
        starter, = [row for row in table["quests"] if row["quest"] == 65973]
        self.assertEqual((starter["issuerEnpc"], starter["options"]), (1011060, []))
        self.assertEqual([r["item"] - 9771 for r in starter["fixed"]], [1, 3, 6, 7, 10])
        for zone, instance, npc, handler in [(144, 5581206, 1011060, 2293771), (401, 5814139, 1012060, 2293801)]:
            layout = self.table(f"{v.CLIENT}/npcs/{zone}.json")
            self.assertEqual(layout["territory"], zone)
            desk, = [e for e in layout["npcs"] if e["instanceId"] == instance]
            self.assertEqual(desk["enpcBaseId"], npc)
            self.assertIn(handler, [h["handlerId"] for h in desk["handlers"] if h["kind"] == "TripleTriad"])
        challenge = self.table("work/codex/systems/gold-saucer/round25-challenge/verified.json")
        main = self.table(v.ARCADE_POINTS)
        self.assertEqual(self.host_digest(v.ARCADE_POINTS),
                         "d612d04d7d007bab74a3b5a89956505023fd569f6d85b636e4aa05934211b6d7")
        stations = main["catalog"]["machines"]
        self.assertEqual(len(stations), 4)
        main_ids = [(row["object"], place) for row in stations.values() for place in row["placements"]]
        self.assertEqual(len(set(main_ids)), 8)
        # The same document also has a non-machine NPC on a different layer.
        self.assertCountEqual(main_ids, [(p["object"], p["instance"]) for p in main["points"]
                                        if p["kind"] == 45 and p["file"] == "planmap"
                                        and p["layer"] == 105800 and p["include"] == 97642])
        machines, points = challenge["machines"], challenge["points"]
        self.assertEqual((len(machines), len(points)), (2, 4))
        self.assertCountEqual(
            [(row["object"], placement, 388) for row in machines.values() for placement in row["placements"]],
            [(p["object"], p["placement"], p["zone"]) for p in points],
        )

    def test_saucer_route_dependencies(self):
        doc = self.table(v.SAUCER_ROUTES)
        front = ast.parse(self.read(f"{v.FRONT}/event_flow.py"))
        desks_fn, = [n for n in front.body if isinstance(n, ast.FunctionDef) and n.name == "_saucer_desks"]
        self.assertIn(self.host_digest(v.SAUCER_ROUTES),
                      {n.value for n in ast.walk(desks_fn) if isinstance(n, ast.Constant)})
        self.assertCountEqual([r["row"] for r in doc["routes"]], range(131177, 131185))
        # Read only our fixed zone list. The return keeper supplements the
        # existing 388 table. A new native keeper would need revalidation.
        desks = {z: self.table(f"{v.CLIENT}/npcs/{z}.json")["npcs"] for z in (128, 130, 132, 144, 388)}
        desks[388].append(doc["keeper"])
        self.assertTrue({144, 388} <= {r["territoryId"] for r in self.table(v.TERRAIN_PACKS)["packs"]})
        warps = self.table(f"{v.CLIENT}/travel/warps.json")["warps"]
        pairs = {(r["territory"], r["dest"]) for r in doc["routes"]}
        self.assertEqual(len(pairs), 8)
        self.assertEqual(pairs, {(dest, source) for source, dest in pairs})
        for route in doc["routes"]:
            npc, = [n for n in desks[route["territory"]] if n["instanceId"] == route["instance"]]
            self.assertEqual((npc["enpcBaseId"], npc["position"]), (route["base"], route["position"]))
            handler, = [h for h in npc["handlers"] if h["kind"] == "Warp" and h["handlerId"] == route["row"]]
            self.assertEqual(handler["condition"], dict(row=route["condition"], gil=route["fee"],
                                                        requiredQuests=route["required"], classLevel=0))
            warp, = [w for w in warps if w["warpRow"] == route["row"]]
            self.assertEqual((warp["destTerritory"], warp["popRange"], warp["warpCondition"]),
                             (route["dest"], route["pop"], route["condition"]))

    def test_three_optional_entry_bindings(self):
        # The three entries reuse the parent job/reward catalogs in all profiles.
        quests = self.table(f"{v.JOBS}/job-quests.json")
        rewards = self.table(f"{v.JOBS}/quest-rewards.json")["questRewards"]
        for job, previous, quest, weapon, stone in (
                ("MCH", 67645, 67232, 10462, 8574), ("DRK", 67646, 67589, 10400, 8839),
                ("AST", 67659, 67548, 10524, 8840)):
            row, = [r for r in quests["jobQuests"] if r["questId"] == quest]
            entry, = [r for r in quests["jobQuestIndex"] if r["questId"] == quest]
            payment, = [r for r in rewards if r["questId"] == quest]
            self.assertEqual((row["targetJobId"], row["requiredLevel"], row["requiredClassQuestId"]),
                             (job, 50, previous))
            self.assertEqual((entry["jobId"], entry["startingLevel"], entry["soulCrystalItemId"]),
                             (job, 30, stone))
            for item in (f"item.{weapon}", f"soul.{stone}"):
                self.assertEqual([r["quantity"] for r in payment["fixed"] if r["itemKey"] == item], [1])

    def test_chapter_index_and_coast_boundary(self):
        path = f"{v.INTEGRATION}/chapters/index.json"
        self.assertEqual(self.host_digest(path),
                         "321889142aee52203b5f59298eeb2e026b0064b13c7bf9789f3298373602dddc")
        chapter = self.table(path)
        rows = chapter["rows"]
        self.assertEqual((chapter["schema"], chapter["sources"]), (1, 129))
        self.assertRegex(chapter["digest"], "^[0-9a-f]{64}$")
        self.assertEqual(len({r["id"] for r in rows}), 1035)
        self.assertEqual([sum(r["v"] == i for r in rows) for i in range(7)], [218, 80, 138, 162, 157, 155, 125])
        chain = self.table(v.CHAIN)["quests"]
        self.assertEqual([r["id"] for r in rows], [q["id"] for q in chain])
        self.assertEqual((rows[143]["id"], rows[144]["id"]), (66346, 66347))
        self.assertCountEqual([r["id"] for r in rows[:144]], (*v.ARR_TRIALS, *v.COAST_TRIALS, *v.COAST_BASE))
        self.assertEqual(sum(len(r["duties"]) for r in rows), 99)
        self.assertEqual(sum(len(r["linked"]) for r in rows), 95)
        self.assertEqual(sum(bool(r["linked"]) for r in rows), 81)
        self.assertEqual(sum(len(r["linked"]) for r in rows if r["v"] < 2), 23)
        self.assertTrue(all(set(r["linked"]) <= set(r["duties"]) for r in rows))
        seen = set()
        for row in rows:
            self.assertTrue(set(row["prev"]) <= seen)
            self.assertIn(row["issuer"], row["zones"])
            seen.add(row["id"])
        for qid, level, territory in ((67149, 52, 398), (67121, 50, 397), (67122, 50, 397),
                                      (67128, 50, 401), (67129, 50, 401)):
            route, = [r for r in rows if r["id"] == qid]
            self.assertEqual((route["level"], route["issuer"], route["zones"], route["prev"]),
                             (level, territory, [territory], [qid - 1]))
        self.assertEqual(sum(bool(r["battles"]) for r in rows), 85)

    def test_systems_flight_and_trade_switches(self):
        # Read only the literal switch list. Do not apply it to this process.
        tree = ast.parse(self.read(f"{v.FRONT}/local_services.py"))
        assignment, = [n.value for n in tree.body if isinstance(n, ast.Assign)
                       and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "SYSTEMS"]
        words, = [node.value.split() for node in ast.walk(assignment) if isinstance(node, ast.Constant)
                  and isinstance(node.value, str) and "QUEST_REPORT_TRADE" in node.value]
        self.assertEqual(len(words), len(set(words)))
        self.assertTrue({"QUEST_ALLOW_HANDOVER", "QUEST_REPORT_TRADE", "QUEST_ITEM_RECEIPTS",
                         "SCENES_NEW", "QUEST_VARS", "FLIGHT_PROGRESS"} <= set(words))
        queries = ast.parse(self.read(f"{v.FRONT}/service_queries.py"))
        flight, = [n for node in ast.walk(queries) if isinstance(node, ast.Dict)
                   for k, n in zip(node.keys, node.values) if isinstance(k, ast.Constant) and k.value == "flight"]
        self.assertIsInstance(flight, ast.Call)
        self.assertEqual([ast.literal_eval(a) for a in flight.args],
                         ["flight-op", "status", "flight-result", ("OF_FLIGHT_PROGRESS",)])

    def test_systems_event_item_receipts(self):
        for name in ("scene_flow", "event_flow", "trade_multi"):
            self.assertEqual(v.FILES[f"{v.FRONT}/{name}.py"], "bridge")
        self.assertIn(f"{v.CLIENT}/quests/trade-multi.json", v.FILES)
        definitions = self.table(f"{v.CLIENT}/quests/playable.json")["quests"]
        variables = self.table(f"{v.CLIENT}/quests/quest-vars.json")["quests"]
        cases = {
            65839: [(1, 1001455, 2000199, "UI8BH"), (255, 1001541, 2000238, "UI8BL")],
            65916: [(1, 1001280, 2000186, "UI8BH"), (2, 1000483, 2000187, "UI8BL"),
                    (255, 1000741, 2000188, "UI8CH")],
            65982: [(255, 1000100, 2000240, "UI8BH")],
            65864: [(255, 1002061, 2000368, "UI8BH")],
            66225: [(255, 1000972, 2000520, "UI8BH")],
        }
        for qid, checks in cases.items():
            scene = self.table(f"{v.CLIENT}/quests/scenes/{qid}.json")
            quest, = [row for row in definitions if row["questId"] == qid]
            var, = [row for row in variables if row["questId"] == qid]
            self.assertEqual((scene["nativeId"], var["nativeId"]), (quest["nativeId"], quest["nativeId"]))
            for seq, npc, item, counter in checks:
                step, = [s for s in var["seqs"] if s["seq"] == seq]
                self.assertEqual([(t["eventItemId"], t["var"]) for t in step["items"] if t["seed"] == 1],
                                 [(item, counter)])
                self.assertIn((seq, npc), [(r["sequence"], r["actor"]["id"]) for r in scene["interactions"]])
                if qid in (65864, 66225):
                    # QuestHost accepts duplicate descriptors here, but the
                    # active event counter proves a single transferred item.
                    report, = [r for r in scene["interactions"] if r["sequence"] == seq]
                    self.assertTrue(report["handsOverItems"])
                    self.assertEqual([t["eventItemId"] for t in report["tradeItems"]], [item, item])
                    self.assertTrue(all(t.get("count", 1) == 1 for t in report["tradeItems"]))
                    self.assertEqual([s["role"] for s in report["scenes"]], ["item-hand-over", "reward"])
                self.assertIn((seq, item, counter), [(s["sequence"], i["eventItemId"], i["var"])
                             for s in scene["eventItemVars"] for i in s["items"]])

    def test_flight_progress_sources(self):
        # Match FlightDocument: normalize CRLF only. The release digest still
        # uses the original, unmodified bytes of each input.
        def checked(name, digest):
            data = self.read(name)
            self.assertLessEqual(len(data), 131072)
            normalized = data.decode("utf-8").replace("\r\n", "\n")
            self.assertEqual(hashlib.sha256(normalized.encode("utf-8")).hexdigest(), digest)
            return json.loads(normalized, object_pairs_hook=v.unique)

        index = checked(f"{v.INTEGRATION}/flight-progress/main.json",
                        "0a944a515fc4c8f641eebe3c0f63b6237b57f88d6f0e39fb10eeb869ff6e63e3")
        sheet = checked(f"{v.CLIENT}/travel/flight.json", index["sourceSha256"])
        self.assertEqual((index["schema"], sheet["kind"], sheet["schema"]), ("flight-progress/1", "flight-unlock", 1))
        self.assertEqual(sheet["arrFlight"]["sharedCompFlgSet"], 19)
        self.assertEqual(len(sheet["compFlgSets"]), 31)
        routes = {row["quest"]: row for row in index["routes"]}
        self.assertEqual((len(routes), len(index["routes"])), (34, 34))
        self.assertEqual([sum(r["exVersion"] == ex for r in routes.values()) for ex in range(1, 6)], [10, 6, 6, 6, 6])
        main = {r["id"] for r in self.table(v.CHAIN)["quests"]}
        self.assertLessEqual(set(routes), main)
        areas, currents, quests = set(), set(), set()
        field_count = 0
        for group in sheet["compFlgSets"]:
            ex, zone, gid = group["exVersion"], group["territory"], group["compFlgSetRow"]
            self.assertEqual(ex == 0, gid == 19)
            if ex == 0:
                continue
            self.assertNotIn(zone, areas)
            areas.add(zone)
            story = []
            for current in group["currents"]:
                key, quest = current["aetherCurrentRow"], current["quest"]
                self.assertNotIn(key, currents)
                currents.add(key)
                if quest == 0:
                    field_count += 1
                    continue
                self.assertNotIn(quest, quests)
                quests.add(quest)
                if quest in main:
                    self.assertEqual(routes.pop(quest), dict(exVersion=ex, territory=zone, compFlgSetRow=gid,
                                                            aetherCurrentRow=key, quest=quest))
                    story.append(quest)
            self.assertTrue(story)
        self.assertEqual(routes, {})
        self.assertEqual((len(areas), len(currents), len(quests - main), field_count), (30, 302, 116, 152))

    def test_continuation_inputs_without_executing_profiles(self):
        # Only compare literals with the closed inventory. Never use a value
        # extracted from a module or JSON to select a file to open.
        tree = ast.parse(self.read(v.CONTINUATION))
        keys = {"CITIES", "STEPS", "_DUTIES", "_BATTLES", "_CITY_DEFAULTS", "_DEFAULTS", "_CITY_ORDINARY",
                "_SCENE_FALLBACK", "_CITY_BATTLES", "_SPECIAL"}
        values = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                  and isinstance(n.targets[0], ast.Name) and n.targets[0].id in keys}
        self.assertEqual(set(values), keys)
        steps, cities = values["STEPS"], values["CITIES"]
        self.assertEqual(len({(city, stage) for city in cities for stage, *_ in steps}), 30)
        self.assertEqual(steps[-1][:2], ("coast", (66346,)))
        self.assertEqual(tuple(q for _, _, ids, _ in steps for q in ids), v.COAST_TRIALS)
        self.assertEqual(values["_SCENE_FALLBACK"], set(v.COAST_FALLBACK))
        self.assertEqual(set().union(*values["_CITY_DEFAULTS"].values(), *values["_DEFAULTS"].values()),
                         set(v.COAST_BASE))
        self.assertIn("OF_JOB_EVENT_TRIAL", {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)})
        for name in values["_SPECIAL"].values():
            self.assertIn(f"{v.CLIENT}/{name}", v.FILES)
        for _, cfc, zone in values["_DUTIES"]:
            self.assertIn((cfc, zone), v.COAST_DUTIES)
        for qb in (44, *set().union(*values["_CITY_BATTLES"].values()), *(qb for _, qb in values["_BATTLES"])):
            self.assertIn(f"{v.CLIENT}/quest-battles/instance-qb{qb}.json", v.FILES)
        for q in (*v.COAST_BASE, *v.COAST_TRIALS, *v.ARR_TRIALS):
            self.assertIn(f"{v.CLIENT}/quests/scenes/{q}.json", v.FILES)
        for q in (*values["_CITY_ORDINARY"], *v.COAST_FALLBACK):
            self.assertIn(f"{v.CLIENT}/quests/trial/scenes/{q}.json", v.ABSENT)
        self.assertIn(f"{v.CLIENT}/quests/trial/scenes/65808.json", v.FILES)
        for q in v.COAST_TRIALS:
            base = f"{v.CLIENT}/quests"
            self.assertEqual(self.table(f"{base}/trial/{q}.json")["questId"], q)
            folder = base if q in v.COAST_FALLBACK else base + "/trial"
            self.assertEqual(self.table(f"{folder}/scenes/{q}.json")["questId"], q)
        for cfc, zone in v.COAST_DUTIES:
            self.assertIn(f"{v.CLIENT}/duties/cfc-{cfc}.json", v.FILES)
            self.assertIn(f"{v.CLIENT}/spawns/encounters/{zone}.json", v.FILES)
            self.assertIn(f"{v.CLIENT}/spawns/{zone}.json", v.ABSENT)
            self.assertIn(f"{v.CLIENT}/spawns/encounters/{zone}.hp.json", v.FILES if zone == 1036 else v.ABSENT)

    def test_manor_encounter_sources(self):
        base = f"{v.CLIENT}/spawns/encounters"
        duty = self.table(f"{v.CLIENT}/duties/cfc-6.json")["duty"]
        self.assertEqual((duty["cfc"], duty["territoryType"], duty["levelRequired"], duty["levelSync"]),
                         (6, 1040, 28, 31))
        quest = self.table(f"{v.CLIENT}/quests/trial/66337.json")
        self.assertEqual([s["dutyClearCfcId"] for s in quest["steps"] if s["type"] == "instance-entry"], [6])
        area = self.table(f"{base}/1040.json")
        sites = [p["instanceId"] for group in area["ambient"] for p in group["points"]]
        self.assertEqual((len(sites), len(set(sites))), (89, 89))
        ref = self.table(f"{base}/duty-hp-reference.json")
        hp = {r["instance"]: r["hp"] for key in ("rows", "historicalRows")
              for r in ref[key] if r["territory"] == 1040}
        self.assertEqual((len(hp), hp[3632938]), (29, 13204))
        cohort, = [r for r in self.table(f"{base}/duty-hp-cohorts.json")["zones"] if r["cfc"] == 6]
        overrides = set(hp) | {i for group in cohort["groups"] for i in group["instances"]}
        self.assertEqual(len(overrides), 58)
        self.assertLessEqual(overrides, set(sites))
        schedule, = [r for r in self.table(f"{base}/duty-cast-rules.json")["duties"] if r["cfc"] == 6]
        self.assertEqual((schedule["territory"], schedule["adapter"]), (1040, "d2"))
        self.assertCountEqual([(a["instance"], a["base"], len(a["casts"])) for a in schedule["actors"]],
                              [(3633770, 272, 2), (3633633, 274, 1)])
        source = self.table(f"{v.CLIENT}/encounters/e28-arr-d2/enc-6.json")
        self.assertEqual((source["cfc"], source["territoryType"]), (6, 1040))

    def test_closed_fate_inputs(self):
        areas = {}
        for directory, key, flag, count in (
            ("e27-fate-1", "playable", "OF_E27_FATE1", 207),
            ("e27-fate-2", "openFates", "OF_E27_FATE2", 182),
            ("e27-sys-fates", "openFates", "OF_E27_FATES", 151),
        ):
            base = f"{v.CLIENT}/{directory}"
            register = self.table(f"{base}/register.json")
            self.assertEqual((register["enabled"], register[key], register["switch"]), (False, [], flag))
            is_observation = directory == "e27-sys-fates"
            table = "fates-2x" if is_observation else "fates"
            rows = self.table(f"{base}/{table}.json")["fates"]
            self.assertEqual((len(rows), len({row["fateId"] for row in rows})), (count, count))
            for row in rows:
                fid = row["fateId"]
                self.assertFalse(row["playable" if directory == "e27-fate-1" else "open"])
                if is_observation:
                    name, territory, instance = areas[fid]
                    self.assertEqual((row["name"], row["columns"]["locationInstance"]), (name, instance))
                    self.assertIn(territory, row["observedTerritories"])
                else:
                    self.assertNotIn(fid, areas)
                    first = directory == "e27-fate-1"
                    territory = row["territory"]["id" if first else "territoryType"]
                    instance = row["location"]["instanceId"] if first else row["position"]["rangeInstanceId"]
                    areas[fid] = row["name"], territory, instance
        self.assertEqual(len(areas), 389)

    def test_blue_book_sources(self):
        book = self.table(f"{v.CLIENT}/e27-sys-blue-mage/spells.json")
        self.assertEqual((book["classJob"]["row"], book["activeLimit"]), (36, 24))
        self.assertEqual(self.table(f"{v.CLIENT}/e27-sys-blue-mage/pairs.json")["pairs"], [])
        spells = book["spells"]
        self.assertCountEqual([s["number"] for s in spells], range(1, 125))
        self.assertEqual(len({s["requiredForQuest"] for s in spells if s["requiredForQuest"]}), 16)
        generated = self.table(f"{v.JOBS}/generated/blu/actions.json")
        self.assertLessEqual({s["action"] for s in spells}, {a["id"] for a in generated["actions"]})
        jobs = self.table(f"{v.JOBS}/job-quests.json")["jobQuestIndex"]
        row, = [job for job in jobs if job["jobId"] == "BLU"]
        self.assertFalse(row["playable"])
        self.assertEqual((row["classJobId"], row["questId"], row["soulCrystalItemId"]), (36, 68728, 22747))
        self.assertEqual(generated["job"]["unlockQuestId"], row["questId"])

    def test_bard_events(self):
        for key in ("quests/playable", "quests/quest-exp", "quests/trade-multi", "quests/quest-vars", "items/items"):
            self.assertEqual(v.FILES[f"{v.CLIENT}/{key}.json"], "common")
        actors = self.table(f"{v.CLIENT}/npcs/153.json")["npcs"]
        self.assertEqual([a["enpcBaseId"] for a in actors if a["instanceId"] == 4254700], [1006750])
        quests = self.table(f"{v.CLIENT}/quests/definitions-e25d.json")["quests"]
        jobs = self.table(f"{v.CLIENT}/quests/class-ARC-BRD.json")["quests"]
        actions = self.table(f"{v.JOBS}/generated/brd/actions.json")["actions"]
        for qid, zone, obj, instance, level, action, enemies in (
            (66622, 137, 2002366, 4305561, 35, 3561, (4305637, 4305638, 4305639)),
            (66623, 145, 2002365, 4305464, 40, 116, (4305478, 4305479)),
        ):
            quest, = [q for q in quests if q["questId"] == qid]
            self.assertEqual(quest["requirements"]["previous"], [qid - 1])
            self.assertEqual(quest["capabilities"], ["event-enemies"])
            self.assertEqual([s["type"] for s in quest["steps"]], ["accept", "kill", "report"])
            cls, = [q["defines"] for q in jobs if q["questId"] == qid]
            self.assertEqual((cls["EOBJECT0"], cls["LOC_WS"]), (obj, action))
            sheet, = [a["sheet"] for a in actions if a["id"] == action]
            self.assertEqual((sheet["unlockLink"], sheet["unlockLevel"]), (qid, level))
            story = self.table(f"data/story/scenes/{qid}.json")
            self.assertEqual((story["questId"], story["nativeId"]), (qid, quest["nativeId"]))
            learn, = [s for s in story["scenes"] if s["scene"] == 5]
            self.assertIn("LearningAction", [s.get("method") for s in learn["steps"]])
            objects = self.table(f"{v.CLIENT}/npcs/{zone}.json")["eobjs"]
            self.assertEqual([o["instanceId"] for o in objects if o["eobjBaseId"] == obj], [instance])
            layout = self.table(f"{v.CLIENT}/spawns/{zone}.json")["separate"]
            for index, row in enumerate(enemies):
                self.assertEqual(cls[f"ENEMY{index}"], row)
                twin, = [p["legacyTwin"] for p in layout["levelSheet"] if p["levelRowId"] == row]
                self.assertEqual((twin["instanceId"], twin["baseEqual"]), (row, True))

    def test_salon_prerequisites(self):
        for name in ("catalogue", "unlock-items"):
            self.assertEqual(v.FILES[f"{v.CLIENT}/store/{name}.json"], "common")
        for zone in range(128, 134):
            self.assertEqual(v.FILES[f"{v.CLIENT}/npcs/{zone}.json"], "npcs")
        for qid, level, category, previous, join, first, npc in (
            (66746, 15, 1, [66209, 66210], "any", 128, 1003601),
            (67109, 50, 34, [66746], "all", 129, 1009153),
        ):
            q = self.table(f"{v.CLIENT}/quests/e27-side-lanoscea/{qid}.json")
            self.assertEqual((q["questId"], q["level"]), (qid, level))
            requires = q["requirements"]
            self.assertEqual((requires["categoryId"], requires["startClassJobId"]), (category, None))
            self.assertEqual((requires["previous"], requires["previousJoin"]), (previous, join))
            self.assertEqual(q["issuer"]["enpcBaseId"], npc)
            self.assertTrue(q["gates"])
            self.assertIn((7005, 1), [(item["itemId"], item["count"]) for item in q["rewards"]["items"]])
            for key, zone in (("issuer", first), ("receiver", 128)):
                actor = q[key]
                self.assertEqual(actor["territoryId"], zone)
                npcs = self.table(f"{v.CLIENT}/npcs/{zone}.json")["npcs"]
                self.assertEqual([n["enpcBaseId"] for n in npcs if n["instanceId"] == actor["levelRow"]],
                                 [actor["enpcBaseId"]])


class Upgrade(unittest.TestCase):
    OLD = "v2-ffeeddccbbaa9988"

    def setUp(self):
        self.current = index(v.V14)
        self.helper = v.FRONT + "/bridge_front.py"
        self.previous = {self.helper: b"original helper\r\n"}
        old = dict(profile=v.V13, release=self.OLD, absent=list(v.V13_ABSENT),
                   files={p: dict(bytes=41, sha256="f" * 64, group=g) for p, g in v.V13_FILES.items()})
        raw = self.previous[self.helper]
        old["files"][self.helper] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), group="bridge")
        self.digest = v.token(old)

    def test_predecessor_and_candidate_are_checked_by_separate_scans(self):
        original = {name: b"prior " + name.encode("ascii") for name in v.MIGRATION_FRONT}
        with fixture_tree(v.V13, original):
            prior = v.snapshot(self.OLD, v.V13)
            stamp = v.token(prior)
            with self.assertRaises(v.CheckError):
                v.snapshot(RELEASE, v.V14)
        with fixture_tree(v.V14):
            with self.assertRaisesRegex(v.CheckError, "Unexpected override"):
                v.snapshot(self.OLD, v.V13)
            candidate = v.upgrade_from_v13(self.OLD, stamp, RELEASE, original)
            self.assertEqual(candidate, v.snapshot(RELEASE, v.V14))
            self.assertEqual(candidate["files"].keys() - prior["files"].keys(), v.V14_FILES.keys() - v.V13_FILES.keys())
            changed = {path for path, record in prior["files"].items() if record != candidate["files"][path]}
            self.assertEqual(changed, set(original))
        with fixture_tree(v.V14, {v.CLIENT + "/duties/cfc-77.json": b"unexpected data change"}):
            with self.assertRaisesRegex(v.CheckError, "Previous dependency digest mismatch"):
                v.upgrade_from_v13(self.OLD, stamp, RELEASE, original)

    def test_upgrade_returns_only_the_full_new_snapshot(self):
        self.assertLess(v.V13_FILES.items(), v.V14_FILES.items())
        self.assertEqual(set(v.V13_ABSENT) - set(v.V14_ABSENT), {v.ARCHON_SCENE})
        self.assertEqual(v.token(dict(profile=v.V14, files=v.V14_FILES, absent=v.V14_ABSENT)),
                         "adc4cd71ba7fde15a6df1188ad95ad778d909ac9584aabe1b750b90a65488458")
        expected = {f"{v.FRONT}/{name}.py": "bridge" for name in (
            "bridge_front", "content_profiles", "event_flow", "qb_prompt", "quest_trial", "range_flow", "station_flow")}
        expected[f"{v.FRONT}/content_profile.ps1"] = "startup"
        self.assertEqual(len(v.MIGRATION_FRONT), 8)
        self.assertEqual({n: v.V13_FILES[n] for n in v.MIGRATION_FRONT}, expected)
        expected = v.token(self.current)
        with patch.object(v, "snapshot", return_value=self.current) as scan:
            actual = v.upgrade_from_v13(self.OLD, self.digest, RELEASE, self.previous)
            scan.assert_called_once_with(RELEASE, v.V14)
        self.assertEqual(v.token(actual), expected)
        self.assertNotEqual(v.token(actual), self.digest)
        self.assertIn(v.ARCHON_SCENE, actual["files"])

    def test_reject_changed_common_data_or_forged_history(self):
        with patch.object(v, "snapshot", return_value=self.current):
            for old, digest, helpers in ((RELEASE, self.digest, self.previous),
                                         ("v2-0000000000000000", self.digest, self.previous),
                                         (self.OLD, "1" * 64, self.previous),
                                         (self.OLD, self.digest, {}),
                                         (self.OLD, self.digest, {self.helper: b"replacement"})):
                with self.subTest(old=old, digest=digest, helpers=helpers), self.assertRaises(v.CheckError):
                    v.upgrade_from_v13(old, digest, RELEASE, helpers)
            self.current["files"][v.CLIENT + "/duties/cfc-77.json"]["sha256"] = "e" * 64
            with self.assertRaisesRegex(v.CheckError, "Previous dependency digest mismatch"):
                v.upgrade_from_v13(self.OLD, self.digest, RELEASE, self.previous)

    def test_reject_untrusted_previous_inputs_before_scan(self):
        bad_helpers = [None, [], {self.helper: b""}, {self.helper: bytearray(b"x")}, {self.helper: "path"},
                       {v.CLIENT + "/quests/scenes/70057.json": b"data"}, {v.FRONT + "/duty_finder.py": b"new"},
                       {"Play-Original.ps1": b"other"}, {v.FRONT + "/content_profile.ps1": "file.ps1"},
                       {v.FRONT + "/inventory_flow.py": b"other"}, {"../bridge_front.py": b"x"}, {(): b"x"}]
        with patch.object(v, "snapshot", side_effect=AssertionError):
            for helpers in bad_helpers:
                with self.subTest(helpers=helpers), self.assertRaises(v.CheckError):
                    v.upgrade_from_v13(self.OLD, self.digest, RELEASE, helpers)
            for old, digest, new in ((None, self.digest, RELEASE), (self.OLD, self.digest, "invalid"),
                                      (self.OLD, None, RELEASE), (self.OLD, "x" * 64, RELEASE)):
                with self.subTest(old=old, digest=digest, new=new), self.assertRaises(v.CheckError):
                    v.upgrade_from_v13(old, digest, new, self.previous)
            with patch.dict(v.V13_FILES, {v.MIGRATION_STARTUP: "bridge"}), self.assertRaises(v.CheckError):
                v.upgrade_from_v13(self.OLD, self.digest, RELEASE, {v.MIGRATION_STARTUP: b"script"})
            with patch.object(v, "FILE_LIMIT", 5), self.assertRaises(v.CheckError):
                v.upgrade_from_v13(self.OLD, self.digest, RELEASE, self.previous)

    def test_scan_failure_and_budgets_propagate(self):
        with patch.object(v, "snapshot", side_effect=v.CheckError("Missing input")):
            with self.assertRaisesRegex(v.CheckError, "Missing input"):
                v.upgrade_from_v13(self.OLD, self.digest, RELEASE, self.previous)
        with patch.object(v, "snapshot", return_value=self.current), patch.object(v, "TOTAL_LIMIT", 10):
            with self.assertRaisesRegex(v.CheckError, "Previous input limit"):
                v.upgrade_from_v13(self.OLD, self.digest, RELEASE, self.previous)

    def test_old_profiles_reject_live_override_without_reading_files(self):
        with patch.object(v, "file_hash", side_effect=AssertionError):
            for profile in v.PROFILES[v.PROFILES.index(v.V13):]:
                with self.subTest(profile=profile):
                    code, data, err = cli(["--profile", profile, "--index"])
                    self.assertEqual((code, data), (1, ""))
                    self.assertEqual(err.strip(), "FAIL Unexpected override " + v.ARCHON_SCENE)


@contextmanager
def fixture_tree(profile=v.V13, replacements=None):
    """A memory fixture for profile routing tests, never a launch index.

    The live project now contains a mandatory scene that every older profile
    must reject. Exercise real inspect, file_hash and CLI logic on unique test
    bytes. The live-tree tests separately scan the entire current file set.
    """
    replacements = replacements or {}
    payload = {v.ROOT / name: replacements.get(name, name.encode("ascii")) for name in v.selection(profile)}
    missing = {v.ROOT / name for name in v.PROBE_NAMES.union(v.FILES)} - payload.keys()
    metadata = {p: info(size=len(raw)) for p, raw in payload.items()}
    for ino, record in enumerate(metadata.values(), start=1):
        record.st_ino = ino
    directories = {parent for path in (*payload, *missing) for parent in path.parents}
    directory = info(mode=stat.S_IFDIR)

    def lstat(path):
        if path in directories:
            return directory
        if path in missing:
            raise FileNotFoundError
        return metadata[path]  # An unlisted access must fail the test.

    def open_file(path, mode):
        if mode != "rb":
            raise AssertionError("Unexpected file access")
        stream = io.BytesIO(payload[path])
        stream.fileno = lambda: path
        return stream

    with patch.object(Path, "lstat", new=lstat), patch.object(Path, "open", new=open_file), \
            patch.object(v.os, "fstat", new=metadata.__getitem__):
        yield


class DawnUpgrade(unittest.TestCase):
    OLD = "v2-0123456789abcde0"

    def setUp(self):
        self.front = {path: ("old " + path).encode("ascii") for path in v.V14_MIGRATION_FRONT}
        self.old = {
            v.SCH_STARTER: v.encoded({"jobs": [{"id": "SCH", "allowedSkillIds": ["sch.adloquium"],
                                                "requiredRoleAbilityIds": ["acn.resurrection", "sch.physick",
                                                                          "sch.succor"]}]}).encode(),
            v.TRIAL_MODELS: v.encoded({"bases": {"1439": {}, "1872": {}, "2987": {"modelChara": 345}}}).encode(),
        }
        self.new = {
            v.SCH_STARTER: self.old[v.SCH_STARTER].replace(b'"sch.succor"', b'"sch.adloquium","sch.succor"'),
            v.TRIAL_MODELS: self.old[v.TRIAL_MODELS].replace(
                b'"1439":', b'"2989":{"modelChara":418,"scale":1.0,"modelType":3},"1439":'),
        }

    def expected(self):
        with fixture_tree(v.V14, {**self.old, **self.front}):
            return v.snapshot(self.OLD, v.V14)

    def test_exact_dawn_scope_and_ancestry(self):
        self.assertLess(v.V14_FILES.items(), v.V15_FILES.items())
        self.assertLess(set(v.V14_ABSENT), set(v.V15_ABSENT))
        self.assertEqual(v.token(dict(profile=v.V15, files=v.V15_FILES, absent=v.V15_ABSENT)),
                         "321949618622b9900d2497bee0ab3276863dfd3e87494dae95fb243db7fef9f1")
        self.assertEqual(v.V14_MIGRATION_FRONT, (*v.MIGRATION_FRONT, v.FRONT + "/duty_finder.py"))
        self.assertEqual(v.V14_MIGRATION_DATA, ("data/jobs/arcanist-starter.json",
                                              "data/original-client/bnpc-models-trials.json"))
        previous = self.expected()
        pin = v.token(previous)
        with fixture_tree(v.V15, self.new):
            candidate = v.upgrade_from_v14(self.OLD, pin, RELEASE, self.front, self.old)
            self.assertEqual(candidate, v.snapshot(RELEASE, v.V15))
            self.assertEqual({n for n, r in previous["files"].items() if r != candidate["files"][n]},
                             set(self.old) | set(self.front))
            self.assertNotEqual(v.token(v.snapshot(self.OLD, v.V14)), pin)
            with self.assertRaises(v.CheckError):
                v.read_reference(io.BytesIO(v.encoded(previous).encode()), self.OLD, pin)
            self.assertEqual(v.read_reference(io.BytesIO(v.encoded(previous).encode()), self.OLD, pin, v.V14), previous)

    def test_unchanged_data_outside_the_two_tables_is_required(self):
        pin = v.token(self.expected())
        with fixture_tree(v.V15, {**self.new, v.CLIENT + "/bnpc-models.json": b"changed unrelated file"}):
            with self.assertRaisesRegex(v.CheckError, "Previous dependency digest mismatch"):
                v.upgrade_from_v14(self.OLD, pin, RELEASE, self.front, self.old)
        with fixture_tree(v.V15, self.new):
            for helpers, tables, digest in (({}, self.old, pin), (self.front, self.old, "a" * 64),
                                           (self.front, {**self.old, v.TRIAL_MODELS: b"forged"}, pin)):
                with self.assertRaisesRegex(v.CheckError, "Previous dependency digest mismatch"):
                    v.upgrade_from_v14(self.OLD, digest, RELEASE, helpers, tables)

    def test_exact_old_paths_before_scan(self):
        for helpers, tables in ((None, self.old), (self.front, []), (self.front, {}),
                                (self.front, {v.SCH_STARTER: b"incomplete"}),
                                ({v.SCH_STARTER: b"wrong group"}, self.old), ({"Play-Original.ps1": b"x"}, self.old),
                                ({v.FRONT + "/other.py": b"x"}, self.old), (self.front, {**self.old, "other": b"x"}),
                                (self.front, {**self.old, v.TRIAL_MODELS: b""}),
                                (self.front, {**self.old, v.SCH_STARTER: "file"}),
                                (self.front, {**self.old, v.SCH_STARTER: b"x" * (v.DELTA_LIMIT + 1)})):
            with patch.object(v, "snapshot", side_effect=AssertionError), self.assertRaises(v.CheckError):
                v.upgrade_from_v14(self.OLD, "a" * 64, RELEASE, helpers, tables)

    def test_only_authorized_json_changes_are_accepted(self):
        starter, models = self.new[v.SCH_STARTER], self.new[v.TRIAL_MODELS]
        changes = (
            (v.SCH_STARTER, self.old[v.SCH_STARTER]), (v.TRIAL_MODELS, self.old[v.TRIAL_MODELS]),
            (v.SCH_STARTER, starter.replace(b'"sch.succor"', b'"sch.esuna"')),
            (v.SCH_STARTER, starter.replace(b'"jobs":', b'"jobs":[],"jobs":')),
            (v.TRIAL_MODELS, models.replace(b"418", b"419")),
            (v.TRIAL_MODELS, models.replace(b"345", b"346")),
            (v.TRIAL_MODELS, models.replace(b'"scale":1.0', b'"scale":true')),
            (v.TRIAL_MODELS, models.replace(b'"scale":1.0', b'"scale":1.0,"npcEquip":0')),
            (v.TRIAL_MODELS, b'{"broken"'),
        )
        for name, raw in changes:
            record = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
            with self.subTest(path=name), fixture_tree(v.V15, {name: raw}):
                with self.assertRaisesRegex(v.CheckError, "Unexpected table delta"):
                    v._check_table_delta(name, self.old[name], record)
        with fixture_tree(v.V15, self.new), self.assertRaisesRegex(v.CheckError, "Changed table during upgrade"):
            v._check_table_delta(v.TRIAL_MODELS, self.old[v.TRIAL_MODELS], dict(bytes=len(models), sha256="a" * 64))


class EscortUpgrade(unittest.TestCase):
    OLD = "v2-ffeeddccbbaa0099"

    def setUp(self):
        self.front = {p: b"original:" + p.encode("ascii") for p in v.V15_MIGRATION_FRONT}

    def baseline(self):
        with fixture_tree(v.V15, self.front):
            old = v.snapshot(self.OLD, v.V15)
            with self.assertRaisesRegex(v.CheckError, "Missing input"):
                v.snapshot(RELEASE, v.V16)
        return old

    def test_escort_and_batch_inputs_are_fixed(self):
        self.assertLess(v.V15_FILES.items(), v.V16_FILES.items())
        self.assertEqual(v.V15_ABSENT, v.V16_ABSENT)
        extra = {f"{v.CLIENT}/quests/{stem}/66726.json" for stem in ("trial", "trial/scenes", "scenes")}
        batch = {f"{v.MSQ_BATCH}/{stem}.json" for stem in ("index", "2x", "3x", "4x", "5x", "6x", "7x")}
        sites = {f"{v.CLIENT}/npcs/{zone}.json" for zone in v.MSQ_SITE_ZONES}
        self.assertEqual(v.V16_FILES.keys() - v.V15_FILES.keys(),
                         extra | batch | (sites - v.V15_FILES.keys()) | {v.MSQ_PACKS, v.FRONT + "/msq_runtime.py"})
        self.assertEqual({n for n, g in v.V16_FILES.items() if g == "msq-batch"}, batch)
        self.assertEqual({n for n, g in v.V16_FILES.items() if g == "msq-npcs"}, sites - v.V15_FILES.keys())
        self.assertEqual({name for name, group in v.V16_FILES.items() if group == "escort"}, extra)
        self.assertEqual(v.token(dict(profile=v.V16, files=v.V16_FILES, absent=v.V16_ABSENT)),
                         "619d63ee3240199e6930a6435d85bde6a11d11330a69bc2f701328cc99cef91b")
        helpers = {v.FRONT + "/" + name for name in ("content_profile.ps1", "content_profiles.py",
                   "bridge_front.py", "event_flow.py", "quest_trial.py", "range_flow.py", "station_flow.py")}
        self.assertEqual(len(v.V15_MIGRATION_FRONT), 7)
        self.assertEqual(set(v.V15_MIGRATION_FRONT), helpers)
        old = self.baseline()
        with fixture_tree(v.V16):
            now = v.upgrade_from_v15(self.OLD, v.token(old), RELEASE, self.front)
            self.assertEqual(now, v.snapshot(RELEASE, v.V16))
            self.assertEqual({p for p, r in old["files"].items() if r != now["files"][p]}, helpers)
            with self.assertRaises(v.CheckError):
                v.read_reference(io.BytesIO(v.encoded(old).encode()), self.OLD, v.token(old))
            self.assertEqual(v.read_reference(io.BytesIO(v.encoded(old).encode()), self.OLD, v.token(old), v.V15), old)

    def test_no_tables_or_unlisted_helpers_can_be_substituted(self):
        excluded = [v.SCH_STARTER, v.TRIAL_MODELS, f"{v.CLIENT}/bnpc-models.json",
                    f"{v.CLIENT}/quests/scenes/66726.json", "Play-Original.ps1", f"{v.FRONT}/duty_finder.py",
                    f"{v.FRONT}/qb_prompt.py", f"{v.FRONT}/msq_runtime.py", f"{v.MSQ_BATCH}/index.json",
                    f"{v.FRONT}/../event_flow.py"]
        invalid = [{name: b"original"} for name in excluded]
        invalid.extend([None, [], {v.MIGRATION_STARTUP: "script.ps1"}, {v.MIGRATION_STARTUP: b""}])
        with patch.object(v, "snapshot", side_effect=AssertionError):
            for helpers in invalid:
                with self.subTest(helpers=helpers), self.assertRaises(v.CheckError):
                    v.upgrade_from_v15(self.OLD, "a" * 64, RELEASE, helpers)
            with self.assertRaisesRegex(v.CheckError, "distinct release"):
                v.upgrade_from_v15(RELEASE, "a" * 64, RELEASE, self.front)
            with patch.dict(v.V15_FILES, {v.MIGRATION_STARTUP: "bridge"}), self.assertRaises(v.CheckError):
                v.upgrade_from_v15(self.OLD, "a" * 64, RELEASE, self.front)
            with patch.object(v, "FILE_LIMIT", 5), self.assertRaises(v.CheckError):
                v.upgrade_from_v15(self.OLD, "a" * 64, RELEASE, self.front)

    def test_v15_shared_tables_and_original_digest_remain_mandatory(self):
        pin = v.token(self.baseline())
        for name in (v.TRIAL_MODELS, v.SCH_STARTER, f"{v.CLIENT}/bnpc-models.json"):
            with self.subTest(name=name), fixture_tree(v.V16, {name: b"unexpected change"}):
                with self.assertRaisesRegex(v.CheckError, "Previous dependency digest mismatch"):
                    v.upgrade_from_v15(self.OLD, pin, RELEASE, self.front)
        with fixture_tree(v.V16):
            for expected, supplied in (("d" * 64, self.front), (pin, {}), (pin, {**self.front, v.MIGRATION_STARTUP: b"x"})):
                with self.assertRaisesRegex(v.CheckError, "Previous dependency digest mismatch"):
                    v.upgrade_from_v15(self.OLD, expected, RELEASE, supplied)


class CrownUpgrade(unittest.TestCase):
    OLD = "v2-f00d111122223333"

    @classmethod
    def setUpClass(cls):
        # Read only the twelve fixed, reviewed sources for the new version.
        # Every other input, including all previous helper bytes, is synthetic.
        cls.data = {p: b"prior:" + p.encode("ascii") for p in v.V16_MIGRATION_DATA}
        cls.front = {p: b"prior:" + p.encode("ascii") for p in v.V16_MIGRATION_FRONT}
        checks = BindingChecks()
        cls.current = {p: checks.read(p) for p in set(cls.data) | v.V17_REVIEWED.keys()}
        with fixture_tree(v.V16, {**cls.data, **cls.front}):
            cls.old = v.snapshot(cls.OLD, v.V16)
            cls.pin = v.token(cls.old)

    def test_exact_scope_and_preserved_predecessor(self):
        self.assertEqual(v.token(dict(profile=v.V17, files=v.V17_FILES, absent=v.V17_ABSENT)),
                         "71ad81f2d9a5b49af390abc53031206a238aa9d7afb633a6baac91e8081fb4b5")
        self.assertLess(v.V16_FILES.items(), v.V17_FILES.items())
        self.assertEqual(v.V17_FILES.keys() - v.V16_FILES.keys(),
                         {v.CLIENT + "/duties/result-contracts/66.json", v.CLIENT + "/bnpc-models-moogle.json"})
        self.assertEqual(set(v.V17_ABSENT) - set(v.V16_ABSENT), {
            v.CLIENT + "/spawns/" + pre + suffix for pre in ("", "encounters/")
            for suffix in ("1067.json", "1067.hp.json")})
        self.assertLess(set(v.V16_ABSENT), set(v.V17_ABSENT))
        self.assertEqual(set(self.front), {f"{v.FRONT}/{name}" for name in (
            "content_profile.ps1", "bridge_front.py", "content_profiles.py", "duty_finder.py",
            "event_flow.py", "msq_runtime.py", "quest_trial.py")})
        self.assertEqual(set(self.data), {v.MSQ_PACKS, v.CLIENT + "/quests/trial/66726.json",
                                         v.CLIENT + "/quests/trial/scenes/66726.json",
                                         *[f"{v.MSQ_BATCH}/{n}.json" for n in ("index", "2x", "3x", "4x", "5x", "6x", "7x")]})
        self.assertEqual(len(self.current), 12)
        with fixture_tree(v.V17, self.current):
            candidate = v.upgrade_from_v16(self.OLD, self.pin, RELEASE, self.front, self.data)
            self.assertEqual(candidate, v.snapshot(RELEASE, v.V17))
            changed = {p for p, r in self.old["files"].items() if candidate["files"][p] != r}
            self.assertEqual(changed, self.data.keys() | self.front.keys())
            self.assertEqual(v.read_reference(io.BytesIO(v.encoded(self.old).encode()),
                                              self.OLD, self.pin, v.V16), self.old)
            with self.assertRaises(v.CheckError):
                v.read_reference(io.BytesIO(v.encoded(self.old).encode()), self.OLD, self.pin)

    def test_reject_unlisted_sources_before_read(self):
        invalid = [(None, {}), ({}, []), ({v.MSQ_PACKS: b"x"}, {}), ({}, {v.MIGRATION_STARTUP: b"x"}),
                   ({v.MIGRATION_STARTUP: b""}, {}), ({}, {v.MSQ_PACKS: b"x" * (v.DELTA_LIMIT + 1)}),
                   ({}, {v.MSQ_PACKS: bytearray(b"x")})]
        invalid.extend(({v.FRONT + "/" + n: b"x"}, {}) for n in
                       ("station_flow.py", "range_flow.py", "qb_prompt.py", "../event_flow.py"))
        invalid.extend(({}, {n: b"x"}) for n in
                       (v.SCH_STARTER, v.CLIENT + "/bnpc-models.json", v.CLIENT + "/bnpc-models-moogle.json",
                        v.CLIENT + "/quests/scenes/66726.json", v.CLIENT + "/travel/flight.json",
                        v.INTEGRATION + "/flight-progress/main.json", v.MSQ_BATCH + "/../msq-batch/2x.json"))
        with patch.object(v, "snapshot", side_effect=AssertionError):
            for helpers, data in invalid:
                with self.assertRaises(v.CheckError):
                    v.upgrade_from_v16(self.OLD, self.pin, RELEASE, helpers, data)
            with self.assertRaisesRegex(v.CheckError, "distinct release"):
                v.upgrade_from_v16(RELEASE, self.pin, RELEASE, self.front, self.data)
            with patch.dict(v.V16_FILES, {v.MSQ_PACKS: "bridge"}), self.assertRaises(v.CheckError):
                v.upgrade_from_v16(self.OLD, self.pin, RELEASE, self.front, self.data)

    def test_unchanged_inputs_and_old_digest_cannot_be_replaced(self):
        with fixture_tree(v.V17, self.current):
            for digest, front, data in (("a" * 64, self.front, self.data), (self.pin, {}, self.data),
                                        (self.pin, self.front, {}), (self.pin, self.front, {**self.data, v.MSQ_PACKS: b"bad"})):
                with self.assertRaisesRegex(v.CheckError, "Previous dependency digest mismatch"):
                    v.upgrade_from_v16(self.OLD, digest, RELEASE, front, data)
        with fixture_tree(v.V17, {**self.current, v.CLIENT + "/travel/flight.json": b"unapproved"}):
            with self.assertRaisesRegex(v.CheckError, "Previous dependency digest mismatch"):
                v.upgrade_from_v16(self.OLD, self.pin, RELEASE, self.front, self.data)

    def test_reviewed_payloads_cannot_be_mixed_or_changed(self):
        # Only the conditional migration can accept changed inputs. Even with
        # valid predecessor data, an unreviewed current version must fail.
        for path in (v.MSQ_PACKS, v.CLIENT + "/quests/trial/66726.json",
                     v.CLIENT + "/bnpc-models-moogle.json", v.MSQ_BATCH + "/index.json", v.MSQ_BATCH + "/7x.json"):
            with self.subTest(path=path), fixture_tree(v.V17, {**self.current, path: b"{}\n"}):
                with self.assertRaisesRegex(v.CheckError, "Unexpected v17"):
                    v.upgrade_from_v16(self.OLD, self.pin, RELEASE, self.front, self.data)
        with fixture_tree(v.V17, self.current):
            doc = v.snapshot(RELEASE, v.V17)
            doc["files"][v.MSQ_PACKS]["sha256"] = "0" * 64
            with self.assertRaisesRegex(v.CheckError, "Changed table during upgrade"):
                v._check_v17_data(doc)


class TidalUpgrade(unittest.TestCase):
    OLD = "v2-aaaa1111bbbb2222"

    @classmethod
    def setUpClass(cls):
        cls.front = {p: b"old:" + p.encode("ascii") for p in v.V17_MIGRATION_FRONT}
        cls.new = {p: BindingChecks().read(p) for p in v.HANDOFF_TABLES + v.TIDAL_TABLES}
        with fixture_tree(v.V17, cls.front):
            cls.prior = v.snapshot(cls.OLD, v.V17)
            cls.pin = v.token(cls.prior)

    def test_v17_scope_and_release_report(self):
        self.assertEqual(v.token(dict(profile=v.V18, files=v.V18_FILES, absent=v.ABSENT)),
                         "79f47e1f16451eef442fc8e41778c9674b91c44526bdc0fc6bcb5f4a6b608316")
        self.assertLess(v.V17_FILES.items(), v.V18_FILES.items())
        self.assertLess(set(v.V17_ABSENT), set(v.ABSENT))
        self.assertEqual(set(self.front), {v.FRONT + "/" + n for n in (
            "content_profile.ps1", "content_profiles.py", "bridge_front.py", "duty_finder.py",
            "event_flow.py", "range_flow.py", "station_flow.py", "quest_trial.py")})
        additions = set(self.new) | {v.FRONT + "/arr_events.py", v.FRONT + "/arr_handoff.py"}
        self.assertEqual(len(additions), 32)
        self.assertEqual(v.V18_FILES.keys() - v.V17_FILES.keys(), additions)
        forbidden = {f"{v.CLIENT}/spawns/{prefix}{tail}" for prefix in ("", "encounters/")
                     for tail in ("281.json", "281.hp.json")}
        self.assertEqual(set(v.ABSENT) - set(v.V17_ABSENT), forbidden)
        with fixture_tree(v.V18, self.new):
            current, report = v.review_v17_upgrade(self.OLD, self.pin, RELEASE, self.front)
            self.assertEqual(current, v.snapshot(RELEASE, v.V18))
            self.assertEqual(report["changed"], sorted(self.front))
            self.assertEqual(report["added"], sorted(additions))
            self.assertEqual(report["forbidden"], sorted(forbidden))
            self.assertEqual(report["unchanged"], len(v.V17_FILES) - len(self.front))
            self.assertEqual(report["from"], {"profile": v.V17, "release": self.OLD, "sha256": self.pin,
                                               "files": 1316, "absent": 151})
            self.assertEqual(report["to"], {"profile": v.V18, "release": RELEASE, "sha256": v.token(current),
                                             "files": 1348, "absent": 155})
            self.assertNotIn("old:", v.encoded(report))
            self.assertNotIn(str(v.ROOT), v.encoded(report))
            self.assertEqual(v.upgrade_from_v17(self.OLD, self.pin, RELEASE, self.front), current)
            self.assertEqual(v.read_reference(io.BytesIO(v.encoded(self.prior).encode()),
                                              self.OLD, self.pin, v.V17), self.prior)
            with self.assertRaises(v.CheckError):
                v.read_reference(io.BytesIO(v.encoded(self.prior).encode()), self.OLD, self.pin)

    def test_no_new_sources_or_data_accepted_as_previous_helpers(self):
        invalid = [None, [], {v.MIGRATION_STARTUP: ""}, {v.MIGRATION_STARTUP: b""}]
        invalid.extend({n: b"x"} for n in (
            v.MSQ_PACKS, v.MSQ_BATCH + "/index.json", v.FRONT + "/msq_runtime.py",
            v.FRONT + "/arr_events.py", v.FRONT + "/arr_handoff.py", v.FRONT + "/qb_prompt.py",
            v.FRONT + "/../event_flow.py", v.INTEGRATION + "/flight-progress/main.json",
            v.CLIENT + "/travel/room-warps.json", v.CLIENT + "/bnpc-models.json", *self.new.keys()))
        with patch.object(v, "snapshot", side_effect=AssertionError):
            for source in invalid:
                with self.assertRaises(v.CheckError):
                    v.upgrade_from_v17(self.OLD, self.pin, RELEASE, source)
            with self.assertRaisesRegex(v.CheckError, "distinct release"):
                v.upgrade_from_v17(RELEASE, self.pin, RELEASE, self.front)
            with patch.dict(v.V17_FILES, {v.MIGRATION_STARTUP: "bridge"}), self.assertRaises(v.CheckError):
                v.upgrade_from_v17(self.OLD, self.pin, RELEASE, self.front)
            with patch.object(v, "FILE_LIMIT", 1), self.assertRaises(v.CheckError):
                v.upgrade_from_v17(self.OLD, self.pin, RELEASE, self.front)

    def test_require_authenticated_v17_and_unchanged_shared_inputs(self):
        with fixture_tree(v.V18, self.new):
            for pin, helpers in (("0" * 64, self.front), (self.pin, {}), (self.pin, {**self.front, v.MIGRATION_STARTUP: b"x"})):
                with self.assertRaisesRegex(v.CheckError, "Previous dependency digest mismatch"):
                    v.review_v17_upgrade(self.OLD, pin, RELEASE, helpers)
        for name in (v.MSQ_BATCH + "/index.json", v.CLIENT + "/travel/room-warps.json"):
            with fixture_tree(v.V18, {**self.new, name: b"unreviewed"}):
                with self.assertRaisesRegex(v.CheckError, "Previous dependency digest mismatch"):
                    v.review_v17_upgrade(self.OLD, self.pin, RELEASE, self.front)

    def test_reject_partial_or_changed_handoff_and_tidal_sources(self):
        for name in (v.HANDOFF_TABLES[1], v.TIDAL_TABLES[-1]):
            with fixture_tree(v.V18, {**self.new, name: b"{}\n"}):
                with self.assertRaisesRegex(v.CheckError, "Unexpected v18 source"):
                    v.upgrade_from_v17(self.OLD, self.pin, RELEASE, self.front)
        with fixture_tree(v.V18, self.new):
            doc = v.snapshot(RELEASE, v.V18)
            doc["files"][v.TIDAL_TABLES[0]]["sha256"] = "a" * 64
            with self.assertRaisesRegex(v.CheckError, "Changed table during upgrade"):
                v._check_v18_data(doc)


class QualificationUpgrade(unittest.TestCase):
    OLD = "v2-aaaa1111bbbb2222"

    def test_search_update_controls(self):
        runtime = v.FRONT + "/msq_runtime.py"
        files = set(v.HW_INPUTS + v.HANDOFF_TABLES + v.TIDAL_TABLES)
        files.update(v.MSQ_AREA_CHANGES)
        files.add(f"{v.MSQ_BATCH}/2x.json")
        updated = {p: BindingChecks().read(p) for p in files}
        # An ordinary input/signature mismatch is rejected even if the older
        # snapshot is consistent with its own replacement data.
        fake = {name: b"unrelated" for name in v.MSQ_AREA_CHANGES}
        with fixture_tree(v.V19, {**updated, **fake}):
            sig = v.token(v.snapshot(self.OLD, v.V19))
        with fixture_tree(v.V19, updated):
            with self.assertRaisesRegex(v.CheckError, "outside the chapter index"):
                v.refresh_search_areas(self.OLD, sig, RELEASE, fake)
            with self.assertRaisesRegex(v.CheckError, "Unverified chapter inputs"):
                v.refresh_search_areas(self.OLD, sig, RELEASE, {**fake, runtime: b"changed"})
            with self.assertRaisesRegex(v.CheckError, "Unexpected area refresh set"):
                v.refresh_search_areas(self.OLD, sig, RELEASE, {**fake, v.FRONT + "/event_flow.py": b"extra"})

    def test_v19_coverage_and_pinned_upgrade(self):
        self.assertEqual(v.token(dict(profile=v.V19, files=v.V19_FILES, absent=v.ABSENT)),
                         "90c4cefb329f9324cbbf9ddfdec8ffdadec5a015c68d366f7d81bb827a7f4429")
        self.assertEqual(set(v.V19_FILES) - set(v.V18_FILES), set(v.HW_INPUTS) |
                         {f"{v.FRONT}/{name}.py" for name in ("hw_quests", "hw_job_view",
                                                              "chara_lobby", "level_packets")})
        self.assertEqual(len(set(v.V18_INPUT_CHANGES)), 13)
        prior = {p: b"prior!" + p.encode() for p in v.V18_INPUT_CHANGES}
        real = set(v.HW_INPUTS + v.HANDOFF_TABLES + v.TIDAL_TABLES)
        real.update(f"{v.MSQ_BATCH}/{n}.json" for n in ("index", *(k for k, _ in v.MSQ_VERSIONS)))
        inputs = {k: BindingChecks().read(k) for k in real}
        with fixture_tree(v.V18, {**inputs, **prior}):
            pin = v.token(v.snapshot(self.OLD, v.V18))
        with fixture_tree(v.V19, inputs), patch.object(v, '_checked_career_catalog',
                lambda snap, check=v._checked_career_catalog: check(snap, v.MSQ_CURRENT_INDEX)):
            self.assertEqual(v.upgrade_from_v18(self.OLD, pin, RELEASE, prior), v.snapshot(RELEASE, v.V19))
            with self.assertRaises(v.CheckError):
                v.upgrade_from_v18(self.OLD, pin, RELEASE, {**prior, v.MIGRATION_STARTUP: b"x"})
            with self.assertRaises(v.CheckError):
                v.upgrade_from_v18(self.OLD, pin, RELEASE, {**prior, v.V18_INPUT_CHANGES[0]: b"drift"})
        for name in (v.HW_INPUTS[1], f"{v.MSQ_BATCH}/3x.json", v.FRONT + "/arr_handoff.py"):
            with self.subTest(name=name), fixture_tree(v.V19, {**inputs, name: b"drift"}):
                with self.assertRaises(v.CheckError):
                    v.upgrade_from_v18(self.OLD, pin, RELEASE, prior)


    def test_gear_refresh_requires_both_exact_catalogs(self):
        names = set(v.HW_INPUTS + v.HANDOFF_TABLES + v.TIDAL_TABLES + v.MSQ_REFRESH + v.AMBIENT_INPUTS)
        names.add(f"{v.MSQ_BATCH}/2x.json")
        current = {n: BindingChecks().read(n) for n in names}
        prior = {n: b"prior:" + n.encode() for n in v.MSQ_REFRESH}
        index = hashlib.sha256(prior[f"{v.MSQ_BATCH}/index.json"]).hexdigest()
        keys = list(v._QUEST_GEAR_TRANSITION)
        self.assertEqual(len(keys), 2)
        before = {k: b"old-" + k.encode() for k in keys}
        after = {k: b"new-" + k.encode() for k in keys}
        signature = lambda b: (len(b), hashlib.sha256(b).hexdigest())
        pins = {k: (signature(before[k]), signature(after[k])) for k in keys}
        with fixture_tree(v.PROFILE, {**current, **prior, **before}):
            digest = v.token(v.snapshot(self.OLD))
        with patch.object(v, "MSQ_PREVIOUS_INDEX", index), patch.object(v, "_QUEST_GEAR_TRANSITION", pins):
            with fixture_tree(v.PROFILE, {**current, **after}):
                proposed = v.refresh_chapters(self.OLD, digest, RELEASE, prior, reward_gear=True)
                self.assertEqual(proposed, v.snapshot(RELEASE))
                with self.assertRaisesRegex(v.CheckError, "Unverified chapter inputs"):
                    v.refresh_chapters(self.OLD, digest, RELEASE, prior)
            for bad in keys:
                with fixture_tree(v.PROFILE, {**current, **after, bad: before[bad]}):
                    with self.assertRaisesRegex(v.CheckError, "Unexpected quest gear"):
                        v.refresh_chapters(self.OLD, digest, RELEASE, prior, reward_gear=True)

    def test_same_profile_refresh(self):
        names = set(v.HW_INPUTS + v.HANDOFF_TABLES + v.TIDAL_TABLES + v.MSQ_REFRESH + v.AMBIENT_INPUTS)
        names.add(f"{v.MSQ_BATCH}/2x.json")
        current = {n: BindingChecks().read(n) for n in names}
        prior = {n: b"prior:" + n.encode() for n in v.MSQ_REFRESH}
        with fixture_tree(v.PROFILE, {**current, **prior}):
            digest = v.token(v.snapshot(self.OLD))
        index = hashlib.sha256(prior[f"{v.MSQ_BATCH}/index.json"]).hexdigest()
        with fixture_tree(v.PROFILE, current):
            with self.assertRaisesRegex(v.CheckError, "previous chapter index"):
                v.refresh_chapters(self.OLD, digest, RELEASE, prior)
            with patch.object(v, "MSQ_PREVIOUS_INDEX", index):
                self.assertEqual(v.refresh_chapters(self.OLD, digest, RELEASE, prior), v.snapshot(RELEASE))
                with self.assertRaisesRegex(v.CheckError, "Unverified chapter inputs"):
                    v.refresh_chapters(self.OLD, digest, RELEASE, {**prior, v.MSQ_REFRESH[0]: b"drift"})
                with self.assertRaisesRegex(v.CheckError, "chapter update set"):
                    v.refresh_chapters(self.OLD, digest, RELEASE, {**prior, "extra": b"unsafe"})
        with patch.object(v, "MSQ_PREVIOUS_INDEX", index), fixture_tree(
                v.PROFILE, {**current, v.MSQ_REFRESH[0]: b"drift"}):
            with self.assertRaisesRegex(v.CheckError, "Unexpected chapter source"):
                v.refresh_chapters(self.OLD, digest, RELEASE, prior)

    def test_v20_chapter_migration(self):
        self.assertEqual(v.token(dict(profile=v.V20, files=v.V20_FILES, absent=v.absent(v.V20))),
                         "2604c0294d021a0c2562d7a1fda562ad64f2dd269e9304a31c28923705d6dd50")
        self.assertEqual(set(v.V20_FILES) - set(v.V19_FILES), set(v.CHAPTER_TRAVEL))
        self.assertEqual(len(v.V19_INPUT_CHANGES), 12)
        names = set(v.HW_INPUTS + v.HANDOFF_TABLES + v.TIDAL_TABLES + v.V19_INPUT_CHANGES)
        names.update(v.CHAPTER_TRAVEL)
        names.add(f"{v.MSQ_BATCH}/2x.json")
        current = {n: BindingChecks().read(n) for n in names}
        previous = {n: b"fixture prior:" + n.encode() for n in v.V19_INPUT_CHANGES}
        previous[f"{v.MSQ_BATCH}/index.json"] = b'{"schema":1,"count":724,"versions":[{"version":"2x","count":22,"sha256":"9e6b2fe20397ae37dbb10fbfa4443a15f5af60742f9227553fb624ed5d620bec"},{"version":"3x","count":126,"sha256":"5f7a774e3c506163131cc0df19077312afe4b92c53052c170c230003a92809f2"},{"version":"4x","count":148,"sha256":"2ceab1e73d2b70845e2831fbbc9f826ae2cac14f6780a66e6139a5f366f27123"},{"version":"5x","count":152,"sha256":"b5170be7e080e61dd433fb165589dad555f0fee60ae3ba7acff03614f857c8f4"},{"version":"6x","count":152,"sha256":"9e8dcfb392b79c4a33c09dfe486e56fd61c99887be84c15e1028198bc408cb5b"},{"version":"7x","count":124,"sha256":"0bea2c30026e8488869a4cb4069124b3a5b62e9d4ee74b92e148bf636b71efe2"}]}\n'
        path = f"{v.INTEGRATION}/terrain-runtime/packs.json"
        previous[path] = current[path].replace(b"        7981395,\n        7981400,\n        8044006,\n", b"")
        with fixture_tree(v.V19, {**current, **previous}):
            old = v.token(v.snapshot(self.OLD, v.V19))
        with fixture_tree(v.V20, current):
            self.assertEqual(v.upgrade_from_v19(self.OLD, old, RELEASE, previous), v.snapshot(RELEASE, v.V20))
            with self.assertRaisesRegex(v.CheckError, "Unverified v19 inputs"):
                v.upgrade_from_v19(self.OLD, old, RELEASE, {**previous, path: b"drift"})
            with self.assertRaisesRegex(v.CheckError, "Unexpected v19 input set"):
                v.upgrade_from_v19(self.OLD, old, RELEASE, {**previous, "extra": b""})
        for name in (next(iter(v.CHAPTER_TRAVEL)), v.FRONT + "/event_flow.py", path, f"{v.MSQ_BATCH}/5x.json"):
            with self.subTest(name=name), fixture_tree(v.V20, {**current, name: b"drift"}):
                with self.assertRaises(v.CheckError):
                    v.upgrade_from_v19(self.OLD, old, RELEASE, previous)


class AmbientUpgrade(unittest.TestCase):
    OLD = "v2-aaaa1111bbbb2222"

    def test_v21_scope(self):
        self.assertEqual(v.token(dict(profile=v.PROFILE, files=v.FILES, absent=v.ABSENT)),
                         "a04bfae6576acb9b26f89643d6f3ab3bc475a0311e2f519c7be4120defd5bd44")
        self.assertEqual(v.absent(v.V20), v.ABSENT)
        self.assertEqual(len(v.AMBIENT_INPUTS), 29)
        self.assertEqual(set(v.FILES) - set(v.V20_FILES), set(v.AMBIENT_INPUTS))
        self.assertEqual({p: v.FILES[p] for p in v.V20_FILES}, v.V20_FILES)
        for zone in (397, 401):
            self.assertIn(f"{v.CLIENT}/e27-xter-hw/spawns/{zone}.json", v.V20_FILES)
        self.assertIn(f"{v.CLIENT}/spawns-sb/613.ambient.json", v.AMBIENT_INPUTS)
        self.assertNotIn(f"{v.CLIENT}/spawns-sb/613.json", v.FILES)

    def test_v20_previous_shape(self):
        with patch.object(v, "snapshot", side_effect=AssertionError("unexpected scan")):
            for previous in (None, {}, {"extra": b"x", v.FIELD_LOOKUP: b"x"},
                             {v.FIELD_LOOKUP: ""}, {v.FIELD_LOOKUP: b""},
                             {v.FIELD_LOOKUP: b"x" * (v.DELTA_LIMIT + 1)}):
                with self.assertRaises(v.CheckError):
                    v.upgrade_from_v20(self.OLD, "a" * 64, RELEASE, previous)
            with self.assertRaises(v.CheckError):
                v.upgrade_from_v20(RELEASE, "a" * 64, RELEASE, {v.FIELD_LOOKUP: b"x"})

    def test_v21_migration(self):
        names = set(v.HW_INPUTS + v.HANDOFF_TABLES + v.TIDAL_TABLES + v.MSQ_REFRESH + v.AMBIENT_INPUTS)
        current = {n: BindingChecks().read(n) for n in names}
        previous = {v.FIELD_LOOKUP: b"previous lookup\r\n"}
        with fixture_tree(v.V20, {**current, **previous}):
            pin = v.token(v.snapshot(self.OLD, v.V20))
        # The prior pin alone cannot admit an unreviewed previous helper.
        with fixture_tree(v.PROFILE, current):
            with self.assertRaisesRegex(v.CheckError, "Unexpected previous field lookup"):
                v.upgrade_from_v20(self.OLD, pin, RELEASE, previous)
        with patch.object(v, "V20_LOOKUP_DIGEST", hashlib.sha256(b"previous lookup\n").hexdigest()):
            # New sources accept equivalent LF and CRLF. The old pin remains byte-exact.
            crlf = {n: current[n].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                    for n in (*v.AMBIENT_INPUTS, v.FIELD_LOOKUP)}
            with fixture_tree(v.PROFILE, {**current, **crlf}):
                self.assertEqual(v.upgrade_from_v20(self.OLD, pin, RELEASE, previous), v.snapshot(RELEASE))
                with self.assertRaisesRegex(v.CheckError, "Unverified v20 inputs"):
                    v.upgrade_from_v20(self.OLD, pin, RELEASE, {v.FIELD_LOOKUP: b"previous lookup\n"})
            for name, reason in (
                (v.FIELD_LOOKUP, "Unexpected chapter source"),
                (v.AMBIENT_INPUTS[0], "Unexpected ambient expansion data"),
                (v.AMBIENT_INPUTS[-1], "Unexpected ambient expansion data"),
                (f"{v.CLIENT}/e27-xter-hw/spawns/397.json", "Unverified v20 inputs"),
                (f"{v.CLIENT}/e27-xter-hw/spawns/401.json", "Unverified v20 inputs"),
                (f"{v.MSQ_BATCH}/index.json", "Unverified v20 inputs"),
            ):
                with self.subTest(name=name), fixture_tree(v.PROFILE, {**current, name: b"drift"}):
                    with self.assertRaisesRegex(v.CheckError, reason):
                        v.upgrade_from_v20(self.OLD, pin, RELEASE, previous)


class Index(unittest.TestCase):
    @fixture_tree()
    def test_legacy_snapshots_never_read_newer_files(self):
        # Seals of path/group maps and negative probes before adding new inputs.
        # This excludes volatile file contents, which the archived index pins.
        self.assertEqual(v.token(dict(profile=v.V5, files=v.V5_FILES, absent=v.V5_ABSENT)),
                         "cde5f4ce2c788be636da356d5fd3103bfbf6aa30846bbaf8aa7f8fa8d2c20108")
        self.assertEqual(v.token(dict(profile=v.V6, files=v.V6_FILES, absent=v.V6_ABSENT)),
                         "d442c64609e53ba5c9038cf04d685c26793d5ab8a53a951f2e5715c41ddf2f8e")
        self.assertEqual(v.token(dict(profile=v.V8, files=v.V8_FILES, absent=v.V8_ABSENT)),
                         "cbf642c70dfd7711fe75142ab45f0ae1efe96eaadcfb1e1d9f0695fcea3bddcf")
        self.assertEqual(v.token(dict(profile=v.V9, files=v.V9_FILES, absent=v.V9_ABSENT)),
                         "30138b5ac05650890bf33d772d0d242bd0c52bd7b2cf63f855688f7305e34c05")
        self.assertEqual(v.token(dict(profile=v.V10, files=v.V10_FILES, absent=v.V10_ABSENT)),
                         "f3f59f8b3e8eb3b1e7faab47de0c49d3c2fabd370cd3dc66e626cd27c4e656cb")
        self.assertEqual(v.token(dict(profile=v.V11, files=v.V11_FILES, absent=v.V11_ABSENT)),
                         "d2b7a169eb5b0eb7c8e346c6a5231e4607481e31b5fbc44000a7e63d0559a756")
        self.assertEqual(v.token(dict(profile=v.V12, files=v.V12_FILES, absent=v.V12_ABSENT)),
                         "95bfc9477e0212b8d0d4c4b5cdfb1bd22ee7f0da5b6f578e5e82dc98be49fb0a")
        self.assertEqual(v.token(dict(profile=v.V13, files=v.V13_FILES, absent=v.V13_ABSENT)),
                         "c777bafaab29435d2dc59c866dcf7ed7990203557609fe7ac693bcca90eac41e")
        for profile in (v.V5, v.V6, v.V8, v.V9, v.V10, v.V11, v.V12, v.V13):
            with self.subTest(profile=profile):
                self.check_legacy_probes(profile)

    def check_legacy_probes(self, profile):
        files, probes = v.selection(profile), v.absent(profile)
        inspect = v.inspect
        visited = set()

        def guard(name, probe=False):
            self.assertIn(name, probes if probe else files)
            visited.add(name)
            return inspect(name, probe)

        with patch.object(v, "inspect", side_effect=guard):
            snap = v.snapshot(profile=profile)
        self.assertEqual(visited, set(files).union(probes))
        self.assertEqual(set(snap["files"]), set(files))
        self.assertEqual(visited.intersection(set(v.FILES) - set(files)), {v.ARCHON_SCENE})

    @fixture_tree()
    def test_legacy_profile_is_explicit_and_separate(self):
        self.assertEqual(len(v.V1_FILES), 584)
        self.assertEqual(len(v.V2_FILES), 646)
        self.assertEqual(len(v.V3_FILES), 713)
        self.assertEqual(len(v.V4_FILES), 974)
        self.assertEqual(len(v.V5_FILES), 990)
        self.assertEqual(len(v.V6_FILES), 994)
        self.assertLess(v.V1_FILES.items(), v.V2_FILES.items())
        self.assertLess(v.V2_FILES.items(), v.V3_FILES.items())
        self.assertLess(v.V3_FILES.items(), v.V4_FILES.items())
        self.assertLess(v.V4_FILES.items(), v.V5_FILES.items())
        self.assertLess(v.V5_FILES.items(), v.V6_FILES.items())
        self.assertLess(v.V6_FILES.items(), v.FILES.items())
        with self.assertRaises(v.CheckError):
            v.selection("not-an-index")
        for profile, files in ((v.LEGACY, v.V1_FILES), (v.V2, v.V2_FILES), (v.V3, v.V3_FILES),
                               (v.V4, v.V4_FILES), (v.V5, v.V5_FILES), (v.V6, v.V6_FILES), (v.V7, v.V7_FILES), (v.V8, v.V8_FILES),
                               (v.V9, v.V9_FILES), (v.V10, v.V10_FILES), (v.V11, v.V11_FILES), (v.V12, v.V12_FILES),
                               (v.V13, v.V13_FILES)):
            code, data, err = cli(["--profile", profile, "--index"])
            self.assertEqual((code, err), (0, ""))
            doc = json.loads(data)
            self.assertEqual(set(doc["files"]), set(files))
            for name, item in doc["files"].items():
                self.assertEqual(item["sha256"], hashlib.sha256(name.encode("ascii")).hexdigest())
            pins = {v.V4: v.V4_ABSENT, v.V5: v.V5_ABSENT, v.V6: v.V6_ABSENT, v.V7: v.V7_ABSENT, v.V8: v.V8_ABSENT, v.V9: v.V9_ABSENT, v.V10: v.V10_ABSENT, v.V11: v.V11_ABSENT, v.V12: v.V12_ABSENT, v.V13: v.V13_ABSENT}
            self.assertEqual(doc["absent"], list(pins.get(profile, v.LEGACY_ABSENT)))
            self.assertEqual(v.read_reference(io.BytesIO(data.encode()), None, v.token(doc), profile), doc)
            with self.assertRaises(v.CheckError):
                v.read_reference(io.BytesIO(data.encode()), None, v.token(doc))

    def test_canonical_and_bound(self):
        doc = index()
        same = dict(reversed(list(doc.items())))
        self.assertEqual(v.token(doc), v.token(same))
        self.assertNotEqual(v.token(doc), v.token({**doc, "release": None}))
        self.assertEqual(v.read_reference(io.BytesIO(json.dumps(doc).encode()), RELEASE, v.token(doc)), doc)

    def test_reject_extra_missing_and_replaced(self):
        for modify in ("missing", "extra", "name", "bytes", "sha256", "group", "absent", "version"):
            doc = index()
            if modify == "missing":
                doc["files"].pop(SAMPLE)
            elif modify == "extra":
                doc["files"]["../../unlisted.json"] = doc["files"][SAMPLE]
            elif modify == "name":
                doc["files"][SAMPLE.upper()] = doc["files"].pop(SAMPLE)
            elif modify == "absent":
                doc["absent"].pop()
            elif modify == "version":
                doc["profile"] = "different"
            else:
                doc["files"][SAMPLE][modify] = {"bytes": True, "group": "new", "sha256": "f"}[modify]
            with self.subTest(mutation=modify), self.assertRaises(v.CheckError):
                v.read_reference(io.BytesIO(v.encoded(doc).encode()), RELEASE, v.token(doc))

    def test_reject_duplicate_keys_and_too_large(self):
        for raw in (b'{"a":1,"a":1}', b"[" * 6000, b"\xff\xff", b" " * (v.INDEX_LIMIT + 1)):
            with self.assertRaises(v.CheckError):
                v.read_reference(io.BytesIO(raw), RELEASE, "f" * 64)

    def test_no_access_for_bad_request(self):
        with patch.object(v, "snapshot", side_effect=AssertionError):
            for args in (["--release", "../candidate"], ["--release", "v2-0000000000000000/../"],
                         ["--expect", "F" * 64], ["--compare"], ["--expect", "0" * 64, "--compare"]):
                self.assertEqual(cli(args)[0], 1)

    def test_changed_input_diagnostic(self):
        old = index()
        new = index()
        new["files"][SAMPLE]["sha256"] = "0" * 64
        args = ["--release", RELEASE, "--compare", "--expect", v.token(old)]
        with patch.object(v, "snapshot", return_value=new):
            code, out, err = cli(args, v.encoded(old).encode())
        self.assertEqual((code, out), (1, ""))
        self.assertIn("Changed " + SAMPLE, err)
        self.assertNotIn(str(v.ROOT), err)

    def test_pinned_identity_required(self):
        old = index()
        args = ["--release", RELEASE, "--compare", "--expect", "0" * 64]
        with patch.object(v, "snapshot", side_effect=AssertionError):
            self.assertEqual(cli(args, v.encoded(old).encode())[0], 1)

    def test_live_project_static_bytes(self):
        code, data, err = cli(["--index", "--release", RELEASE])
        self.assertEqual((code, err), (0, ""))
        self.assertFalse(str(v.ROOT) in data)
        self.assertLess(len(data.encode()), v.INDEX_LIMIT)
        doc = json.loads(data)
        for name in (*doc["files"], *doc["absent"]):
            self.assertNotIn("state", name.split("/"))
            self.assertFalse(Path(name).is_absolute())
        code, out, err = cli(["--release", RELEASE, "--expect", v.token(doc), "--compare"], data.encode())
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.startswith("MATCH "))


if __name__ == "__main__":
    unittest.main()
