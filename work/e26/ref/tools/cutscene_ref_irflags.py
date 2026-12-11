"""Read-only: aggregate the scene-flag sets (those with CONDITION_CUTSCENE) in the reference's community (Sapphire C++) quest IR.
Usage: python -I -B cutscene_ref_irflags.py <community_quest_ir.jsonl.gz> [questId ...]
Other-version reference data: names are Sapphire's; values resolved with the TC 7.3 table measured by cutscene_sceneflags_peek.py
(NO_DEFAULT_CAMERA / FADE_OUT = 1.0 / 2.0 read by cutscene_sceneflags_peek2.py)."""
import gzip, json, sys, collections

TC = {'NO_DEFAULT_CAMERA': 0x1, 'FADE_OUT': 0x2, 'INVIS_ENPC': 0x4, 'INVIS_EOBJ': 0x8, 'INVIS_BNPC': 0x10, 'INVIS_OTHER_PC': 0x20,
      'INVIS_PARTY_PC': 0x40, 'INVIS_GATHERING_POINT': 0x80, 'INVIS_AETHERYTE': 0x100, 'INVIS_TREASURE': 0x200,
      'CONDITION_CUTSCENE': 0x400, 'HIDE_UI': 0x800, 'AUTO_LOC_CAMERA': 0x1000, 'HIDE_HOTBAR': 0x2000, 'INVINCIBLE': 0x4000,
      'SILENT_ENTER_TERRI_ENV': 0x8000, 'SILENT_ENTER_TERRI_BGM': 0x10000, 'SILENT_ENTER_TERRI_SE': 0x20000,
      'SILENT_ENTER_TERRI_ALL': 0x38000, 'DISABLE_SKIP': 0x80000, 'HIDE_FESTIVAL': 0x200000, 'DISABLE_STEALTH': 0x400000,
      'ROLLBACK_HIDE_UI': 0x800000, 'LOCK_HUD': 0x1000000, 'LOCK_HOTBAR': 0x2000000, 'DISABLE_CANCEL_EMOTE': 0x4000000,
      'INVIS_AOE': 0x8000000, 'INVIS_ALL': 0xf80003fc, 'SET_BASE': 0xf8400efb}


def flat(n, out):
    if isinstance(n, dict):
        if n.get('k') == 'binary_expression' and n.get('op') == '|':
            flat(n.get('a'), out); flat(n.get('b'), out)
        elif n.get('k') in ('identifier', 'number_literal'):
            out.append(n.get('v'))
        else:
            out.append('?' + str(n.get('k')))


def walk(n, hits):
    if isinstance(n, dict):
        if n.get('k') == 'call_expression':
            args = n.get('args') or []
            for i, a in enumerate(args):
                if isinstance(a, dict) and (a.get('k') == 'binary_expression' and a.get('op') == '|' or a.get('v') == 'CONDITION_CUTSCENE'):
                    o = []
                    flat(a, o)
                    if 'CONDITION_CUTSCENE' in o:
                        prev = args[i - 1] if i else {}
                        hits.append((prev.get('v') if isinstance(prev, dict) else None, tuple(sorted(set(o))), (a.get('at') or {}).get('line')))
        for v in n.values():
            walk(v, hits)
    elif isinstance(n, list):
        for v in n:
            walk(v, hits)


want = set(int(x) for x in sys.argv[2:])
agg = collections.Counter()
nrec = 0
for line in gzip.open(sys.argv[1], 'rt', encoding='utf-8'):
    d = json.loads(line)
    nrec += 1
    hits = []
    walk(d.get('functions'), hits)
    for scene, names, ln in hits:
        agg[names] += 1
    if d.get('comment_quest_id') in want:
        for scene, names, ln in hits:
            print('quest', d['comment_quest_id'], d['source_path'], 'line', ln, 'scene', scene, ' | '.join(names))
print('records', nrec, 'source', d.get('source_repository'), d.get('source_commit'))
for names, n in agg.most_common(15):
    v = 0; unk = []
    for x in names:
        if x in TC: v |= TC[x]
        elif str(x).startswith('0x'): v |= int(x, 16)
        else: unk.append(x)
    print(n, ' | '.join(map(str, names)), '-> TC value %#x' % v, ('unknown %s' % unk) if unk else '')
print('distinct sets', len(agg), 'total uses', sum(agg.values()))
