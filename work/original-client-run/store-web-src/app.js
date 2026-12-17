// 新製 store page logic. Same-origin requests only; all data goes into the DOM through textContent only (no HTML string injection).
'use strict';
(function () {
  const base = location.pathname.replace(/[^/]*$/, '');           // /s/<token>/
  const token = (base.match(/^\/s\/([A-Za-z0-9_-]+)\/$/) || [])[1] || '';
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const icon = (n) => n ? base + 'icons/' + String(n).padStart(6, '0') + '.png' : '';
  function showIcon(image, id) {
    image.hidden = !id;
    if (id) image.src = icon(id);
    else image.removeAttribute('src');
  }
  let D = null, S = { online: false, owned: [], balance: null }, tab = null, sel = null, owned = new Set();

  let cannotEquip = new Set(), confirmation = null;
  const clean = (s) => String(s || '').replace(/[\u0000-\u001f]/g, '');
  function toast(msg, ok) {
    const t = $('toast'); t.textContent = msg; t.className = 'toast ' + (ok ? 'ok' : 'bad'); t.hidden = false;
    clearTimeout(toast.h); toast.h = setTimeout(() => { t.hidden = true; }, 5000);
  }
  async function getJSON(p) { const r = await fetch(base + p, { cache: 'no-store', credentials: 'omit' }); return r.json(); }

  async function refresh() {
    try { S = await getJSON('api/state'); } catch (e) { S = { online: false, owned: [] }; }
    owned = new Set(S.owned || []);
    cannotEquip = new Set(S.cannotEquip || []);
    $('balanceNum').textContent = S.balance == null ? '—' : Number(S.balance).toLocaleString();
    const n = $('notice');
    n.hidden = !!S.online; n.textContent = S.online ? '' : '角色不在線上：可以瀏覽，但無法購買。';
    render(); detail();
  }

  function tabs() {
    const box = $('tabs'); box.textContent = '';
    for (const t of D.tabs) {
      const sale = D.items.some((i) => i.tab === t.key && i.onSale);
      const b = el('button', 'tab' + (t.key === tab ? ' on' : ''), t.name);
      b.type = 'button';
      if (!sale) { b.disabled = true; b.title = '暫停販售'; }
      b.onclick = () => { tab = t.key; sel = null; tabs(); render(); detail(); };
      box.appendChild(b);
    }
    $('setsWrap').hidden = tab !== 'outfit';
  }

  // Mirrors the host's item eligibility. A set is priced only for pieces still purchasable.
  function purchaseOffer(item, products, held, restricted) {
    const ids = item.isSet ? item.pieces : [item.item];
    const remaining = ids.filter((id) => products[id]?.onSale && !held.has(id) && !restricted.has(id));
    const price = item.isSet ? remaining.reduce((n, id) => n + products[id].price, 0) : item.price;
    const stamp = JSON.stringify([item.isSet ? item.set : item.item, price, remaining]);
    return { price, stamp, items: remaining, available: remaining.length > 0 };
  }

  const offer = (item) => purchaseOffer(item, byId, owned, cannotEquip);

  function rows() {
    const q = clean($('search').value).trim().toLowerCase();
    const hide = $('hideOwned').checked;
    let list;
    if (tab === 'outfit' && $('setsView').checked) {
      list = D.sets.filter((s) => s.pieces.length).map((s) => {
        const item = { set: s.set, name: s.name, icon: (byId[s.pieces[0]] || {}).icon, onSale: true, isSet: true, pieces: s.pieces };
        return { ...item, price: offer(item).price };
      });
    } else {
      list = D.items.filter((i) => i.tab === tab);
    }
    if (q) list = list.filter((i) => clean(i.name).toLowerCase().includes(q));
    if (hide) list = list.filter((i) => !isOwned(i));
    const s = $('sort').value;
    if (s === 'price-asc') list.sort((a, b) => a.price - b.price);
    else if (s === 'price-desc') list.sort((a, b) => b.price - a.price);
    else if (s === 'name') list.sort((a, b) => clean(a.name).localeCompare(clean(b.name), 'zh-Hant'));
    return list;
  }
  const isOwned = (i) => i.isSet ? i.pieces.every((p) => owned.has(p)) : owned.has(i.item);
  const key = (i) => i.isSet ? 's' + i.set : 'i' + i.item;

  function render() {
    const g = $('grid'); g.textContent = '';
    const list = rows();
    $('empty').hidden = list.length > 0;
    for (const i of list) {
      const c = el('div', 'card' + (sel && key(sel) === key(i) ? ' sel' : ''));
      c.setAttribute('role', 'listitem'); c.tabIndex = 0;
      const im = el('img', 'icon'); im.alt = ''; showIcon(im, i.icon); c.appendChild(im);
      c.appendChild(el('div', 'name', clean(i.name)));
      const p = el('div', 'price'); const ci = el('img'); ci.alt = ''; showIcon(ci, D.currencyIcon); p.appendChild(ci);
      p.appendChild(el('span', null, Number(i.price).toLocaleString())); c.appendChild(p);
      if (!i.onSale) c.appendChild(el('span', 'badge held', '暫停販售'));
      else if (isOwned(i)) c.appendChild(el('span', 'badge', '已持有'));
      else if (!offer(i).available) c.appendChild(el('span', 'badge held', '無法裝備'));
      c.onclick = () => { sel = i; render(); detail(); };
      c.onkeydown = (e) => { if (e.key === 'Enter') c.onclick(); };
      g.appendChild(c);
    }
  }

  function detail() {
    $('detailEmpty').hidden = !!sel; $('detailBody').hidden = !sel;
    if (!sel) return;
    showIcon($('dIcon'), sel.icon); $('dName').textContent = clean(sel.name);
    $('dCat').textContent = sel.isSet ? '套裝（' + sel.pieces.length + ' 件）' : (D.tabs.find((t) => t.key === sel.tab) || {}).name || '';
    const current = offer(sel);
    showIcon($('dCur'), D.currencyIcon); $('dPrice').textContent = Number(current.price).toLocaleString() + ' ' + D.currencyName;
    const st = !sel.onSale ? '暫停販售' : isOwned(sel) ? '已持有' : !current.available ? '無法裝備' : '';
    $('dState').textContent = st;
    const ul = $('dPieces'); ul.textContent = '';
    if (sel.isSet) for (const p of sel.pieces) {
      const label = owned.has(p) ? '（已持有）' : !byId[p]?.onSale ? '（暫停販售）' : cannotEquip.has(p) ? '（無法裝備）' : '';
      ul.appendChild(el('li', null, clean((byId[p] || {}).name) + label));
    }
    $('buyBtn').disabled = !S.online || !current.available;
  }

  function confirmBuy() {
    if (!sel || !S.online) return;
    const current = offer(sel);
    if (!current.available) return;
    confirmation = current.stamp;
    $('confirmText').textContent = '要用 ' + Number(current.price).toLocaleString() + ' 個' + D.currencyName + '交換「' + clean(sel.name) + '」嗎？'
      + (sel.isSet ? '\n（已持有的部件不會重複購買）' : '');
    $('confirm').hidden = false;
  }
  async function buy() {
    $('confirm').hidden = true;
    const expected = confirmation;
    confirmation = null;
    if (!sel || !S.online || !expected || offer(sel).stamp !== expected) {
      toast('商品或持有狀態已變更，請重新確認。', false);
      return;
    }
    const current = offer(sel);
    const body = JSON.stringify({ entry: sel.isSet ? sel.set : sel.item, piece: 0, confirm: true,
      expectedTotal: current.price, expectedItems: current.items });
    let r;
    try {
      const res = await fetch(base + 'api/buy', { method: 'POST', credentials: 'omit', cache: 'no-store',
        headers: { 'Content-Type': 'application/json', 'X-Store-Token': token }, body });
      r = await res.json();
    } catch (e) { r = { ok: false, message: '無法連線到伺服器。' }; }
    toast(r.message || (r.ok ? '' : '購買失敗。'), r.ok);
    await refresh();
  }

  // overlay mode (?overlay=1): close button and Esc ask the front to close the overlay window; focus then returns to the game by itself
  const overlay = new URLSearchParams(location.search).get('overlay') === '1';
  async function closeOverlay() {
    // inside our own host (store-host.exe, WebView2): tell the host directly; the host hides, Windows activates the game, the host exits
    const wv = window.chrome && window.chrome.webview;
    if (wv) { wv.postMessage('close'); return; }
    try {
      await fetch(base + 'api/overlay', { method: 'POST', credentials: 'omit', cache: 'no-store',
        headers: { 'Content-Type': 'application/json', 'X-Store-Token': token }, body: JSON.stringify({ action: 'close' }) });
    } catch (e) { /* the front is gone; the window goes with its job */ }
  }
  // The overlay is sized from the game window; on a small game window at a high DPI it may be narrower than the layout needs,
  // so scale the whole page down (never up) to keep the three-pane layout of the in-game window.
  function fit() {
    const z = Math.min(1, innerWidth / 1060, innerHeight / 620);
    document.documentElement.style.zoom = String(z);
    $('app').style.height = Math.floor(innerHeight / z) + 'px';
  }
  if (overlay) {
    document.documentElement.classList.add('overlay');
    fit(); addEventListener('resize', fit);
    $('closeBtn').onclick = closeOverlay;
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      e.preventDefault();
      if (!$('confirm').hidden) { $('confirm').hidden = true; return; }      // Esc closes the confirm dialog first, like the game
      closeOverlay();
    });
  }

  let byId = {};
  async function init() {
    D = await getJSON('data.json');
    for (const i of D.items) byId[i.item] = i;
    showIcon($('curIcon'), D.currencyIcon);
    tab = D.tabs[0].key;
    for (const id of ['search', 'sort', 'setsView', 'hideOwned']) $(id).addEventListener('input', () => { sel = null; render(); detail(); });
    $('buyBtn').onclick = confirmBuy; $('yesBtn').onclick = buy; $('noBtn').onclick = () => { $('confirm').hidden = true; };
    tabs(); await refresh();
    setInterval(refresh, 15000);
  }
  init();
})();
