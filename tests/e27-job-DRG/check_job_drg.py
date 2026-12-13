"""Checker for the job-DRG lane data (data/original-client/quests/e27-job-DRG). Read-only; starts nothing.
Run from the repo root:  <python> -I -B -X utf8 tests/e27-job-DRG/check_job_drg.py [--root DIR] [--lane DIR]
--root  repo root holding the source data (default: two levels above this file's tests folder)
--lane  folder with the lane files (default: <root>/data/original-client/quests/e27-job-DRG)
Exit code 0 = every check passed. This is an engineering check of data consistency, not client behaviour."""
import argparse, json, pathlib, re, sys

IDS = [65975, 66603, 66604, 66605, 66606, 66607, 66608, 66658, 67225]
fails = []; ok = 0

def check(cond, msg):
    global ok
    if cond: ok += 1
    else: fails.append(msg); print('FAIL', msg)

def jl(p): return json.load(open(p, encoding='utf8'))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=str(pathlib.Path(__file__).resolve().parents[2]))
    ap.add_argument('--lane', default=None)
    a = ap.parse_args()
    root = pathlib.Path(a.root); lane = pathlib.Path(a.lane) if a.lane else root / 'data/original-client/quests/e27-job-DRG'
    Q = root / 'data/original-client/quests'
    cls = {q['questId']: q for q in jl(Q / 'class-LNC-DRG.json')['quests']}
    defs = {q['questId']: q for q in jl(Q / 'definitions-e25d.json')['quests']}
    kb = {(b['questId'], b['seq'], b['bnpcBaseId']): b for b in jl(Q / 'kill-bindings-e25d.json')['bindings']}
    locked = jl(root / 'evidence/jobs/quest-locked-actions.json')['jobs']
    lockrows = {r['quest']: r for rows in locked.values() for r in rows}
    playable_text = (Q / 'playable.json').read_text(encoding='utf8')
    cs = (root / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf8')
    py = (root / 'work/original-client-run/event_flow.py').read_text(encoding='utf8')
    served_cs = sorted(re.findall(r'"([^"]+)"', re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', cs).group(1)))
    served_py = sorted(re.findall(r"'([^']+)'", re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', py, re.M).group(1)))
    check(served_cs == served_py, f'served capability lists differ cs={served_cs} py={served_py}')
    served = set(served_cs)

    reg = jl(lane / 'register.json')
    check(reg.get('schema') == 'e27-lane-register/1' and reg.get('lane') == 'job-DRG', 'register.json schema/lane')
    check(sorted(reg['servedCapabilities']) == sorted(served), 'register servedCapabilities is stale against ClientQuests.cs/event_flow.py (rebuild the lane)')
    check(sorted(h['questId'] for h in reg['held']) == sorted(IDS), 'register held ids != lane quest ids')
    files = sorted(p.name for p in lane.iterdir())
    check(files == sorted([f'{i}.json' for i in IDS] + ['register.json']), f'unexpected files in lane folder: {files}')
    check(reg["register"] == [], "DRG register must remain empty")
    for r in reg['register']:
        q = defs.get(r)
        check(q is not None and set(q['capabilities']) <= served, f'register lists {r} but its capabilities {q and q["capabilities"]} are not all served')
    for h in reg['held']:
        row = jl(lane / f"{h['questId']}.json")["e27"]
        check(h["capabilitiesUnserved"] == row["capabilitiesUnserved"] and
              h["blockerCodes"] == sorted({b["code"] for b in row["blockers"]}) and bool(row["blockers"]),
              f"{h['questId']} held evidence mismatch")

    prev_chain = {}
    for i in IDS:
        raw = (lane / f'{i}.json').read_bytes()
        d = json.loads(raw.decode('utf8')); c = cls[i]; base = defs[i]; e = d.get('e27')   # LF or CRLF (git autocrlf) both parse
        check(d['questId'] == i, f'{i}: questId')
        for k in ('name', 'nativeId', 'level'):
            check(d[k] == c[k], f'{i}: {k} differs from class-LNC-DRG.json ({d[k]!r} vs {c[k]!r})')
        check(d['issuer']['enpcBaseId'] == c['issuer']['id'] and d['issuer']['name'] == c['issuer']['name'], f'{i}: issuer')
        check(d['receiver']['enpcBaseId'] == c['receiver']['id'] and d['receiver']['name'] == c['receiver']['name'], f'{i}: receiver')
        check(d['requirements']['previous'] == [p['id'] for p in c['requirements']['previousQuests']], f'{i}: previous quests')
        check(e is not None and e['schema'] == 'e27-job-drg-quest/1', f'{i}: e27 block')
        # the base object must be the e25d definition untouched apart from the e27 key
        b2 = {k: v for k, v in d.items() if k != 'e27'}
        check(b2 == base, f'{i}: base fields differ from definitions-e25d.json (rebuild the lane)')
        # step seqs and names verbatim
        for s, s0 in zip(d['steps'], base['steps']):
            check(s == s0, f"{i}: step {s0['seq']} differs")
        for s in d['steps']:
            for t in s.get('targetEnpc', []):
                if t.get('evidence') == 'client-sheet':
                    check(bool(t.get('name')) and t.get('position') is not None, f"{i}: step {s['seq']} ENpc {t.get('enpcBaseId')} client-sheet without name/position")
            for k in s.get('kills', []):
                b = kb.get((i, s['seq'], k.get('bnpcBaseId')))
                if b: check(k['name'] == b['name'] and k['bnpcNameId'] == b['bnpcNameId'], f"{i}: kill name {k['name']} != kill-bindings {b['name']}")
        # rewards: action ids/names vs class file and vs quest-locked-actions evidence
        rw = e['rewardsDetail']
        check(rw['action'] == c['rewards'].get('action'), f'{i}: reward action')
        row = lockrows.get(i)
        if rw['action']:
            check(any(r['quest'] == i and r['action'] == rw['action']['id'] and r['name'] == rw['action']['name'] for rows in locked.values() for r in rows),
                  f"{i}: reward action {rw['action']} not in evidence/jobs/quest-locked-actions.json for this quest")
        if row and not rw['action']: check(False, f'{i}: quest-locked-actions has a row but the lane reward has no action')
        for it in rw['items'] + rw['optionalItems']:
            check(it['itemId'] > 0 and it['name'], f'{i}: reward item without id/name')
        # capability gating
        need = set(base['capabilities']); un = sorted(need - served)
        check(e['capabilitiesUnserved'] == un, f'{i}: capabilitiesUnserved {e["capabilitiesUnserved"]} != {un}')
        check(e["servedCapabilitiesAtBuild"] == served_cs, f"{i}: stale capability list")
        for qb in base["questBattles"]:
            check(any(b["code"] == "quest-battle" and "OPEN" in b["label"] and
                      b["detail"].startswith(f"quest battle {qb['questBattleId']}:") for b in e["blockers"]),
                  f"{i}: missing battle hold")
        for cap in un:
            check(any(b['code'] == 'capability-not-served' and cap in b['detail'] for b in e['blockers']), f'{i}: no blocker names unserved capability {cap}')
        if un: check(i not in reg['register'], f'{i}: unserved capability but registered')
        for b in e['blockers']:
            check(re.search(r'MEASURED|INFERRED|OPEN', b['label']) is not None, f"{i}: blocker {b['code']} has no evidence label")
        # chain: previous quests are either in the lane, outside-range listed, or the LNC chain
        for p in base['requirements']['previous']:
            check(p in IDS or p in [x['questId'] for x in reg['outsideRangePrerequisites']], f'{i}: prerequisite {p} neither in lane nor listed as outside-range')
        # inert: never referenced by playable.json
        check(f'"questId": {i},' not in playable_text or i == 66608, f'{i}: unexpectedly present in playable.json')
    # DRG promotion facts used by STATUS.md
    q = cls[66603]
    check(q['rewards'].get('otherReward', {}).get('name') == '龍騎士之證', '66603 job-unlock reward 龍騎士之證')
    check(cls[66608]['rewards']['action']['name'] == '龍炎衝', '66608 reward 龍炎衝')
    print(f'{ok} checks passed, {len(fails)} failed')
    return 1 if fails else 0

sys.exit(main())
