# Charamake integration self-test (docs/original-client-charamake.md): lobby record -> GameLogin select -> zone character fields ->
# rules host career. Engineering check only: no game client. Needs the PATCHED zone_c.py / bridge_front.py / rules host
# (work/original-client-run/pending-charamake) and starts its own rules host on a free loopback port with a temp state dir.
#   ..\original-client-study\venv\Scripts\python.exe -B test_charamake.py
import json, os, socket, struct, subprocess, sys, tempfile, time, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lobby_b as lb
import zone_c as zc
import bridge_front as bf
import chara_lobby as cl

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
DOTNET = os.path.join(ROOT, 'work', 'engine_route', 'dotnet', 'dotnet.exe')
DLL = os.path.join(ROOT, 'work', 'original-front-build', 'bin', 'Reimagined.OriginalFront', 'release', 'Reimagined.OriginalFront.dll')
TC = json.load(open(os.path.join(ROOT, 'data', 'original-client', 'charamake-tc.json'), encoding='utf-8'))
R = []


def check(name, ok, info=''):
    R.append((name, bool(ok))); print('%s %s %s' % ('PASS' if ok else 'FAIL', name, info), flush=True)


def free_port():
    while True:
        s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close()
        if p not in (54992, 54993, 54994, 54995, 54996, 17431):
            return p


# Hyur Midlander female (race 1, gender 1, tribe 1) customize; synthetic, not a logged client payload
CZ_F = [1, 1, 1, 50, 1, 3, 2, 0, 4, 5, 6, 0, 1, 2, 3, 1, 0, 0, 0, 0, 0, 50, 0, 0, 0, 0]


def args(**kw):
    a = types.SimpleNamespace(opcode={}, character_name='Local Tester', dummy_content_id=cl.LEGACY_CONTENT_ID, dummy_actor_id=cl.LEGACY_ACTOR_ID,
                              world_id=63, char_class=7, exp_index=5, char_level=1, hp=100, mp=10000, pos=(0.0, 0.0, 0.0), rot=0.0,
                              territory=140, bridge=0)
    a.__dict__.update(kw)
    return a


def make_lobby(work):
    lob = cl.CharaLobby(os.path.join(work, 'lobby-characters.json'), os.path.join(work, 'careers.json'), log=lambda s: None)
    reply = lambda *x: b'R'; nack = lambda *x: b'N'
    created = {}
    for name, cls in (('Aera Glad', 1), ('Bryn Lance', 4)):
        req = cl.parse_request(cl.build_request(10, 1, name))
        out, res = lob.handle(req, (63, 'LocalWorld'), None, reply, nack)
        js = cl.chara_make_json(CZ_F, 3, 5, 4, 12, cls)
        out, _ = lob.handle(cl.parse_request(cl.build_request(11, 2, name, js)), (63, 'LocalWorld'), res, reply, nack)
        check('lobby Create %s (class %d) answered with CharaMakeReply' % (name, cls), out and out[0][0] == 14)
        created[name] = next(r for r in lob.store.characters() if r['name'] == name)
    return lob, created


def offline_select(work):
    lob, created = make_lobby(work)
    zs = zc.ZoneServer(args(), lambda s: None, None)
    lob.select_hooks.append(zs.select)
    rec = created['Aera Glad']
    v = lob.select(int(rec['contentId'], 16))
    c = zs.chara
    w = TC['startingClasses']['1']; town = TC['towns'][str(w['startingTown'])]
    check('select: zone chara takes the record (name, ids, class 1, exp index %d, race/tribe/gender 1/1/1)' % w['expArrayIndex'],
          c['name'] == 'Aera Glad' and c['content_id'] == int(rec['contentId'], 16) and c['actor_id'] == int(rec['actorId'], 16)
          and c['class_id'] == 1 and c['exp_index'] == w['expArrayIndex'] and (c['race'], c['tribe'], c['gender']) == (1, 1, 1)
          and zs.a.char_class == 1 and zs.a.dummy_actor_id == int(rec['actorId'], 16))
    check('select (no bridge): a new character starts at its class start town %s territory %s pop position' % (town['townName'], town['homeAetheryte']['territoryType']),
          zs.a.territory == town['homeAetheryte']['territoryType'] and list(c['pos']) == town['homeAetheryte']['position'], '%s %s' % (zs.a.territory, c['pos']))
    su = zc.p_player_setup(c)
    check('PlayerSetup 0x88..0x8b = guardian 5, month 4, day 12, city-state %d' % w['startingTown'], tuple(su[0x88:0x8c]) == (5, 4, 12, w['startingTown']))
    c2 = dict(c, gear=True, rot=0.0)
    ps = zc.p_player_spawn(c2); o = 0x20
    main, = struct.unpack_from('<Q', ps, o + 0x10)
    gear = list(struct.unpack_from('<10I', ps, o + 0x1fc))
    want_main = w['weapon']['ModelMain']['u64ForSpawn']
    clothes = TC['races']['1']['starterClothes']['female']
    want_body = clothes['Body']['ModelMain']['u32ForSpawn']
    check('PlayerSpawn: voice 3, weapon = Item %d %s ModelMain, body = Item %d %s (Hyur female)' % (
        w['weapon']['itemRow'], w['weapon']['name'], clothes['Body']['itemRow'], clothes['Body']['name']),
          ps[o + 0x73] == 3 and main == want_main and gear[1] == want_body and list(ps[o + 0x252:o + 0x26c]) == CZ_F, '%d %s' % (main, gear))
    legacy = zc.ZoneServer(args(), lambda s: None, None)
    ps0 = zc.p_player_spawn(dict(legacy.chara, gear=True))
    check('without a select the THM E4 dress is unchanged (Item 2055 main)', struct.unpack_from('<Q', ps0, o + 0x10)[0] == bf.PLAYER_MAIN)
    return lob, created


def bridge_select(work):
    lob, created = make_lobby(work)
    state = os.path.join(work, 'rules'); port = free_port()
    env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=os.path.join(ROOT, 'work', 'engine_route', 'dotnet-home'))
    host = subprocess.Popen([DOTNET, DLL, '--project-root', ROOT, '--state', state, '--port', str(port)],
                            stdout=open(os.path.join(work, 'rules.log'), 'w'), stderr=subprocess.STDOUT, env=env)
    logs = []
    try:
        bf.LINK = bf.Link(port, logs.append)
        m0 = bf.LINK.connect(timeout=120)
        check('rules hello -> entered (legacy local-tester, territory 140)', m0['characterId'] == 'local-tester' and m0['territory'] == 140, json.dumps(m0)[:200])
        a = args(bridge=port, territory=m0['territory'])
        zs = zc.ZoneServer(a, logs.append, None)
        lob.select_hooks.append(zs.select)
        for name, cls in (('Aera Glad', 1), ('Bryn Lance', 4)):
            rec = created[name]; w = TC['startingClasses'][str(cls)]; town = TC['towns'][str(w['startingTown'])]
            lob.select(int(rec['contentId'], 16))
            m = bf.LINK.entered or {}
            tp = town['homeAetheryte']['position']
            check('select %s: rules created career %s job %s Lv%s, entered %s at the TC home aetheryte pop (%s)' % (
                name, rec['careerCharacterId'], w['abbreviation'], m.get('level'), m.get('territory'), town['townName']),
                  m.get('characterId') == rec['careerCharacterId'] and m.get('jobId') == w['abbreviation'] and m.get('level') == 1
                  and m.get('territory') == town['homeAetheryte']['territoryType'] and all(abs(m[k] - tp[i]) < 0.01 for i, k in enumerate('xyz'))
                  and m.get('name') == name, json.dumps(m, ensure_ascii=False)[:300])
            check('select %s: zone territory/pos follow the rules (%s)' % (name, a.territory), a.territory == m.get('territory') and zs.chara['pos'] == a.pos)
        # back to the legacy record: existing career, no new creation, host --territory
        lob.select(cl.LEGACY_CONTENT_ID)
        m = bf.LINK.entered or {}
        check('select legacy record: existing career local-tester THM, territory 140', m.get('characterId') == 'local-tester' and m.get('jobId') == 'THM' and m.get('territory') == 140, json.dumps(m)[:200])
        bf.LINK.close(); time.sleep(1.5)
    finally:
        host.terminate()
        try:
            host.wait(20)
        except subprocess.TimeoutExpired:
            host.kill()
        bf.LINK = None
    careers = cl.read_careers(os.path.join(state, 'careers.json'))
    for name in ('Aera Glad', 'Bryn Lance'):
        rec = created[name]; c = careers.get(rec['careerCharacterId'], {})
        w = TC['startingClasses']['1' if name == 'Aera Glad' else '4']
        weapon = (c.get('equipment') or c.get('Equipment') or {}).get('weapon')
        check('careers.json: %s saved with starter weapon item.%d (%s, TC ClassJob.ItemStartingWeapon)' % (rec['careerCharacterId'], w['weapon']['itemRow'], w['weapon']['name']),
              weapon == 'item.%d' % w['weapon']['itemRow'], '%s' % weapon)
    v = lob.view(created['Aera Glad'], careers)
    check('lobby list view reads the new career (class 1, level 1, territory from the save or start town)', v['career_exists'] and v['class_job'] == 1 and v['level'] == 1, '%s' % ((v['class_job'], v['level'], v['territory']),))


def job_starters():
    """abbreviation -> StarterEquipmentId from the rules job data (data/jobs/*.json)."""
    out = {}
    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get('id'), str) and o.get('starterEquipmentId'):
                out[o['id']] = o['starterEquipmentId']
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    d = os.path.join(ROOT, 'data', 'jobs')
    for f in os.listdir(d):
        if f.endswith('.json'):
            try:
                walk(json.load(open(os.path.join(d, f), encoding='utf-8')))
            except ValueError:
                pass
    return out


def start_host(work):
    os.makedirs(work, exist_ok=True)
    state = os.path.join(work, 'rules'); port = free_port()
    env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=os.path.join(ROOT, 'work', 'engine_route', 'dotnet-home'))
    host = subprocess.Popen([DOTNET, DLL, '--project-root', ROOT, '--state', state, '--port', str(port)],
                            stdout=open(os.path.join(work, 'rules.log'), 'w'), stderr=subprocess.STDOUT, env=env)
    return host, port, state


def stop_host(host):
    if bf.LINK is not None:
        bf.LINK.close(); time.sleep(1.0)
    host.terminate()
    try:
        host.wait(20)
    except subprocess.TimeoutExpired:
        host.kill()
    bf.LINK = None


def all_classes(work):
    """Every CharaMakeClassEquip class is created on the rules host through select, with its own StarterEquipmentId."""
    path = os.path.join(work, 'lobby-characters.json')
    cl.CharaStore(path, seed_legacy=False)
    lob = cl.CharaLobby(path, os.path.join(work, 'rules', 'careers.json'), log=lambda s: None)
    reply = lambda *x: b'R'; nack = lambda *x: b'N'
    names = {1: 'Gla Test', 2: 'Pgl Test', 3: 'Mrd Test', 4: 'Lnc Test', 5: 'Arc Test', 6: 'Cnj Test', 7: 'Thm Test', 26: 'Acn Test'}
    for cls, name in names.items():
        lob.handle(cl.parse_request(cl.build_request(20, 2, name, cl.chara_make_json(CZ_F, 1, 2, 3, 4, cls))), (63, 'LocalWorld'), name, reply, nack)
    starters = job_starters()
    host, port, state = start_host(work)
    try:
        bf.LINK = bf.Link(port, lambda s: None); bf.LINK.connect(timeout=120)
        a = args(bridge=port); zs = zc.ZoneServer(a, lambda s: None, None); lob.select_hooks.append(zs.select)
        recs = {r['firstClass']: r for r in lob.store.characters()}
        for cls in names:
            w = TC['startingClasses'][str(cls)]; town = TC['towns'][str(w['startingTown'])]; rec = recs[cls]
            try:
                lob.select(int(rec['contentId'], 16)); m = bf.LINK.entered or {}; err = ''
            except Exception as e:  # noqa: BLE001
                m = {}; err = repr(e)
            check('all classes: %s created at Lv1 in %s (%s) at the home aetheryte pop' % (w['abbreviation'], town['homeAetheryte']['territoryType'], town['townName']),
                  m.get('jobId') == w['abbreviation'] and m.get('level') == 1 and m.get('territory') == town['homeAetheryte']['territoryType']
                  and abs(m.get('x', 0) - town['homeAetheryte']['position'][0]) < 0.01 and zs.chara['class_id'] == cls and zs.chara['exp_index'] == w['expArrayIndex'],
                  err or json.dumps(m, ensure_ascii=False)[:160])
        # failure: a record whose class has no rules job (ROG, not creatable) -> select raises, nothing switches
        lob.store.delete(int(recs[7]['contentId'], 16))       # free a slot (8 used)
        bad = lob.store.create('Rog Test', 63, 'LocalWorld', dict(cl.parse_chara_make_json(cl.chara_make_json(CZ_F, 1, 1, 1, 1, 29))), '')
        before = (zs.chara['name'], a.char_class, (bf.LINK.entered or {}).get('characterId'))
        try:
            lob.select(int(bad['contentId'], 16)); raised = False
        except Exception:  # noqa: BLE001
            raised = True
        after = (zs.chara['name'], a.char_class, (bf.LINK.entered or {}).get('characterId'))
        check('failed select (no rules job for ClassJob 29) raises, zone and rules stay on the previous character', raised and before == after, '%s %s' % (before, after))
    finally:
        stop_host(host)
    careers = cl.read_careers(os.path.join(state, 'careers.json'))
    for cls in names:
        rec = recs[cls]; w = TC['startingClasses'][str(cls)]; c = careers.get(rec['careerCharacterId'], {})
        weapon = (c.get('equipment') or {}).get('weapon'); want = starters.get(w['abbreviation'])
        check('careers.json: %s weapon %s == rules StarterEquipmentId %s (TC Item %d %s)' % (w['abbreviation'], weapon, want, w['weapon']['itemRow'], w['weapon']['name']),
              weapon is not None and weapon == want)


def wire(work):
    """Real sockets: lobby ServiceLogin/GameLogin with --chara-state, then the zone connection (PlayerSetup/InitZone/PlayerSpawn)."""
    from test_zone_c import run_stack, ZClient, ipc_op
    from test_lobby_b import Client, login_ex
    lob, created = make_lobby(work)
    acn_js = cl.chara_make_json(CZ_F, 2, 7, 6, 30, 26)
    lob.handle(cl.parse_request(cl.build_request(30, 2, 'Cael Arcan', acn_js)), (63, 'LocalWorld'), 'Cael Arcan', lambda *x: b'R', lambda *x: b'N')
    created['Cael Arcan'] = next(r for r in lob.store.characters() if r['name'] == 'Cael Arcan')
    path = os.path.join(work, 'lobby-characters.json')

    def session(extra, rec):
        box, t, lp, zp = run_stack('-charamake-wire', ['--spawn-timeout', '0', '--chara-state', path] + extra)
        sh = box['sh']
        c = Client(lp, (7201, 4, 'trim')); c.recv_bundle(); c.security_setup(); c.recv_bundle()
        c.send_ipc(5, login_ex()); c.recv_bundle()
        c.send_ipc(3, struct.pack('<QBBHIII', 8, 0, 0, 0, 0, 1, 0)); c.recv_bundle()
        slr = [c.ipc(c.recv_bundle()[1][0])[1] for _ in range(4)]
        names = [lb.cstr(p[0x50 + i * 0x4a0 + 0x2c:0x50 + i * 0x4a0 + 0x4c]) for p in slr for i in range(2)]
        cid = int(rec['contentId'], 16)
        c.send_ipc(4, struct.pack('<QQ', 11, cid) + bytes(16))
        op, p, _ = c.ipc(c.recv_bundle()[1][0]); actor = struct.unpack_from('<I', p, 8)[0] if op == 15 else None
        c.s.close()
        out = dict(names=names, op=op, actor=actor)
        if op == 15:
            z = ZClient(zp, 1); z.setup(actor); z.recv_bundle(); z.recv_bundle()
            z.send([lb.build_segment(3, lb.build_ipc(0x123, bytes(120), 0), actor, actor)])
            got = z.until(lambda h, sg: ipc_op(sg) == 916)
            out['setup'] = next(sg['data'][16:] for h, sg in got if ipc_op(sg) == 483)
            out['initzone'] = next(sg['data'][16:] for h, sg in got if ipc_op(sg) == 916)
            z.send([lb.build_segment(3, lb.build_ipc(133, bytes(72), 0), actor, actor)], comp=2)
            got = z.until(lambda h, sg: ipc_op(sg) == 159, 20)
            sp = [sg for h, sg in got if ipc_op(sg) == 159]
            out['spawn'] = sp[0]['data'][16:] if sp else None
            time.sleep(0.5)      # E19: after_spawn now also sends the zeroed gauge for GLA/ACN; let it arrive before the test client closes
            z.s.close()
        time.sleep(0.5); sh.stop.set(); t.join(10)
        out['log'] = open(sh.log.path, encoding='utf-8').read()
        return out

    for name, cls in (('Aera Glad', 1), ('Cael Arcan', 26)):
        rec = created[name]; w = TC['startingClasses'][str(cls)]; town = TC['towns'][str(w['startingTown'])]
        o = session([], rec)
        su, iz, ps = o.get('setup'), o.get('initzone'), o.get('spawn')
        ok = (o['op'] == 15 and o['actor'] == int(rec['actorId'], 16) and su is not None and su[0x86] == cls and su[0x87] == cls  # E20: first class, not the exp index
              and lb.cstr(su[0x323:0x343]) == name and struct.unpack_from('<H', iz, 2)[0] == town['homeAetheryte']['territoryType']
              and ps is not None and lb.cstr(ps[0x20 + 0x232:0x20 + 0x252]) == name and list(ps[0x20 + 0x252:0x20 + 0x26c]) == CZ_F
              and struct.unpack_from('<Q', ps, 0x20 + 0x10)[0] == w['weapon']['ModelMain']['u64ForSpawn'] and 'HANDLER ERROR' not in o['log'])
        check('wire (no bridge) %s: list has %s; GameLogin actor %s; PlayerSetup class %d exp %d; InitZone %d; PlayerSpawn name/customize/weapon %s' % (
            w['abbreviation'], o['names'][:4], o['actor'], cls, w['expArrayIndex'], town['homeAetheryte']['territoryType'], w['weapon']['name']), ok)
    # with the rules host: GLA through select
    host, port, state = start_host(os.path.join(work, 'b'))
    try:
        o = session(['--bridge', str(port)], created['Aera Glad'])
    finally:
        stop_host(host)
    su, iz, ps = o.get('setup'), o.get('initzone'), o.get('spawn')
    check('wire (rules bridge) GLA: InitZone 130, PlayerSetup class 1, PlayerSpawn weapon Item 1601, no handler/thread errors',
          o['op'] == 15 and su is not None and su[0x86] == 1 and struct.unpack_from('<H', iz, 2)[0] == 130 and ps is not None
          and struct.unpack_from('<Q', ps, 0x20 + 0x10)[0] == TC['startingClasses']['1']['weapon']['ModelMain']['u64ForSpawn']
          and 'HANDLER ERROR' not in o['log'] and 'THREAD ERROR' not in o['log'] and 'CHARA SELECT Aera Glad' in o['log'],
          '%s' % [l for l in o['log'].splitlines() if 'ERROR' in l][:3])
    # the legacy record's computed look is the E4 in-frame THM dress
    v = lob.view(lob.store.by_content_id(cl.LEGACY_CONTENT_ID), {})
    main, off, gear, _ = v['look']
    check('legacy record look == E4 in-frame dress (PLAYER_MAIN, PLAYER_GEAR)', main == bf.PLAYER_MAIN and gear == [bf.PLAYER_GEAR.get(s, 0) for s in bf.GEAR_SLOTS],
          '%s %s' % (main, gear))


def reselect(work):
    """A created character's second login (no saved town location yet) goes back to its start city, not the host --territory."""
    lob, created = make_lobby(work)
    host, port, state = start_host(work)
    try:
        bf.LINK = bf.Link(port, lambda s: None); bf.LINK.connect(timeout=120)
        a = args(bridge=port); zs = zc.ZoneServer(a, lambda s: None, None); lob.select_hooks.append(zs.select)
        aera = int(created['Aera Glad']['contentId'], 16)
        lob.select(aera); lob.select(cl.LEGACY_CONTENT_ID); lob.select(aera)
        m = bf.LINK.entered or {}
        check('re-select Aera after the legacy character: territory 130 again (start city, no saved location)', m.get('territory') == 130 and m.get('jobId') == 'GLA', json.dumps(m)[:160])
        # E21 (original-front-player-hp-v2): the town HP is the selected character's own level-table max HP (rules `entered` hpMax), not a
        # fixed default and not the previous character's
        check("hp/mp after a town select are the selected character's own (%s/%s, rules hpMax %s)" % (a.hp, a.mp, m.get('hpMax')),
              (a.hp, a.mp) == (m.get('hpMax', zc.DEFAULT_HP), m.get('mp', zc.DEFAULT_MP)))
    finally:
        stop_host(host)


def last_login(work):
    """E12 item 3: set_last_login rewrites only LastLogin0/1 of the game's own FFXIV.cfg copy to slot 0 of the lobby file."""
    import set_last_login as sl
    cfg = os.path.join(work, 'FFXIV.cfg')
    raw = b'\r\n<FINAL FANTASY XIV Config File>\r\n\r\nPort\t55296\r\nLastLogin0\t2\r\nLastLogin1\t4194304\r\nWorldId\t63\r\n'
    open(cfg, 'wb').write(raw)
    lob = os.path.join(work, 'lobby-characters.json')
    json.dump({'characters': [{'slot': 1, 'contentId': '0x0040000000000002'}, {'slot': 0, 'contentId': '0x0040000000000001'}]}, open(lob, 'w'))
    sl.main([cfg, lob])
    out = open(cfg, 'rb').read()
    check('E12 LastLogin set to slot 0 (0x0040000000000001 = 1 / 4194304), every other byte kept',
          out == raw.replace(b'LastLogin0\t2', b'LastLogin0\t1'), repr(out))
    check('E12 missing lobby file -> legacy seed content id', sl.slot0_content_id(os.path.join(work, 'none.json')) == cl.LEGACY_CONTENT_ID)
    nb, prev = sl.rewrite(b'Port\t1\n', 5)
    check('E12 config without LastLogin lines is left unchanged', nb == b'Port\t1\n' and prev is None)


def main():
    w1 = tempfile.mkdtemp(prefix='charamake-test-'); offline_select(w1)
    w2 = tempfile.mkdtemp(prefix='charamake-test-'); bridge_select(w2)
    all_classes(tempfile.mkdtemp(prefix='charamake-test-'))
    wire(tempfile.mkdtemp(prefix='charamake-test-'))
    reselect(tempfile.mkdtemp(prefix='charamake-test-'))
    last_login(tempfile.mkdtemp(prefix='charamake-test-'))
    n = sum(ok for _, ok in R)
    print('%d/%d' % (n, len(R)))
    sys.exit(0 if n == len(R) else 1)


if __name__ == '__main__':
    main()
