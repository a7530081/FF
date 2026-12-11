"""Read-only: list TMB entry tags and embedded strings of every lbk_* timeline used by LB Action rows.
Source: asset_inventory.jsonl (path match) -> member of 素材提取/ffxiv/040000.zip (read only). Writes _lb_tmb.json."""
import json, re, zipfile, collections
INV = 'D:/Download/remake/state/asset-audit/asset_inventory.jsonl'
ROOT = 'D:/Download/FINAL FANTASY XIV TC/素材提取/'
anim = json.load(open('D:/Download/remake/work/lane-rotations/derive/lb-pets/_lb_anim.json', encoding='utf-8'))
want = set()
for o in anim.values():
    for k in ('castTimelineKey', 'animationEndKey', 'hitKey'):
        if o.get(k): want.add('chara/action/' + o[k] + '.tmb')
mem = {}
for line in open(INV, encoding='utf-8'):
    if '.tmb' not in line: continue
    r = json.loads(line)
    for p in r.get('candidate_source_paths') or []:
        if p in want: mem[p] = r['local_path']
zcache = {}
out = {}
for p in sorted(want):
    lp = mem.get(p)
    if not lp:
        out[p] = dict(found=False); continue
    zname, m = lp.split('!/')
    z = zcache.get(zname) or zcache.setdefault(zname, zipfile.ZipFile(ROOT + zname))
    b = z.read(m)
    tags = collections.Counter(t.decode() for t in re.findall(rb'C\d{3}', b))
    strs = sorted(set(s.decode('ascii', 'replace') for s in re.findall(rb'[\x20-\x7e]{5,}', b)))
    out[p] = dict(found=True, member=lp, bytes=len(b), tags=dict(tags), strings=strs)
json.dump(out, open('D:/Download/remake/work/lane-rotations/derive/lb-pets/_lb_tmb.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for p, o in out.items():
    print(p, o.get('bytes'), o.get('tags'), [s for s in o.get('strings', []) if not re.fullmatch(r'C\d{3}', s)][:12])
