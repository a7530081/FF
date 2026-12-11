"""E25-C helper: parse the client quest Lua hook IsAcceptEvent (data/story/scenes/<id>.json, client-lua-static) into the ordered
event table [(seqDefine, targetKind, targetDefine, value, guards)] -- the per-quest dispatch table the client consults per (sequence, target)."""
import json, re
ROOT = 'D:/Download/remake'


def split_top(c):
    out, depth, cur, i = [], 0, '', 0
    while i < len(c):
        ch = c[i]
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
        if depth == 0 and c.startswith(' and ', i):
            out.append(cur); cur = ''; i += 5; continue
        cur += ch; i += 1
    if cur:
        out.append(cur)
    return out


SEQ_RE = re.compile(r'^p1:GetQuestSequence\(p0:GetQuestId\(\)\) == (\w+)$')
TGT_RE = re.compile(r'^(?:p[2-4]|p2:GetBaseId\(\)|p2:GetLayoutId\(\)) == (\w+)$')


def entries(d, hook='IsAcceptEvent'):
    h = (d.get('hooks') or {}).get(hook)
    if not h:
        return None
    out = []
    for s in h['steps']:
        c = s.get('condition')
        if not c:
            continue
        pos = [p for p in split_top(c) if not p.startswith('not (')]
        seq = next((SEQ_RE.match(p).group(1) for p in pos if SEQ_RE.match(p)), None)
        tg = [TGT_RE.match(p).group(1) for p in pos if TGT_RE.match(p)]
        guards = [p for p in pos if not SEQ_RE.match(p) and not TGT_RE.match(p)]
        out.append(dict(seq=seq, targets=tg, value=(s['args'][0] if s.get('args') else None), guards=guards))
    return out


def unique_events(d, hook='IsAcceptEvent'):
    """(seq, target) in first-occurrence order, with the values seen (True = the event is accepted in that state)."""
    es = entries(d, hook)
    if es is None:
        return None
    order, seen = [], {}
    for e in es:
        k = (e['seq'], tuple(e['targets']))
        if k not in seen:
            seen[k] = dict(seq=e['seq'], targets=list(e['targets']), values=[], guards=[])
            order.append(seen[k])
        seen[k]['values'].append(e['value']); seen[k]['guards'].append(e['guards'])
    return order
