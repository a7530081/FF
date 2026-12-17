"""Validate the explicitly reviewed estimate against the full, unmodified evidence.
This is a release check, not an automatic source of new actor assignments.
"""
from check_references import DATA, PROFILE, ROOT, read
from urllib.parse import urlsplit
import sys
sys.path.insert(0, str(ROOT / "tools/suite"))
from duty_hp_model import MODEL, eligible
from estimate_hp import TARGETS, analyse, load


# Conservative use only on the single unambiguous target. The 1040 source
# combines levels 28 and 50. A separate pre-6.1 report supports 13204 on the old base only.
BLOCKED = {1040: 'https://ffxiv.gamerescape.com/wiki/Lady_Amandine'}
REVIEWED = set(TARGETS) - BLOCKED.keys()


def check_fold(result):
    if (result['skipped_duties'] or len(result['folds']) < 5 or
            result['interpolation_duties'] < 2 or
            not 0 <= result['macro_mape_pct'] <= 20 or
            not 0 <= result['interpolation_mape_pct'] <= 25 or
            not 0 <= result['worst_actor_ape_pct'] <= 30):
        raise ValueError('outside exploratory error budget')


def review(profile, report):
    refs = {(r['territory'], r['instance']) for r in profile['rows']}
    if set(profile['models']) != {MODEL} or not profile['models'][MODEL]['basis'].strip():
        raise ValueError('estimate metadata')
    training = profile['models'][MODEL]['trainingDuties']
    if len(training) < 5 or sorted(set(training)) != training:
        raise ValueError('training duties')
    definition = profile['models'][MODEL]
    if (definition['fit'], definition['dutyClass'], definition['players'], definition['parties'], definition['role']) != (
            'median-hp-per-level-squared', 'dungeon', 4, 1, 'final'):
        raise ValueError('unreviewed duty category')
    samples, _, _ = load(profile)
    calibration = [dict(territory=x.zone, level=x.level, sync=x.sync, hp=x.hp, source=x.source, instance=x.site,
                        base=x.base, name=x.name, publisher='layout' if x.source=='1036.hp' else
                        urlsplit(profile['sources'][x.source]['url']).hostname)
                   for x in sorted(samples, key=lambda s: s.zone) if x.role == 'final']
    if definition['calibration'] != calibration:
        raise ValueError('frozen calibration disagrees with source files')
    bucket = report['buckets']['final']
    alt = report.get('sensitivity_1042')
    for branch in [bucket] + ([alt['final']] if alt else []):
        if branch['duties'] != len(training) or branch['identities'] != len(training):
            raise ValueError('inconsistent training sample')
        for kind in ['models', 'source_models']:
            check_fold(branch[kind]['level2'])
    targets = {r['territory']: r for r in report['targets']}
    published = {}
    for row in profile['modelRows']:
        t = row['territory']
        if t not in REVIEWED or t in published or (t, row['instance']) in refs:
            raise ValueError('ineligible or duplicate target')
        if any(type(row.get(k)) is not int or row[k] <= 0
               for k in ('territory', 'instance', 'base', 'name', 'level', 'hp')):
            raise ValueError('invalid estimate number')
        doc = read(DATA / 'duties' / ('cfc-%d.json' % row['cfc']))
        d = doc['duty']
        finals = [x for x in doc['bosses'] if x['role'] == 'final']
        if ((d['cfc'], d['territoryType'], d['dutyClass'], d['totalPlayers'], d['parties'],
             d['levelRequired'], d['levelSync']) !=
                (row['cfc'], t, 'dungeon', 4, 1, row['level'], row['sync']) or len(finals) != 1 or
                finals[0]['bnpcNameId'] != row['name'] or finals[0]['placementBaseCandidates'] != [row['base']] or
                not finals[0]['observedBases'].get(str(row['base']))):
            raise ValueError('target lacks an unambiguous, observed final identity')
        item = targets[t]
        if item['status'] != 'exploratory_only' or item['training_duties'] != training or t in training:
            raise ValueError('estimate eligibility changed')
        ident = row['instance'], row['base'], row['name'], row['level']
        if (ident != TARGETS[t] or row['role'] != 'final' or row['model'] != MODEL or
                row['hp'] != item['hp']['level2'] or 'source' in row):
            raise ValueError('estimate identity, value or evidence type changed')
        if eligible(profile, row):
            raise ValueError('no deployment has passed version validation')
        published[t] = row['hp']
    if set(published) != REVIEWED:
        raise ValueError('missing estimate')
    return published


if __name__ == '__main__':
    profile = read(PROFILE)
    report = analyse(*load())
    print('PASS reviewed estimates (version hold, not applied)', review(profile, report), 'conflicts held', sorted(BLOCKED))
