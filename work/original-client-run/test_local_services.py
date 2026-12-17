"""Validate only the local service switches and the import point. No client import."""
import ast
from pathlib import Path
import unittest
import local_services as services


class TestLocalServices(unittest.TestCase):
    def test_no_default(self):
        for env in ({}, {services.SELECTOR:""}, {services.SELECTOR:"0"}, {"OF_DUTY":"1"}):
            original = env.copy()
            services.apply(env)
            self.assertEqual(env, original)

    def test_no_silent_conflicts(self):
        for key in services.SYSTEMS:
            env = {services.SELECTOR:"systems", key:"0"}
            original = env.copy()
            with self.assertRaisesRegex(ValueError, key):
                services.apply(env)
            self.assertEqual(env, original)
        for value in ("all", "1", "systems,debug", "SYSTEMS", "test"):
            with self.assertRaises(ValueError):
                services.resolve({services.SELECTOR:value})

    def test_named_selection(self):
        env = {services.SELECTOR:"systems", "OF_DUTY":"1", "OTHER":"preserve"}
        selected = services.resolve(env)
        self.assertEqual(len(services.SYSTEMS), len(selected))
        self.assertTrue(all(x == "1" for x in selected.values()))
        self.assertTrue({"OF_DUTY","OF_DOH","OF_ESTATE","OF_SAUCER","OF_SERVICE_INDEX"} <= selected.keys())
        self.assertTrue({"OF_DUTY_HP_REFERENCE", "OF_DUTY_HP_ESTIMATES", "OF_DUTY_HP_HISTORICAL",
                         "OF_COPPERBELL_ARENA", "OF_DUTY_CAST_TRIAL", "OF_MOB_SKILLS",
                         "OF_DUTY_COMPANION_DODGE"} <= selected.keys())
        for key in selected:
            # REPORT_TRADE checks the report-stage handover. Its PORT substring is not a network setting.
            if key in ("OF_DUTY_CAST_TRIAL", "OF_QUEST_REPORT_TRADE"):
                continue
            self.assertFalse(any(x in key for x in ("GRANT", "TRIAL", "HANDIN", "OWNER", "TEST", "DEBUG",
                "BYPASS", "CREDENTIAL", "PORT", "LOGIN", "DUMP", "NETWORK", "PASSWORD")))
        self.assertTrue({"OF_QUEST_ITEM_RECEIPTS", "OF_QUEST_REPORT_TRADE",
                         "OF_QUEST_ALLOW_HANDOVER", "OF_QUEST_VARS", "OF_FLIGHT_PROGRESS"} <= selected.keys())
        self.assertNotIn("OF_QUEST_LOCK_INTERIM", selected)
        self.assertNotIn("OF_OPTIONAL_JOBS", selected)
        services.apply(env)
        once = env.copy()
        services.apply(env)
        self.assertEqual(env, once)
        self.assertEqual(env["OTHER"], "preserve")

    def test_combined_cities(self):
        import arr_profile
        for name in arr_profile.PROFILES:
            env = {arr_profile.SELECTOR: name, services.SELECTOR: "systems"}
            env.update(arr_profile.resolve(env))
            services.apply(env)
            arr_profile.validate(env, expected_profile=name)
            for key, bad in (("OF_QUEST_TRIAL", "1"), ("OF_DUTY_TEST_WARP", "1"),
                             ("OF_DUTY_CAST_TRIAL", "0"), ("OF_DUTY_HP_REFERENCE", ""),
                             ("OF_MOB_SKILLS", "0"), ("OF_DUTY_PLACEMENT_HP_SCALE", "2")):
                with self.assertRaises(ValueError, msg=key):
                    arr_profile.validate(dict(env, **{key: bad}), expected_profile=name)
            with self.assertRaises(ValueError):
                arr_profile.validate({k:v for k,v in env.items() if k != services.SELECTOR}, expected_profile=name)

    def test_apply_before_consumers(self):
        path = Path(__file__).with_name("bridge_front.py")
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        points = [n.lineno for n in tree.body if isinstance(n, ast.Expr)
                  and ast.unparse(n) == "local_services.apply(os.environ)"]
        self.assertEqual(len(points), 1)
        imports = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Import)
                   and any(a.name in ("event_flow", "service_queries", "e3_exp") for a in n.names)]
        self.assertLess(points[0], min(imports))


if __name__ == "__main__":
    unittest.main()
