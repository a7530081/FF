"""Offline manifest 139-143 checks. Never load a character or change the served index."""
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data/original-client'
LANES = ROOT / 'work/e27/lanes'
sys.path.insert(0, str(ROOT / 'work/original-client-run'))
from event_flow import EXPANSION_PLACEMENTS, NpcTable

WINNERS = {144: 'sb', 399: 'hw', 612: 'sb', 635: 'sb', 737: 'sb',
           **dict.fromkeys((621, 813, 815, 817, 819, 820, 844, 962, 987), 'ew')}

# The first commit of the SB and DT patches (2dfbadf0) predates the -text rule.
# Keep the original manifest authoritative even on a fresh checkout of that tree.
STEPS = {
    139: ('hw', '0001-e27-blk-npcs-hw.patch', (), 'b45b64bbd70e8f7547d545d28a52132ef6e52a02e62c9ec30df72ee86ffe4739'),
    140: ('sb', 'blk-npcs-sb.patch', (144, 399, 621), 'eef1c932c6adc0e8a9812cb63c331bfd5948de58fdc0facb95f6ea6f6a8e8a31'),
    141: ('shb', 'blk-npcs-shb-no-overlap.patch', (612,), '89214a265bc65b2b5a13254a4e82108dad38c98d21df84941158700f678d2af0'),
    142: ('ew', 'blk-npcs-ew.patch', (635, 737), 'c774e07f9464fb18094f67e0440bd8995683582dd80a09acc951d8a30e362edf'),
    143: ('dt', 'blk-npcs-dt.patch', (962, 987), '4de6cf19736945555e73eb46472d182f4db0267a1d92da2a6dcc2fef87e50d20'),
}
CHECKOUTS = {
    140: ('cc3e88884e6ba520a66d5809626c7744bc8ac2652dc367b51e0c35e8dcadd1ef',
          ('npcs-sb-report', 'npcs-sb-summary', 'travel/aetherytes-sb', 'travel/zone-lines-sb')),
    143: ('e1b718c437fbab8f04194f93d6f1e7b8692d4a99fae2d92359bc463f18b143d2',
          ('travel/aetherytes-dt', 'travel/zone-lines-dt')),
}


def checked_path(number, step):
    name, filename, excluded, expected = STEPS[number]
    lane = f'blk-npcs-{name}'
    path = f'work/e27/lanes/{lane}/{filename}'
    reference = dict(step=number, lane=lane, patch=path, sha256=expected)
    if excluded:
        reference['exclude'] = [f'data/original-client/npcs/{i}.json' for i in excluded]
    if step != reference or type(step['step']) is not int:
        raise ValueError(f'Unexpected placement manifest row {number}')
    return ROOT / path


def checked_bytes(number, data):
    expected = STEPS[number][3]
    digest = hashlib.sha256(data).hexdigest()
    if digest == expected:
        return data
    if number not in CHECKOUTS or digest != CHECKOUTS[number][0]:
        raise ValueError(f'Unrecognised placement patch {number}')

    # Only interior JSON line endings in the six non-NPC files were converted.
    # Leave the diff headers, hunk boundaries and no-final-newline markers intact.
    parts, cursor = [], 0
    for name in CHECKOUTS[number][1]:
        marker = b'+++ b/data/original-client/' + name.encode('ascii') + b'.json\n'
        start = data.index(marker, cursor) + len(marker)
        header = re.compile(rb'@@ -0,0 \+1,(\d+) @@\n').match(data, start)
        if not header:
            raise ValueError(f'Unexpected patch header {name}')
        start = header.end()
        end = data.index(b'\n\\ No newline at end of file\n', start)
        lines = data[start:end].split(b'\n')
        if len(lines) != int(header[1]) or not all(line.startswith(b'+') for line in lines):
            raise ValueError(f'Unexpected patch lines {name}')
        parts.extend((data[cursor:start], b'\r\n'.join(lines)))
        cursor = end
    original = b''.join([*parts, data[cursor:]])
    if hashlib.sha256(original).hexdigest() != expected:
        raise ValueError(f'Original placement digest mismatch {number}')
    return original


def proof_checks(number, step, original):
    # Exercise both accepted forms regardless of the developer's checkout.
    canonical = original.replace(b'\r\n', b'\n')
    assert checked_bytes(number, original) == checked_bytes(number, canonical) == original
    failed = 0

    def reject(fn, *args):
        nonlocal failed
        try:
            fn(*args)
        except ValueError:
            failed += 1
            return
        raise AssertionError(f'Accepted altered placement proof {number}')

    for change in (dict(step=141), dict(lane='blk-npcs-ew'), dict(patch=step['patch'] + '.other'),
                   dict(exclude=[]), dict(include=['*']), dict(sha256=CHECKOUTS[number][0])):
        reject(checked_path, number, {**step, **change})
    reject(checked_bytes, 141, canonical)
    for old, new in ((b'index 0000000..', b'index 0000001..'), (b'diff --git ', b'diff --Git '),
                     (b'+++ b/data/', b'+++ b/dAta/'), (b'+{', b'+['), (b'\n+', b'\r\n+')):
        assert old in canonical
        reject(checked_bytes, number, canonical.replace(old, new, 1))
    reject(checked_bytes, number, original.replace(b'\r\n', b'\n', 1))
    reject(checked_bytes, number, canonical.replace(b'\\ No newline at end of file', b''))
    reject(checked_bytes, number, canonical + b'\n')
    reject(checked_bytes, number, canonical[:-1])
    print('PASS placement digest', number, '2 accepted forms,', failed, 'mutations refused')


def placements(path, verified=None):
    # Each input is an add-only patch. Consume just placement files, never execute tooling.
    current = None
    lines = []
    with (path.open('rb') if verified is None else BytesIO(verified)) as source:
        for line in source:
            if line.startswith(b'diff --git '):
                if current is not None:
                    yield current, b''.join(lines)
                current, lines = None, []
            elif line.startswith(b'+++ b/'):
                match = re.fullmatch(rb'\+\+\+ b/data/original-client/npcs/(\d+)\.json', line.strip())
                if match:
                    current = int(match[1])
            elif current is not None and line.startswith(b'+'):
                lines.append(line[1:])
    if current is not None:
        yield current, b''.join(lines)


def main():
    steps = json.loads((LANES / 'integration-manifest.json').read_bytes())['applySteps']
    expected, variants = {}, {}
    for number, step in zip(STEPS, steps[138:143], strict=True):
        path = checked_path(number, step)
        name = STEPS[number][0]
        verified = checked_bytes(number, path.read_bytes())
        if '--self-test' in sys.argv and number in CHECKOUTS:
            proof_checks(number, step, verified)
        for area, raw in placements(path, verified):
            if area in WINNERS:
                variants.setdefault(area, {})[name] = json.loads(raw)
            if f'data/original-client/npcs/{area}.json' in step.get('exclude', []):
                continue
            if area in expected:
                raise ValueError(('unexpected overlap', area))
            expected[area] = name
            if json.loads(raw) != NpcTable.load(DATA / f'npcs/{area}.json').doc:
                raise ValueError(('source changed', area))
    for area, raw in placements(LANES / 'blk-npcs-shb/blk-npcs-shb.patch'):
        if area in WINNERS:
            variants.setdefault(area, {})['shb'] = json.loads(raw)
    assert len(expected) == 190 and set(expected) == EXPANSION_PLACEMENTS
    for value in ('', '0', 'true', '1'):
        with patch.dict(os.environ, OF_E27_EXPANSION_NPCS=value):
            for area in expected:
                if value == '1':
                    assert NpcTable.load_runtime(DATA, area).territory == area
                else:
                    assert NpcTable.runtime_path(DATA, area) is None
    for area, winner in sorted(WINNERS.items()):
        chosen = NpcTable.load(DATA / f'npcs/{area}.json').doc
        assert chosen == variants[area][winner] and expected.get(area, 'sb') == winner
        for name, other in variants[area].items():
            if name == winner:
                continue
            for key in ('npcs', 'eobjs'):
                def ids(doc):
                    return {x['instanceId'] for x in doc[key]}
                if area in (399, 612, 621, 635, 737, 962, 987):
                    base = {x['instanceId']: x for x in chosen[key]}
                    diff = [x for x in other[key] if x['instanceId'] in base and x != base[x['instanceId']]]
                    if diff:
                        keys = sorted({k for x in diff for k in set(x) | set(base[x['instanceId']])
                                       if x.get(k) != base[x['instanceId']].get(k)})
                        print('REVIEW', area, name, key, len(diff), keys)
                missing = ids(other) - ids(chosen)
                if missing:
                    print('OPEN', area, winner, 'excludes', name, key, len(missing), sorted(missing)[:8])
    for filename, key, field in (('aetherytes', 'aetherytes', 'aetheryteId'), ('zone-lines', 'zoneLines', 'exitInstanceId')):
        rows = {}
        for suffix in ('', 'hw', 'sb', 'shb', 'ew', 'dt'):
            path = DATA / (f'e27-blk-npcs-hw/{filename}.json' if suffix == 'hw'
                           else f'travel/{filename}' + ('-' + suffix if suffix else '') + '.json')
            for row in json.loads(path.read_bytes())[key]:
                rows.setdefault(row[field], []).append(suffix or 'base')
        overlaps = {k: v for k, v in rows.items() if len(v) > 1}
        assert (len(rows), len(overlaps)) == ((226, 45) if key == 'aetherytes' else (187, 17))
        print(field, 'distinct', len(rows), 'overlaps', len(overlaps), list(overlaps.items())[:12])
    print('PASS 190 opt-in placements, 14 designated sources')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    main()
