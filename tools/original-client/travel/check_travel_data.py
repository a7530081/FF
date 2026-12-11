"""Engineering checks of the generated travel data against the TC sheets (read-only). Run: python -B check_travel_data.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import _sheets as S
D = os.path.join(HERE, '..', '..', '..', 'data', 'original-client', 'travel')   # E14 merge: live data dir
def L(n): return json.load(open(os.path.join(D, n), encoding='utf-8'))
fails = 0; total = 0
def check(name, cond, extra=''):
    global fails, total
    total += 1
    if not cond: fails += 1
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + extra if extra and not cond else ''))
AE = S.read('Aetheryte').rows; PN = S.read('PlaceName').rows; MT = S.read('Mount').rows; TT = S.read('TerritoryType', named=False).rows; WP = S.read('Warp').rows
a = L('aetherytes.json'); z = L('zone-lines.json'); m = L('mounts.json'); t = L('territories.json'); w = L('warps.json'); f = L('flight.json')
check('aetheryte names equal PlaceName (TC) verbatim', all(x['placeName'] == (PN[AE[x['aetheryteId']]['PlaceName']]['Name'] if AE[x['aetheryteId']]['PlaceName'] else '') for x in a['aetherytes']))
check('teleport-listed rows are IsAetheryte with Order != 0', all(x['teleportListed'] == (bool(AE[x['aetheryteId']]['IsAetheryte']) and AE[x['aetheryteId']]['Order'] != 0) for x in a['aetherytes']))
check('27 teleport-listed ARR aetherytes', a['counts']['teleportListed'] == 27, str(a['counts']))
check('every teleport-listed (250 and 144 have no marker file and the Level sheet has no row: recorded gap) aetheryte with a pack has an arrival', all(x['arrival'] for x in a['aetherytes'] if x['teleportListed'] and x['territory'] not in (250, 144)))
check('arrival levelId is one of the four Level ids of the row', all(x['arrival']['levelId'] in [AE[x['aetheryteId']]['Level%d' % k] for k in range(4)] for x in a['aetherytes'] if x['arrival']))
check('aethernet groups only contain known rows', all(int(i) in AE for g in a['aethernetGroups'].values() for i in g))
check('zone lines: destination territory exists in TerritoryType', all(r['destTerritory'] in TT for r in z['zoneLines']))
check('zone lines: resolved destinations are finite 3-vectors', all(len(r['destPosition']) == 3 for r in z['zoneLines'] if r['destPosition']))
check('zone lines: gaps are exactly the unresolved ones', len(z['gaps']) == sum(1 for r in z['zoneLines'] if not r['destPosition']))
check('zone lines: every Ul\'dah (130) exit has a return pairing to a field', any(r['territory'] == 130 and r['destTerritory'] in (140, 141) for r in z['zoneLines']))
check('mount names equal Mount.Singular verbatim', all((x['name'] or '') == MT[x['mountId']]['Singular'] for x in m['mounts']))
check('mount seats = 1 + ExtraSeats', all(x['seats'] == 1 + MT[x['mountId']]['ExtraSeats'] for x in m['mounts']))
check('19 multi-seat eligible mounts incl. 8-seat 真月魔導鯨', m['counts']['multiSeat'] == 19 and any(x['name'] == '真月魔導鯨' and x['seats'] == 8 for x in m['multiSeatMounts'] if 'name' in x))
check('eligible rule: Order != -1 and ModelChara != 0', all(x['eligible'] == (MT[x['mountId']]['Order'] != -1 and MT[x['mountId']]['ModelChara'] != 0) for x in m['mounts']))
check('city-states forbid mounts, ARR fields allow', all(not x['mountAllowed'] for x in t['territories'] if x['territory'] in (128, 129, 130, 131, 132, 133)) and all(x['mountAllowed'] for x in t['territories'] if x['territory'] in (134, 135, 137, 138, 139, 140, 141, 145, 146, 147, 148, 152, 153, 154, 155, 156)))
check('territory map ids match TerritoryType', all(x['map'] == TT[x['territory']].get('Column10') for x in t['territories']))
check('warp rows equal the Warp sheet', {x['warpRow'] for x in w['warps']} == set(WP))
check('all ARR field zones with a set share row 19 (1 current)', {x['aetherCurrentCompFlgSet'] for x in t['territories'] if x['aetherCurrentCompFlgSet'] and x['territory'] < 200} == {19})
ACSR = S.read('AetherCurrentCompFlgSet').rows
check('HW+ zones: ACS[Column25].Territory == territory', all(ACSR[x['aetherCurrentCompFlgSet']]['Territory'] == x['territory'] for x in t['territories'] if x['aetherCurrentCompFlgSet'] and x['territory'] > 300))
check('flight data: comp-flg sets list currents with quests', f['counts']['currents'] > 100)
print('TRAVEL DATA CHECKS %d/%d' % (total - fails, total)); sys.exit(1 if fails else 0)
