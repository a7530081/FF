# Character creation, character list, delete and selection for the loopback lobby (docs/original-client-charamake.md).
#
# Used by lobby_b.py only when it is started with --chara-state PATH. Without that option lobby_b keeps its stage-C
# behaviour byte for byte (one fixed "Local Tester" entry). Python 3.12 stdlib only. Never connects anywhere.
#
# Evidence labels: MEASURED = read from the TC exe copy or the installed TC sheets; REFERENCE = Kawari (AGPL-3.0, 7.3 era;
# d6b7f9b in work/original-client-study/web and 4d92fd3 in work/world-evidence-pack, read for behaviour only, code written
# independently); INFERRED = ours; implementation_choice = adopted project value.
#
# Files:
#   state file (--chara-state)        the lobby's character records (this module owns it; format in the doc, schema below)
#   careers file (--careers)          the rules host's save (Reimagined.Runs). READ ONLY here: level, job and location
#   data/original-client/charamake-tc.json   TC sheet data (work/original-client-run/sheets/gen_charamake.py)
import json, os, struct, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
TC_DATA = os.path.join(ROOT, 'data', 'original-client', 'charamake-tc.json')
SCHEMA = 'original-client-lobby-characters/1'
MAX_CHARACTERS = 8            # ServiceLoginReply head u16 +0x3c = 8 (REFERENCE d6b7f9b max_characters_on_world); 4 replies x 2 entries (MEASURED 0x1bf37d0)
DEFAULT_WORLD_ID, DEFAULT_WORLD_NAME = 4033, "巴哈姆特"   # E18: TC World 4033 TcBahamut / display 巴哈姆特 (DC column 151)
LEGACY_CONTENT_ID = 0x0040000000000001      # = lobby_b --dummy-content-id default; the real logged GameLogin carries it
LEGACY_ACTOR_ID = 0x10000001
FIRST_CONTENT_ID = 0x0040000000000002       # implementation_choice: new characters count up from here
FIRST_ACTOR_ID = 0x10000002
# ClassJob rows by abbreviation (TC ClassJob sheet; the starting rows are in charamake-tc.json, jobs added for careers)
CLASSJOB_BY_ABBR = {'GLA': 1, 'PGL': 2, 'MRD': 3, 'LNC': 4, 'ARC': 5, 'CNJ': 6, 'THM': 7, 'PLD': 19, 'MNK': 20, 'WAR': 21,
                    'DRG': 22, 'BRD': 23, 'WHM': 24, 'BLM': 25, 'ACN': 26, 'SMN': 27, 'SCH': 28, 'ROG': 29, 'NIN': 30}
# ExpArrayIndex of jobs that share their class slot (ClassJob sheet column ExpArrayIndex; jobs = parent class)
JOB_PARENT = {19: 1, 20: 2, 21: 3, 22: 4, 23: 5, 24: 6, 25: 7, 27: 26, 28: 26, 30: 29}

# CharaMake (client -> lobby, opcode 11, 496 bytes) layout: REFERENCE Kawari chara_make.rs (seq u64, content id u64, 8 pad,
# index u8 @24, action u8 @25, world u16 @26, name[32] @28, json[436] @60). Not measured in the TC exe; every request is
# written raw to the log before parsing ("capture first").
ACTIONS = {1: 'ReserveName', 2: 'Create', 3: 'Rename', 4: 'Delete', 5: 'Move', 6: 'RemakeRetainer', 7: 'RemakeChara',
           8: 'SettingsUploadBegin', 10: 'UploadData', 12: 'SettingsUpload', 13: 'SettingsUploadCompleted', 14: 'WorldVisit',
           15: 'DataCenterToken', 21: 'Request'}
ACK_ONLY = {8, 10, 12, 13}    # REFERENCE Kawari acks 8/10/13 with an empty CharaMakeReply; 12 INFERRED (Kawari: todo!)
# CharaMake JSON field order MEASURED: TC exe reflection table at RVA 0x2745728 ("CharaMake": Customize, Voice, GuardianDeity,
# BirthMonth, Birthday, Class, IsNewGame). Encoding (strings, {"classid":118,...}) REFERENCE Kawari chara_make.rs test vector.
CHARAMAKE_FIELDS = ('Customize', 'Voice', 'GuardianDeity', 'BirthMonth', 'Birthday', 'Class', 'IsNewGame')
# Customize byte order (26): data/original-client/appearance-tc.json customizeMapping.clientOrder26
CZ_RACE, CZ_GENDER, CZ_TRIBE = 0, 1, 4
NACK_NAME_TAKEN = (0x0BDB, 13004)     # REFERENCE Kawari; TC Error row 13004 = 無法使用指定的角色名。請嘗試使用其他名字。 (MEASURED sheet text)
NACK_LOBBY = (2002, 13006)            # REFERENCE Kawari; TC Error row 13006 = 大廳伺服器發生了錯誤。


def load_tc(path=TC_DATA):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def parse_request(p):
    seq, cid = struct.unpack_from('<QQ', p, 0)
    idx, act, wid = struct.unpack_from('<BBH', p, 24)
    name = p[28:60].split(b'\0', 1)[0].decode('utf-8', 'replace')
    js = p[60:496].split(b'\0', 1)[0].decode('utf-8', 'replace')
    return dict(seq=seq, content_id=cid, index=idx, action=act, action_name=ACTIONS.get(act, '?%d' % act), world=wid, name=name, json=js)


def build_request(seq, action, name='', js='', content_id=0, index=0, world=0):
    """Inverse of parse_request (tests and replay only)."""
    nb = name.encode('utf-8')[:31]; jb = js.encode('utf-8')[:435]
    return (struct.pack('<QQ8xBBH', seq, content_id, index, action, world) + nb.ljust(32, b'\0') + jb.ljust(436, b'\0'))


def parse_chara_make_json(js):
    """CharaMake JSON -> dict. Raises ValueError on anything unexpected (the caller logs and answers with a Nack)."""
    d = json.loads(js)
    c = d.get('content')
    if d.get('classname') != 'CharaMake' or not isinstance(c, list) or len(c) < 6:
        raise ValueError('not a CharaMake object: %r' % (js[:120],))
    cz = [int(x) for x in c[0]]
    if len(cz) != 26 or any(not 0 <= v <= 255 for v in cz):
        raise ValueError('customize must be 26 bytes: %r' % (c[0],))
    out = dict(customize=cz, voice=int(c[1]), guardian=int(c[2]), birth_month=int(c[3]), birth_day=int(c[4]), class_job=int(c[5]),
               is_new_game=int(c[6]) if len(c) > 6 else None, classid=d.get('classid'))
    out.update(race=cz[CZ_RACE], gender=cz[CZ_GENDER], tribe=cz[CZ_TRIBE])
    return out


def chara_make_json(customize, voice, guardian, month, day, class_job, is_new_game=1):
    """Builds a CharaMake JSON the way Kawari's test vector is encoded (tests/replay)."""
    return json.dumps({'classid': 118, 'classname': 'CharaMake',
                       'content': [[str(x) for x in customize], str(voice), str(guardian), str(month), str(day), str(class_job), str(is_new_game)]},
                      separators=(',', ':'))


def name_problem(name):
    """Server-side name check. The client validates the format itself before ReserveName (its own UI feedback); this only
    keeps impossible names out of the state file. INFERRED rule (FFXIV forename + surname, 2-15 letters each, <= 20 total)."""
    parts = name.split(' ')
    if len(parts) == 1:
        # E26 live 2026-12-12: the TC client sends ONE name without a space (owner typed a two-character Chinese name and the
        # two-part rule refused it). The client already validated it; keep only sanity bounds. Bounds are implementation_choice.
        if not (1 <= len(name) <= 12) or len(name.encode('utf-8')) > 31 or any(ord(c) < 0x20 for c in name):
            return 'format'
        return None
    if len(parts) != 2 or any(not (2 <= len(p) <= 15) for p in parts) or len(name) > 21:
        return 'format'
    return None


# ---------------------------------------------------------------- careers (read only)
def read_careers(path):
    """Reimagined.Runs save: {"version","sha256","payload": "<json>"}; returns {characterId: career} or {}."""
    try:
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        p = d.get('payload')
        p = json.loads(p) if isinstance(p, str) else (p or d)
        return p.get('careers') or {}
    except (OSError, ValueError, AttributeError):
        return {}


def career_view(careers, career_id):
    """(ClassJob row, level, territory or None) of a career, or None when the rules host has no such career yet."""
    c = careers.get(career_id)
    if not c:
        return None
    job = c.get('selectedJobId') or c.get('startingJobId')
    prog = (c.get('progress') or {}).get(job) or {}
    loc = c.get('townLocation') or {}
    return CLASSJOB_BY_ABBR.get(job), int(prog.get('level') or 1), loc.get('territoryId')


# ---------------------------------------------------------------- appearance
def starter_look(tc, class_job, race, gender):
    """(main u64, off u64, gear u32[10], item names) for a class + race + gender: ClassJob.ItemStartingWeapon and the
    Race RSE{M,F} Body/Hands/Legs/Feet rows (TC sheets, MEASURED). Accessories stay empty (gap: see doc)."""
    cls = tc['startingClasses'].get(str(JOB_PARENT.get(class_job, class_job)))
    rc = tc['races'].get(str(race))
    main = off = 0; names = []
    if cls:
        main = cls['weapon']['ModelMain']['u64ForSpawn']; off = cls['weapon']['ModelSub']['u64ForSpawn']
        names.append('%d %s' % (cls['weapon']['itemRow'], cls['weapon']['name']))
    gear = [0] * 10
    if rc:
        clothes = rc['starterClothes']['female' if gender == 1 else 'male']
        for i, slot in ((1, 'Body'), (2, 'Hands'), (3, 'Legs'), (4, 'Feet')):
            gear[i] = clothes[slot]['ModelMain']['u32ForSpawn']; names.append('%d %s' % (clothes[slot]['itemRow'], clothes[slot]['name']))
    return main, off, gear, names


def start_point(tc, class_job):
    """Starting city of a class: ClassJob.StartingTown -> Town -> home aetheryte -> served territory + first pop position."""
    cls = tc['startingClasses'].get(str(JOB_PARENT.get(class_job, class_job)))
    if not cls:
        return None
    t = tc['towns'].get(str(cls['startingTown']))
    if not t:
        return None
    h = t['homeAetheryte']
    return dict(town=t['town'], town_name=t['townName'], territory=h['territoryType'], pos=h['position'], aetheryte=h['aetheryte'],
                pop_range=h['popRange'], opening_territory=t['openingTerritory']['territoryType'], opening_name=t['openingTerritory']['name'])


# E26-opening (switch OF_OPENING=1, default off; the rules host reads the same variable): the opening territories 181 / 182 / 183 and their
# cities, data/original-client/opening/territories.json (tools/original-client/opening/build_opening_territories.py).
OPENING_DATA = os.path.join(ROOT, 'data', 'original-client', 'opening', 'territories.json')


def opening_on():
    return os.environ.get('OF_OPENING') == '1'


def opening_territory(sp, path=OPENING_DATA):
    """The opening TerritoryType a NEW character of this start point begins in, or None (switch off, no start point, data file missing,
    or the file does not list the town's opening territory). The start position is the rules host's (same data file), not sent from here."""
    if not opening_on() or not sp or not sp.get('opening_territory'):
        return None
    try:
        towns = json.load(open(path, encoding='utf-8'))['towns']
    except (OSError, ValueError, KeyError):
        return None
    return next((t['openingTerritory'] for t in towns if t.get('openingTerritory') == sp['opening_territory']), None)


def client_select_json(rec, world_name, class_job, level, territory, look):
    """ClientSelectData JSON for one record. Field order MEASURED (exe reflection table 0x2745650, 27 fields); encoding and
    the ClassLv indexing by ExpArrayIndex REFERENCE Kawari client_select_data.rs test vector (GLA: levels[1] = 1)."""
    main, off, gear, _ = look
    cls = rec_class_row(class_job)
    lv = ['0'] * 32
    exp_index = EXP_INDEX.get(cls)
    if exp_index is not None and 0 <= exp_index < 32:
        lv[exp_index] = str(level)
    cz = [str(x) for x in rec['customize']]
    content = [rec['name'], str(class_job), lv, cz[CZ_RACE], cz[CZ_TRIBE], cz[CZ_GENDER], str(rec['birthMonth']), str(rec['birthDay']),
               str(rec['guardian']), str(rec['firstClass']), '0', str(territory), '0', cz, str(main), str(off),
               [str(g) for g in gear], ['0'] * 10, ['0', '0'], '0', '0', '0', str(rec['voice']), '0', world_name, '0', '0']
    assert len(content) == 27
    return json.dumps({'classid': 116, 'classname': 'ClientSelectData', 'content': content}, ensure_ascii=False, separators=(',', ':'))


EXP_INDEX = {}      # ClassJob row -> ExpArrayIndex, filled from charamake-tc.json by CharaLobby (jobs map to their class)


_HW_CLASSES = {}
if os.environ.get('OF_HW_JOBS') == '1':
    import hw_job_view
    _HW_CLASSES = hw_job_view.classes()
    CLASSJOB_BY_ABBR.update({row['abbreviation']: cls for cls, row in _HW_CLASSES.items()})
    EXP_INDEX.update({cls: row['expArrayIndex'] for cls, row in _HW_CLASSES.items()})


def rec_class_row(class_job):
    return JOB_PARENT.get(class_job, class_job)


# ---------------------------------------------------------------- state file
class CharaStore:
    """The lobby's character records. Atomic writes (tmp + replace), the previous file kept as <name>.previous.
    Deletion is soft: the record moves to "deleted" (recoverable by hand; the rules career is never touched)."""

    def __init__(self, path, log=print, seed_legacy=True):
        self.path, self.log = path, log
        self.lock = threading.RLock()
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                self.d = json.load(f)
            if self.d.get('schema') != SCHEMA:
                raise ValueError('%s: unexpected schema %r' % (path, self.d.get('schema')))
        else:
            self.d = {'schema': SCHEMA, 'note': 'Lobby character records for the original-client route (docs/original-client-charamake.md). '
                      'Written by work/original-client-run/chara_lobby.py. Progress (level, EXP, position) lives in careers.json beside it.',
                      'nextContentId': '0x%016x' % FIRST_CONTENT_ID, 'nextActorId': '0x%08x' % FIRST_ACTOR_ID,
                      'characters': [], 'deleted': []}
            if seed_legacy:
                self.d['characters'].append(legacy_record())
            self.save()

    def save(self):
        with self.lock:
            os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
            tmp = self.path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(self.d, f, ensure_ascii=False, indent=1)
            if os.path.exists(self.path):
                try:
                    os.replace(self.path, self.path + '.previous')
                except OSError:
                    pass
            os.replace(tmp, self.path)

    def characters(self):
        with self.lock:
            return sorted(self.d['characters'], key=lambda r: r['slot'])

    def by_content_id(self, cid):
        with self.lock:
            return next((r for r in self.d['characters'] if int(r['contentId'], 16) == cid), None)

    def name_taken(self, name):
        n = name.casefold()
        with self.lock:
            return any(r['name'].casefold() == n for r in self.d['characters'])

    def free_slot(self):
        used = {r['slot'] for r in self.characters()}
        return next((i for i in range(MAX_CHARACTERS) if i not in used), None)

    def create(self, name, world_id, world_name, mk, raw_json):
        with self.lock:
            slot = self.free_slot()
            if slot is None:
                raise ValueError('all %d slots used' % MAX_CHARACTERS)
            cid = int(self.d['nextContentId'], 16); aid = int(self.d['nextActorId'], 16)
            if os.environ.get('OF_UNIQUE_CONTENT_ID') == '1':
                from secrets import randbits
                used = {int(r['contentId'], 16) for r in self.d['characters'] + self.d.get('deleted', [])}
                for _ in range(32):
                    cid = (FIRST_CONTENT_ID & ~0xffffffffffff) | randbits(48)
                    if cid >= FIRST_CONTENT_ID and cid not in used:
                        break
                else:
                    raise ValueError('content id allocation failed')
            else:
                while any(int(r['contentId'], 16) == cid for r in self.d['characters'] + self.d.get('deleted', [])):
                    cid += 1
                self.d['nextContentId'] = '0x%016x' % (cid + 1)
            self.d['nextActorId'] = '0x%08x' % (aid + 1)
            rec = {'contentId': '0x%016x' % cid, 'actorId': '0x%08x' % aid, 'slot': slot, 'name': name,
                   'worldId': world_id, 'worldName': world_name,
                   'race': mk['race'], 'tribe': mk['tribe'], 'gender': mk['gender'], 'customize': mk['customize'],
                   'voice': mk['voice'], 'birthMonth': mk['birth_month'], 'birthDay': mk['birth_day'], 'guardian': mk['guardian'],
                   'firstClass': mk['class_job'], 'careerCharacterId': 'oc-%016x' % cid, 'createdAt': int(time.time()),
                   'source': 'lobby CharaMake Create', 'charaMakeJson': raw_json}
            self.d['characters'].append(rec)
            self.save()
            return rec

    def delete(self, cid):
        with self.lock:
            rec = self.by_content_id(cid)
            if rec is None:
                return None
            self.d['characters'].remove(rec)
            rec = dict(rec, deletedAt=int(time.time()))
            self.d['deleted'].append(rec)
            self.save()
            return rec


def legacy_record():
    """The existing owner character (careers.json 'local-tester', THM) as slot 0, so earlier progress stays reachable.
    Its look was never chosen in the client: the values are lobby_b.DEFAULT_CUSTOMIZE (INFERRED Hyur Midlander male),
    voice/birthday/guardian 1 as stage C showed them."""
    cz = [1, 0, 1, 50, 1, 1, 1, 0, 1, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 50, 0, 0, 0, 0]
    return {'contentId': '0x%016x' % LEGACY_CONTENT_ID, 'actorId': '0x%08x' % LEGACY_ACTOR_ID, 'slot': 0, 'name': 'Local Tester',
            'worldId': DEFAULT_WORLD_ID, 'worldName': DEFAULT_WORLD_NAME, 'race': 1, 'tribe': 1, 'gender': 0, 'customize': cz, 'voice': 1,
            'birthMonth': 1, 'birthDay': 1, 'guardian': 1, 'firstClass': 7, 'careerCharacterId': 'local-tester',
            'createdAt': 0, 'source': 'legacy seed: stage-C test character (customize INFERRED, never chosen in the client)'}


# ---------------------------------------------------------------- lobby glue
class CharaLobby:
    """One per lobby process (lobby_b.Shared.chara). Builds entries, handles CharaMake, resolves GameLogin."""

    def __init__(self, state_path, careers_path, log=print, tc_path=TC_DATA):
        self.log = log
        self.tc = load_tc(tc_path)
        for k, c in self.tc['startingClasses'].items():
            EXP_INDEX[int(k)] = c['expArrayIndex']
        self.store = CharaStore(state_path, log)
        self.careers_path = careers_path
        self.selected = None
        self.select_hooks = []          # zone/bridge register callables(record_view) here (pending zone patch)

    # ---- views
    def view(self, rec, careers=None):
        """Everything the list entry and the zone need for one record."""
        careers = read_careers(self.careers_path) if careers is None else careers
        cv = career_view(careers, rec['careerCharacterId'])
        class_job, level, territory = (cv if cv else (rec['firstClass'], 1, None))
        class_job = class_job or rec['firstClass']
        sp = start_point(self.tc, rec['firstClass'])
        if not territory:
            territory = sp['territory'] if sp else 130
        look = starter_look(self.tc, class_job, rec['race'], rec['gender'])
        cls = self.tc['startingClasses'].get(str(rec_class_row(class_job)), {})
        if class_job in _HW_CLASSES:
            look, weapon = hw_job_view.appearance(class_job, careers[rec['careerCharacterId']])
            cls = dict(_HW_CLASSES[class_job], weapon={'itemRow': weapon})
        return dict(rec=rec, content_id=int(rec['contentId'], 16), actor_id=int(rec['actorId'], 16), class_job=class_job,
                    exp_index=cls.get('expArrayIndex', EXP_INDEX.get(rec_class_row(class_job), 0)), level=level, territory=territory,
                    start=sp, look=look, career_exists=cv is not None, job_abbr=cls.get('abbreviation'),
                    weapon_item=(cls.get('weapon') or {}).get('itemRow'))

    def entries(self, world_name, details_fn, world_id=None):
        """CharacterDetails entries (1184 B each, lobby_b.p_character_details) in slot order. A record that cannot be
        encoded is logged and left out; the rest of the list is still sent. E18: this server has one world; every record is
        listed on the lobby's world (world_id), so records saved with the old 63 'LocalWorld' show 巴哈姆特 without editing the file."""
        careers = read_careers(self.careers_path)
        out = []
        for rec in self.store.characters():
            try:
                v = self.view(rec, careers)
                js = client_select_json(rec, world_name, v['class_job'], v['level'], v['territory'], v['look'])
                e = details_fn(rec['name'], world_name, v['content_id'], v['actor_id'], rec['slot'], rec['worldId'] if world_id is None else world_id, js)
                self.log('  chara entry slot=%d name=%r content_id=%#x actor=%#x class=%s lv=%d territory=%s career=%s gear=%s json(%dB)=%s' % (
                    rec['slot'], rec['name'], v['content_id'], v['actor_id'], v['class_job'], v['level'], v['territory'],
                    rec['careerCharacterId'] if v['career_exists'] else 'none yet', v['look'][3], len(js.encode()), js))
                out.append(e)
            except Exception as e:  # noqa: BLE001 - one bad record must not blank the list
                self.log('  CHARA ENTRY SKIPPED slot=%s name=%r: %r' % (rec.get('slot'), rec.get('name'), e))
        return out

    # ---- CharaMake actions; returns list of (opcode, payload) to send
    def handle(self, req, world, reserved, build_reply, build_nack):
        a = req['action']
        if a == 1:
            name = req['name']
            why = name_problem(name) or ('taken' if self.store.name_taken(name) else None)
            if why:
                self.log('  ReserveName %r refused (%s) -> NackReply %d/%d' % (name, why, *NACK_NAME_TAKEN))
                return [(2, build_nack(req['seq'], *NACK_NAME_TAKEN))], None
            return [(14, build_reply(req['seq'] + 1, 1, name, world[1]))], name
        if a == 2:
            name = req['name'] or reserved or ''
            if reserved and req['name'] and reserved != req['name']:
                self.log('  Create name %r differs from the reserved %r; using the Create name' % (req['name'], reserved))
            try:
                mk = parse_chara_make_json(req['json'])
                if name_problem(name) or self.store.name_taken(name):
                    raise ValueError('name %r not usable at Create' % name)
                if str(mk['class_job']) not in self.tc['startingClasses']:
                    raise ValueError('ClassJob %d is not a starting class (CharaMakeClassEquip)' % mk['class_job'])
                if mk['tribe'] not in (2 * mk['race'] - 1, 2 * mk['race']) or mk['gender'] not in (0, 1):
                    self.log('  note: race %d tribe %d gender %d outside the Race/Tribe pairing rule (INFERRED); stored as sent' % (
                        mk['race'], mk['tribe'], mk['gender']))
                rec = self.store.create(name, world[0], world[1], mk, req['json'])
            except Exception as e:  # noqa: BLE001
                self.log('  Create refused: %r -> NackReply %d/%d' % (e, *NACK_LOBBY))
                return [(2, build_nack(req['seq'], *NACK_LOBBY))], reserved
            sp = start_point(self.tc, rec['firstClass'])
            self.log('  CREATED slot=%d name=%r content_id=%s actor=%s race=%d tribe=%d gender=%d class=%d voice=%d birthday=%d/%d guardian=%d '
                     'start=%s customize=%s' % (rec['slot'], rec['name'], rec['contentId'], rec['actorId'], rec['race'], rec['tribe'], rec['gender'],
                                                rec['firstClass'], rec['voice'], rec['birthMonth'], rec['birthDay'], rec['guardian'], sp, rec['customize']))
            return [(14, build_reply(req['seq'] + 1, 2, rec['name'], world[1], int(rec['contentId'], 16), int(rec['actorId'], 16)))], None
        if a == 4:
            rec = self.store.delete(req['content_id'])
            if rec is None:
                self.log('  Delete: no record with content_id %#x -> NackReply %d/%d' % (req['content_id'], *NACK_LOBBY))
                return [(2, build_nack(req['seq'], *NACK_LOBBY))], reserved
            self.log('  DELETED (soft, kept under "deleted") name=%r content_id=%s; career %r untouched' % (rec['name'], rec['contentId'], rec['careerCharacterId']))
            return [(14, build_reply(req['seq'] + 1, 4, rec['name'], world[1], req['content_id'], 0))], reserved
        if a in ACK_ONLY:
            return [(14, build_reply(req['seq'] + 1, a, '', ''))], reserved
        self.log('  CharaMake action %s not supported -> NackReply %d/%d (UNVERIFIED client reaction)' % (req['action_name'], *NACK_LOBBY))
        return [(2, build_nack(req['seq'], *NACK_LOBBY))], reserved

    def select(self, content_id):
        """The record for a GameLogin, after every select hook (zone, rules) accepted it. A hook failure is raised: the
        caller refuses the login, so the zone and the rules host never serve different characters."""
        rec = self.store.by_content_id(content_id)
        if rec is None:
            return None
        v = self.view(rec)
        for h in list(self.select_hooks):
            h(v)
        self.selected = v
        return v


def zone_chara(v, hp=100, mp=10000):
    """The zone_c ZoneServer.chara fields for a selected record view (used by the pending zone patch)."""
    rec = v['rec']; main, off, gear, _ = v['look']; sp = v['start'] or {}
    z = _zone_chara(v, rec, main, off, gear, sp, hp, mp)
    # E26-opening: only with OF_OPENING=1 and only for a record whose career does not exist yet; without the switch the dict has no such key
    ot = None if v.get('career_exists') else opening_territory(sp)
    if ot:
        z['opening_territory'] = ot
    return z


def _zone_chara(v, rec, main, off, gear, sp, hp, mp):
    return dict(weapon_item=v.get('weapon_item'),name=rec['name'], content_id=v['content_id'], actor_id=v['actor_id'], world_id=rec['worldId'], class_id=v['class_job'],
                exp_index=v['exp_index'], level=v['level'], race=rec['race'], tribe=rec['tribe'], gender=rec['gender'],
                customize=list(rec['customize']), voice=rec['voice'], guardian=rec['guardian'], birth_month=rec['birthMonth'],
                birth_day=rec['birthDay'], city_state=sp.get('town', 0), gear_main=main, gear_off=off, gear_list=list(gear),
                start_territory=sp.get('territory'), start_pos=tuple(sp['pos']) if sp.get('pos') else None,
                career_id=rec['careerCharacterId'], job=v['job_abbr'], hp=hp, mp=mp)
