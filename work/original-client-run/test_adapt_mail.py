"""Offline replay test of adapt_mail.py (lane adapt-mail, 改編). fixtures/adapt-mail-replay.json is the mail-result stream the rules produced for
tests/Reimagined.AdaptMail.Checks/replay.jsonl (REIMAGINED_MAIL_DUMP); each result is replayed into client steps here. Engineering only: no
client, no sockets. Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/test_adapt_mail.py"""
import json
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import adapt_mail as am          # noqa: E402
import inventory_packets as ip   # noqa: E402

ON = {'OF_ADAPT_MAIL': '1', 'OF_ADAPT_MAIL_352': '1'}
FIXTURE = os.path.join(HERE, 'fixtures', 'adapt-mail-replay.json')


def log_rows(steps):
    return [struct.unpack_from('<I', s.payload, 4)[0] for s in steps if s.name == 'SystemLogMessage']


def log_params(step):
    n = step.payload[8]
    return [struct.unpack_from('<I', step.payload, 0xc + 4 * i)[0] for i in range(n)]


class Switches(unittest.TestCase):
    def test_default_off(self):
        self.assertIsNone(am.on_client(am.C_REWARD_DELIVERY, b'\0' * 8, env={}))
        self.assertIsNone(am.on_client(am.C_MAIL_LIST_REQUEST, b'\0' * 8, env={}))
        self.assertIsNone(am.status_step({'unread': 1}, env={'OF_ADAPT_MAIL_STATUS_REF': '1'}), 'TC opcode OPEN: never sent')

    def test_secondary_flags_cannot_enable_mail(self):
        for value in ('', '0', 'yes', 'true', ' 1', '1 '):
            env = dict.fromkeys(am.SWITCHES, '1')
            env['OF_ADAPT_MAIL'] = value
            for op in (am.C_REWARD_DELIVERY, am.C_MAIL_LIST_REQUEST):
                self.assertIsNone(am.on_client(op, bytes(8), env=env))

    def test_switch_values_match_rules_side(self):
        self.assertIsNone(am.on_client(am.C_REWARD_DELIVERY, b'\0' * 8, env={'OF_ADAPT_MAIL': 'on', 'OF_ADAPT_MAIL_352': 'on'}),
                          "only '1' turns a switch on, as in Program.cs and store_flow")
        self.assertIsNotNone(am.on_client(am.C_REWARD_DELIVERY, b'\0' * 8, env=ON))

    def test_352_stays_with_store_claim_unless_store_list_is_absorbed(self):
        both = dict(ON, OF_STORE_MAIL='1')
        self.assertIsNone(am.on_client(am.C_REWARD_DELIVERY, b'\0' * 8, env=both), 'store mailbox on, not absorbed: store claim keeps 352')
        self.assertEqual(am.on_client(am.C_REWARD_DELIVERY, b'\0' * 8, env=dict(both, OF_ADAPT_MAIL_STORE='1'))['op'], 'request')

    def test_352_needs_its_own_switch(self):
        self.assertIsNone(am.on_client(am.C_REWARD_DELIVERY, b'\0' * 8, env={'OF_ADAPT_MAIL': '1'}), 'store claim keeps 352 by default')
        self.assertEqual(am.on_client(am.C_REWARD_DELIVERY, b'\0' * 8, ctx=4, env=ON), dict(type='mail-op', ctx=4, op='request', take=True))
        self.assertEqual(am.on_client(am.C_MAIL_LIST_REQUEST, b'\0' * 8, env=ON)['op'], 'sync')
        self.assertIsNone(am.on_client(999, b'', env=ON))


class Chat(unittest.TestCase):
    def test_commands(self):
        self.assertEqual(am.parse_chat('mail')['op'], 'request')
        self.assertTrue(am.parse_chat('/mail')['take'])
        self.assertEqual(am.parse_chat('mail list')['op'], 'sync')
        self.assertEqual(am.parse_chat('mail request'), dict(type='mail-op', ctx=0, op='request', take=False))
        self.assertEqual(am.parse_chat('mail read 3'), dict(type='mail-op', ctx=0, op='view', id=3))
        self.assertEqual(am.parse_chat('mail take all')['id'], 0)
        self.assertEqual(am.parse_chat('mail take 2')['id'], 2)
        self.assertEqual(am.parse_chat('mail delete read')['id'], 0)
        self.assertEqual(am.parse_chat('mail delete 5'), dict(type='mail-op', ctx=0, op='delete', id=5))
        self.assertEqual(am.parse_chat('mail send bob'), ('usage', None), 'no player-to-player mail')
        self.assertEqual(am.parse_chat('mail read x'), ('usage', None))
        self.assertIsNone(am.parse_chat('store mail'))
        self.assertIsNone(am.parse_chat('mailbox'))


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(FIXTURE, encoding='utf-8') as f:
            cls.stream = json.load(f)

    def test_stream_shape(self):
        self.assertGreaterEqual(len(self.stream), 15)
        for e in self.stream:
            self.assertEqual(e['result']['type'], 'mail-result', e['step'])

    def test_every_result_replays_to_steps(self):
        for e in self.stream:
            m = e['result']
            steps = am.result_steps(m)
            self.assertEqual(log_rows(steps), [lg['row'] for lg in m['logs']], e['step'])
            ups = [s for s in steps if s.name == 'UpdateInventorySlot']
            self.assertEqual(len(ups), len(m['changed']) if m['accepted'] else 0, e['step'])
            for s in steps:
                self.assertIsInstance(s.payload, (bytes, bytearray))
            self.assertTrue(am.describe(m)[0].startswith('MAIL '), e['step'])

    def test_take_line_params(self):
        take = next(e['result'] for e in self.stream if e['step'].startswith('take moves item and gil'))
        steps = [s for s in am.result_steps(take) if s.name == 'SystemLogMessage']
        self.assertEqual(log_rows(steps), [am.LOG_TOOK_ITEM, am.LOG_TOOK_GIL])
        self.assertEqual(log_params(steps[0]), [5056, 3])
        self.assertEqual(log_params(steps[1]), [500])
        self.assertTrue(any(int(c['c']) == 2000 for c in take['changed']), 'gil slot change sent')

    def test_refusals_send_only_their_line(self):
        for e in self.stream:
            m = e['result']
            if not m['accepted']:
                steps = am.result_steps(m)
                self.assertFalse([s for s in steps if s.name != 'SystemLogMessage'], e['step'])

    def test_letter_header_follows_category(self):
        take = next(e['result'] for e in self.stream if e['step'].startswith('take all'))
        heads = {l['category']: l['senderRef']['row'] for l in take['letters']}
        self.assertEqual(heads, {'reward': 1808, 'system': 1809}, 'Addon 1808 reward header, Addon 1809 system header')

    def test_request_lists_letters(self):
        req = next(e['result'] for e in self.stream if e['step'].startswith('client 352 request'))
        self.assertEqual(len(req['taken']), 7)
        self.assertEqual(len(req['letters']), 2, 'split by 5 -> two letters')
        lines = am.describe(req)
        self.assertEqual(len(lines), 3)
        self.assertIn('特典與商城道具郵件', lines[1], 'Addon 1808 header shown in the front log')


class FakeFront:
    def __init__(self):
        self.lines = []; self.sent = []; self.msgs = []; self.applied = []
        front = self

        class C:
            def ipc(self, name, payload, opcode=None, src=None):
                front.sent.append((name, opcode, bytes(payload)))

        class Link:
            def send(self, **m):
                front.msgs.append(m)

        class Mirror:
            def apply(self, changed, ctx):
                front.applied.extend(changed)
        self.c = C(); self.link = Link(); self.inv_mirror = Mirror()

    def L(self, s):
        self.lines.append(s)


class Hooks(unittest.TestCase):
    def setUp(self):
        self.saved = {k: os.environ.get(k) for k in am.SWITCHES + ('OF_STORE_MAIL', 'OF_ADAPT_MAIL_STORE')}

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_hooks_inert_when_off(self):
        for k in am.SWITCHES:
            os.environ.pop(k, None)
        f = FakeFront()
        self.assertFalse(am.on_chat(f, 'mail'))
        self.assertFalse(am.on_client_packet(f, am.C_REWARD_DELIVERY, b'\0' * 8))
        self.assertEqual(f.msgs, [])

    def test_no_accidental_bulk_or_out_of_range_claim(self):
        os.environ.update(ON)
        f = FakeFront()
        for raw in ('mail take', 'mail take all 4', 'mail take 1 2', 'mail delete read 1',
                    'mail take 0', 'mail take -1', 'mail delete 9223372036854775808',
                    'mail take \u00b2', 'mail read ' + '9' * 5000):
            self.assertTrue(am.on_chat(f, raw))
        self.assertEqual(f.msgs, [])
        self.assertTrue(am.on_chat(f, 'mail take 9223372036854775807'))
        self.assertEqual(f.msgs, [dict(type='mail-op', ctx=0, op='take', id=9223372036854775807)])

    def test_bad_confirmation_cannot_trigger_either_handler(self):
        os.environ.update(ON, OF_STORE_MAIL='1', OF_ADAPT_MAIL_STORE='1')
        f = FakeFront()
        for data in (b'', bytes(7), bytes(9), b'x' + bytes(7)):
            self.assertIsNone(am.on_client(am.C_REWARD_DELIVERY, data))
            self.assertTrue(am.on_client_packet(f, am.C_REWARD_DELIVERY, data))
        self.assertEqual(f.msgs, [])
        self.assertTrue(am.on_client_packet(f, am.C_REWARD_DELIVERY, bytes(8)))
        self.assertEqual(f.msgs, [dict(type='mail-op', ctx=0, op='request', take=True)])
        os.environ['OF_ADAPT_MAIL_STORE'] = '0'
        self.assertFalse(am.on_client_packet(f, am.C_REWARD_DELIVERY, bytes(8)))
        self.assertEqual(len(f.msgs), 1)

    def test_hooks_on(self):
        os.environ.update(ON, OF_STORE_MAIL='0')
        f = FakeFront()
        self.assertTrue(am.on_chat(f, 'mail take all'))
        self.assertTrue(am.on_chat(f, 'mail bogus'))
        self.assertFalse(am.on_chat(f, 'store mail'))
        self.assertTrue(am.on_client_packet(f, am.C_REWARD_DELIVERY, b'\0' * 8))
        self.assertFalse(am.on_client_packet(f, am.C_MAIL_LIST_REQUEST, b'\0' * 8), '351 is observed, not consumed')
        self.assertEqual([m['op'] for m in f.msgs], ['take', 'request', 'sync'])
        with open(FIXTURE, encoding='utf-8') as fh:
            take = next(e['result'] for e in json.load(fh) if e['step'].startswith('take moves item and gil'))
        steps = am.on_result(f, take)
        self.assertEqual(len(f.sent), len(steps))
        self.assertEqual(len(f.applied), len(take['changed']))


class Ref(unittest.TestCase):
    def test_status_layout(self):
        b = am.mailbox_status_ref({'unread': 3, 'reward': 2, 'system': 1}, sendback=0)
        self.assertEqual(len(b), 16)
        self.assertEqual(struct.unpack_from('<IHHHBB', b, 0), (0, 0, 3, 2, 1, 0))

    def test_log_rows_are_the_sheet_rows(self):
        self.assertEqual((am.LOG_DELETED, am.LOG_TOOK_ITEM, am.LOG_TOOK_GIL, am.LOG_FULL, am.LOG_NEARLY_FULL), (26, 27, 28, 3902, 3903))
        op, _ = ip.system_log_message(27, [1, 2])
        self.assertIn(op, dict(ip.LOG_FAMILY).values())


if __name__ == '__main__':
    unittest.main(verbosity=1)
