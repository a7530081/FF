// 新製 store page logic. Same-origin requests only; all data goes into the DOM through textContent only (no HTML string injection).
'use strict';
(function () {
  const base = location.pathname.replace(/[^/]*$/, '');           // /s/<token>/
  const token = (base.match(/^\/s\/([A-Za-z0-9_-]+)\/$/) || [])[1] || '';
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const icon = (n) => n ? base + 'icons/' + String(n).padStart(6, '0') + '.png' : '';
  let D = null, S = { online: false, owned: [], balance: null }, tab = null, sel = null, owned = new Set();

  const clean = (s) => String(s || '').replace(/[\u0000-\u001f]/g, '');
  function toast(msg, ok) {
    const t = $('toast'); t.textContent = msg; t.className = 'toast ' + (ok ? 'ok' : 'bad'); t.hidden = false;
    clearTimeout(toast.h); toast.h = setTimeout(() => { t.hidden = true; }, 5000);
  }
  async function getJSON(p) { const r = await fetch(base + p, { cache: 'no-store', credentials: 'omit' }); return r.json(); }

  async function refresh() {
    try { S = await getJSON('api/state'); } catch (e) { S = { online: false, owned: [] }; }
    owned = new Set(S.owned || []);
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

  function rows() {
    const q = clean($('search').value).trim().toLowerCase();
    const hide = $('hideOwned').checked;
    let list;
    if (tab === 'outfit' && $('setsView').checked) {
      list = D.sets.filter((s) => s.pieces.length).map((s) => ({ set: s.set, name: s.name, price: s.pieces.reduce((a, p) => a + ((byId[p] || {}).price || 0), 0),
        icon: (byId[s.pieces[0]] || {}).icon, onSale: true, isSet: true, pieces: s.pieces }));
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
      const im = el('img', 'icon'); im.alt = ''; im.src = icon(i.icon); c.appendChild(im);
      c.appendChild(el('div', 'name', clean(i.name)));
      const p = el('div', 'price'); const ci = el('img'); ci.alt = ''; ci.src = icon(D.currencyIcon); p.appendChild(ci);
      p.appendChild(el('span', null, Number(i.price).toLocaleString())); c.appendChild(p);
      if (!i.onSale) c.appendChild(el('span', 'badge held', '暫停販售'));
      else if (isOwned(i)) c.appendChild(el('span', 'badge', '已持有'));
      c.onclick = () => { sel = i; render(); detail(); };
      c.onkeydown = (e) => { if (e.key === 'Enter') c.onclick(); };
      g.appendChild(c);
    }
  }

  function detail() {
    $('detailEmpty').hidden = !!sel; $('detailBody').hidden = !sel;
    if (!sel) return;
    $('dIcon').src = icon(sel.icon); $('dName').textContent = clean(sel.name);
    $('dCat').textContent = sel.isSet ? '套裝（' + sel.pieces.length + ' 件）' : (D.tabs.find((t) => t.key === sel.tab) || {}).name || '';
    $('dCur').src = icon(D.currencyIcon); $('dPrice').textContent = Number(sel.price).toLocaleString() + ' ' + D.currencyName;
    const st = !sel.onSale ? '暫停販售' : isOwned(sel) ? '已持有' : '';
    $('dState').textContent = st;
    const ul = $('dPieces'); ul.textContent = '';
    if (sel.isSet) for (const p of sel.pieces) ul.appendChild(el('li', null, clean((byId[p] || {}).name) + (owned.has(p) ? '（已持有）' : '')));
    $('buyBtn').disabled = !S.online || !sel.onSale;
  }

  function confirmBuy() {
    if (!sel) return;
    $('confirmText').textContent = '要用 ' + Number(sel.price).toLocaleString() + ' 個' + D.currencyName + '交換「' + clean(sel.name) + '」嗎？'
      + (sel.isSet ? '\n（已持有的部件不會重複購買）' : '');
    $('confirm').hidden = false;
  }
  async function buy() {
    $('confirm').hidden = true;
    const body = JSON.stringify({ entry: sel.isSet ? sel.set : sel.item, piece: 0, confirm: true });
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
    $('curIcon').src = icon(D.currencyIcon);
    tab = D.tabs[0].key;
    for (const id of ['search', 'sort', 'setsView', 'hideOwned']) $(id).addEventListener('input', () => { sel = null; render(); detail(); });
    $('buyBtn').onclick = confirmBuy; $('yesBtn').onclick = buy; $('noBtn').onclick = () => { $('confirm').hidden = true; };
    tabs(); await refresh();
    setInterval(refresh, 15000);
  }
  init();
})();
