# Build work/lane-flight/mounts.json and territories-flight.json from the installed TC sheets (read-only; project reader
# tools/job_audit/local_excel.py; no extraction). Column offsets are the EXH physical offsets; which offsets the exe reads is
# recorded in findings.md (MEASURED RVAs). Names of columns that the exe was not seen to read are EXDSchema names (REFERENCE).
# Run: work/original-client-study/venv/Scripts/python.exe -I -B work/lane-flight/build_data.py
import sys, json, hashlib, os
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
from local_excel import read_sheet
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
OUT = Path(__file__).resolve().parent


def sheet(name, ids=None):
    return read_sheet(EXD, name, None, row_ids=ids)


def g(r, i, d=0):
    v = r.get(f'Column{i}')
    return d if v is None else v


def src(*names):
    out = []
    for n in names:
        for p in sorted(EXD.glob(n + '*.ex[hd]')):
            out.append({'file': p.name, 'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
    return out


# ---------------------------------------------------------------- mounts
mfc = sheet('MountFlyingCondition')
mfc_quest = {k: g(r, 0) for k, r in mfc.rows.items()}
quest_ids = {q for q in mfc_quest.values() if q & 0xFFFF}
mount = sheet('Mount')
quests = sheet('Quest', quest_ids) if quest_ids else None
mounts = []
for k in sorted(mount.rows):
    r = mount.rows[k]
    fc = g(r, 26)
    fq = mfc_quest.get(fc) if fc else None
    qid = fq if (fq and fq & 0xFFFF) else None
    order = g(r, 25)
    mounts.append({
        'id': k,
        'name': g(r, 0, ''),                    # Singular, verbatim TC text (decode_text drops SeString macros)
        'order': order,                          # +0x42 i16, unlock bit index in PlayerSetup 0x2cc (MEASURED, travel-re)
        'modelChara': g(r, 11),                  # +0x1c
        'usable': bool(g(r, 11)) and 0 <= order <= 0x147,   # IsMountUnlocked 0x9e3060 conditions (MEASURED)
        'extraSeats': g(r, 39),                  # +0x51, read by 0xa333cc / 0xa3340e (MEASURED)
        'seats': 1 + g(r, 39),
        'flyingCondition': fc,                   # +0x44, read by GetFlightAllowedStatus 0x17222f0 (MEASURED)
        'flyingConditionQuest': qid,             # MountFlyingCondition[fc] u32; only the low word is tested (0x17223d5)
        'flyingConditionQuestName': (g(quests.rows.get(qid, {}), 0, None) if (quests and qid) else None),
        'canFly': fc != 0,                       # fc == 0 -> status 5 (MEASURED 0x17223bd)
        'flyIgnoresZoneFlag': fc == 3,           # fc == 3 -> status 0 before the PlayerState+0x5e9 test (MEASURED 0x172237f)
        'isFlyingByte': g(r, 30),                # +0x48 'IsFlying' (EXDSchema name, REFERENCE; no exe read found)
        'isAirborneBit': bool(g(r, 45)),         # +0x54 bit3 'IsAirborne' (REFERENCE)
        'isImmobileBit': bool(g(r, 49)),         # +0x54 bit7 'IsImmobile' (REFERENCE)
        'mountAction': g(r, 20),                 # +0x38
        'moveControl': g(r, 16),                 # +0x30 (REFERENCE name)
        'underwater': None,                      # no Mount column is read by the dive gate 0x1721100 (see findings.md)
    })
mounts_doc = {
    'schema': 'lane-flight mounts v1',
    'source': {'sheets': src('Mount', 'MountFlyingCondition'), 'reader': 'tools/job_audit/local_excel.py'},
    'mountFlyingCondition': {str(k): {'quest': v, 'questTested': bool(v & 0xFFFF)} for k, v in sorted(mfc_quest.items())},
    'notes': [
        'name = Mount Column0 (Singular) verbatim; empty for unused rows.',
        'canFly/flyIgnoresZoneFlag/extraSeats/order/modelChara are offsets the exe reads (findings.md, MEASURED); other flags are EXDSchema names (REFERENCE).',
        'underwater: no Mount column gates diving in the client; diving is gated by UnlockLink 340 and flight/swim state (findings.md).',
    ],
    'mounts': mounts,
}
(OUT / 'mounts.json').write_text(json.dumps(mounts_doc, ensure_ascii=False, indent=1), 'utf-8')

# ---------------------------------------------------------------- territories
tt = sheet('TerritoryType')
acs = sheet('AetherCurrentCompFlgSet')
ac = sheet('AetherCurrent')
pn = sheet('PlaceName')
set_by_terr = {}
for k, r in acs.rows.items():
    t = g(r, 0)
    if t:
        set_by_terr.setdefault(t, []).append(k)
terrs = []
for k in sorted(tt.rows):
    r = tt.rows[k]
    flg = g(r, 25)
    b3b = sum((1 << i) for i in range(8) if g(r, 29 + i))
    b3c = sum((1 << i) for i in range(7) if g(r, 37 + i))
    cur = []
    if flg and flg in acs.rows:
        cur = [c for c in (g(acs.rows[flg], i) for i in range(1, 16)) if c]
    terrs.append({
        'territory': k,
        'bg': g(r, 1, ''),
        'placeName': g(pn.rows.get(g(r, 9), {}), 0, ''),
        'placeNameZone': g(pn.rows.get(g(r, 8), {}), 0, ''),
        'intendedUse': g(r, 19),
        'aetherCurrentCompFlgSet': flg,           # TerritoryType +0x37 (Column25)
        'aetherCurrents': cur,                    # AetherCurrent rows of that set (bit index = row - 0x2B0000)
        'aetherCurrentQuests': [g(ac.rows.get(c, {}), 0) or None for c in cur],
        'mountAllowed': bool(g(r, 33)),           # +0x3b bit4 'Mount' (REFERENCE name; data pattern matches, travel-re)
        'flightAllowedOriginal': bool(flg),       # INFERRED rule: the original allows flight where the zone has an aether-current set
        'diveAllowed': None,                      # no TerritoryType column is read by the dive gate (findings.md); water is layout data
        'flags3b': b3b, 'flags3c': b3c,           # raw packed bools for later correlation
    })
terr_doc = {
    'schema': 'lane-flight territories v1',
    'source': {'sheets': src('TerritoryType', 'AetherCurrentCompFlgSet', 'AetherCurrent', 'PlaceName'),
               'reader': 'tools/job_audit/local_excel.py'},
    'compFlgSets': {str(k): {'territory': g(r, 0), 'currents': [c for c in (g(r, i) for i in range(1, 16)) if c]}
                    for k, r in sorted(acs.rows.items()) if g(r, 0)},
    'notes': [
        'flightAllowedOriginal is INFERRED (zone has an AetherCurrentCompFlgSet). The client itself only reads PlayerState+0x5e9, set from InitZone flag 0x10 / ACS 164 p4 / ACS 165 p1 (MEASURED).',
        'Territories that share a set: set_by_territory below. Mor Dhona (156) owns set 19 with one current (quest 70058); ARR fields have no set of their own.',
        'diveAllowed is null on purpose: no TerritoryType byte is tested in 0x1721100. Underwater areas come from the zone layout (WaterRange, REFERENCE).',
    ],
    'setByTerritory': {str(k): v for k, v in sorted(set_by_terr.items())},
    'territories': terrs,
}
(OUT / 'territories-flight.json').write_text(json.dumps(terr_doc, ensure_ascii=False, indent=1), 'utf-8')
print('mounts', len(mounts), 'canFly', sum(m['canFly'] for m in mounts), 'withSeats', sum(1 for m in mounts if m['extraSeats']),
      'fc3', [m['id'] for m in mounts if m['flyIgnoresZoneFlag']][:20], 'fc2', sum(1 for m in mounts if m['flyingCondition'] == 2))
print('territories', len(terrs), 'withSet', sum(1 for t in terrs if t['aetherCurrentCompFlgSet']))
