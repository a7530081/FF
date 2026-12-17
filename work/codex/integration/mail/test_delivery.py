"""Offline only: data projection, store receipts and mailbox ownership. No server or browser."""
import json
from pathlib import Path
from types import SimpleNamespace
import struct
import sys
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'work' / 'original-client-run'))
import adapt_mail as mail
import store_flow as flow
import store_web as web


class LocalDelivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = json.loads(web.RULES_CATALOGUE.read_bytes())
        cls.local = web._local_catalogue(cls.source)

    def test_local_projection_matches_rules_and_excludes_metadata(self):
        d = self.local
        if not (web.DATA_DIR / 'data.json').exists():
            self.assertEqual(web.Catalogue().d, d)
        products = {p['item']: p for p in d['items']}
        self.assertEqual(len(products), len(self.source['items']))
        self.assertEqual(len(d['sets']), len(self.source['sets']))
        self.assertEqual(sum(p['onSale'] for p in products.values()), self.source['onSale'])
        for p in self.source['items']:
            row = products[p['item']]
            self.assertEqual((row['name'], row['price'], row['onSale']), (p['name'], p['price'], p['onSale']))
            self.assertEqual(row['icon'], 0)
        for row, original in zip(d['sets'], self.source['sets']):
            self.assertEqual(row['pieces'], [p['item'] for p in original['pieces'] if p['item'] in products])
            self.assertEqual(row['name'], original['name'].strip() or '#' + str(original['set']))
        for marker in ('source_url', 'serverPath', 'https://', 'evidence', 'priceBasis'):
            self.assertNotIn(marker, json.dumps(d))

    def test_only_missing_default_pack_falls_back(self):
        with patch.object(Path, 'read_bytes', side_effect=[FileNotFoundError(), json.dumps(self.source).encode()]):
            result = web.Catalogue()
            self.assertEqual(result.d, self.local)
        with patch.object(Path, 'read_bytes', side_effect=FileNotFoundError()):
            with self.assertRaises(FileNotFoundError):
                web.Catalogue(web.DATA_DIR / 'custom')
        with patch.object(Path, 'read_bytes', return_value=b'{'):
            with self.assertRaises(json.JSONDecodeError):
                web.Catalogue()
        with patch.object(Path, 'read_bytes', side_effect=[FileNotFoundError(), b'{']):
            with self.assertRaises(json.JSONDecodeError):
                web.Catalogue()
        with patch.object(Path, 'read_bytes', return_value=json.dumps(self.local).encode()):
            self.assertEqual(web.Catalogue().d, self.local)

    def test_ownership_includes_unused_unlocks_mailbox_and_unclaimed_letters(self):
        cat = SimpleNamespace(items={n: dict(unlock=dict(kind='minion', row=n)) for n in range(1, 6)})
        st = dict(minions=[1], mailbox=[2], inDelivery=[3])
        self.assertEqual(web.owned_items(cat, st, [4]), [1, 2, 3, 4])
        front = SimpleNamespace(store_state=st, inv_mirror=None, L=lambda _line: None)
        mail.on_result(front, dict(op='request', accepted=False, reason='bag-full',
                                  storeDelivery=dict(mailbox=[], inDelivery=[2, 3])))
        self.assertEqual(front.store_state['minions'], [1])
        self.assertEqual(web.owned_items(cat, front.store_state, [4]), [1, 2, 3, 4])
        self.assertEqual(web.BridgeBackend(front).state()['mailbox'], 2)
        mail.on_result(front, dict(op='take', accepted=True, storeDelivery=dict(mailbox=[], inDelivery=[3])))
        self.assertEqual(web.owned_items(cat, front.store_state, [4, 2]), [1, 2, 3, 4])
        self.assertEqual(web.BridgeBackend(front).state()['mailbox'], 1)
        mail.on_result(front, dict(op='take', accepted=False, reason='bad-letter-id'))
        self.assertEqual(front.store_state['inDelivery'], [3])

    def test_real_store_result_mailed_flag_wins_over_legacy_fixture(self):
        with patch.object(Path, 'read_bytes', return_value=json.dumps(self.local).encode()):
            host = SimpleNamespace(cat=web.Catalogue())
        row = self.local['items'][0]
        msg = dict(accepted=True, bought=[dict(item=row['item'], qty=1, price=row['price'])])
        for flags, expected in ((dict(mailed=True), True), (dict(mail=True), True), (dict(mailed=False, mail=True), False)):
            result = web.StoreWeb.result_message(host, dict(msg, **flags), row['item'])
            self.assertEqual(result['mailed'], expected)
            self.assertEqual(web.NOTE_MAILED in result['message'], expected)
            self.assertIn(row['name'], result['message'])
            self.assertIn(str(row['price']), result['message'])

    def test_refused_quote_shows_reason_and_target_piece(self):
        steps = flow.store_result_steps(dict(op='quote', accepted=False, entry=1000001, piece=1234, log=1268))
        self.assertEqual(len(steps), 1)
        self.assertEqual(struct.unpack_from('<I', steps[0].payload, 4)[0], 1268)
        self.assertEqual(struct.unpack_from('<I', steps[0].payload, 12)[0], 1234)

    def test_confirmation_survives_full_bag_retry_and_missing_prices_are_rejected(self):
        row = next(i for i in self.local['items'] if i['onSale'])
        entry, amount = row['item'], row['price']
        sent = []

        def send(**order):
            sent.append(order)
            web.notify_result(dict(ctx=order['ctx'], accepted=order['mail'], reason=None if order['mail'] else 'bag-full',
                                   mailed=order['mail'], bought=[dict(item=entry, price=amount)]))

        bridge = SimpleNamespace(link=SimpleNamespace(send=send), inv_alloc=SimpleNamespace(next=lambda: 36), in_world=True)
        with patch.object(Path, 'read_bytes', return_value=json.dumps(self.local).encode()):
            instance = SimpleNamespace(cat=web.Catalogue(), backend_provider=lambda: web.BridgeBackend(bridge),
                                       buy_lock=threading.Lock(), mail_fallback=lambda: True)
        instance.result_message = lambda m, e: web.StoreWeb.result_message(instance, m, e)
        original = dict(entry=entry, confirm=True)
        for price in (None, 0, -1, True, '1', 0.25, 2147483648):
            code, r = web.StoreWeb.api_buy(instance, dict(original, expectedTotal=price))
            self.assertEqual((code, r['reason']), (400, 'bad-quote'))
        for products in ([], [False], None, [0], [1000000], '123'):
            code, r = web.StoreWeb.api_buy(instance, dict(original, expectedTotal=amount, expectedItems=products))
            self.assertEqual((code, r['reason']), (400, 'bad-quote'))
        self.assertFalse(sent)
        code, r = web.StoreWeb.api_buy(instance, dict(original, expectedTotal=amount, expectedItems=[entry]))
        self.assertEqual(code, 200)
        self.assertTrue(r['mailed'])
        self.assertEqual([m['mail'] for m in sent], [False, True])
        self.assertTrue(all(m['expectedTotal'] == amount and m['expectedItems'] == [entry] for m in sent))
        sent.clear()
        self.assertTrue(web.StoreWeb.api_buy(instance, original)[1]['ok'])
        self.assertTrue(web.StoreWeb.api_buy(instance, dict(original, entry=str(entry), piece='0'))[1]['ok'])
        self.assertTrue(all('expectedTotal' not in m and 'expectedItems' not in m for m in sent))

    def test_unpriced_local_row_is_not_displayed_as_free(self):
        for bad in (0, -1, False, None, '50'):
            broken = dict(self.source, items=[dict(self.source['items'][0], price=bad)])
            with self.assertRaises(ValueError):
                web._local_catalogue(broken)

    def test_buyer_wakes_after_state_update(self):
        front = SimpleNamespace(store_state={}, r_store_result=lambda msg: setattr(front, 'store_state', msg['state']))
        seen = []
        with patch.object(web, 'ensure_started', return_value=None), patch.object(web, 'CURRENT', None), \
                patch.object(web, 'notify_result', side_effect=lambda _: seen.append(front.store_state)):
            web.attach(front)
            front.r_store_result(dict(state=dict(mailbox=[7])))
        self.assertEqual(seen, [dict(mailbox=[7])])


if __name__ == '__main__':
    unittest.main()
