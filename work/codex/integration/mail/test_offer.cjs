// Evaluate only the price helper. Never run the page, fetch data, or create a window.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const file = path.join(__dirname, '../../../original-client-run/store-web-src/app.js');
const app = fs.readFileSync(file, 'utf8');
const from = app.indexOf('function purchaseOffer(');
const to = app.indexOf('  const offer =', from);
assert.ok(from >= 0 && to > from);
const quote = vm.runInNewContext('(' + app.slice(from, to) + ')');
const items = {
  1: { onSale: true, price: 10, item: 1 },
  2: { onSale: true, price: 20, item: 2 },
  3: { onSale: true, price: 20, item: 3 },
  4: { onSale: false, price: 80, item: 4 },
};
const outfit = { isSet: true, pieces: [1, 2, 3, 4, 5], set: 1000001 };
const offer = (held, locked, item = outfit) => quote(item, items, new Set(held), new Set(locked));
assert.equal(offer([], []).price, 50);
assert.equal(offer([1], [2]).price, 20);
assert.equal(offer([1, 2], [3]).available, false);
assert.equal(offer([1, 2, 3], []).price, 0);
assert.notEqual(offer([2], []).stamp, offer([3], []).stamp);
assert.equal(offer([], [1], items[1]).available, false);
assert.equal(offer([1], [], items[1]).available, false);
assert.equal(offer([], [], items[1]).available, true);
assert.deepEqual(Array.from(offer([1], [2]).items), [3]);
assert.deepEqual(Array.from(offer([], [], items[1]).items), [1]);
console.log('10/10 local offer checks passed');
