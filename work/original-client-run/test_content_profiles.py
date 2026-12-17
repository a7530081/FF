"""Pure preset and CLI checks. No launcher, client, account, save, or network."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import content_profiles as profiles

SELECT = profiles.SELECTOR
LOCK = "OF_QUEST_LOCK_INTERIM"
IDS = "OF_QUEST_TRIAL"
CONTEST = "OF_QB59_CONTEST"
SYSTEMS = {"OF_LOCAL_SERVICES": "systems"}
# Initial settings supplied by Play-Trial.cmd. Unrelated options stay with the caller.
DEFAULTS = dict(OF_OPENING="1", OF_SCENES_NEW="1", OF_QUEST_CUTSCENE_FLAGS="0",
                OF_QUEST_INTRO="1", OF_QUEST_SCENE_FLAGS="1", OF_QUEST_VARS="1",
                OF_QUEST_ALLOW_HANDOVER="1", OF_QB_PROMPT="1", OF_QUEST_BATTLE="instance",
                OF_DUTY="1", OF_DUTY_WIRE="spawnid,acs-late", OF_STARTER_APPEARANCE="1")


class Guarded(dict):
    def __getitem__(self, key):
        if key.endswith("_PRIVATE"):
            raise AssertionError("Unrelated value accessed")
        return super().__getitem__(key)


class ContentProfiles(unittest.TestCase):
    def test_no_selection_does_not_touch_existing_choices(self):
        for env in ({}, {SELECT: ""}, SYSTEMS, {IDS: "66207", "OF_ARR_LIVE_ULDAH": "1"}):
            untouched = Guarded(env, OTHER_PRIVATE="not needed", OF_QUEST_PRIVATE="not needed")
            with patch.object(profiles, "_exists", side_effect=AssertionError):
                self.assertEqual(profiles.resolve(untouched), {})

    def test_all_profiles_against_existing_resolvers_and_actual_files(self):
        self.assertEqual(len(profiles.PROFILES), 45)
        self.assertEqual(len(set(profiles.PROFILES)), 45)
        keys = set()
        all_quests = set()
        for provider in (profiles.arr_profile, profiles.continuation):
            for name in provider.PROFILES:
                request = {SELECT: name}
                canonical = provider.resolve(request)
                canonical.pop(SELECT)
                canonical[LOCK] = "0"
                with self.subTest(profile=name):
                    result = profiles.resolve(request)
                    self.assertEqual(result, canonical)
                    keys.update(result)
                    ids = result[IDS].split(",")
                    self.assertEqual(len(ids), len(set(ids)))
                    self.assertTrue(all(q.isascii() and q.isdecimal() for q in ids))
                    all_quests.update(map(int, ids))
                    if name.endswith("-coast"):
                        self.assertEqual(ids[-2:], ["66345", "66346"])
                        city = name.split("-")[0]
                        self.assertEqual(len(ids), {"uldah": 44, "gridania": 47, "limsa": 48}[city])
                    env = Guarded(request, **DEFAULTS, **SYSTEMS, OTHER_PRIVATE="unused")
                    original = env.copy()
                    delta = profiles.resolve(env)
                    self.assertEqual(env, original)
                    self.assertEqual(delta, {k: v for k, v in canonical.items() if k not in DEFAULTS})
                    self.assertTrue(delta.keys().isdisjoint(DEFAULTS))
                    self.assertNotIn("OF_SERVICE_INDEX", delta)
                    self.assertEqual(delta[LOCK], "0")
        self.assertNotIn(CONTEST, keys)
        self.assertEqual(keys | {CONTEST}, profiles.KEYS)
        self.assertEqual(len(keys), 61)
        self.assertEqual(len(all_quests), 69)
        self.assertTrue(all_quests.isdisjoint({66347, 70057, 69409, 70058}))

    def test_contest_extends_each_coast_without_faking_prerequisites(self):
        for city in ("limsa", "uldah", "gridania"):
            for switches in ({}, {**SYSTEMS, **DEFAULTS}):
                with self.subTest(city=city, systems=bool(switches)):
                    coast = profiles.resolve({SELECT: city + "-coast", **switches})
                    contest = profiles.resolve({SELECT: city + "-contest", **switches})
                    self.assertEqual(contest, {**coast, CONTEST: "1"})
                    self.assertNotIn("66347", contest[IDS].split(","))
                    self.assertEqual(contest[LOCK], "0")

    def test_contest_refuses_manual_switch_and_conflicts(self):
        for name in ("", *profiles.PROFILES):
            for value in ("0", "1"):
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    profiles.resolve({SELECT: name, CONTEST: value})
        for env in ({CONTEST: "1"}, {"of_qb59_contest": "1"}, {"OF_QB59": "1"},
                    {"OF_QB_WIRE": "seq=early"}, {"OF_QB_BIND": "strict"},
                    {"OF_QB_PROMPT_WIRE": "check=none"}, {"OF_DUTY_COMBAT": "0"},
                    {"OF_QB_PROMPT": "0"}, {"OF_QUEST_TRIAL": "66347"}):
            with self.assertRaises(ValueError):
                profiles.resolve({SELECT: "limsa-contest", **env})
        with self.assertRaises(ValueError):
            profiles.resolve({CONTEST: "1"})

    def test_contest_requires_matching_sidecar_scene_and_catalogues(self):
        request = {SELECT: "gridania-contest"}
        read = profiles._dependency
        sidecar = "quest-battles/instance-qb59.json"
        scene = "quests/scenes/66347.json"
        regular = "quest-battles/instance-bindings.json"
        base = "quests/playable.json"
        for path, bad in ((sidecar, b"{}"), (scene, b"{}"),
                          (regular, b'{"battles":[{"questBattleId":59,"questId":1}]}'),
                          (regular, b'{"battles":[{"questBattleId":1,"questId":66347}]}'),
                          (base, b'{"quests":[]}'), (base, b'{')):
            def modified(key, limit):
                return bad if key == path else read(key, limit)
            with self.subTest(path=path), patch.object(profiles, "_dependency", modified):
                with self.assertRaises(ValueError):
                    profiles.resolve(request)

        def crlf(key, limit):
            return read(key, limit).replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")

        with patch.object(profiles, "_dependency", crlf):
            self.assertEqual(profiles.resolve(request)[CONTEST], "1")
        with patch.object(profiles, "_dependency", side_effect=AssertionError):
            self.assertNotIn(CONTEST, profiles.resolve({SELECT: "gridania-coast"}))

    def test_changed_fields_only_and_no_reapplication(self):
        for name in ("limsa-envoy", "gridania-sastasha", "uldah-coast"):
            env = {SELECT: name, LOCK: "0", "OF_NO_QUESTS": "0", "OF_ARR_LIVE_ULDAH": "0",
                   "OF_LOCAL_SERVICES": "0", "OF_DUTY": "", "OF_DUTY_WIRE": "spawnid,acs-late"}
            delta = profiles.resolve(env)
            self.assertNotIn(LOCK, delta)
            self.assertNotIn("OF_DUTY_WIRE", delta)
            self.assertEqual(delta["OF_DUTY"], "1")
            with self.assertRaises(ValueError):
                profiles.resolve({**env, **delta})

    def test_conflicts_and_handoffs(self):
        for name in ("gridania-copperbell", "limsa-coast"):
            for key, value in ((LOCK, "1"), ("OF_ARR_LIVE_ULDAH", "1"), (IDS, "66347"),
                               ("OF_DUTY", "0"), ("OF_NO_TRAVEL", "1"), ("OF_PREGRANT", "1"),
                               ("OF_INV_TEST_KIT", "1"), ("OF_TEST_TERRITORY", "128"),
                               ("OF_QUEST_INTRO_TRADE_AID", "1"), ("OF_QB_WIRE", "noenemies"),
                               ("OF_QUEST_VARS_COMPLETE", "first"), ("OF_LOCAL_SERVICES", "invalid"),
                               ("OF_JOB_EVENT_TRIAL", "66622"), ("OF_EXPANSION_QUEST_TRIAL", "67125"),
                               ("OF_QUEST_PRIVATE", "not needed"), ("OF_UNLOCK_ROUTE_TRIAL", "66235"),
                               ("of_arr_profile", name)):
                with self.subTest(profile=name, key=key), self.assertRaises(ValueError):
                    profiles.resolve(Guarded({SELECT: name, key: value}))
            with self.assertRaises(ValueError):
                profiles.resolve({SELECT: name, **SYSTEMS, "OF_MOB_SKILLS": "0"})
            with self.assertRaises(ValueError):
                profiles.resolve({SELECT: name, "OF_DUTY": "1", "of_duty": "1"})
        with self.assertRaises(ValueError):
            profiles.resolve({SELECT: "uldah-envoy", "OF_LIMSA_TOOLS": "1"})
        for name in ("all", "limsa-acn", "limsa-66347", "limsa-coast,uldah-coast", "../route"):
            with self.assertRaises(ValueError):
                profiles.resolve({SELECT: name})

    def test_missing_or_ambiguous_dependencies(self):
        for name, path in (("gridania-copperbell", "duties/cfc-3.json"),
                           ("limsa-coast", "quests/trial/scenes/65808.json"),
                           ("uldah-coast", "spawns/1040.json"),
                           ("uldah-contest", "quest-battles/instance-qb59.json"),
                           ("limsa-contest", "quests/scenes/66347.json"),
                           ("limsa-contest", "quests/trial/scenes/66347.json"),
                           ("gridania-contest", "quests/trial/66347.json")):
            real = profiles._exists
            def changed(key):
                return not real(key) if key == path else real(key)
            with self.subTest(profile=name, path=path), patch.object(profiles, "_exists", changed):
                with self.assertRaises(ValueError):
                    profiles.resolve({SELECT: name})
        for path in ("../outside.json", "quests/../../outside.json", str(Path(profiles.__file__).resolve())):
            with self.assertRaises(ValueError):
                profiles._exists(path)

    def test_unreviewed_output_is_rejected(self):
        original = profiles.arr_profile.resolve
        def unexpected(env):
            return {**original(env), "OF_UNRELATED": "1"}
        with patch.object(profiles.arr_profile, "resolve", unexpected):
            with self.assertRaises(ValueError):
                profiles.resolve({SELECT: "uldah-envoy"})

    def test_isolated_cli(self):
        def execute(env, *args):
            return subprocess.run([sys.executable, "-I", "-S", "-B", "-X", "utf8",
                                   profiles.__file__, *args], env=env, text=True,
                                  capture_output=True, timeout=25, check=False)
        for args, env, expected in (([], {}, {}),
                                    (["--list"], {}, list(profiles.PROFILES)),
                                    (["--keys"], {}, sorted(profiles.KEYS)),
                                    ([], {SELECT: "uldah-contest"}, profiles.resolve({SELECT: "uldah-contest"})),
                                    ([], {SELECT: "limsa-coast", **DEFAULTS, **SYSTEMS},
                                     profiles.resolve({SELECT: "limsa-coast", **DEFAULTS, **SYSTEMS}))):
            result = execute({**env, "OTHER_PRIVATE": "do-not-show"}, *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            self.assertEqual(len(result.stdout.splitlines()), 1)
            self.assertEqual(json.loads(result.stdout), expected)
        for args, env in (([], {SELECT: "do-not-show"}), (["--file", "do-not-show"], {}),
                          ([], {SELECT: "uldah-coast", IDS: "do-not-show"})):
            result = execute(env, *args)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("do-not-show", result.stderr)
            self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
