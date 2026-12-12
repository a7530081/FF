"""Per-action hit frame table (E26-hittiming, switch OF_HIT_TMB, default off).

Output: data/original-client/action-hit-frames.json, read by work/original-client-run/hit_timing.py (front) only when OF_HIT_TMB=1.

Inputs (local project cache only; the install folder and the unverified reference folder are NOT read):
  * state/conversion-cache/vfx/actions/presentation.json   actions[<id>].release = the action's release timeline (.tmb game path),
                                                            sources[<path>] = {file, sha256, bytes} of the raw local copy
  * state/conversion-cache/vfx/actions/raw/<file>           the raw .tmb bytes (sha256 verified against the manifest here)

MEASURED-static (read from those files by this script):
  * the C011 entry of each release timeline: tag 'C011', then u32 size, u16 id, u16 time (frames) at +4; an entry is accepted when its
    size is one of 0x10 / 0x14 / 0x18 / 0x1c (the parse of work/e26/ref/tools/combat-timing_tmb_local.py). The script FAILS unless a
    timeline holds exactly one accepted C011 (true for all rows today); it never silently takes "the first".
  * 30 frames per second: tools/engine_route/evidence/vfx/tmb-pap-clock-check.json (project file; recorded in work/e26/ref/combat-timing.md)
INFERRED (never measured in the client):
  * that C011 is the moment the client shows the hit's fly text, counted from the moment it receives the Effect
    (name from VFXEditor; same frame as the target hit VFX; work/e26/ref/combat-timing.md). For the local player's own instant
    actions the client may start the timeline at its request, not at the Effect: OPEN.
Not covered (the front falls back to OF_HIT_DELAY_S for these): every action without a row here - auto-attack 7 / 8 (no release
timeline in the manifest), jobs whose kits are not in the manifest (PGL/MNK, LNC/DRG, ROG/NIN, ACN/SMN/SCH), and nearly all monster
actions (presentation.json `enemyAttacks`, read 2026-12-12: 32 entries, 13 with a sourceActionId that is already one of the 127
rows, 19 with none; monster-skills.json has 152 action ids, 6 of them among the rows: 9, 20, 97, 100, 101, 364).
A row with c011Frame 0 (Manafont 158, Swiftcast 7561) is kept for the record; the front treats 0 as "no value".

Run: work/original-client-study/venv/Scripts/python.exe -B tools/original-client/build_action_hit_frames.py [--check]
"""
from __future__ import annotations
import hashlib, json, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MANIFEST = 'state/conversion-cache/vfx/actions/presentation.json'
RAW = 'state/conversion-cache/vfx/actions/raw'
OUT = 'data/original-client/action-hit-frames.json'
FPS = 30
SIZES = (0x10, 0x14, 0x18, 0x1c)


def c011_frames(b: bytes) -> list[int]:
    out = []; i = 0
    while True:
        i = b.find(b'C011', i)
        if i < 0:
            break
        if i + 12 <= len(b):
            size, _id, t = struct.unpack_from('<IHH', b, i + 4)
            if size in SIZES:
                out.append(t)
        i += 4
    return out


def build() -> dict:
    mp = os.path.join(ROOT, MANIFEST)
    raw = open(mp, 'rb').read()
    man = json.loads(raw.decode('utf-8'))
    rows = []
    for key in sorted(man['actions'], key=lambda k: int(k)):
        a = man['actions'][key]
        path = a.get('release')
        if not path:
            raise SystemExit('action %s has no release timeline in the manifest' % key)
        src = man['sources'].get(path)
        if not src:
            raise SystemExit('action %s: %s is not in manifest sources' % (key, path))
        b = open(os.path.join(ROOT, RAW, src['file']), 'rb').read()
        sha = hashlib.sha256(b).hexdigest()
        if sha != src['sha256']:
            raise SystemExit('action %s: %s sha256 %s != manifest %s' % (key, src['file'], sha, src['sha256']))
        fr = c011_frames(b)
        if len(fr) != 1:
            raise SystemExit('action %s: %s holds %d accepted C011 entries (exactly one expected)' % (key, path, len(fr)))
        rows.append({'actionId': int(key), 'name': a.get('name'), 'tmb': path, 'rawFile': RAW + '/' + src['file'], 'sha256': sha,
                     'c011Frame': fr[0], 'seconds': round(fr[0] / FPS, 4), 'source': 'local-tmb'})
    return {
        'schema': 1,
        'generatedBy': 'tools/original-client/build_action_hit_frames.py',
        'status': 'E26-hittiming, switch OF_HIT_TMB (default off). Engineering data only; nothing here was seen in the client.',
        'labels': {
            'c011Frame / tmb / sha256 / name': 'MEASURED-static (local raw .tmb copies named by ' + MANIFEST + '; name = TC Action sheet name as stored in that manifest)',
            'fps 30': 'MEASURED-static (tools/engine_route/evidence/vfx/tmb-pap-clock-check.json)',
            'C011 = the moment the client shows the fly text, counted from Effect receipt': 'INFERRED (work/e26/ref/combat-timing.md); for the local player\'s own instant actions the reference point may be the request: OPEN',
            'actions without a row (auto-attack 7/8, kits not in the manifest, nearly all monster actions)': 'not covered: the front keeps OF_HIT_DELAY_S',
        },
        'fps': FPS,
        'manifest': MANIFEST,
        'manifestSha256': hashlib.sha256(raw).hexdigest(),
        'count': len(rows),
        'zeroFrameActions': [r['actionId'] for r in rows if r['c011Frame'] == 0],
        'actions': rows,
    }


def render(doc: dict) -> bytes:
    return (json.dumps(doc, ensure_ascii=False, indent=1) + '\n').replace('\n', '\r\n').encode('utf-8')


def main() -> int:
    if not os.path.exists(os.path.join(ROOT, MANIFEST)):
        print('SKIP: %s is not on this machine (local cache, not in git); the data file cannot be regenerated or checked here' % MANIFEST)
        return 3
    data = render(build())
    out = os.path.join(ROOT, OUT)
    if '--check' in sys.argv:
        cur = open(out, 'rb').read() if os.path.exists(out) else b''
        if cur != data:
            print('DIFF: %s is not what the generator produces from the local cache' % OUT)
            return 1
        print('OK: %s matches the generator (%d rows)' % (OUT, json.loads(data)['count']))
        return 0
    with open(out, 'wb') as f:
        f.write(data)
    print('wrote %s: %d rows' % (OUT, json.loads(data)['count']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
