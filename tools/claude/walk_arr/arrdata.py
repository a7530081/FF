"""E27 lane tool-walker: read-only project data the 2.0 walker needs. Nothing is invented: every list comes from a data file.

  target lists   data/original-client/quests/msq-arr.json routes[city] (TC MSQ chain per start city) and
                 data/original-client/quests/class-<CLS>-<JOB...>.json order[] (class and job chains)
  start city     data/original-client/charamake-tc.json startingClasses[id].startingTown -> data/original-client/opening/territories.json towns[].city
  step data      the catalogue the host actually loaded: <state>/quest-trial/playable.json when the host merged trial quests, else
                 data/original-client/quests/playable.json (read again per character, so it is whatever is registered at run time)
  front served   data/original-client/quests/coverage-arr.json quests[].frontServed (a separate column: the walker bypasses the front)
  travel         data/original-client/travel/zone-lines.json (exit graph), travel/aetherytes.json (attunement / teleport)
  monsters       data/original-client/spawns/<territory>.json ambient groups (BNpcName -> points, level range)
  soul crystals  data/original-client/items/items.json rows whose slots contain 13 (slotIndexNames[13] == SoulCrystal)
"""
import collections
import glob
import json
import os

START_CLASSES = ('GLA', 'PGL', 'MRD', 'LNC', 'ARC', 'CNJ', 'THM', 'ACN')


def _load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


class ArrData:
    def __init__(self, root):
        self.root = root
        q = os.path.join(root, 'data', 'original-client', 'quests')
        self.charamake = _load(os.path.join(root, 'data', 'original-client', 'charamake-tc.json'))
        self.opening = _load(os.path.join(root, 'data', 'original-client', 'opening', 'territories.json'))
        self.msq = _load(os.path.join(q, 'msq-arr.json'))
        self.msq_by_id = {x['questId']: x for x in self.msq['quests']}
        self.class_files = {}
        for path in sorted(glob.glob(os.path.join(q, 'class-*.json'))):
            d = _load(path)
            self.class_files[os.path.basename(path)] = d
        try:
            cov = _load(os.path.join(q, 'coverage-arr.json'))
            self.front_served = {x['questId']: x.get('frontServed') for x in cov.get('quests', [])}
            self.coverage_status = {x['questId']: x.get('status') for x in cov.get('quests', [])}
        except (OSError, ValueError):
            self.front_served, self.coverage_status = {}, {}
        try:
            self.intro = {x['questId']: x for x in _load(os.path.join(q, 'intro-tour.json'))['quests']}
        except (OSError, ValueError, KeyError):
            self.intro = {}
        travel = os.path.join(root, 'data', 'original-client', 'travel')
        self.zone_lines = _load(os.path.join(travel, 'zone-lines.json')).get('zoneLines', [])
        self.aetherytes = [a for a in _load(os.path.join(travel, 'aetherytes.json')).get('aetherytes', []) if a.get('kind') == 'aetheryte']
        self.graph = collections.defaultdict(list)
        for z in self.zone_lines:
            self.graph[z['territory']].append((z['destTerritory'], z['exitInstanceId']))
        self.spawn_dir = os.path.join(root, 'data', 'original-client', 'spawns')
        self._spawns = {}
        self._soul = None

    # ---------------------------------------------------------------- characters
    def start_class(self, abbr):
        for cid, c in self.charamake['startingClasses'].items():
            if c['abbreviation'] == abbr:
                return int(cid), c
        raise KeyError(abbr)

    def start_point(self, abbr):
        cid, c = self.start_class(abbr)
        town = self.charamake['towns'][str(c['startingTown'])]
        h = town['homeAetheryte']
        city = next(t for t in self.opening['towns'] if t['town'] == c['startingTown'])
        return dict(classJob=cid, town=c['startingTown'], city=city['city'], startTerritory=h['territoryType'], startPos=h['position'],
                    weaponItem=c['weapon']['itemRow'], openingTerritory=city['openingTerritory'], cityTerritory=city['cityTerritory'])

    def class_file(self, abbr):
        for name, d in self.class_files.items():
            if name.startswith('class-%s-' % abbr):
                return name, d
        raise KeyError(abbr)

    def targets(self, abbr):
        """Ordered target list for a new character of start class abbr: the MSQ route of its city, then its class file order.
        Each entry: questId, name, level, kind (msq|class-join|class|job), abbr (the class or job the entry belongs to), role."""
        sp = self.start_point(abbr)
        out, seen = [], set()
        for i, qid in enumerate(self.msq['routes'][sp['city']]):
            m = self.msq_by_id.get(qid, {})
            if qid in seen:
                continue
            seen.add(qid)
            out.append(dict(questId=qid, name=m.get('name'), level=m.get('level') or 1, kind='msq', abbr=None, role='route',
                            index=i, source='msq-arr.json routes.%s[%d]' % (sp['city'], i)))
        name, d = self.class_file(abbr)
        byid = {x['questId']: x for x in d['quests']}
        for i, o in enumerate(d['order']):
            qid = o['questId']
            if qid in seen:
                continue
            seen.add(qid)
            out.append(dict(questId=qid, name=o.get('name') or byid.get(qid, {}).get('name'), level=o.get('level') or 1,
                            kind=o.get('phase', 'class'), abbr=o.get('abbr'), role=o.get('role'), index=i,
                            source='%s order[%d]' % (name, i)))
        return out

    def requirement_previous(self, qid, abbr):
        """(previous ids, join) from the local records; used only to order attempts, never to refuse (the host decides)."""
        rec = self.msq_by_id.get(qid)
        if rec is None:
            try:
                _, d = self.class_file(abbr)
                rec = next((x for x in d['quests'] if x['questId'] == qid), None)
            except KeyError:
                rec = None
        if not rec:
            return [], 'all'
        r = rec.get('requirements', {})
        return [p['id'] for p in r.get('previousQuests', [])], r.get('previousQuestJoin', 'all')

    # ---------------------------------------------------------------- the host's catalogue
    @staticmethod
    def catalogue(root, state_dir):
        merged = os.path.join(state_dir, 'quest-trial', 'playable.json')
        path = merged if os.path.isfile(merged) else os.path.join(root, 'data', 'original-client', 'quests', 'playable.json')
        d = _load(path)
        return path, {q['questId']: q for q in d['quests']}, d.get('aliases', {})

    # ---------------------------------------------------------------- travel
    def path(self, src, dst):
        """Shortest zone-line path [(from, to, exitInstanceId), ...] or None."""
        if src == dst:
            return []
        prev = {src: None}
        dq = collections.deque([src])
        while dq:
            t = dq.popleft()
            for nxt, exit_id in self.graph.get(t, []):
                if nxt not in prev:
                    prev[nxt] = (t, exit_id)
                    if nxt == dst:
                        hops = []
                        cur = dst
                        while prev[cur] is not None:
                            p, e = prev[cur]
                            hops.append((p, cur, e))
                            cur = p
                        return list(reversed(hops))
                    dq.append(nxt)
        return None

    def aetherytes_in(self, territory):
        return [a['aetheryteId'] for a in self.aetherytes if a.get('territory') == territory]

    # ---------------------------------------------------------------- monsters
    def spawns(self, territory):
        if territory not in self._spawns:
            path = os.path.join(self.spawn_dir, '%d.json' % territory)
            groups = []
            if os.path.isfile(path):
                for g in _load(path).get('ambient', []):
                    try:
                        bn = g['bnpcName']['id']['value']
                        lr = g.get('levelRange', {}).get('value') or [0, 0]
                        pts = [p['position'] for p in g.get('points', []) if p.get('position')]
                    except (KeyError, TypeError):
                        continue
                    if pts:
                        groups.append(dict(bnpcName=bn, name=g['bnpcName'].get('tcName', {}).get('value'), levels=lr, points=pts,
                                           group=g.get('groupKey')))
            self._spawns[territory] = groups
        return self._spawns[territory]

    def spawn_territories(self):
        out = []
        for path in glob.glob(os.path.join(self.spawn_dir, '*.json')):
            b = os.path.basename(path)[:-5]
            if b.isdigit():
                out.append(int(b))
        return sorted(out)

    def soul_crystals(self):
        if self._soul is None:
            d = _load(os.path.join(self.root, 'data', 'original-client', 'items', 'items.json'))
            self._soul = {r['id']: r for r in d['rows'] if 13 in (r.get('slots') or [])}
        return self._soul


def exp_to_next(level):
    """RunService.CareerExperienceToNext (src/Reimagined.Runs/RunService.cs:828): 100 x level (project rule, not the TC table)."""
    return 100 * level


def shortfall(level, exp, gate):
    """EXP still needed from (level, exp) to reach gate level under exp_to_next."""
    if level >= gate:
        return 0
    return sum(exp_to_next(lv) for lv in range(level, gate)) - (exp or 0)
