"""Resolve animation keys for every LB Action row (T1, TC sheets). Writes _lb_anim.json."""
import sys, json
sys.path.insert(0, 'D:/Download/remake/work/lane-rotations/derive/lb-pets')
from _h import sheet
a = sheet('Action', True).rows
at = sheet('ActionTimeline', True).rows
act = sheet('ActionCastTimeline', True).rows
acv = sheet('ActionCastVFX', True).rows
vfx = sheet('VFX').rows
d = json.load(open('D:/Download/remake/work/lane-rotations/derive/lb-pets/limit-breaks.json', encoding='utf-8'))
ids = [x['actionId'] for x in d['limitBreaks']] + [x['actionId'] for x in d['nonPlayerOrUnlistedRows']]

def tl(i):
    r = at.get(i)
    return None if r is None else r.get('Key')

def vfxkey(i):
    r = vfx.get(i)
    if not r: return None
    return {k: v for k, v in r.items() if isinstance(v, str) and v}

out = {}
for i in ids:
    r = a[i]
    cs = act.get(r['AnimationStart']) or {}
    ce = acv.get(r['VFX']) or {}
    out[i] = dict(
        name=r['Name'],
        AnimationStart_ActionCastTimeline=r['AnimationStart'],
        castTimelineRow=cs.get('Name'), castTimelineKey=tl(cs.get('Name')) if cs else None,
        castTimelineVFXRow=cs.get('VFX'), castTimelineVFX=vfxkey(cs.get('VFX')) if cs else None,
        VFX_ActionCastVFX=r['VFX'], castVFXRow=ce.get('VFX'), castVFX=vfxkey(ce.get('VFX')) if ce else None,
        AnimationEnd_ActionTimeline=r['AnimationEnd'], animationEndKey=tl(r['AnimationEnd']),
        ActionTimelineHit=r['ActionTimelineHit'], hitKey=tl(r['ActionTimelineHit']),
        animEndRow=at.get(r['AnimationEnd']),
        Omen=r['Omen'], OmenAlt=r.get('OmenAlt'),
    )
json.dump(out, open('D:/Download/remake/work/lane-rotations/derive/lb-pets/_lb_anim.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
for i, o in out.items():
    print(i, o['name'], '| cast', o['castTimelineKey'], o['castTimelineVFX'], '| castvfx', o['castVFX'], '| end', o['animationEndKey'], '| hit', o['hitKey'])
