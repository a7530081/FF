import json, collections, statistics as st
d = json.load(open('work/e26/ref/tools/monsters_damage_out.json', encoding='utf-8'))
for r in d['rows']:
    print(r['source'][:14], r['territory'], f"b{r['base']}/n{r['name']}", r['mobName'], 'Lv', r['mobLevel'], 'act', r['action'], 'n', r['n'], 'miss', r['miss'], 'pct', r['pctMin'], r['pctMedian'], r['pctMax'], 'dmg', r['dmgMedian'], 'tLv', r['targetLevels'], 'tJob', r['targetJobs'], 'tHP', r['targetMaxHp'])
