"""Synthetic front messages only. No game, network, files or character state."""
import runpy
import unittest
from pathlib import Path

observe = runpy.run_path(str(Path(__file__).with_name('observe_qb37.py')))['observe']
request = 'QB PROMPT CT 9003 slot 0 kind 10 qb 37 p4 1 -> session 0x10226 scene 2'
reply = 'QB PROMPT reply acs925 deadbeef (slot 0 kind 10 qb 37 flag 0x1; INFERRED carrier)'
enter = 'QB enter QB37 territory 270 cfc 335 at (0, 0, 0)'
ready = 'QB FinishZoning in QB37 territory 270: timer Notice not sent'
won = 'QB state won outcome victory quest seq 255 (director 0x80060025)'


class Evidence(unittest.TestCase):
    def test_retalk(self):
        rows = observe([request, reply, request, reply, enter, ready, won])
        self.assertEqual(rows, [dict(request=1, reply=2), dict(request=3, reply=4, entry=5,
                              zone_ready=6, possible_win_seq255=7)])

    def test_other_battle(self):
        self.assertEqual(observe([request.replace('qb 37', 'qb 35'), reply, enter.replace('QB37', 'QB35'), ready, won]), [])
        self.assertEqual(observe([enter, ready, won.replace('0025', '0023')]), [dict(entry=1, zone_ready=2)])

    def test_no_splicing(self):
        self.assertEqual(observe([request, reply.replace('slot 0', 'slot 1'), enter, won]),
                         [dict(request=1), dict(entry=3)])
        self.assertEqual(observe([enter, ready, enter.replace('270', '271'), won]), [dict(entry=1, zone_ready=2)])

    def test_refusal(self):
        self.assertEqual(observe([request, 'QB PROMPT check -> refused (private)', reply]),
                         [dict(request=1, refusal=2)])

    def test_timeout(self):
        self.assertEqual(observe([request, reply, 'QB PROMPT no return 30 s after the reply', ready, won]),
                         [dict(request=1, reply=2, timeout_or_unlock=3)])

    def test_unmatched(self):
        self.assertEqual(observe([request.replace('scene 2', 'scene 3'), reply]), [dict(unmatched_request=1)])

    def test_no_raw_output(self):
        self.assertEqual(observe(['sensitive ' + request, reply, 'sensitive']), [dict(request=1, reply=2)])


if __name__ == '__main__':
    unittest.main()
