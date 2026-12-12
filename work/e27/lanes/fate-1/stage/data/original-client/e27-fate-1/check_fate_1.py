"""fate-1 checker. Run from the repo root:
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/e27-fate-1/check_fate_1.py
Re-reads the TC sheets (audit export) and checks fates.json / packets.json / register.json. Needs no state/ folder.
Optionally (if the file exists) checks that every Fate name occurs byte-exact in the raw Fate_0_tc.exd.
"""
import base64, copy, gzip, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('FATE1_ROOT') or os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SHEETS = os.path.join(ROOT, 'work/world-evidence-pack/v2/FFXIV_TW_7_3_Official_Client_Audit/client_tables/sheets')
RAW = 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd/Fate_0_tc.exd'
SCOPE = {134, 135, 137, 138, 139, 180, 148, 152, 153, 154}


def sheet(name):
    out = {}
    with gzip.open(os.path.join(SHEETS, name), 'rt', encoding='utf-8') as f:
        for l in f:
            r = json.loads(l)
            out[r['row_id']] = r['values']
    return out


def validate(doc, packets, register, fate, bn, opcodes):
    err = []
    seen = set()
    for e in doc['fates']:
        i = e['fateId']
        if i in seen:
            err.append('duplicate fate %d' % i)
        seen.add(i)
        if i not in fate:
            err.append('fate %d not in Fate sheet' % i); continue
        v = fate[i]
        if e['name'] != v[0] or not e['name']:
            err.append('fate %d name differs from sheet' % i)
        if e['territory']['id'] not in SCOPE:
            err.append('fate %d territory out of scope' % i)
        if e['location']['instanceId'] != v[9]:
            err.append('fate %d location instance differs from Fate.Location' % i)
        if e['level'] != {'min': v[10], 'max': v[11]}:
            err.append('fate %d level differs' % i)
        if e['columns']['rule'] != v[7]:
            err.append('fate %d rule differs' % i)
        if e['playable'] is not False or not e['openItems']:
            err.append('fate %d must be closed with openItems' % i)
        if len(e['location']['position']) != 3 or len(e['location']['scale']) != 3 or e['location']['shape'] != 'TriggerBoxShapeCylinder':
            err.append('fate %d bad location block' % i)
        if not e['description']:
            err.append('fate %d empty description' % i)
        for m in e['bnpcs']:
            nm = bn.get(m['bnpcNameId'], [None])[0] or None
            if m['tcName'] != nm:
                err.append('fate %d monster %s name differs from BNpcName' % (i, m['bnpcNameId']))
            if m['attribution'] == 'observation-only' and m['points']:
                err.append('fate %d observation-only monster has points' % i)
            if not str(m.get('role', '')).startswith('OPEN'):
                err.append('fate %d bnpc role must stay OPEN' % i)
        others = set(e['sharedLocationWith'])
        for o in others:
            if o not in fate or fate[o][9] != v[9]:
                err.append('fate %d sharedLocationWith %d does not share Location' % (i, o))
        if e['rewards']['exp'] is not None or e['rewards']['gil'] is not None or e['duration']['seconds'] is not None or e['objective']['goalCount'] is not None:
            err.append('fate %d carries an invented value' % i)
        for r in e['rewards']['itemCandidates']:
            if not r['name']:
                err.append('fate %d reward item without name' % i)
    for s in doc['seasonalExcluded']:
        if s['layer'].startswith('FATE_') and s['layer'][5:].isdigit():
            err.append('numbered layer listed as seasonal: %s' % s['layer'])
    c = doc['counts']
    if c['entries'] != len(doc['fates']):
        err.append('count entries mismatch')
    if doc['problems']:
        err.append('builder problems: %s' % doc['problems'])
    if register.get('enabled') is not False or register.get('playable'):
        err.append('register must be disabled with no playable fate')
    names = {(p['name'], p.get('category'), p.get('command')) for p in packets['serverToClient'] + packets['clientToServer']}
    ops = {o['opcode']: o.get('name') for o in opcodes['server_zone']}
    for p in packets['serverToClient']:
        if p.get('tcOpcode') is not None and ops.get(p['tcOpcode']) != p['name']:
            err.append('server opcode %s is %r in opcodes-tc-7.3.json, not %r' % (p['tcOpcode'], ops.get(p['tcOpcode']), p['name']))
    cl = {o['opcode'] for o in opcodes['client_zone']}
    for p in packets['clientToServer']:
        if p['tcOpcode'] not in cl:
            err.append('client opcode %s not in file' % p['tcOpcode'])
    return err


def check_markers(doc):
    """Optional: location blocks against the cached client layout (state/ is local and not part of Git)."""
    err, done = [], 0
    cache = {}
    for e in doc['fates']:
        bg = e['territory']['bg']
        p = os.path.join(ROOT, 'state/conversion-cache/territories/%s/scene/markers.json' % bg)
        if not os.path.exists(p):
            return err, None
        if bg not in cache:
            cache[bg] = {o['InstanceId']: o for o in json.load(open(p, encoding='utf-8'))['markers']['eventRanges']}
        o = cache[bg].get(e['location']['instanceId'])
        L = e['location']
        if o is None or o['type'] != 'EventRange' or o['layer'] != L['layer'] or o['layerId'] != L['layerId'] \
                or o['position'] != L['position'] or o['transform']['scale'] != L['scale']:
            err.append('fate %d location block differs from client marker' % e['fateId'])
        done += 1
    return err, done


def main():
    doc = json.load(open(os.path.join(HERE, 'fates.json'), encoding='utf-8'))
    packets = json.load(open(os.path.join(HERE, 'packets.json'), encoding='utf-8'))
    register = json.load(open(os.path.join(HERE, 'register.json'), encoding='utf-8'))
    opcodes = json.load(open(os.path.join(ROOT, 'data/original-client/opcodes-tc-7.3.json'), encoding='utf-8'))
    fate, bn = sheet('fate_tc.jsonl.gz'), sheet('bnpcname_tc.jsonl.gz')
    err = validate(doc, packets, register, fate, bn, opcodes)
    if os.path.exists(RAW):
        raw = open(RAW, 'rb').read()
        miss = [e['fateId'] for e in doc['fates'] if e['name'].encode('utf-8') not in raw]
        if miss:
            err.append('names not byte-exact in raw Fate_0_tc.exd: %s' % miss)
        raw_note = 'raw exd checked'
    else:
        raw_note = 'raw exd absent, skipped'
    merr, mdone = check_markers(doc)
    err += merr
    marker_note = 'markers checked %s' % mdone if mdone is not None else 'markers absent, skipped'
    if mdone is not None:
        d = copy.deepcopy(doc); d['fates'][0]['location']['position'][0] += 0.5
        if not check_markers(d)[0]:
            err.append('mutation not detected: marker position')
    # mutation tests: the checker must notice each of these
    muts = []
    d = copy.deepcopy(doc); d['fates'][0]['name'] += 'X'; muts.append(('rename', d))
    d = copy.deepcopy(doc); d['fates'][0]['playable'] = True; muts.append(('open', d))
    d = copy.deepcopy(doc); d['fates'][0]['rewards']['exp'] = 100; muts.append(('invented exp', d))
    d = copy.deepcopy(doc); d['fates'][0]['location']['instanceId'] += 1; muts.append(('location', d))
    d = copy.deepcopy(doc); d['fates'].append(copy.deepcopy(d['fates'][0])); muts.append(('duplicate', d))
    d = copy.deepcopy(doc)
    mm = next(m for e in d['fates'] for m in e['bnpcs'])
    mm['tcName'] = 'ZZ'; muts.append(('monster name', d))
    d = copy.deepcopy(doc); d['fates'][0]['territory']['id'] = 999; muts.append(('territory', d))
    for label, m in muts:
        if not validate(m, packets, register, fate, bn, opcodes):
            err.append('mutation not detected: ' + label)
    reg = dict(register, enabled=True)
    if not validate(doc, packets, reg, fate, bn, opcodes):
        err.append('mutation not detected: register enabled')
    print('fates', len(doc['fates']), raw_note, marker_note, 'mutations', len(muts) + 1, 'errors', len(err))
    for e in err:
        print('FAIL', e)
    return 1 if err else 0


sys.exit(main())
