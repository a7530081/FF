"""Offline service diagnostics. All replies below are synthetic and never sent to a host."""
import ast
import json
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import service_queries as sq

# Independent expectation for the request and response envelopes.
CASES = {
    "index": ("service-index", "status", "service-result", (), {}),
    "activities": ("service-index", "status", "service-result", (), {}),
    "jobs": ("service-index", "status", "service-result", (), {}),
    "progress": ("service-index", "progress", "service-result", (), {}),
    "estate": ("estate-op", "status", "estate-result", ("OF_HOUSING", "OF_ESTATE"), {}),
    "saucer": ("saucer-op", "mgp-sync", "saucer-result", ("OF_SAUCER",), {}),
    "artisan": ("artisan-op", "actions", "artisan-result", ("OF_DOH",), {}),
    "company": ("company-op", "status", "company-result", ("OF_E27_GC",), {}),
    "weather": ("weather-op", "status", "weather-result", ("OF_E27_WEATHER_TIME",), {}),
    "flight": ("flight-op", "status", "flight-result", ("OF_FLIGHT_PROGRESS",), {}),
    "retainer": ("retainer-op", "status", "retainer-result", ("OF_E27_RETAINERS",), {}),
    "fishing": ("fishing-op", "sync", "fishing-result", ("OF_E27_FISHING",), {}),
    "fates": ("fates-op", "status", "fates-result", ("OF_E27_FATES",), {}),
    "chapters": ("chapters-op", "status", "chapters-result", ("OF_CHAPTERS",), {}),
    "appearance": ("appearance-op", "status", "appearance-result", ("OF_APPEARANCE",), {}),
    "blue-book": ("blue-book-op", "status", "blue-book-result", ("OF_E27_BLUE_MAGE",), {}),
    "expansions": ("duty-op", "expansion-list", "duty-result", ("OF_DUTY", "OF_EXPANSION_DUTIES"), {}),
    **{topic: ("duty-difficulty", "list", "duty-difficulty-result", ("OF_DUTY", "OF_DUTY_DIFFICULTY"),
               dict(limit=1, **({} if topic == "duties" else {"difficulty": topic})))
       for topic in ("duties", "extreme", "savage", "ultimate")},
}
FLAGS = {"OF_SERVICE_INDEX": "1", **{k: "1" for row in CASES.values() for k in row[3]}}


class Front:
    def __init__(self):
        self.rules_player = "private-character"
        self.sent = []
        self.lines = []
        self.link = SimpleNamespace(conn=self, send=lambda **m: self.sent.append(m))
        self.inv_alloc = SimpleNamespace(next=iter(range(0x20000000, 0x20001000)).__next__)
        self.L = self.lines.append

    def query(self, topic="index"):
        n = len(self.sent)
        assert sq.on_chat(self, "services" if topic == "index" else "/SERVICES " + topic)
        assert len(self.sent) == n + 1
        req = self.sent[-1]
        return dict(type=CASES[topic][2], op=req["op"], ctx=req["ctx"], accepted=True)


class Queries(unittest.TestCase):
    def setUp(self):
        self.f = Front()
        self.env = FLAGS.copy()
        getter = patch.object(sq.os, "getenv", side_effect=self.env.get)
        getter.start()
        self.addCleanup(getter.stop)

    def test_bridge_consumes_before_raw_chat_and_legacy_result_logging(self):
        # Parse only. Importing the live front would also load its client dependencies.
        path = Path(__file__).with_name("bridge_front.py")
        code = ast.parse(path.read_text(encoding="utf-8-sig"))
        [name] = [x.asname or x.name for n in code.body if isinstance(n, ast.Import)
                  for x in n.names if x.name == "service_queries"]
        [bridge] = [n for n in code.body if isinstance(n, ast.ClassDef) and n.name == "BridgeConn"]
        methods = {n.name: n for n in bridge.body if isinstance(n, ast.FunctionDef)}
        client = methods["on_client_ipc"]
        [chat] = [n for n in ast.walk(client) if isinstance(n, ast.If) and ast.unparse(n.test) == "op == C_CHAT"]
        for node, call in ((chat, "on_chat(self, ch[1])"), (methods["on_rules"], "on_result(self, m)")):
            [gate] = [n for n in node.body if isinstance(n, ast.If) and any(
                isinstance(c, ast.Call) and ast.unparse(c) == name + "." + call for c in ast.walk(n.test))]
            self.assertIsInstance(gate.body[0], ast.Return)
            for prior in node.body[:node.body.index(gate)]:
                self.assertIsInstance(prior, ast.Assign)  # decoding and type extraction only
                self.assertNotIn("self.L(", ast.unparse(prior))

    def test_idle_query_expires_on_next_host_update(self):
        with patch.object(sq.time, "monotonic", return_value=1.0):
            reply = self.f.query("saucer")
        with patch.object(sq.time, "monotonic", return_value=11.1):
            self.assertFalse(sq.on_result(self.f, {"type": "stats"}))
        self.assertFalse(self.f._service_queries_pending)
        self.assertTrue(sq.on_result(self.f, reply))
        self.assertFalse(self.f.lines)

    def test_index_only_reports_known_modules_as_booleans(self):
        row = dict(housing=False, estate=True, mail=10, store="secret", market=None,
                   soulChange=True, collection="secret", other=True)
        self.assertTrue(sq.on_result(self.f, dict(self.f.query(), attached=row)))
        self.assertEqual(self.f.lines, ["SERVICES index accepted=1 soulChange=1 housing=0 estate=1"])

    def test_all_index_services_are_distinct_from_definition_counts(self):
        names = ("duty difficultyChecks expansionDutyChecks inventory classChange soulChange artisanDelivery "
                 "travel housing estate saucer crafting gathering repair mail store market tribes treasure companion")
        row = dict.fromkeys(names.split(), True)
        row.update(quests=False, questDefinitions=189, dutyDefinitions=6, other=True)
        sq.on_result(self.f, dict(self.f.query(), attached=row))
        output = self.f.lines[-1].split()
        self.assertEqual(output[:3], ["SERVICES", "index", "accepted=1"])
        self.assertCountEqual(output[3:], ["quests=189", "duties=6", "quest_service=0",
                                           *(k + "=1" for k in names.split())])

    def test_activity_status_does_not_touch_any_activity(self):
        names = ("achievement appearance blue-book cards chapters collection company cosmetics fates "
                 "fishing flight hunts leves retainer saucer-games weather").split()
        self.assertEqual(len(names), 16)
        for present in ([], names, ["cards", "collection", "saucer-games"]):
            answer = self.f.query("activities")
            self.assertEqual(self.f.sent[-1], dict(type="service-index", op="status", ctx=answer["ctx"]))
            data = dict(activities=[n + "-op" for n in present] + ["private-extension-op"])
            self.assertTrue(sq.on_result(self.f, dict(answer, attached=data)))
            self.assertEqual(self.f.lines[-1].split()[3:], [n + "=" + str(int(n in present)) for n in names])
        for invalid in (None, "secret", {}, [1], ["cards-op", {}], ["cards-op"] * 2, ["cards"]):
            sq.on_result(self.f, dict(self.f.query("activities"), attached=dict(activities=invalid)))
            self.assertEqual(self.f.lines[-1], "SERVICES activities accepted=1")

    def test_index_projections_share_an_envelope_but_never_share_a_reply(self):
        a = self.f.query("jobs")
        b = self.f.query("activities")
        c = self.f.query("progress")
        self.assertEqual(len({a["ctx"], b["ctx"], c["ctx"]}), 3)
        for bad in (dict(a, op="progress"), dict(c, op="status"), dict(b, type="saucer-result"),
                    dict(c, ctx=a["ctx"]), dict(b, op=None)):
            self.assertTrue(sq.on_result(self.f, bad))
        self.assertFalse(self.f.lines)
        for msg in (c, b, a):
            for _ in range(2):
                self.assertTrue(sq.on_result(self.f, msg))
        self.assertEqual(self.f.lines, ["SERVICES progress accepted=1", "SERVICES activities accepted=1",
                                        "SERVICES jobs accepted=1"])

    def test_progress_fields_are_bounded_counts_only(self):
        names = ("achievements titles pendingRewards emotes songs leves cards questsCompleted questsActive jobs").split()
        data = {name: i for i, name in enumerate(names)}
        data.update(ticket="secret", owner="secret", totalGil=1, balance=2, pending=[42])
        sq.on_result(self.f, dict(self.f.query("progress"), progress=data))
        self.assertEqual(self.f.lines[-1].split()[3:], [n + "=" + str(i) for i, n in enumerate(names)])
        for invalid in (None, "secret", {}, [], True, -1, 1.1, 1_000_001):
            sq.on_result(self.f, dict(self.f.query("progress"), progress=dict.fromkeys(names, invalid)))
            self.assertEqual(self.f.lines[-1], "SERVICES progress accepted=1")

    def test_exact_requests_and_independent_replies(self):
        self.assertEqual(set(CASES), set(sq._ROUTES))
        replies = []
        for i, (topic, (request, op, result, flags, extra)) in enumerate(CASES.items()):
            with self.subTest(topic=topic):
                resp = self.f.query(topic)
                ctx = resp["ctx"]
                self.assertLess(ctx, 2**53)
                self.assertGreaterEqual(ctx, 2**52)
                self.assertEqual(ctx & 0xffffffff, 0x20000000 + i)
                self.assertEqual(self.f.sent[-1], dict(type=request, op=op, ctx=ctx, **extra))
                self.assertEqual(resp["type"], result)
                replies.append((topic, resp))
        self.assertEqual(len(set(r["ctx"] for _, r in replies)), len(CASES))
        for topic, resp in reversed(replies):
            self.assertTrue(sq.on_result(self.f, json.loads(json.dumps(resp))))
            self.assertEqual(self.f.lines[-1], "SERVICES %s accepted=1" % topic)
        self.assertFalse(self.f._service_queries_pending)

    def test_flight_status_is_current_zone_only_and_does_not_inspect(self):
        answer = self.f.query("flight")
        self.assertEqual(self.f.sent, [dict(type="flight-op", op="status", ctx=answer["ctx"])])
        for bad in (dict(answer, op="inspect"), dict(answer, type="flight-state"),
                    dict(answer, ctx=answer["ctx"] + 1)):
            self.assertTrue(sq.on_result(self.f, bad))
        self.assertFalse(self.f.lines)
        full = dict(territory=398, applicable=True, requiredQuests=5, verifiedQuests=3, requiredField=4,
                    verifiedField=2, evidenceComplete=False, owner="secret", pointIds=[42], coordinates=[1, 2, 3])
        self.assertTrue(sq.on_result(self.f, dict(answer, **full)))
        self.assertEqual(self.f.lines[-1], "SERVICES flight accepted=1 applicable=1 territory=398 "
                         "requiredQuests=5 verifiedQuests=3 requiredField=4 verifiedField=2 evidenceComplete=0")
        sq.on_result(self.f, dict(self.f.query("flight"), **dict(full, applicable=False)))
        self.assertEqual(self.f.lines[-1], "SERVICES flight accepted=1 applicable=0 territory=398")
        sq.on_result(self.f, dict(self.f.query("flight"), **dict(full, applicable=1)))
        self.assertEqual(self.f.lines[-1], "SERVICES flight accepted=1")

    def test_flight_field_evidence_never_guesses_missing_values(self):
        for invalid in (None, "secret", {}, [], True, -1, 1.25, 1_000_001):
            reply = dict(self.f.query("flight"), applicable=True, territory=invalid, requiredField=4,
                         verifiedField=invalid, verifiedQuests=invalid, requiredQuests=0, evidenceComplete=1)
            sq.on_result(self.f, reply)
            self.assertEqual(self.f.lines[-1], "SERVICES flight accepted=1 applicable=1 requiredQuests=0 requiredField=4")
        sq.on_result(self.f, dict(self.f.query("flight"), applicable=True, territory=398,
                                  requiredField=0, verifiedField=0, evidenceComplete=True))
        self.assertEqual(self.f.lines[-1], "SERVICES flight accepted=1 applicable=1 territory=398 "
                         "requiredField=0 verifiedField=0 evidenceComplete=1")

    def test_flags_fail_closed_before_and_after_send(self):
        for topic, (_, _, _, flags, _) in CASES.items():
            for flag in ("OF_SERVICE_INDEX", *flags):
                with self.subTest(topic=topic, flag=flag):
                    f = Front()
                    msg = f.query(topic)
                    self.env[flag] = "true"
                    self.assertTrue(sq.on_result(f, msg))
                    self.assertFalse(f.lines)
                    self.assertFalse(f._service_queries_pending)
                    handled = sq.on_chat(f, "services " + topic)
                    self.assertEqual(handled, flag != "OF_SERVICE_INDEX")
                    self.assertEqual(len(f.sent), 1)
                    self.env[flag] = "1"

    def test_other_commands_and_normal_results_remain_owned_by_their_handlers(self):
        for value in (None, False, [], {}, 0, "", "service", "market list", "duties", "servicesX", "!store"):
            self.assertFalse(sq.on_chat(self.f, value))
        for value in (None, [], {}, {"type": []}, {"type": "stats"}, {"type": "saucer-result", "ctx": 1},
                      {"type": "duty-result", "ctx": 0x4446}, {"type": "service-result", "ctx": True}):
            self.assertFalse(sq.on_result(self.f, value))
        self.assertFalse(self.f.sent or self.f.lines)

    def test_no_requests_or_echo_for_unsupported_actions_and_arguments(self):
        for value in ("cards", "leves", "collection", "games", "hunts", "cosmetics", "achievement",
                      "activities cards", "activities sync", "jobs unlock", "progress 1", "progress claim",
                      "progress owner=private", "progress {}",
                      "flight inspect", "flight status", "flight 398", "flight territory=398", "flight {}",
                      "flight-sync", "flight grant", "flight-op", "flight\n",
                      "saucer mgp.exchange", "mini.open", "estate buy", "artisan equip", "company quote",
                      "weather 12", "retainer send", "fishing hook", "duties clear", "duties 1", "savage 2",
                      "expansions register", "extreme\n", "\tcompany", "never-log-" * 18, "foo\x00bar", "ｃards"):
            self.assertTrue(sq.on_chat(self.f, "services " + value))
        self.assertEqual(set(self.f.lines), {"SERVICES invalid query"})
        self.assertFalse(self.f.sent)

    def test_only_safe_counts_never_identity_balances_or_untrusted_text(self):
        hidden = {"name": "secret", "gil": 5555555, "balance": 8888888, "key": "secret", "ticket": "secret",
                  "account": "secret", "owner": "secret", "reason": "secret\nextra", "characterId": "secret"}
        fixtures = {
            "index": ({"attached": dict(hidden, questDefinitions=225, dutyDefinitions=6, artisanClasses=11,
                                        activities=["secret"])}, " quests=225 duties=6 artisan_classes=11 activities=1"),
            "artisan": ({"actions": [hidden, hidden]}, " actions=2"),
            "jobs": ({"attached": dict(hidden, registeredJobs=["secret"], reviewedJobs=[hidden, hidden],
                                       artisanClasses=11, classChange=True, soulChange=False)},
                     " registered=1 review_only=2 artisan_classes=11 classChange=1 soulChange=0"),
            "progress": ({"progress": dict(hidden, questsCompleted=42, jobs=0, cards=None)},
                         " questsCompleted=42 jobs=0"),
            "fishing": ({"data": dict(hidden, localSites=[hidden], questHints=[])}, " sites=1 hints=0"),
            "weather": ({"data": dict(hidden, weatherId=7)}, " weather=7"),
            "chapters": ({"total":1035, "registered":143, "checkable":4, "data":hidden},
                         " indexed=1035 registered=143 checkable=4"),
            "retainer": ({"candidateCount": 18}, " candidates=18"),
            "expansions": ({"availability": [hidden]}, " reference_rows=1"),
            "duties": ({"total": 252}, " reference_rows=252"),
            "savage": ({"total": 60}, " reference_rows=60"),
            "extreme": ({"total": 41}, " reference_rows=41"),
            "ultimate": ({"total": 6}, " reference_rows=6"),
        }
        for topic in CASES:
            data, suffix = fixtures.get(topic, ({}, ""))
            answer = dict(self.f.query(topic), **hidden, **data)
            self.assertTrue(sq.on_result(self.f, answer))
            self.assertEqual(self.f.lines[-1], "SERVICES %s accepted=1%s" % (topic, suffix))
            self.assertTrue(sq.on_result(self.f, dict(self.f.query(topic), **hidden, **data, accepted=False)))
            self.assertEqual(self.f.lines[-1], "SERVICES %s accepted=0" % topic)

    def test_no_interpretation_of_malformed_fields(self):
        for invalid in (None, "secret", {}, True, -1, 1.1, 10**15):
            sq.on_result(self.f, dict(self.f.query("duties"), total=invalid))
            self.assertEqual(self.f.lines[-1], "SERVICES duties accepted=1")
        sq.on_result(self.f, dict(self.f.query("saucer"), accepted=1, reason="secret"))
        self.assertEqual(self.f.lines[-1], "SERVICES saucer invalid reply")

    def test_reply_needs_context_type_and_operation_and_is_used_once(self):
        msg = self.f.query("estate")
        for datum in (dict(ctx=msg["ctx"] + 1), dict(type="service-result"), dict(op="buy"), dict(op=[])):
            self.assertTrue(sq.on_result(self.f, dict(msg, **datum)))
        self.assertFalse(self.f.lines)
        self.assertTrue(sq.on_result(self.f, msg))
        self.assertTrue(sq.on_result(self.f, msg))
        self.assertEqual(self.f.lines, ["SERVICES estate accepted=1"])

    def test_log_with_active_query_id_is_not_forwarded(self):
        msg = self.f.query("progress")
        for kind in ("log", "cards-result", None, []):
            self.assertTrue(sq.on_result(self.f, dict(msg, type=kind, text="secret")))
        self.assertFalse(self.f.lines)
        self.assertFalse(sq.on_result(self.f, {"type": "log", "ctx": 7}))
        self.assertTrue(sq.on_result(self.f, dict(msg, progress={"jobs": 1})))
        self.assertEqual(self.f.lines, ["SERVICES progress accepted=1 jobs=1"])

    def test_cancel_on_character_change_zone_or_reconnect(self):
        for t in ("entered", "zone"):
            reply = self.f.query("saucer")
            self.assertFalse(sq.on_result(self.f, {"type": t}))
            self.assertTrue(sq.on_result(self.f, reply))
        reply = self.f.query("saucer")
        self.f.rules_player = "other-private-character"
        self.assertTrue(sq.on_result(self.f, reply))
        reply = self.f.query("saucer")
        self.f.link.conn = None
        self.assertTrue(sq.on_result(self.f, reply))
        self.assertFalse(self.f.lines)
        old, current = Front(), Front()
        stale, next_reply = old.query("saucer"), current.query("saucer")
        self.assertNotEqual(stale["ctx"], next_reply["ctx"])
        sq.on_result(current, stale)
        self.assertFalse(current.lines)
        sq.on_result(current, next_reply)
        self.assertEqual(current.lines, ["SERVICES saucer accepted=1"])

    def test_deadline_expiry_and_clock_regression(self):
        for t in (9.0, 20.0, 21.0):
            with patch.object(sq.time, "monotonic", return_value=10.0):
                reply = self.f.query("company")
            with patch.object(sq.time, "monotonic", return_value=t):
                self.assertTrue(sq.on_result(self.f, reply))
            self.assertFalse(self.f.lines or self.f._service_queries_pending)

    def test_unready_or_failed_transport_never_exposes_details(self):
        for field, value in (("zoning", True), ("in_world", False), ("rules_player", None), ("link", None)):
            f = Front()
            setattr(f, field, value)
            self.assertTrue(sq.on_chat(f, "services"))
            self.assertFalse(f.sent)
        def fail(**_):
            raise OSError("do not log")
        self.f.link.send = fail
        self.assertTrue(sq.on_chat(self.f, "!Services"))
        self.assertFalse(self.f._service_queries_pending)
        self.assertEqual(self.f.lines, ["SERVICES index unavailable"])

    def test_concurrent_duplicates_issue_one_request(self):
        with ThreadPoolExecutor(4) as workers:
            self.assertTrue(all(workers.map(lambda _: sq.on_chat(self.f, "services artisan"), range(20))))
        self.assertEqual(len(self.f.sent), 1)
        self.assertEqual(self.f.lines.count("SERVICES artisan pending"), 19)
        sq.cancel(self.f)
        self.f.query("artisan")
        self.assertEqual(len(self.f.sent), 2)


if __name__ == "__main__":
    unittest.main()
