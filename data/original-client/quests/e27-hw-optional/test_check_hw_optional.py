"""Mutation test for check_hw_optional.py: a clean copy of this folder passes, and each mutation is reported (plain asserts, no pytest).
Usage: python -I -B -X utf8 test_check_hw_optional.py --repo-root <repo> [--exd <dir>]
Works on a temporary copy; nothing in the repo is written."""
import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_hw_optional as ck  # noqa: E402


def rd(p):
    return json.load(open(p, encoding='utf-8'))


def wr(p, o):
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--exd', default=None)
    a = ap.parse_args()
    exd = a.exd or os.path.join(os.path.dirname(os.path.abspath(a.repo_root)), 'FINAL FANTASY XIV TC', '素材提取', 'named_tables', 'exd')
    ids = sorted(int(f[:-5]) for f in os.listdir(HERE) if f[:-5].isdigit() and f.endswith('.json'))
    kill_q = next(q for q in ids if any(s['kills'] for s in rd(HERE / ('%d.json' % q))['steps']))
    item_q = next(q for q in ids if any('itemId' in i for i in rd(HERE / ('%d.json' % q))['rewards']['items']))
    duty_q = next(q for q in ids if rd(HERE / ('%d.json' % q))['instances'])
    npc_q = next(q for q in ids if any(s['targetEnpc'] and s['seq'] not in (0, 255) for s in rd(HERE / ('%d.json' % q))['steps']))
    glyph_q = next(q for q in ids if rd(HERE / ('%d.json' % q))['name'][0] in '\ue0be\ue0bf')
    done = []

    def case(label, mutate, expect):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / 'e27-hw-optional'
            shutil.copytree(HERE, d, ignore=shutil.ignore_patterns('__pycache__'))
            mutate(d)
            errs, _ = ck.check(a.repo_root, d, exd)
        hit = [e for e in errs if expect in e]
        assert hit, '%s: expected %r in %s' % (label, expect, errs[:5])
        done.append(label)

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / 'e27-hw-optional'
        shutil.copytree(HERE, d, ignore=shutil.ignore_patterns('__pycache__'))
        errs, n = ck.check(a.repo_root, d, exd)
        assert not errs, errs[:5]
        assert n == len(ids)
    done.append('clean copy passes')

    def m_name(d):
        o = rd(d / ('%d.json' % glyph_q)); o['name'] = o['name'][1:]; wr(d / ('%d.json' % glyph_q), o)
    case('glyph prefix stripped from a name', m_name, '%d: name' % glyph_q)

    def m_level(d):
        o = rd(d / ('%d.json' % ids[0])); o['level'] += 1; wr(d / ('%d.json' % ids[0]), o)
    case('level changed', m_level, '%d: level' % ids[0])

    def m_prev(d):
        o = rd(d / ('%d.json' % ids[1])); o['requirements']['previous'] = [1]; wr(d / ('%d.json' % ids[1]), o)
    case('previous changed', m_prev, '%d: previous' % ids[1])

    case('file removed', lambda d: os.remove(d / ('%d.json' % ids[2])), 'scope: file ids differ')

    def m_extra(d):
        shutil.copy(d / ('%d.json' % ids[3]), d / '65537.json')
    case('extra file', m_extra, 'scope: file ids differ')

    def m_npc(d):
        o = rd(d / ('%d.json' % npc_q))
        for s in o['steps']:
            if s['targetEnpc'] and s['seq'] not in (0, 255):
                s['targetEnpc'][0]['name'] += 'X'
                break
        wr(d / ('%d.json' % npc_q), o)
    case('npc name altered', m_npc, 'NPC')

    def m_kill(d):
        o = rd(d / ('%d.json' % kill_q))
        for s in o['steps']:
            for k in s['kills']:
                k['bnpcNameId'] = 123
        wr(d / ('%d.json' % kill_q), o)
    case('enemy name bound without evidence', m_kill, 'BNpcName binding')

    def m_reg(d):
        o = rd(d / ('%d.json' % kill_q)); o['e27hwo']['registrable'] = True; o['e27hwo']['decision'] = '接'; wr(d / ('%d.json' % kill_q), o)
    case('blocked quest flagged registrable', m_reg, 'registrable but has blockers')

    def m_item(d):
        o = rd(d / ('%d.json' % item_q))
        for i in o['rewards']['items']:
            if 'itemId' in i:
                i['name'] += 'X'
        wr(d / ('%d.json' % item_q), o)
    case('reward item name altered', m_item, 'reward item')

    def m_duty(d):
        o = rd(d / ('%d.json' % duty_q)); o['instances'][0]['name'] += 'X'; wr(d / ('%d.json' % duty_q), o)
    case('duty name altered', m_duty, 'duty')

    def m_path(d):
        o = rd(d / ('%d.json' % ids[4])); o['note'] = 'Z' + chr(58) + '/Users/invalid'; wr(d / ('%d.json' % ids[4]), o)
    case('private path text', m_path, 'private or install path')

    def m_enable(d):
        o = rd(d / ('%d.json' % ids[5])); o['enabled'] = True; wr(d / ('%d.json' % ids[5]), o)
    case('definition enabled', m_enable, 'not inert')

    def m_blk(d):
        o = rd(d / ('%d.json' % ids[6])); o['e27hwo']['blockers'] = []; wr(d / ('%d.json' % ids[6]), o)
    case('blockers emptied on a blocked quest', m_blk, 'no blocker text')

    def m_reg2(d):
        r = rd(d / 'register.json')
        r['register'].append(dict(questId=ids[7], name='x', file='x', needsTestGrant=[], frontScenePlan=False, pendingEffects=[]))
        wr(d / 'register.json', r)
    case('blocked quest added to register[]', m_reg2, 'register[] != registrable')

    def m_issuer(d):
        o = rd(d / ('%d.json' % ids[8])); o['issuer']['id'] += 1; wr(d / ('%d.json' % ids[8]), o)
    case('issuer id altered', m_issuer, 'issuer/receiver id')

    def m_hand(d):
        o = rd(d / ('%d.json' % ids[9])); o['nativeId'] = 'X'; wr(d / ('%d.json' % ids[9]), o)
    case('hand edit is caught by the rebuild', m_hand, 'rebuild differs')
    def m_class(d):
        o = rd(d / '67633.json'); o['e27hwo']['blockerKinds'].remove('class-not-modelled'); wr(d / '67633.json', o)
    case('class gate dropped from a crafter quest', m_class, '67633: recorded blockers / decision differ')

    def m_cat(d):
        o = rd(d / '67633.json'); o['requirements']['categoryId'] = 142; o['requirements']['categoryName'] = '戰鬥精英和魔法導師（除設限特職）'; wr(d / '67633.json', o)
    case('class category rewritten', m_cat, '67633: category')

    def m_eff(d):
        o = rd(d / '67817.json'); o['pendingEffects'] = [e for e in o['pendingEffects'] if e['kind'] != 'duty-unlock']; wr(d / '67817.json', o)
    case('duty-unlock effect removed', m_eff, '67817: Quest.InstanceContentUnlock')

    def m_zone(d):
        os.remove(d / '67928.json')
    case('zone unlock-signal quest removed', m_zone, 'scope: file ids differ')

    def m_terr(d):
        o = rd(d / '69262.json'); o['territoriesTouched'] = [t for t in o['territoriesTouched'] if t != 886]; wr(d / '69262.json', o)
    case('touched territory list edited by hand', m_terr, 'rebuild differs from the shipped file 69262.json')

    print('%d cases passed: %s' % (len(done), '; '.join(done)))


if __name__ == '__main__':
    main()
