"""Offline inventory packet regression. Reads no saves and sends nothing."""
from pathlib import Path
from struct import unpack_from
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'original-client-run'))
import inventory_flow as flow
import inventory_packets as ip


class ConditionTests(unittest.TestCase):
    @staticmethod
    def row(c, s, item, qty=1, cond=0, hq=False):
        return dict(c=c, s=s, item=item, qty=qty, hq=hq, cond=cond)

    def test_broken_gear(self):
        for row in (self.row(1000, 0, 1607), self.row(1000, 3, 2983, hq=True),
                    self.row(3500, 49, 1607), self.row(3202, 19, 2983), self.row(3300, 0, 4426)):
            with self.subTest(slot=row):
                login = flow.login_batches({'slots': [row]})
                slot = next(p for _, op, p in login if op == ip.OP['ItemInfo'])
                self.assertEqual(unpack_from('<H', slot, 0x22)[0], 0)
                change = flow.reply_to_server_change({'accepted': True, 'changed': [row]})
                self.assertEqual(unpack_from('<H', change[0][2], 0x22)[0], 0)
                self.assertEqual(change[0][2][0x20], int(row['hq']))

    def test_no_condition_default_regression(self):
        missing = self.row(1000, 0, 1607)
        del missing['cond']
        for row in (missing, self.row(1000, 0, 1607, cond=None), self.row(1000, 0, 0, qty=0),
                    self.row(0, 0, 5106), self.row(0, 1, 5107, qty=2), self.row(2000, 0, 1, qty=5),
                    self.row(2001, 0, 2), self.row(3400, 0, 4542), self.row(1000, 13, 4542)):
            with self.subTest(slot=row):
                self.assertNotIn('condition', flow._wire(row)[1])
        for cond in (1, 29400, 30000, 45000):
            self.assertEqual(flow._wire(self.row(1000, 0, 1607, cond=cond))[1]['condition'], cond)


if __name__ == '__main__':
    unittest.main()
