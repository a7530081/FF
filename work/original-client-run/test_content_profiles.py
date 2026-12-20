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
BRAY = "OF_DUTY_BRAY_TRIAL"
SYSTEMS = {"OF_LOCAL_SERVICES": "systems"}
DUTY_CORE = dict(OF_DUTY_HP_REFERENCE="1", OF_DUTY_HP_ESTIMATES="1",
                 OF_MOB_SKILLS="1", OF_FIELD_ACTION_RANGE="1", OF_DUTY_COMPANION_DODGE="1")
DUTY_CAST = {"OF_DUTY_CAST_TRIAL": "1"}
COPPER_FLOOR = {"OF_COPPERBELL_ARENA": "1"}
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
        self.assertEqual(len(profiles.PROFILES), 103)
        self.assertEqual(len(set(profiles.PROFILES)), 103)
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
        self.assertEqual(keys | DUTY_CORE.keys() | DUTY_CAST.keys() | COPPER_FLOOR.keys() |
                         profiles._VIGIL_FLAGS | {"OF_CITY_FLIGHT", "OF_CITY_FLIGHT_CONFIRM", "OF_SASTASHA_PRESENCE", "OF_E27_LOOT_COFFERS", "OF_DUTY_EOBJ_HANDLER", "OF_DUTY_SASTASHA_GATE", "OF_DUTY_ENTER_ARG", CONTEST, BRAY, profiles._TITAN,
            "OF_QB86", "OF_DUTY_GARUDA_TRIAL", "OF_SPARK_REPORT", "OF_QB62", "OF_QB63",
            "OF_QB64", "OF_QB65", "OF_WORKSHOP_TRIAL", "OF_QB5060", "OF_QB5061", "OF_DUTY_CASTRUM_TRIAL",
            "OF_DUTY_PRAETORIUM_TRIAL", "OF_DUTY_ULTIMA_TRIAL", "OF_DUTY_THUNDER_TRIAL",
            "OF_EXPANSION_TERRAIN", "OF_DAWN", "OF_CHASE", "OF_MOOGLE_ESCORT", "OF_DUTY_MOOGLE_TRIAL", "OF_DUTY_LEVIATHAN_TRIAL", "OF_THUNDER_PHASES",
            "OF_MARKET", "OF_CRATE", "OF_INTERCEPT", "OF_CROSSROADS", "OF_OATH", "OF_SEARCH65956",
            "OF_FORK65956", "OF_BANQUET"}, profiles.KEYS)
        self.assertEqual(len(keys), 61)
        self.assertEqual(len(all_quests), 69)
        self.assertTrue(all_quests.isdisjoint({66347, 70057, 69409, 70058}))

    def test_arr_handoff_standalone_source_and_limits(self):
        handoff = profiles.arr_handoff
        request = {SELECT: "arr-handoff"}
        expected = "65900,65901,65904,65965,65954,65956,65957,65958,65959,65960,65962,65963"
        for extra in ({}, {**SYSTEMS, **DEFAULTS}):
            initial = Guarded({**request, **extra}, OTHER_PRIVATE="unused")
            delta = profiles.resolve(initial)
            self.assertEqual(delta[IDS], expected)
            self.assertEqual(delta[LOCK], "0")
            self.assertTrue(delta.keys().isdisjoint(extra))
            self.assertTrue(handoff.enabled({**initial, **delta}))
            self.assertFalse(handoff.enabled({**initial, **delta, "OF_QUEST_BATTLE": "aid-win"}))
            for key in handoff.FLAGS:
                self.assertFalse(handoff.enabled({**initial, **delta, key: ""}), key)
        for key, value in ((IDS, expected), ("OF_QUEST_VARS_COMPLETE", "first"),
                           ("OF_CONTENT_PROFILE", "chapters-batch"), ("OF_QUEST_BATTLE", "aid-win"),
                           ("OF_MARSHAL", "1"), ("OF_PILLARS", "1"), ("OF_MARKET", "1"),
                           ("OF_PREGRANT", "1"), ("OF_MSQ_BATCH", "1"), ("OF_QUEST_LOCK_INTERIM", "1")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                profiles.resolve({**request, key: value})

    def test_arr_handoff_rejects_changed_inputs(self):
        read = profiles._dependency
        for file, mutate in (
                ("quests/trial/65959.json", lambda d: d["requirements"].update(previous=[65958])),
                ("quests/trial/scenes/65962.json", lambda d: d["interactions"].pop()),
                ("quests/trial/65954.json", lambda d: d["trial"]["eventEnemies"].pop()),
                ("npcs/145.json", lambda d: d["npcs"].clear()),
                ("npcs/351.json", lambda d: d.update(bg="wrong")),
                ("npcs/153.json", lambda d: d["eobjs"].clear()),
                ("quests/range-triggers.json", lambda d: d["rows"].clear())):
            def alter(name, limit):
                raw = read(name, limit)
                if name != file:
                    return raw
                doc = json.loads(raw)
                mutate(doc)
                return json.dumps(doc).encode()
            with self.subTest(file=file), patch.object(profiles, "_dependency", alter), self.assertRaises(ValueError):
                profiles.resolve({SELECT: "arr-handoff"})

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

    def test_banquet_adds_only_checked_trials(self):
        first = profiles.arr_profile.PROFILES + profiles.continuation.PROFILES
        cities = profiles.continuation.CITIES
        self.assertEqual(profiles.PROFILES[:45], first + tuple(c + "-contest" for c in cities))
        suffix = "66348,69401,66357,66358,66368,66384,66386,66391,66392"
        for city in cities:
            for flags in ({}, {**DEFAULTS, **SYSTEMS}):
                base = profiles.resolve({SELECT: city + "-contest", **flags})
                result = profiles.resolve({SELECT: city + "-banquet", **flags})
                self.assertEqual(result, {**base, IDS: base[IDS] + "," + suffix, BRAY: "1"})
                self.assertTrue(set(result[IDS].split(",")).isdisjoint({"66347", "66393", "66056"}))
                self.assertEqual(result[CONTEST], "1")
                self.assertEqual(result[LOCK], "0")
        for manual in ({BRAY: "1"}, {IDS: "66348"}, {"OF_DUTY_TITAN_TRIAL": "1"},
                       {"OF_SPARK_REPORT": "1"}, {"OF_QB_WIRE": "seq=early"},
                       {"OF_QUEST_REPORT_TRADE": "0"}, {"OF_QUEST_VARS_SEED": "off"}):
            with self.assertRaises(ValueError):
                profiles.resolve({SELECT: "limsa-banquet", **manual})

    def test_late_settings(self):
        for phase, key in (("campfire", "QB86"), ("wind", "SPARK_REPORT"), ("breakout", "QB62"),
                           ("council", "WORKSHOP_TRIAL")):
            self.assertEqual(profiles.resolve({SELECT: "uldah-" + phase})["OF_" + key], "1")
            with self.assertRaises(ValueError):
                profiles.resolve({SELECT: "limsa-return", "OF_" + key: "1"})
        original = profiles._dependency
        for path, old, new in (
                ("quests/trial/66540.json", b"66537", b"66522"),
                ("quest-battles/86.json", b"66503", b"66511"),
                ("spawns/encounters/1047.json", b"4246177", b"4246419")):
            def changed(name, limit):
                raw = original(name, limit)
                return raw.replace(old, new) if name == path else raw
            with patch.object(profiles, "_dependency", changed), self.assertRaises(ValueError):
                profiles.resolve({SELECT: "limsa-council"})

    def test_archon_and_finale_extend_the_three_city_profiles(self):
        finale_flags = dict(OF_DUTY_CASTRUM_TRIAL="1", OF_DUTY_PRAETORIUM_TRIAL="1",
                            OF_DUTY_ULTIMA_TRIAL="1", OF_QB5061="1")
        for city in ("uldah", "gridania", "limsa"):
            for defaults in ({}, {**DEFAULTS, **SYSTEMS}):
                with self.subTest(city=city, systems=bool(defaults)):
                    council = profiles.resolve({SELECT: city + "-council", **defaults})
                    archon = profiles.resolve({SELECT: city + "-archon", **defaults})
                    finale = profiles.resolve({SELECT: city + "-finale", **defaults})
                    self.assertEqual(archon, {**council, IDS: council[IDS] + ",70057", "OF_QB5060": "1"})
                    self.assertEqual(finale, {**archon, IDS: archon[IDS] + ",69408,69409,70058", **finale_flags})
                    ids = finale[IDS].split(",")
                    self.assertEqual(len(ids), len(set(ids)))
                    self.assertTrue(set(ids).isdisjoint({"66573", "66711", "69421"}))
                    full = {**defaults, **finale}
                    for k in ("OF_SCENES_NEW", "OF_QUEST_EOBJ", "OF_QUEST_EOBJ_SPAWN", "OF_QUEST_VARS",
                              "OF_DUTY", "OF_DUTY_COMBAT", "OF_QB_PROMPT", "OF_QUEST_EMOTE"):
                        self.assertEqual(full[k], "1")
                    self.assertEqual(full["OF_QUEST_BATTLE"], "instance")
                    self.assertEqual(full[LOCK], "0")
                    self.assertEqual(full["OF_DUTY_WIRE"], DEFAULTS["OF_DUTY_WIRE"])

    def test_dawn_reuses_finale_and_stops_at_66725(self):
        for city in ("uldah", "gridania", "limsa"):
            for defaults in ({}, {**DEFAULTS, **SYSTEMS}):
                with self.subTest(city=city, systems=bool(defaults)):
                    prior = profiles.resolve({SELECT: city + "-finale", **defaults})
                    delta = profiles.resolve({SELECT: city + "-dawn", **defaults})
                    self.assertEqual(delta, {**prior, IDS: prior[IDS] + ",69410", "OF_DAWN": "1", "OF_CHASE": "1"})
                    full = {**defaults, **delta}
                    for name in ("OF_QUEST_ALLOW_HANDOVER", "OF_QUEST_EVENT_ENEMIES", "OF_QUEST_VARS",
                                 "OF_QUEST_RANGE", "OF_QUEST_RANGE_FALLBACK", "OF_QUEST_VARS_SEED", "OF_SCENES_NEW"):
                        self.assertEqual(full[name], "1")
                    self.assertTrue(set(delta[IDS].split(",")).isdisjoint(
                        {"66711", "69411", "69412", "69413", "66725", "66726", "69421"}))
        self.assertEqual(profiles._SEGMENTS["dawn"][-5:], ((69410, "trial-scene"), (69411, "base"),
                         (69412, "base"), (69413, "base"), (66725, "base")))
        for key, value in (("OF_DAWN", "1"), ("OF_CHASE", "1"), ("OF_QUEST_ALLOW_HANDOVER", "0"),
                           ("OF_QUEST_EVENT_ENEMIES", "0"), ("OF_QUEST_RANGE", "0"), ("OF_QUEST_RANGE_FALLBACK", "0"),
                           ("OF_QUEST_VARS_COMPLETE", "first"), ("OF_QUEST_VARS_SEED", "off"), (IDS, "69410,66726")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                profiles.resolve({SELECT: "uldah-dawn", key: value})

    def test_escort_only_adds_66726_before_registration(self):
        for city in ("uldah", "gridania", "limsa"):
            for defaults in ({}, {**DEFAULTS, **SYSTEMS}):
                with self.subTest(city=city, systems=bool(defaults)):
                    previous = profiles.resolve({SELECT: city + "-dawn", **defaults})
                    escort = profiles.resolve({SELECT: city + "-escort", **defaults})
                    self.assertEqual(escort, {**previous, IDS: previous[IDS] + ",66726", "OF_MOOGLE_ESCORT": "1"})
                    self.assertEqual(escort[IDS].split(",")[-2:], ["69410", "66726"])
                    self.assertEqual(escort[IDS].split(",").count("66726"), 1)
                    self.assertTrue(set(escort[IDS].split(",")).isdisjoint({"66727", "66728"}))
                    effective = {**defaults, **escort}
                    for name in ("OF_DAWN", "OF_CHASE", "OF_QUEST_RANGE", "OF_QUEST_EOBJ", "OF_QUEST_EOBJ_SPAWN",
                                 "OF_QUEST_VARS", "OF_QUEST_RANGE_FALLBACK", "OF_SCENES_NEW"):
                        self.assertEqual(effective[name], "1")
                    self.assertEqual(effective["OF_DUTY_WIRE"], DEFAULTS["OF_DUTY_WIRE"])
        self.assertEqual(profiles._SEGMENTS["escort"], profiles._SEGMENTS["dawn"] + ((66726, "trial-scene"),))
        for key, value in (("OF_MOOGLE_ESCORT", "1"), ("OF_MOOGLE_REPLAY", "1"), ("OF_QUEST_EOBJ", "0"),
                           ("OF_QUEST_RANGE", "0"), ("OF_DUTY_WIRE", "finder"), ("OF_DUTY_MOOGLE_TRIAL", "1"),
                           ("OF_DUTY_AUTOWALK", "bosses"), ("OF_PREGRANT", "1"), (IDS, "66726,66727")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                profiles.resolve({SELECT: "limsa-escort", key: value})
        with self.assertRaises(ValueError):
            profiles.resolve({SELECT: "gridania-dawn", "OF_MOOGLE_ESCORT": "1"})

    def test_escort_rejects_bad_evidence_and_late_progression(self):
        read = profiles._dependency
        qfile = "quests/trial/66726.json"
        sfile = "quests/trial/scenes/66726.json"
        base = json.loads(read("quests/playable.json", 4*1024*1024))["quests"]
        def check():
            return profiles._checked_trials(base, ((66726, "trial-scene"),), 66725)
        self.assertEqual(check(), ["66726"])
        for path, mutate in (
                (qfile, lambda d: d["trial"].update(stopAt=8)),
                (qfile, lambda d: d["trial"].update(blocked=[])),
                (qfile, lambda d: d["trial"]["escort"].update(rangeProgress=True)),
                (qfile, lambda d: d["trial"]["escort"].update(guardLevelRow=4491855)),
                (qfile, lambda d: d["steps"][4]["interactions"][0].update(completesStep=True)),
                (qfile, lambda d: d["steps"][4]["targetEnpc"][0].update(levelRow=4491865)),
                (qfile, lambda d: d["steps"][6]["targetEobj"][0].update(levelRow=4550125)),
                (sfile, lambda d: d["interactions"][4].update(hostBranch="retry")),
                (sfile, lambda d: d["interactions"][-1].update(playPlan=[{"scene": 24}])),
                (qfile, lambda d: d["requirements"].update(previous=[69413])),
                (qfile, lambda d: d["instances"][0].update(cfcId=77)),
                (qfile, lambda d: d["steps"][7].update(dutyClearCfcId=77)),
                (qfile, lambda d: d["steps"][8].update(scenes=[{"scene": 25}])),
                (qfile, lambda d: d["steps"][-1].update(interactions=[{"actorId": 1007862}])),
                (sfile, lambda d: d["interactions"].append({"sequence": 255, "headScene": 35})),
                ("npcs/133.json", lambda d: d.update(npcs=[])),
                ("npcs/152.json", lambda d: d.update(eobjs=[])),
                ("quests/range-triggers.json", lambda d: d.update(rows=[])),
                ("quests/quest-vars.json", lambda d: d.update(quests=[]))):
            def changed(key, limit):
                raw = read(key, limit)
                if key != path:
                    return raw
                doc = json.loads(raw)
                mutate(doc)
                return json.dumps(doc).encode()
            with self.subTest(path=path), patch.object(profiles, "_dependency", changed), self.assertRaises(ValueError):
                check()

    def test_crown_shared_quest_and_manual_finder(self):
        self.assertEqual(profiles._SEGMENTS["crown"], profiles._SEGMENTS["escort"])
        self.assertEqual(profiles._STAGE_FLAGS["crown"],
                         profiles._STAGE_FLAGS["escort"] | {"OF_DUTY_MOOGLE_TRIAL"})
        self.assertEqual({name for name in profiles.PROFILES if name.endswith("-crown")},
                         {"uldah-crown", "gridania-crown", "limsa-crown"})
        for city in ("uldah", "gridania", "limsa"):
            for extra in ({}, {**DEFAULTS, **SYSTEMS, profiles.CONTENT: "chapters-batch"}):
                with self.subTest(city=city, chapters=bool(extra)):
                    request = Guarded({SELECT: city + "-crown", **extra}, OTHER_PRIVATE="unused")
                    delta = profiles.resolve(request)
                    self.assertFalse(delta.keys() & (extra.keys() - {"OF_DUTY_WIRE"}))
                    effective = {**extra, **delta}
                    self.assertEqual(delta[IDS].split(",")[-2:], ["69410", "66726"])
                    self.assertEqual(delta[IDS].split(",").count("66726"), 1)
                    self.assertFalse({"66727", "66728", "69421"}.intersection(delta[IDS].split(",")))
                    self.assertEqual(delta["OF_DUTY_WIRE"], "spawnid,acs-late,finder,finder-929")
                    self.assertEqual("OF_MSQ_BATCH" in delta, bool(extra))
                    self.assertNotIn("66726", delta.get("OF_EXPANSION_QUEST_TRIAL", "").split(","))
                    for key in ("OF_MOOGLE_ESCORT", "OF_DUTY_MOOGLE_TRIAL", "OF_DAWN", "OF_CHASE",
                                "OF_DUTY", "OF_DUTY_COMBAT", "OF_EXPANSION_TERRAIN", "OF_SCENES_NEW",
                                "OF_QUEST_EOBJ", "OF_QUEST_EOBJ_SPAWN", "OF_QUEST_RANGE"):
                        self.assertEqual(effective[key], "1")
                    self.assertNotIn("OF_DUTY_THUNDER_TRIAL", delta)

    def test_crown_refuses_manual_selection(self):
        for key, value in (("OF_DUTY_MOOGLE_TRIAL", "1"), ("OF_MOOGLE_ESCORT", "1"), ("OF_MOOGLE_REPLAY", "1"),
                           ("OF_THUNDER_PHASES", "1"), ("OF_DUTY_WIRE", "spawnid,acs-late,finder,finder-929"),
                           ("OF_DUTY_WIRE", "spawnid,acs-late,finder-auto"), ("OF_DUTY_WIRE", "finder-797"),
                           ("OF_DUTY_WIRE", "finder-only-66"), ("OF_DUTY_COMBAT", "0"), ("OF_DUTY", "0"),
                           ("OF_SCENES_NEW", "0"), ("OF_EXPANSION_TERRAIN", "0"), ("OF_PREGRANT", "1"),
                           (IDS, "66726")):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                profiles.resolve({SELECT: "limsa-crown", key: value})
        for route in ("", "uldah-escort"):
            with self.assertRaises(ValueError):
                profiles.resolve({SELECT: route, "of_duty_moogle_trial": "1"})

    def test_crown_rejects_incomplete_entry_return_report_and_actors(self):
        qfile = "quests/trial/66726.json"
        sfile = "quests/trial/scenes/66726.json"
        read = profiles._dependency
        base = json.loads(read("quests/playable.json", 4*1024*1024))["quests"]
        def check():
            return profiles._checked_trials(base, ((66726, "trial-scene"),), 66725, crown=True)
        self.assertEqual(check(), ["66726"])
        for path, change in (
                (qfile, lambda d: d["trial"].pop("continuation")),
                (qfile, lambda d: d["trial"].update(stopAt=8)),
                (qfile, lambda d: d["trial"]["continuation"].update(switch="OF_MOOGLE_ESCORT")),
                (qfile, lambda d: d["steps"][7].update(dutyClearCfcId=None)),
                (qfile, lambda d: d["steps"][7].update(instanceContentRow=20022)),
                (qfile, lambda d: d["steps"][8].update(arrivalTerritory=153)),
                (qfile, lambda d: d["steps"][8]["interactions"][0].update(completesStep=True)),
                (qfile, lambda d: d["steps"][-1]["targetEnpc"][0].update(levelRow=4307835)),
                (sfile, lambda d: d["interactions"][-2].update(trigger="talk")),
                (sfile, lambda d: d["interactions"][-1].update(headScene=32)),
                ("duties/index.json", lambda d: d.update(duties=[])),
                ("duties/cfc-66.json", lambda d: d["duty"].update(totalPlayers=4)),
                ("duties/cfc-66.json", lambda d: d.update(observedOnlyNames=[])),
                ("duties/result-contracts/66.json", lambda d: d["objectives"][1].update(acceptsClear=True)),
                ("duties/result-contracts/66.json", lambda d: d.update(registered=True)),
                ("npcs/153.json", lambda d: d.update(npcs=[])),
                ("bnpc-models-moogle.json", lambda d: d["bases"]["14627"].update(scale=3.0))):
            doc = json.loads(read(path, 1024*1024))
            change(doc)
            def changed(key, limit):
                return json.dumps(doc).encode() if key == path else read(key, limit)
            with self.subTest(path=path), patch.object(profiles, "_dependency", changed), self.assertRaises(ValueError):
                check()
        exists = profiles._exists
        with patch.object(profiles, "_exists", lambda key: key == "spawns/1067.json" or exists(key)), self.assertRaises(ValueError):
            check()

    def test_tidal_single_quest_manual_finder_and_room(self):
        expected = {**profiles.arr_profile._COMMON, IDS: "66897", LOCK: "0",
                    "OF_DUTY_LEVIATHAN_TRIAL": "1", "OF_DUTY_COMBAT": "1",
                    "OF_DUTY_WIRE": "spawnid,acs-late,finder,finder-929",
                    "OF_EXPANSION_TERRAIN": "1", "OF_ROOM_WARP": "1"}
        self.assertEqual(profiles.PROFILES.count("tidal-check"), 1)
        for extra in ({}, DEFAULTS, {**SYSTEMS, **DEFAULTS}):
            request = Guarded({SELECT: "tidal-check", **extra}, OTHER_PRIVATE="unused")
            delta = profiles.resolve(request)
            self.assertEqual(delta, {k: v for k, v in expected.items() if extra.get(k) != v})
            self.assertFalse({"OF_MSQ_BATCH", "OF_DUTY_MOOGLE_TRIAL", "OF_DUTY_THUNDER_TRIAL",
                              "OF_PREGRANT", "OF_EXPANSION_QUEST_TRIAL"}.intersection(delta))

    def test_tidal_refuses_manual_selection_and_mixed_chapters(self):
        for key, value in ((profiles.CONTENT, "chapters-batch"), ("OF_MSQ_BATCH", "1"),
                           ("OF_DUTY_LEVIATHAN_TRIAL", "1"), ("OF_DUTY_THUNDER_TRIAL", "1"),
                           ("OF_LEVIATHAN_REPLAY", "1"), ("OF_NO_TRAVEL", "1"), ("OF_ROOM_WARP", "0"),
                           ("OF_NO_QUESTS", "1"), ("OF_QUEST_VARS", "0"), ("OF_SCENES_NEW", "0"),
                           ("OF_DUTY", "0"), ("OF_DUTY_COMBAT", "0"), ("OF_EXPANSION_TERRAIN", "0"),
                           ("OF_DUTY_WIRE", "finder-auto"), ("OF_DUTY_WIRE", "finder-only-72"),
                           ("OF_DUTY_WIRE", "finder-797"), (IDS, "66897"), ("OF_PREGRANT", "1")):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                profiles.resolve({SELECT: "tidal-check", key: value})

    def test_tidal_rejects_unverified_room_duty_or_report(self):
        qfile = "quests/trial/66897.json"
        sfile = "quests/trial/scenes/66897.json"
        read = profiles._dependency
        for path, change in (
                (qfile, lambda d: d["requirements"].update(previous=[])),
                (qfile, lambda d: d["steps"][1].update(dutyClearCfcId=72)),
                (qfile, lambda d: d["steps"][1].update(listener=5020000)),
                (qfile, lambda d: d["steps"][1].update(arrivalTerritory=198)),
                (qfile, lambda d: d["steps"][-1]["interactions"][-1].update(completesStep=True)),
                (sfile, lambda d: d["interactions"][0]["playPlan"].reverse()),
                (sfile, lambda d: d["interactions"][-1].update(headScene=15)),
                ("npcs/135.json", lambda d: d.update(npcs=[])),
                ("npcs/129.json", lambda d: d.update(npcs=[])),
                ("npcs/198.json", lambda d: d.update(npcs=[])),
                ("travel/room-warps.json", lambda d: d.update(records=[])),
                ("duties/cfc-72.json", lambda d: d["duty"].update(totalPlayers=4)),
                ("duties/cfc-72.json", lambda d: d.update(observedOnlyNames=[])),
                ("duties/result-contracts/72.json", lambda d: d.update(registered=True)),
                ("duties/blk-duty-bosses/boss-72.json", lambda d: d.update(notSequenced=[])),
                ("bnpc-models-leviathan.json", lambda d: d["bases"]["2694"].update(modelChara=305))):
            doc = json.loads(read(path, 1024*1024))
            change(doc)
            def changed(key, limit):
                return json.dumps(doc).encode() if key == path else read(key, limit)
            with self.subTest(path=path), patch.object(profiles, "_dependency", changed), self.assertRaises(ValueError):
                profiles.resolve({SELECT: "tidal-check"})

    def test_thunder_separate_finder_and_no_replay(self):
        expected = {IDS: "69421", LOCK: "0", "OF_DUTY_THUNDER_TRIAL": "1", "OF_DUTY_COMBAT": "1",
                    "OF_QUEST_RANGE": "1", "OF_QUEST_RANGE_FALLBACK": "1", "OF_EXPANSION_TERRAIN": "1",
                    "OF_DUTY_WIRE": "spawnid,acs-late,finder,finder-929,finder-only-77"}
        for defaults in ({}, DEFAULTS, {**DEFAULTS, **SYSTEMS}):
            env = Guarded({SELECT: "thunder-check", **defaults}, OTHER_PRIVATE="unused")
            before = env.copy()
            delta = profiles.resolve(env)
            self.assertEqual(env, before)
            self.assertEqual(delta, expected if defaults else {**profiles.arr_profile._COMMON, **expected})
            with self.assertRaises(ValueError):
                profiles.resolve({**env, **delta})
        for manual in ({IDS: "69421"}, {"OF_THUNDER_REPLAY": "1"}, {"OF_DUTY_COMBAT": "0"},
                       {"OF_QUEST_RANGE_FALLBACK": "0"}, {"OF_QUEST_RANGE": "0"}, {"OF_SCENES_NEW": "0"},
                       {"OF_EXPANSION_TERRAIN": "0"}, {"OF_DUTY_WIRE": "spawnid,acs-late,finder"},
                       {profiles.CONTENT: "chapters"}, {"OF_DUTY_THUNDER_TRIAL": "1"}, {"OF_QB5060": "1"}):
            with self.subTest(manual=manual), self.assertRaises(ValueError):
                profiles.resolve({SELECT: "thunder-check", **manual})

    def test_thunder_phases_only_adds_the_reinforcement_switch(self):
        phase = "OF_THUNDER_PHASES"
        for defaults in ({}, DEFAULTS, {**DEFAULTS, **SYSTEMS}):
            regular = profiles.resolve({SELECT: "thunder-check", **defaults})
            alternate = profiles.resolve({SELECT: "thunder-phases-check", **defaults})
            self.assertNotIn(phase, regular)
            self.assertEqual(alternate, {**regular, phase: "1"})
        for profile in ("thunder-check", "thunder-phases-check", "limsa-dawn", "uldah-sastasha-check"):
            for value in ("0", "1"):
                with self.subTest(profile=profile, value=value), self.assertRaises(ValueError):
                    profiles.resolve({SELECT: profile, phase: value})

    def test_thunder_phases_refuses_missing_wrong_or_equipped_actor(self):
        read = profiles._dependency
        regular = profiles.resolve({SELECT: "thunder-check"})
        for change in (None, dict(modelChara=345), dict(modelType=1), dict(scale=1.2), dict(scale=True),
                       dict(gear=[]), dict(npcEquip=0), dict(customize26=[]), dict(other=0)):
            def variant(key, limit):
                raw = read(key, limit)
                if key != "bnpc-models-trials.json":
                    return raw
                doc = json.loads(raw)
                if change is None:
                    del doc["bases"]["2989"]
                else:
                    doc["bases"]["2989"].update(change)
                return json.dumps(doc).encode()
            with self.subTest(change=change), patch.object(profiles, "_dependency", variant):
                self.assertEqual(profiles.resolve({SELECT: "thunder-check"}), regular)
                with self.assertRaisesRegex(ValueError, "reinforcement model"):
                    profiles.resolve({SELECT: "thunder-phases-check"})

    def test_archon_and_finale_refuse_manual_activations(self):
        for key, value in (("OF_QB5060", "1"), ("OF_QB5061", "1"), ("OF_DUTY_CASTRUM_TRIAL", "1"),
                           ("OF_DUTY_PRAETORIUM_TRIAL", "1"), ("OF_DUTY_ULTIMA_TRIAL", "1"),
                           ("OF_QB_BIND", "strict"), ("OF_QB_WIRE", "seq=early,noenemies"),
                           ("OF_QB_PROMPT_WIRE", "check=none"), ("OF_DUTY_COMBAT", "0"),
                           ("OF_QUEST_EOBJ_SPAWN", "0"), ("OF_NO_TRAVEL", "1"), (LOCK, "1")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                profiles.resolve({SELECT: "limsa-finale", key: value})

    def test_late_profiles_refuse_wrong_or_ambiguous_sources(self):
        read, exists = profiles._dependency, profiles._exists
        for name, path, mutate in (
            ("uldah-archon", "quest-battles/instance-qb5060.json", lambda d: d["battles"][0].update(cfc=867)),
            ("uldah-archon", "bnpc-models-trials.json", lambda d: d["bases"].pop("1872")),
            ("uldah-archon", "quests/trial/70057.json", lambda d: d["steps"][3].update(targetEobj=[])),
            ("uldah-archon", "duties/e27-2x-b/865.json", lambda d: d["duty"].update(territoryType=140)),
            ("uldah-archon", "quests/trial/70057.json", lambda d: d["steps"][4].update(arrivalTerritory=1049)),
            ("uldah-archon", "quests/trial/scenes/70057.json", lambda d: d["interactions"].pop()),
            ("gridania-finale", "quest-battles/instance-bindings.json",
             lambda d: d["battles"].append(dict(questBattleId=5061, questId=70058))),
            ("gridania-finale", "quests/trial/70058.json", lambda d: d["steps"][4].update(dutyClearCfcId=16)),
            ("gridania-finale", "npcs/1053.json", lambda d: d.update(npcs=[])),
            ("gridania-finale", "spawns/encounters/1043.json", lambda d: d.update(ambient=[])),
            ("gridania-finale", "duties/cfc-16.json", lambda d: d["duty"].update(territoryType=1048)),
            ("gridania-finale", "spawns/encounters/1048.json", lambda d: d["ambient"].pop()),
            ("limsa-dawn", "quests/trial/69410.json", lambda d: d["trial"].update(eventEnemies=[])),
            ("limsa-dawn", "quests/trial/69410.json", lambda d: d["steps"][3]["targetEnpc"].reverse()),
            ("limsa-dawn", "quests/trial/scenes/69410.json",
             lambda d: next(i for i in d["interactions"] if i["sequence"] == 5).update(completesStep=True)),
            ("limsa-dawn", "quests/range-triggers.json", lambda d: d.update(rows=[])),
            ("limsa-dawn", "quests/scenes/69412.json",
             lambda d: next(i for i in d["interactions"] if i["sequence"] == 255).update(tradeItems=[])),
            ("limsa-dawn", "quests/playable.json",
             lambda d: next(i for i in d["quests"] if i["questId"] == 66725)["requirements"].update(previous=[69412])),
            ("limsa-dawn", "npcs/205.json", lambda d: d.update(npcs=[])),
            ("limsa-dawn", "spawns/encounters/1048.json", lambda d: d.update(ambient=[])),
            ("thunder-check", "quests/trial/69421.json", lambda d: d["steps"][5].update(dutyClearCfcId=77)),
            ("thunder-check", "bnpc-models-trials.json", lambda d: d["bases"].pop("2987")),
            ("thunder-check", "quests/range-triggers.json", lambda d: d.update(rows=[])),
            ("thunder-check", "duties/cfc-77.json", lambda d: d["duty"].update(totalPlayers=4)),
            ("thunder-check", "duties/result-contracts/77.json", lambda d: d.update(clearSequence=[6])),
            ("thunder-check", "encounters/e28-arr-d4/77.json", lambda d: d.update(bosses=[])),
            ("thunder-check", "duties/blk-duty-bosses/boss-77.json", lambda d: d.update(bosses=[])),
            ("thunder-check", "monster-hp-v3.json", lambda d: d.update(maxHpByLevel=[])),
        ):
            def changed(key, limit):
                raw = read(key, limit)
                if key != path:
                    return raw
                doc = json.loads(raw)
                mutate(doc)
                return json.dumps(doc).encode()
            with self.subTest(path=path), patch.object(profiles, "_dependency", changed), self.assertRaises(ValueError):
                profiles.resolve({SELECT: name})
        for name, path in (("limsa-finale", "spawns/1044.json"), ("limsa-finale", "spawns/1048.json"),
                           ("limsa-finale", "quests/trial/66573.json"), ("limsa-finale", "quests/trial/66711.json"),
                           ("limsa-dawn", "quests/trial/69411.json"), ("limsa-dawn", "quests/trial/66725.json"),
                           ("limsa-dawn", "quests/scenes/69413.json"), ("limsa-dawn", "quests/trial/scenes/69410.json"),
                           ("limsa-archon", "quests/trial/scenes/70057.json"), ("thunder-check", "npcs/152.json"),
                           ("thunder-check", "spawns/374.json"), ("thunder-check", "spawns/encounters/374.json")):
            with self.subTest(path=path), patch.object(profiles, "_exists", lambda p: exists(p) != (p == path)):
                with self.assertRaises(ValueError):
                    profiles.resolve({SELECT: name})

    def test_data_directory_only_accepts_the_project_share(self):
        root = profiles._ROOT
        target = root / "data"
        cache = root / "work/codex/cache"
        session = cache / "live-0123abcd"
        self.assertEqual(profiles._data_directory(root), target / "original-client")
        with patch.object(Path, "resolve", autospec=True, return_value=target):
            self.assertEqual(profiles._data_directory(session), target / "original-client")
            for other in (cache / "live-123", root / "different/live-0123abcd"):
                self.assertEqual(profiles._data_directory(other), other / "data/original-client")
        with patch.object(Path, "resolve", autospec=True, return_value=root / "other"):
            with self.assertRaises(ValueError):
                profiles._data_directory(session)
            with self.assertRaises(ValueError):
                profiles._exists("quests/playable.json")
        with patch.object(Path, "resolve", autospec=True, side_effect=(target, root / "other")):
            with self.assertRaises(ValueError):
                profiles._data_directory(session)

    def test_sastasha_check_only_adds_observation_options(self):
        for city in ("uldah", "limsa", "gridania"):
            name = city + "-sastasha"
            for defaults in ({}, DEFAULTS, {**DEFAULTS, **SYSTEMS}):
                plain = profiles.resolve({SELECT: name, **defaults})
                self.assertFalse(plain.keys() & profiles._PROBE_FLAGS.keys())
                check = profiles.resolve({SELECT: name + "-check", **defaults})
                self.assertEqual(check, {**plain, **DUTY_CORE, "OF_DUTY_SASTASHA_GATE": "1", "OF_SASTASHA_PRESENCE": "1", "OF_E27_LOOT_COFFERS": "1",
                    "OF_DUTY_EOBJ_HANDLER": "coral", "OF_DUTY_ENTER_ARG": "1", "OF_DUTY_WIRE": "spawnid,acs-late,finder"})
                self.assertIn("65781", check[IDS].split(","))
            for key, value in (("OF_DUTY_WIRE", "finder-auto"), ("OF_DUTY_COMBAT", "0"),
                               ("OF_SASTASHA_PRESENCE", "1"), ("OF_E27_LOOT_COFFERS", "1"),
                               ("OF_DUTY_SASTASHA_GATE", "1"), ("OF_DUTY_EOBJ_HANDLER", "coral"), ("OF_DUTY_ENTER_ARG", "1")):
                with self.assertRaises(ValueError):
                    profiles.resolve({SELECT: name + "-check", key: value})

    def test_manual_finder_and_city_fares_after_the_first_duty(self):
        for city in ("uldah", "limsa", "gridania"):
            for route, cfc, quest in (("tamtara", 2, "66213"), ("copperbell", 3, "66196")):
                original = city + "-" + route
                checked = original + "-check"
                for base in ({}, DEFAULTS, {**DEFAULTS, **SYSTEMS}):
                    plain = profiles.resolve({SELECT: original, **base})
                    trial = profiles.resolve({SELECT: checked, **base})
                    self.assertFalse(plain.keys() & profiles._CITY_TRAVEL.keys())
                    combat = {**DUTY_CORE, **DUTY_CAST, **(COPPER_FLOOR if cfc == 3 else {})}
                    self.assertEqual(trial, {**plain, **combat, "OF_CITY_FLIGHT": "1", "OF_CITY_FLIGHT_CONFIRM": "1",
                                             "OF_DUTY_WIRE": f"spawnid,acs-late,finder,finder-929,finder-only-{cfc}"})
                    self.assertIn(quest, trial[IDS].split(","))
                    self.assertFalse(trial.keys() & profiles._PROBE_FLAGS.keys())
                for k, v in (("OF_DUTY_COMBAT", "0"), ("OF_DUTY_WIRE", "finder-auto"),
                             ("OF_DUTY_WIRE", "finder,finder-929"), *profiles._CITY_TRAVEL.items(), *profiles._PROBE_FLAGS.items()):
                    with self.assertRaises(ValueError):
                        profiles.resolve({SELECT: checked, k: v})

    def test_early_duty_combat_is_explicit_and_scoped(self):
        combat = {**DUTY_CORE, **DUTY_CAST, **COPPER_FLOOR}
        for city in ("uldah", "limsa", "gridania"):
            for duty in ("sastasha", "tamtara", "copperbell"):
                route = city + "-" + duty
                request = {SELECT: route + "-check", **DEFAULTS}
                wanted = set(DUTY_CORE)
                if duty != "sastasha":
                    wanted.update(DUTY_CAST)
                if duty == "copperbell":
                    wanted.update(COPPER_FLOOR)
                with self.subTest(route=route):
                    self.assertFalse(profiles.resolve({SELECT: route}).keys() & combat.keys())
                    actual = profiles.resolve(request)
                    self.assertEqual({k: actual[k] for k in combat if k in actual},
                                     dict.fromkeys(wanted, "1"))
                    self.assertFalse(actual.keys() & {"OF_LOCAL_SERVICES", "OF_DUTY_HP_HISTORICAL",
                                     "OF_HOUSING", "OF_SAUCER", "OF_STORE", "OF_DUTY_AUTOWALK"})
                    self.assertEqual(profiles.resolve({**request, **SYSTEMS}), actual)
                    for key in wanted:
                        with self.subTest(flag=key), self.assertRaises(ValueError):
                            profiles.resolve({**request, key: "0"})
                    for key in set(combat) - wanted:
                        with self.subTest(extra=key), self.assertRaises(ValueError):
                            profiles.resolve({**request, key: "1"})

    def test_early_duty_checks_require_matching_combat_files(self):
        cases = (("sastasha", "monster-skills.json"),
                 ("sastasha", "spawns/encounters/duty-hp-reference.json"),
                 ("tamtara", "spawns/encounters/duty-hp-cohorts.json"),
                 ("copperbell", "spawns/encounters/duty-cast-rules.json"),
                 ("tamtara", "encounters/e28-arr-d1/cfc2-tam-tara.json"),
                 ("copperbell", "encounters/e28-arr-d1/cfc3-copperbell.json"))
        exists = profiles._exists
        for duty, missing in cases:
            route = "uldah-" + duty
            with self.subTest(path=missing), patch.object(
                    profiles, "_exists", lambda rel: rel != missing and exists(rel)):
                with self.assertRaises(ValueError):
                    profiles.resolve({SELECT: route + "-check"})
                self.assertIn(IDS, profiles.resolve({SELECT: route}))
                if duty != "sastasha" and "cast" in missing:
                    self.assertIn(IDS, profiles.resolve({SELECT: "uldah-sastasha-check"}))

    def test_return(self):
        for city in ("limsa", "uldah", "gridania"):
            for flags in ({}, {**DEFAULTS, **SYSTEMS}):
                expected = profiles.resolve({SELECT: city + "-vigil", **flags})
                expected[IDS] += ",66492"
                self.assertEqual(profiles.resolve({SELECT: city + "-return", **flags}), expected)
        original = profiles._dependency
        def changed(name, limit):
            raw = original(name, limit)
            if name == "quests/trial/66492.json":
                data = json.loads(raw)
                data["requirements"]["previous"] = [66489]
                return json.dumps(data).encode()
            return raw
        with patch.object(profiles, "_dependency", changed), self.assertRaises(ValueError):
            profiles.resolve({SELECT: "uldah-return"})

    def test_vigil(self):
        for city in ("limsa", "uldah", "gridania"):
            for flags in ({}, {**DEFAULTS, **SYSTEMS}):
                expected = profiles.resolve({SELECT: city + "-highlands", **flags})
                expected[IDS] += ",66448,66463,66475,66476,66477,66488"
                expected.update(OF_QB60="1", OF_QB61="1", OF_DUTY_VIGIL_TRIAL="1")
                self.assertEqual(profiles.resolve({SELECT: city + "-vigil", **flags}), expected)
        for key in profiles._VIGIL_FLAGS:
            with self.assertRaises(ValueError):
                profiles.resolve({SELECT: "limsa-highlands", key: "1"})
        original = profiles._dependency
        def changed(name, limit):
            raw = original(name, limit)
            if name != "spawns/encounters/1042.json":
                return raw
            return raw.replace(b"4001014", b"4270034")
        with patch.object(profiles, "_dependency", changed), self.assertRaises(ValueError):
            profiles.resolve({SELECT: "limsa-vigil"})

    def test_highlands(self):
        for city in ("limsa", "uldah", "gridania"):
            for flags in ({}, {**DEFAULTS, **SYSTEMS}):
                expected = profiles.resolve({SELECT: city + "-aftermath", **flags})
                expected[IDS] += ",66054,66422,66425,66426,66446,66447"
                self.assertEqual(profiles.resolve({SELECT: city + "-highlands", **flags}), expected)

    def test_aftermath(self):
        for city in ("limsa", "uldah", "gridania"):
            for flags in ({}, {**DEFAULTS, **SYSTEMS}):
                expected = profiles.resolve({SELECT: city + "-titan", **flags})
                expected[IDS] += ",66053,66412"
                self.assertEqual(profiles.resolve({SELECT: city + "-aftermath", **flags}), expected)
        original = profiles._dependency
        for path, mutate in (
            ("quests/trial/66053.json", lambda d: d["requirements"].update(previous=[66392])),
            ("quests/trial/66412.json", lambda d: d["steps"][2]["targetEnpc"].pop()),
            ("quests/trial/scenes/66412.json", lambda d: d["interactions"][2]["actor"].update(id=1006347)),
            ("quests/trial/scenes/66412.json", lambda d: d["interactions"][6]["actor"].update(id=1006349)),
            ("quests/trial/scenes/66412.json", lambda d: d["interactions"][11].update(scenes=[])),
            ("quests/scenes/66414.json", lambda d: d.update(interactions=[]))):
            def changed(name, limit):
                raw = original(name, limit)
                if name != path:
                    return raw
                doc = json.loads(raw)
                mutate(doc)
                return json.dumps(doc).encode()
            with self.subTest(path=path), patch.object(profiles, "_dependency", changed):
                with self.assertRaises(ValueError):
                    profiles.resolve({SELECT: "limsa-aftermath"})

    def test_titan_is_an_explicit_extension(self):
        for city in ("limsa", "uldah", "gridania"):
            for flags in ({}, {**DEFAULTS, **SYSTEMS}):
                expected = profiles.resolve({SELECT: city + "-banquet", **flags})
                expected[IDS] += ",66393"
                expected[profiles._TITAN] = "1"
                self.assertEqual(profiles.resolve({SELECT: city + "-titan", **flags}), expected)
        with self.assertRaises(ValueError):
            profiles.resolve({SELECT: "uldah-titan", profiles._TITAN: "1"})
        original = profiles._dependency
        for path, mutate in (
            ("duties/cfc-57.json", lambda d: d["duty"].update(levelSync=35)),
            ("quests/trial/66393.json", lambda d: d["requirements"].update(previous=[66391])),
            ("spawns/encounters/1046.json", lambda d: d["ambient"].extend(d["ambient"][:]))):
            def replace(name, limit):
                raw = original(name, limit)
                if name != path:
                    return raw
                doc = json.loads(raw)
                mutate(doc)
                return json.dumps(doc).encode()
            with self.subTest(path=path), patch.object(profiles, "_dependency", replace):
                with self.assertRaises(ValueError):
                    profiles.resolve({SELECT: "limsa-titan"})

    def test_banquet_refuses_changed_progression(self):
        read = profiles._dependency
        for path, mutate in (
            ("quests/trial/66348.json", lambda d: d["requirements"].update(previous=[])),
            ("quests/trial/66368.json", lambda d: d["steps"][3].update(dutyClearCfcId=6)),
            ("quests/trial/scenes/66391.json", lambda d: d.update(questId=66392)),
            ("quests/scenes/66367.json", lambda d: d.update(interactions=[])),
            ("duties/cfc-8.json", lambda d: d["duty"].update(territoryType=1040)),
            ("spawns/encounters/1041.json", lambda d: d.update(ambient=[])),
        ):
            def modified(key, limit):
                raw = read(key, limit)
                if key != path:
                    return raw
                doc = json.loads(raw)
                mutate(doc)
                return json.dumps(doc).encode()
            with self.subTest(path=path), patch.object(profiles, "_dependency", modified):
                with self.assertRaises(ValueError):
                    profiles.resolve({SELECT: "limsa-banquet"})
        with patch.object(profiles, "_banquet_trials", side_effect=AssertionError):
            self.assertNotIn(BRAY, profiles.resolve({SELECT: "uldah-contest"}))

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
                           ("gridania-contest", "quests/trial/66347.json"),
                           ("limsa-banquet", "quests/trial/66348.json"),
                           ("limsa-banquet", "quests/trial/66350.json"),
                           ("limsa-banquet", "quests/trial/scenes/66386.json"),
                           ("uldah-banquet", "quests/trial/scenes/66391.json"),
                           ("gridania-banquet", "quests/scenes/66391.json"),
                           ("limsa-banquet", "duties/cfc-8.json"),
                           ("limsa-banquet", "spawns/encounters/1041.json"),
                           ("limsa-banquet", "spawns/1041.json")):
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

    def test_chapters_batch_named_profile(self):
        expected = dict.fromkeys(("OF_" + name for name in """
            EXPANSION_ROUTES EXPANSION_TERRAIN SCENES_NEW E27_EXPANSION_NPCS E27_HW_398
            QUEST_ALLOW_HANDOVER QUEST_ITEM_RECEIPTS QUEST_VARS QUEST_REPORT_TRADE QUEST_EMOTE
            HW_SUPPLY_397 HW_PATROL_401 QUEST_EOBJ QUEST_EOBJ_SPAWN QUEST_EVENT_ENEMIES
            EXPANSION_SCENE_PROOF MSQ_BATCH
        """.split()), "1")
        expected[LOCK] = "0"
        expected["OF_EXPANSION_QUEST_TRIAL"] = (
            "67125,67127,67132,67136,67149,67178,67778,67891,69546,69549,69550,70062,67122,67129,67121,67128")
        self.assertEqual(set(expected) | set(profiles._JOB_SWITCHES), profiles.CHAPTER_KEYS)
        self.assertEqual(profiles.CHAPTER_PROFILES.count("chapters-batch"), 1)
        for extra in ({}, SYSTEMS, {**SYSTEMS, **DEFAULTS}):
            env = Guarded({**extra, profiles.CONTENT: "chapters-batch"}, OTHER_PRIVATE="unused")
            delta = profiles.resolve(env)
            self.assertEqual(delta, {k: v for k, v in expected.items() if extra.get(k) != v})
            self.assertNotIn(IDS, delta)
            self.assertFalse(delta.keys() & profiles._LATE_FLAGS)

    def test_qualification_is_a_standalone_named_selection(self):
        for env in ({}, SYSTEMS, {**DEFAULTS, **SYSTEMS}):
            base = profiles.resolve({**env, profiles.CONTENT: "chapters-batch"})
            request = {**env, profiles.CONTENT: "chapters-jobs"}
            overlay = profiles.resolve(request)
            self.assertEqual({**env, **overlay}, {**env, **base, "OF_HW_JOBS": "1", "OF_HW_ENTRY": "1",
                "OF_HW_QUALIFICATION": "1", "OF_HW_QUESTS": "1", "OF_OPTIONAL_JOBS": "MCH,DRK,AST",
                "OF_CLASS_CHANGE": "1", "OF_SOUL_CRYSTALS": "1"})
            for key, value in ((SELECT,"uldah-escort"), ("OF_HW_ENTRY","1"), ("OF_OPTIONAL_JOBS","AST"),
                               ("OF_SOUL_CRYSTALS","0"), ("OF_PLAYER_STATS","0"), ("OF_FIELD_DRAFT","1")):
                with self.assertRaises(ValueError):
                    profiles.resolve({**request, key:value})

    def test_chapters_batch_with_escort(self):
        for city in ("uldah", "gridania", "limsa"):
            with self.subTest(city=city):
                env = {**DEFAULTS, **SYSTEMS, SELECT: city + "-escort", profiles.CONTENT: "chapters-batch"}
                delta = profiles.resolve(env)
                self.assertFalse(delta.keys() & env.keys())
                self.assertEqual(delta[IDS].split(",")[-2:], ["69410", "66726"])
                self.assertEqual(delta[IDS].split(",").count("66726"), 1)
                self.assertNotIn("66726", delta["OF_EXPANSION_QUEST_TRIAL"].split(","))
                self.assertFalse({"66727", "66728", "69421"}.intersection(delta[IDS].split(",")))
                for key in ("OF_MOOGLE_ESCORT", "OF_DAWN", "OF_CHASE", "OF_E27_EXPANSION_NPCS",
                            "OF_EXPANSION_TERRAIN", "OF_SCENES_NEW", "OF_MSQ_BATCH",
                            "OF_QUEST_EOBJ", "OF_QUEST_EOBJ_SPAWN", "OF_EXPANSION_SCENE_PROOF"):
                    self.assertEqual({**env, **delta}[key], "1")
                self.assertNotIn("OF_DUTY_THUNDER_TRIAL", delta)

    def test_chapters_batch_refuses_manual_overrides(self):
        base = {profiles.CONTENT: "chapters-batch"}
        for key, value in (("OF_MSQ_BATCH", "1"), ("of_msq_batch", "0"), ("OF_MSQ_SKIP", "1"),
                           ("OF_MOOGLE_ESCORT", "1"), ("OF_QB5060", "1"), ("OF_THUNDER_PHASES", "1"),
                           ("OF_QUEST_TRIAL", "66726"), ("OF_EXPANSION_QUEST_TRIAL", "67125"),
                           ("OF_EXPANSION_SCENE_PROOF", "0"), ("OF_E27_EXPANSION_NPCS", "0"),
                           ("OF_EXPANSION_TERRAIN", "0"), ("OF_SCENES_NEW", "0"), (LOCK, "1"),
                           ("OF_HW_UNKNOWN", "1"), ("OF_PREGRANT", "1"), ("OF_TEST_TERRITORY", "123"),
                           ("of_content_profile", "chapters-batch"), (SELECT, "thunder-check")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                profiles.resolve({**base, key: value})
        with patch.dict(profiles._CHAPTER_BASE, OF_EXPANSION_TERRAIN="0"), self.assertRaises(ValueError):
            profiles.resolve(base)
        with patch.object(profiles, "_exists", return_value=False), self.assertRaises(ValueError):
            profiles.resolve(base)

    def test_chapters_batch_pinned_cli(self):
        requested = {**DEFAULTS, **SYSTEMS, profiles.CONTENT: "chapters-batch"}
        result = subprocess.run([sys.executable, "-I", "-S", "-B", "-X", "utf8", profiles.__file__],
                                env=requested, text=True, capture_output=True, timeout=25, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), profiles.resolve(requested))
        import msq_runtime
        rows = msq_runtime.load_manifest(profiles._DATA / "quests/msq-batch")
        self.assertEqual(len(rows), 724)
        self.assertTrue(all(s["op"] == "blocked" and not s["sites"] and s["block"] == "reserved-escort"
                            for s in rows[66726]["steps"]))
        with patch.dict(profiles.os.environ, {**requested, **profiles.resolve(requested)}, clear=True):
            self.assertFalse(rows.keys() & set(profiles.expansion_quests.reserved_ids()))
            self.assertTrue(msq_runtime.enabled())
        with patch.object(msq_runtime, "INDEX_SHA256", "0" * 64), self.assertRaises(ValueError):
            profiles._check_batch_manifest()
        with patch.object(msq_runtime, "load_manifest", return_value=rows):
            with patch.dict(rows[66726]["steps"][0], block=""), self.assertRaises(ValueError):
                profiles._check_batch_manifest()
            with patch.dict(rows[66726]["steps"][8], seq=9), self.assertRaises(ValueError):
                profiles._check_batch_manifest()
            moved = dict(rows)
            moved[67125] = moved.pop(next(q for q in moved if q != 66726))
            with patch.object(msq_runtime, "load_manifest", return_value=moved), self.assertRaises(ValueError):
                profiles._check_batch_manifest()

    def test_chapters_and_shared_city(self):
        for mode, n in (("chapters", 14), ("chapters-scenes", 16)):
            for extra in ({}, SYSTEMS, {SELECT: "limsa-banquet", **SYSTEMS, **DEFAULTS}):
                env = Guarded({profiles.CONTENT: mode, **extra}, OTHER_PRIVATE="unused")
                delta = profiles.resolve(env)
                ids = set(map(int, delta["OF_EXPANSION_QUEST_TRIAL"].split(",")))
                self.assertEqual(len(ids), n)
                self.assertEqual(ids & {69546, 69550}, {69546, 69550} if n == 16 else set())
                self.assertEqual(delta["OF_EXPANSION_SCENE_PROOF"], str(int(n == 16)))
                self.assertEqual(delta["OF_EXPANSION_TERRAIN"], "1")
                self.assertEqual(delta["OF_EXPANSION_ROUTES"], "1")
                with patch.dict(profiles.os.environ, {**extra, **delta}, clear=True):
                    registered = set(profiles.expansion_quests.ids())
                    reserved = set(profiles.expansion_quests.reserved_ids())
                    self.assertEqual(len(reserved), 35)
                    self.assertEqual(registered, reserved if mode == "chapters-scenes" else ids)
                self.assertEqual(delta[LOCK], "0")
                self.assertEqual(IDS in delta, SELECT in env)
                self.assertFalse(delta.keys() & env.keys())

    def test_chapters_refuse_conflicts_and_stale_sources(self):
        for key, value in (("of_content_profile", "chapters"), ("OF_SCENES_NEW", "0"),
                           ("OF_EXPANSION_SCENE_PROOF", "1"), ("OF_EXPANSION_QUEST_TRIAL", "69546"),
                           ("OF_EXPANSION_TERRAIN", "0"), ("OF_QUEST_VARS_SEED", "off"),
                           ("OF_QUEST_VARS_COMPLETE", "first"), ("OF_NO_TRAVEL", "1"),
                           ("OF_LOCAL_SERVICES", "wrong"), ("OF_PREGRANT", "1"),
                           ("OF_QUEST_TRIAL", "67128"), (LOCK, "1"), ("OF_TEST_TERRITORY", "123")):
            with self.subTest(k=key), self.assertRaises(ValueError):
                profiles.resolve({profiles.CONTENT: "chapters", key: value})
        with self.assertRaises(ValueError):
            profiles.resolve({profiles.CONTENT: "other"})
        with patch.object(profiles, "_exists", return_value=False), self.assertRaises(ValueError):
            profiles.resolve({profiles.CONTENT: "chapters"})

    def test_isolated_cli(self):
        def execute(env, *args):
            return subprocess.run([sys.executable, "-I", "-S", "-B", "-X", "utf8",
                                   profiles.__file__, *args], env=env, text=True,
                                  capture_output=True, timeout=25, check=False)
        for args, env, expected in (([], {}, {}),
                                    (["--list"], {}, list(profiles.PROFILES)),
                                    (["--keys"], {}, sorted(profiles.KEYS | profiles.CHAPTER_KEYS)),
                                    (["--chapters"], {}, list(profiles.CHAPTER_PROFILES)),
                                    ([], {profiles.CONTENT: "chapters"}, profiles.resolve({profiles.CONTENT: "chapters"})),
                                    ([], {SELECT: "uldah-contest"}, profiles.resolve({SELECT: "uldah-contest"})),
                                    ([], {SELECT: "uldah-sastasha-check", **DEFAULTS},
                                     profiles.resolve({SELECT: "uldah-sastasha-check", **DEFAULTS})),
                                    ([], {SELECT: "limsa-tamtara-check", **DEFAULTS},
                                     profiles.resolve({SELECT: "limsa-tamtara-check", **DEFAULTS})),
                                    ([], {SELECT: "gridania-copperbell-check", **DEFAULTS},
                                     profiles.resolve({SELECT: "gridania-copperbell-check", **DEFAULTS})),
                                    ([], {SELECT: "thunder-check", **DEFAULTS},
                                     profiles.resolve({SELECT: "thunder-check", **DEFAULTS})),
                                    ([], {SELECT: "thunder-phases-check", **DEFAULTS},
                                     profiles.resolve({SELECT: "thunder-phases-check", **DEFAULTS})),
                                    ([], {SELECT: "gridania-escort", **DEFAULTS},
                                     profiles.resolve({SELECT: "gridania-escort", **DEFAULTS})),
                                    ([], {SELECT: "limsa-dawn", **DEFAULTS},
                                     profiles.resolve({SELECT: "limsa-dawn", **DEFAULTS})),
                                    ([], {SELECT: "uldah-finale", **DEFAULTS, **SYSTEMS},
                                     profiles.resolve({SELECT: "uldah-finale", **DEFAULTS, **SYSTEMS})),
                                    ([], {SELECT: "limsa-banquet"}, profiles.resolve({SELECT: "limsa-banquet"})),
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
