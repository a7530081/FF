# Self-test for lobby_b.py: known-answer vectors + a fabricated client over loopback (ephemeral ports).
# Proves internal consistency of parse/decrypt/reply only. It does NOT prove the real TC client accepts anything.
import os, socket, struct, sys, tempfile, threading, time, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lobby_b as lb

R = []
def check(name, ok, info=''):
    R.append((name, bool(ok))); print('%s %s %s' % ('PASS' if ok else 'FAIL', name, info), flush=True)

def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p

# ---- known answers from sources independent of this code
def known_answers():
    # Kawari test vectors: d6b7f9b (GAME_VERSION u32 7201) and the local HEAD copy (LOBBY_GAME_VERSION 7500)
    k = lb.derive_key(b'\0\0\0\0', b'foobar', 7201, 4, 'trim')
    check('kawari d6b7f9b key vector (7201,u32,trim)', list(k) == [227, 149, 193, 76, 138, 70, 97, 23, 16, 47, 127, 153, 97, 109, 29, 87])
    k = lb.derive_key(b'\0\0\0\0', b'foobar', 7500, 4, 'trim')
    check('kawari HEAD key vector (7500,u32,trim)', list(k) == [147, 75, 201, 132, 255, 202, 150, 130, 59, 31, 162, 205, 133, 248, 14, 1])
    # Standard Blowfish (Schneier/Eric Young) ECB vectors; words big-endian in the vector = our LE word values.
    for key, pt, ct in [('0000000000000000', '0000000000000000', '4EF997456198DD78'),
                        ('FFFFFFFFFFFFFFFF', 'FFFFFFFFFFFFFFFF', '51866FD5B85ECB8A'),
                        ('3000000000000000', '1000000000000001', '7D856F9A613063F2'),
                        ('0123456789ABCDEF', '1111111111111111', '61F9C3802281B096')]:
        bf = lb.Blowfish(bytes.fromhex(key))
        l, r = bf._enc(int(pt[:8], 16), int(pt[8:], 16))
        got = '%08X%08X' % (l, r)
        # 0x89/0xAB/0xCD/0xEF bytes are sign-extended in the FFXIV schedule, so that vector must DIFFER from standard
        if key == '0123456789ABCDEF':
            check('FFXIV sign-extension quirk changes schedule for key %s' % key, got != ct, got)
        else:
            check('standard blowfish vector key=%s' % key, got == ct, got)
        check('blowfish decrypt inverse key=%s' % key, bf._dec(l, r) == (int(pt[:8], 16), int(pt[8:], 16)))
    bf = lb.Blowfish(bytes(range(16)), 32); d = os.urandom(1160)
    e = bf.encrypt(d); check('align32 leaves tail (len&-32) untouched', e[1152:] == d[1152:] and e[:1152] != d[:1152])
    check('align32 round trip', bf.decrypt(e) == d)
    bf8 = lb.Blowfish(bytes(range(16)), 8); e8 = bf8.encrypt(d)
    check('align8 encrypts full 8-byte blocks; first 1152 bytes identical to align32', e8[:1152] == e[:1152] and e8[1152:] != d[1152:])

# ---- fabricated client
class Client:
    def __init__(self, port, cand, phrase=b'ClientPhrase0123ClientPhrase0123', key4=bytes([0x9C, 0x01, 0xF0, 0x7E]), align=32):
        self.s = socket.create_connection(('127.0.0.1', port), timeout=5); self.buf = b''
        self.phrase, self.key4 = phrase, key4
        self.bf = lb.Blowfish(lb.derive_key(key4, phrase, *cand), align)
    def send(self, segs, comp=0, chunked=False):
        b = lb.build_bundle(segs, 3)
        if comp == 1:
            body = zlib.compress(b[lb.BUNDLE_HDR:]); b = bytearray(b[:lb.BUNDLE_HDR] + body)
            struct.pack_into('<I', b, 0x18, len(b)); b[0x21] = 1; b = bytes(b)
        elif comp == 2:
            b = bytearray(b); b[0x21] = 2; b = bytes(b)            # fake Oodle flag; body is just opaque bytes
        if chunked:
            for i in range(0, len(b), 7): self.s.sendall(b[i:i + 7]); time.sleep(0.001)
        else:
            self.s.sendall(b)
    def recv_bundle(self):
        while True:
            if len(self.buf) >= lb.BUNDLE_HDR:
                n = struct.unpack_from('<I', self.buf, 0x18)[0]
                if len(self.buf) >= n:
                    b, self.buf = self.buf[:n], self.buf[n:]
                    h = lb.parse_bundle_header(b); segs, _ = lb.split_segments(b[lb.BUNDLE_HDR:], h['count'])
                    return h, segs
            d = self.s.recv(65536)
            if not d: raise EOFError
            self.buf += d
    def ipc(self, seg):
        assert seg['type'] == 3; p = self.bf.decrypt(seg['data'])
        return struct.unpack_from('<H', p, 2)[0], p[16:], p
    def security_setup(self):
        d = bytearray(616); d[36:36 + len(self.phrase)] = self.phrase; d[100:104] = self.key4
        self.send([lb.build_segment(9, bytes(d))])
    def send_ipc(self, op, payload, chunked=False):
        self.send([lb.build_segment(3, self.bf.encrypt(lb.build_ipc(op, payload)))], chunked=chunked)

def login_ex(seq=7):
    p = struct.pack('<QII', seq, int(time.time()), 0) + b'\0\0' + lb.fixed('0' * 63, 64) + \
        lb.fixed('ffxiv_dx11.exe/50148096/0000+2026.10.26.0000+2026.10.26.0000', 144)
    return p.ljust(1144, b'\0')

def run_server(tag, extra):
    tmp = tempfile.mkdtemp(prefix='lobbyb-test-'); lp = free_port(); ep = free_port() if extra else None
    ev = threading.Event(); box = {}
    argv = ['--lobby-port', str(lp), '--extra-ports', str(ep) if ep else '', '--duration', '60', '--logdir', tmp, '--tag=' + tag]
    t = threading.Thread(target=lambda: box.setdefault('sh', lb.main(argv, ready=lambda sh: (box.__setitem__('live', sh), ev.set()))), daemon=True)
    t.start(); ev.wait(5); time.sleep(0.3)
    return box, t, lp, ep, tmp

def scenario_main():
    box, t, lp, ep, tmp = run_server('-selftest-main', True)
    sh = box['live']
    c = Client(lp, (7201, 4, 'trim'))
    h, segs = c.recv_bundle()
    check('server sends KeepAliveRequest first', segs and segs[0]['type'] == 7 and struct.unpack_from('<I', segs[0]['data'])[0] == 0xE0037603)
    c.send([lb.build_segment(7, struct.pack('<II', 0x1234, 99))])
    h, segs = c.recv_bundle(); check('client KeepAliveRequest echoed as type 8', segs[0]['type'] == 8 and segs[0]['data'][:8] == struct.pack('<II', 0x1234, 99))
    c.security_setup()
    h, segs = c.recv_bundle()
    ok = segs[0]['type'] == 10 and segs[0]['size'] == 0x290 and struct.unpack_from('<I', c.bf.decrypt(segs[0]['data']))[0] == 0xE0003C2A
    check('SecurityInitialize 0x290 decrypts to 0xE0003C2A with client-side key', ok, 'conn=%d comp=%d' % (h['conn'], h['comp']))
    c.send_ipc(5, login_ex(), chunked=True)
    h, segs = c.recv_bundle(); op, p, raw = c.ipc(segs[0])
    check('LoginEx (sent in 7-byte fragments) -> LoginReply op 12, 656 B, 1 account', op == 12 and len(p) == 656 and p[9] == 1 and raw[0] == 0x14,
          'name=%r' % lb.cstr(p[28:96]))
    c.send_ipc(3, struct.pack('<QBBHIII', 8, 0, 0, 0, 0, 1, 0))
    h, segs = c.recv_bundle(); ops = [c.ipc(s)[0] for s in segs]
    w = c.ipc(segs[0])[1]
    check('ServiceLogin -> one bundle [DistWorldInfo 21, DistRetainerInfo 23]', ops == [21, 23] and struct.unpack_from('<I', w, 12)[0] == 1 and struct.unpack_from('<H', w, 24)[0] == 4033 and lb.cstr(w[44:108]) == '巴哈姆特',   # E18: TC World 4033 巴哈姆特
          'world=%r' % lb.cstr(w[44:108]))
    ctr = []
    for i in range(4):
        h, segs = c.recv_bundle(); op, p, _ = c.ipc(segs[0]); ctr.append((op, len(p), p[8], p[14], p[44]))
    check('then 4 x ServiceLoginReply (counters 0,4,8,13; last has unk3/unk6=192)', [x[2] for x in ctr] == [0, 4, 8, 13] and all(x[0] == 13 and x[1] == 2472 for x in ctr)
          and ctr[3][3] == 192 and ctr[3][4] == 192, str(ctr))
    cm = struct.pack('<QQ8xBBH', 9, 0, 0, 1, 63) + lb.fixed('Test Name', 32) + lb.fixed('{}', 436)
    c.send_ipc(11, cm)
    h, segs = c.recv_bundle(); op, p, _ = c.ipc(segs[0])
    check('CharaMake ReserveName -> CharaMakeReply op 14 seq+1, name echoed', op == 14 and len(p) == 2568 and struct.unpack_from('<Q', p)[0] == 10 and lb.cstr(p[48 + 44:48 + 76]) == 'Test Name')
    # compressed bundles must not kill the server
    c.send([lb.build_segment(7, struct.pack('<II', 0x55, 1))], comp=1)
    h, segs = c.recv_bundle(); check('zlib (comp=1) client bundle inflated and handled', segs[0]['type'] == 8 and segs[0]['data'][:4] == struct.pack('<I', 0x55))
    c.send([lb.build_segment(7, struct.pack('<II', 0x66, 1))], comp=2)
    c.send([lb.build_segment(7, struct.pack('<II', 0x77, 1))])
    h, segs = c.recv_bundle(); check('Oodle-flagged bundle logged and skipped; next bundle still handled', struct.unpack_from('<I', segs[0]['data'])[0] == 0x77)
    c.s.close()
    # log-only listener
    x = socket.create_connection(('127.0.0.1', ep), timeout=5); x.sendall(b'GET / HTTP/1.1\r\nHost: test\r\nUser-Agent: selftest-client\r\n\r\n'); time.sleep(0.3); x.close()
    time.sleep(0.5); sh.stop.set(); t.join(10)
    log = open(sh.log.path, encoding='utf-8').read()
    check('log has KEY OK, LoginEx fields, Oodle message, DESYNC raw for HTTP',
          'KEY OK' in log and "version_info='ffxiv_dx11.exe/50148096" in log and 'cannot decode' in log and 'DESYNC' in log and 'GET / HTTP' in log)
    bins = [f for f in os.listdir(tmp) if f.endswith('.bin')]
    check('ordered raw rx/tx .bin files written', any('rx' in f for f in bins) and any('tx' in f for f in bins), str(bins))
    return sh, lp, ep

def scenario_other_candidate():
    box, t, lp, ep, tmp = run_server('-selftest-cand', False)
    sh = box['live']
    c = Client(lp, (7500, 4, 'trim'))   # client uses a non-default candidate; server first answers with 7201
    c.recv_bundle(); c.security_setup(); h, segs = c.recv_bundle()
    wrong = struct.unpack_from('<I', c.bf.decrypt(segs[0]['data']))[0] != 0xE0003C2A
    c.send_ipc(5, login_ex())
    h, segs = c.recv_bundle(); op, p, _ = c.ipc(segs[0])
    check('non-default client key (7500/u32/trim): server brute-forces it and replies decryptably', wrong and op == 12 and sh.winner == (7500, 4, 'trim'))
    c.s.close()
    c2 = Client(lp, (7500, 4, 'trim')); c2.recv_bundle(); c2.security_setup(); h, segs = c2.recv_bundle()
    check('next connection reuses the winner for SecurityInitialize', struct.unpack_from('<I', c2.bf.decrypt(segs[0]['data']))[0] == 0xE0003C2A)
    c2.s.close(); time.sleep(0.3); sh.stop.set(); t.join(10)
    return lp

def scenario_align8_and_encoding():
    # Client encrypts with 8-byte blocks, sends a non-UTF-8 phrase and a CJK/accented name, while stdout is strict cp950.
    old = sys.stdout
    sys.stdout = open(sys.stdout.fileno(), 'w', encoding='cp950', errors='strict', closefd=False)
    try:
        box, t, lp, ep, tmp = run_server('-selftest-align8', False)
        sh = box['live']
        c = Client(lp, (7201, 4, 'trim'), phrase=bytes([0xFF, 0xFE, 0x80]) + b'x' * 29, align=8)
        c.recv_bundle(); c.security_setup(); h, segs = c.recv_bundle()
        check('non-UTF-8 phrase: SecurityInitialize still sent and decryptable', struct.unpack_from('<I', c.bf.decrypt(segs[0]['data']))[0] == 0xE0003C2A)
        c.send_ipc(5, login_ex()); c.recv_bundle()
        c.send_ipc(3, struct.pack('<QBBHIII', 8, 0, 0, 0, 0, 1, 0))
        h, segs = c.recv_bundle(); ok = [c.ipc(x)[0] for x in segs] == [21, 23]
        for i in range(4): c.recv_bundle()
        cm = struct.pack('<QQ8xBBH', 9, 0, 0, 1, 63) + lb.fixed('測試é☃', 32) + lb.fixed('{"a":"☃"}', 436)
        c.send_ipc(11, cm); h, segs = c.recv_bundle(); op, p, _ = c.ipc(segs[0])
        c.s.close(); time.sleep(0.3); sh.stop.set(); t.join(10)
        log = open(sh.log.path, encoding='utf-8').read()
        check('align8 client detected via ServiceLogin account_id (ALIGN WINNER: align8) and replies stay decryptable', ok and 'ALIGN WINNER: align8' in log and op == 14)
        check('strict cp950 console did not abort handlers (CJK/snowman name logged, reply sent)', '☃' in log and op == 14)
        return lp
    finally:
        sys.stdout.flush(); sys.stdout = old

# ---------------------------------------------------------------- character creation / list / delete / select
# (docs/original-client-charamake.md). Vectors marked REAL come from logs of the live TC client; KAWARI ones from Kawari test
# vectors (retail-era JSON, external to this code); the rest are synthetic. No real CharaMake request has been logged yet.
import json, hashlib, shutil
import chara_lobby as cl

REAL_GAMELOGIN = bytes.fromhex('0300000000000000010000000000400000000000000000000000000007000000')   # REAL logs/lobby-b-1796489465-c.log
REAL_SERVICELOGIN = bytes.fromhex('020000000000000000010000000000000100000000000000')                    # REAL same log, IPC opcode 3
KAWARI_CHARAMAKE = ('{"classid":118,"classname":"CharaMake","content":[["1","0","1","50","1","5","161","0","3","30","103","0","0","0",'
                    '"1","30","4","5","2","128","35","50","0","0","0","0"],"1","1","1","1","1","1"]}')
KAWARI_SELECT = ('{"content":["Lavenaa Warren","1",["0","1","0","0","0","0","0","0","0","0","0","0","0","0","0","0","0","0","0","0","0",'
                 '"0","0","0","0","0","0","0","0","0","0","0"],"1","2","1","1","1","8","1","0","182","0",["1","1","1","46","2","2","122","0",'
                 '"0","137","98","0","1","0","2","137","5","5","0","131","169","0","0","100","1","5"],"4297785545","0",["0","131157","131157",'
                 '"131157","131157","131073","131073","131073","65537","131073"],["0","0","0","0","0","0","0","0","0","0"],["0","0"],"0","0","52",'
                 '"93","0","","0","0"],"classname":"ClientSelectData","classid":116}')
# sha256 of the default-path (no --chara-state) packets, computed from lobby_b.py as it was before the chara work
DEFAULT_SLR_SHA = ['adc00efed5be0699181dd3a845b4cc56fdfdb156cd4dc2560c21fd7acd317e0a', '6f7f5cde1a01cd216a948cdbbc4f540445916a1970a21963f407b6395b64f169',
                   'dae2795ecac099f73678aad39c111b3aa0d97343a6e22005c0778fdbc2861cc1', 'e98313fa333c8913e8d069e204377d5d4a96e28a909f98cf2212fe6a78adf00b']
DEFAULT_CMR_SHA = '1dcc278488df8332e75193c8b16bafc6ef5ff38ea1a8ab88b673a871b600b0dd'

def fake_careers(path, level=6, territory=140):
    payload = {'schemaVersion': 1, 'careers': {'local-tester': {'characterId': 'local-tester', 'ownerId': 'original-client', 'selectedJobId': 'THM',
               'startingJobId': 'THM', 'progress': {'THM': {'level': level, 'experience': 0}},
               'townLocation': {'territoryId': territory, 'x': 0, 'y': 0, 'z': 0, 'facing': 0}}}}
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'version': 1, 'sha256': '', 'payload': json.dumps(payload)}, f)

def chara_known_answers():
    js = lb.client_select_json('Local Tester', 'LocalWorld', 7, 1, 130)
    e = lb.p_character_details('Local Tester', 'LocalWorld', 0x0040000000000001, 0x10000001, 0, 63, js)
    got = [hashlib.sha256(lb.p_service_login_reply(5, i, i == 3, 5, [e] if i == 0 else [], (1000, 2000, 3000))).hexdigest() for i in range(4)]
    check('default path unchanged: ServiceLoginReply x4 byte-identical to pre-chara lobby_b', got == DEFAULT_SLR_SHA)
    check('default path unchanged: CharaMakeReply byte-identical', hashlib.sha256(lb.p_chara_make_reply(10, 1, 'Test Name', 'LocalWorld')).hexdigest() == DEFAULT_CMR_SHA)
    check('--chara-state is off by default', lb.parse_args([]).chara_state == '')
    # KAWARI CharaMake vector: parse and exact re-encode
    mk = cl.parse_chara_make_json(KAWARI_CHARAMAKE)
    check('KAWARI CharaMake JSON parsed (race 1, gender 0, tribe 1, voice 1, deity 1, 1/1, class 1, IsNewGame 1)',
          (mk['race'], mk['gender'], mk['tribe'], mk['voice'], mk['guardian'], mk['birth_month'], mk['birth_day'], mk['class_job'], mk['is_new_game'])
          == (1, 0, 1, 1, 1, 1, 1, 1, 1) and len(mk['customize']) == 26)
    check('CharaMake JSON re-encodes to the KAWARI vector exactly', cl.chara_make_json(mk['customize'], 1, 1, 1, 1, 1, 1) == KAWARI_CHARAMAKE)
    for bad in ('{}', '{"classname":"CharaMake","content":[["1"],"1","1","1","1","1"]}', 'not json'):
        try:
            cl.parse_chara_make_json(bad); ok = False
        except (ValueError, KeyError, TypeError):
            ok = True
        check('malformed CharaMake JSON rejected: %s' % bad[:30], ok)
    req = cl.build_request(41, 2, 'Aria Testwind', KAWARI_CHARAMAKE, content_id=0, index=0, world=63)
    r = cl.parse_request(req)
    check('CharaMake request layout round trip (496 B; Kawari offsets)', len(req) == 496 and r['seq'] == 41 and r['action'] == 2 and r['name'] == 'Aria Testwind'
          and r['json'] == KAWARI_CHARAMAKE and r['world'] == 63)
    # TC sheet data (charamake-tc.json, generated from the installed sheets)
    tc = cl.load_tc()
    check('8 starting classes from CharaMakeClassEquip (GLA PGL MRD LNC ARC CNJ THM ACN), ROG not creatable',
          sorted(c['abbreviation'] for c in tc['startingClasses'].values()) == sorted(['GLA', 'PGL', 'MRD', 'LNC', 'ARC', 'CNJ', 'THM', 'ACN']) and '29' not in tc['startingClasses'])
    check('starter weapon names verbatim from TC Item (1601 風化短劍, 2055 風化咒杖, 2142 風化魔導書)',
          tc['startingClasses']['1']['weapon']['name'] == '風化短劍' and tc['startingClasses']['7']['weapon']['name'] == '風化咒杖'
          and tc['startingClasses']['26']['weapon']['name'] == '風化魔導書')
    sp = {k: cl.start_point(tc, k) for k in (1, 2, 3, 4, 5, 6, 7, 26)}
    check('start city by ClassJob.StartingTown: GLA/PGL/THM 130, MRD/ACN 129, LNC/ARC/CNJ 132 (home aetherytes 9/8/2)',
          [sp[k]['territory'] for k in (1, 2, 7)] == [130] * 3 and [sp[k]['territory'] for k in (3, 26)] == [129] * 2
          and [sp[k]['territory'] for k in (4, 5, 6)] == [132] * 3 and sp[7]['aetheryte'] == 9 and sp[7]['pos'] == [-144.305, -3.155, -163.06])
    check('opening areas recorded (181 s1t1_opening, 182 w1t1_opening, 183 f1t1_opening)',
          (sp[3]['opening_territory'], sp[7]['opening_territory'], sp[6]['opening_territory']) == (181, 182, 183))
    # KAWARI ClientSelectData vector (a level-1 GLA, Hyur Highlander female): our builder agrees on every field we derive
    kv = json.loads(KAWARI_SELECT)['content']
    rec = dict(name='Lavenaa Warren', customize=[int(x) for x in kv[13]], birthMonth=1, birthDay=1, guardian=8, firstClass=1, voice=93)
    look = cl.starter_look(tc, 1, 1, 1)
    for k, c in tc['startingClasses'].items():
        cl.EXP_INDEX[int(k)] = c['expArrayIndex']
    ours = json.loads(cl.client_select_json(rec, '', 1, 1, 182, look))['content']
    same = [i for i in range(27) if ours[i] == kv[i]]
    differ = [i for i in range(27) if ours[i] != kv[i]]
    check('KAWARI ClientSelectData vector: class, ClassLv[ExpArrayIndex], race/tribe/sex, nameday, deity, FirstClass, customize, '
          'GLA weapon model (Item 1601) equal; only ModelEquip (no accessories, gap) and ConfigFlags differ', differ == [16, 21],
          'differ=%s' % differ)
    check('Hyur female starter clothes = the vector body/hands/legs/feet models (Item 2984/3521/3297/3751 ModelMain 131157)',
          ours[16][1:5] == kv[16][1:5] and look[3][1:] == ['2984 人族緊胸衣', '3521 人族半指手套', '3297 人族短裙', '3751 人族高靴'])
    worst = dict(rec, name='測' * 7 + ' ' + '試' * 13)
    big = cl.client_select_json(worst, 'W' * 31, 25, 90, 65535, (2 ** 48 - 1, 2 ** 48 - 1, [2 ** 24 - 1] * 10, []))
    check('ClientSelectData worst case (CJK 20-char name, 31-char world, max models) fits the 0x400 field', len(big.encode()) < 0x400, '%d B' % len(big.encode()))

def run_server_args(tag, args):
    tmp = tempfile.mkdtemp(prefix='lobbyb-test-'); lp = free_port()
    ev = threading.Event(); box = {}
    argv = ['--lobby-port', str(lp), '--extra-ports=', '--duration', '60', '--logdir', tmp, '--tag=' + tag] + args
    t = threading.Thread(target=lambda: box.setdefault('sh', lb.main(argv, ready=lambda sh: (box.__setitem__('live', sh), ev.set()))), daemon=True)
    t.start(); ev.wait(5); time.sleep(0.3)
    return box, t, lp, tmp

def lobby_session(lp):
    c = Client(lp, (7201, 4, 'trim')); c.recv_bundle(); c.security_setup(); c.recv_bundle()
    c.send_ipc(6, bytes(1456)); c.recv_bundle()                   # TC sends ShandaLogin (opcode 6), REAL
    return c

def service_login(c):
    c.send_ipc(3, REAL_SERVICELOGIN); c.recv_bundle()
    entries = []; heads = []
    for i in range(4):
        h, segs = c.recv_bundle(); op, p, _ = c.ipc(segs[0]); heads.append(p[:0x50])
        for k in range(2):
            e = p[0x50 + k * 0x4a0:0x50 + (k + 1) * 0x4a0]
            if struct.unpack_from('<Q', e, 8)[0]:
                entries.append(dict(cid=struct.unpack_from('<Q', e, 8)[0], player=struct.unpack_from('<Q', e, 0)[0], index=e[0x10],
                                    name=lb.cstr(e[0x2c:0x4c]), json=json.loads(lb.cstr(e[0x8c:0x48c]))))
    return entries, heads

def scenario_chara():
    work = tempfile.mkdtemp(prefix='chara-test-')
    state = os.path.join(work, 'lobby-characters.json'); fake_careers(os.path.join(work, 'careers.json'))
    box, t, lp, tmp = run_server_args('-selftest-chara', ['--chara-state', state, '--zone-port', '54321'])
    sh = box['live']; seen = []
    sh.chara.select_hooks.append(lambda v: seen.append(cl.zone_chara(v)))
    check('fresh state file seeds the legacy owner character (local-tester) in slot 0', os.path.exists(state) and
          [r['careerCharacterId'] for r in json.load(open(state, encoding='utf-8'))['characters']] == ['local-tester'])
    c = lobby_session(lp)
    ents, heads = service_login(c)
    j = ents[0]['json']['content'] if ents else None
    check('list: legacy entry shows careers.json level 6 THM at ClassLv[5] and location 140 (read only)', len(ents) == 1 and j[1] == '7'
          and j[2][5] == '6' and j[2].count('0') == 31 and j[11] == '140' and ents[0]['cid'] == 0x0040000000000001, str(j[:12] if j else None))
    check('list: legacy entry dressed in THM starter weapon (Item 2055) + Hyur male clothes', j and j[14] == '38655689605' and j[16][1] == '131156')
    check('ServiceLoginReply u16 +0x3e = 521 (create flag, REFERENCE) with free slots', struct.unpack_from('<H', heads[3], 0x3e)[0] == 521)
    def cm(seq, action, name='', js='', cid=0, idx=0):
        c.send_ipc(11, cl.build_request(seq, action, name, js, cid, idx, 63))
        h, segs = c.recv_bundle(); return c.ipc(segs[0])
    op, p, _ = cm(20, 1, 'local tester')
    check('ReserveName of an existing name (case-insensitive) -> NackReply op 2, Error 13004', op == 2 and struct.unpack_from('<IIH', p, 8) == (0x0BDB, 0, 13004))
    op, p, _ = cm(22, 1, 'Aria Testwind')
    check('ReserveName free name -> CharaMakeReply seq+1, action 1, name echoed', op == 14 and struct.unpack_from('<Q', p)[0] == 23 and p[10] == 1 and lb.cstr(p[0x30 + 0x2c:0x30 + 0x4c]) == 'Aria Testwind')
    gla = cl.chara_make_json([1, 1, 1, 46, 2, 2, 122, 0, 0, 137, 98, 0, 1, 0, 2, 137, 5, 5, 0, 131, 169, 0, 0, 100, 1, 5], 93, 8, 3, 14, 1, 1)
    op, p, _ = cm(24, 2, 'Aria Testwind', gla)
    cid = struct.unpack_from('<Q', p, 0x30 + 8)[0]
    check('Create -> CharaMakeReply action 2 with new content id 0x40000000000002 and actor 0x10000002', op == 14 and p[10] == 2 and cid == 0x0040000000000002
          and struct.unpack_from('<Q', p, 0x30)[0] == 0x10000002)
    recs = json.load(open(state, encoding='utf-8'))['characters']
    r2 = recs[-1] if len(recs) == 2 else {}
    check('Create persisted: name, race/tribe/gender, 26 customize bytes, voice, nameday, deity, class, slot 1, career id',
          r2.get('name') == 'Aria Testwind' and (r2.get('race'), r2.get('tribe'), r2.get('gender'), r2.get('voice'), r2.get('birthMonth'), r2.get('birthDay'),
          r2.get('guardian'), r2.get('firstClass'), r2.get('slot')) == (1, 2, 1, 93, 3, 14, 8, 1, 1) and len(r2.get('customize', [])) == 26
          and r2.get('careerCharacterId') == 'oc-0040000000000002', str({k: r2.get(k) for k in ('name', 'race', 'tribe', 'gender', 'slot')}))
    op, p, _ = cm(26, 2, 'Aria Testwind', gla)
    check('second Create with the same name -> NackReply 13006, nothing stored', op == 2 and len(json.load(open(state, encoding='utf-8'))['characters']) == 2)
    op, p, _ = cm(28, 2, 'Rogue Tester', cl.chara_make_json([1] * 26, 1, 1, 1, 1, 29, 1))
    check('Create with a non-starting class (ROG 29) -> NackReply', op == 2)
    ents, heads = service_login(c)
    j2 = ents[1]['json']['content'] if len(ents) == 2 else None
    check('list after Create: 2 entries in slot order, new one GLA Lv1 at ClassLv[1], Ul\'dah 130, Item 1601 model, female clothes',
          j2 is not None and ents[1]['cid'] == cid and ents[1]['index'] == 1 and j2[1] == '1' and j2[2][1] == '1' and j2[11] == '130'
          and j2[14] == '4297785545' and j2[16][1:5] == ['131157'] * 4 and (j2[3], j2[4], j2[5], j2[6], j2[7], j2[8], j2[22]) == ('1', '2', '1', '3', '14', '8', '93'),
          str(j2[:12] if j2 else None))
    op, p, _ = cm(30, 8)
    check('SettingsUploadBegin (8) acknowledged with an empty CharaMakeReply (REFERENCE)', op == 14 and p[10] == 8)
    op, p, _ = cm(32, 5)
    check('unsupported action Move (5) -> NackReply 2002/13006 (no silent hang)', op == 2 and struct.unpack_from('<IIH', p, 8) == (2002, 0, 13006))
    # GameLogin: the REAL logged payload resolves to the legacy record; the new content id to the new record
    c.send_ipc(4, REAL_GAMELOGIN); h, segs = c.recv_bundle(); op, p, _ = c.ipc(segs[0])
    check('REAL GameLogin payload (content id 0x40000000000001) -> GameLoginReply actor 0x10000001, select hook = Local Tester THM Lv6',
          op == 15 and struct.unpack_from('<I', p, 8)[0] == 0x10000001 and seen and seen[-1]['name'] == 'Local Tester' and seen[-1]['level'] == 6
          and seen[-1]['class_id'] == 7 and seen[-1]['career_id'] == 'local-tester')
    c.send_ipc(4, struct.pack('<QQIIII', 4, cid, 0, 0, 0, 1)); h, segs = c.recv_bundle(); op, p, _ = c.ipc(segs[0])
    z = seen[-1] if seen else {}
    check('GameLogin with the created character -> actor 0x10000002; zone view: GLA Lv1, Hyur female look, deity/nameday/city 3, start 130 aetheryte pop',
          op == 15 and struct.unpack_from('<I', p, 8)[0] == 0x10000002 and z.get('name') == 'Aria Testwind' and z.get('class_id') == 1 and z.get('exp_index') == 1
          and z.get('gender') == 1 and z.get('tribe') == 2 and (z.get('guardian'), z.get('birth_month'), z.get('birth_day'), z.get('city_state')) == (8, 3, 14, 3)
          and z.get('start_territory') == 130 and z.get('gear_main') == 4297785545 and z.get('career_id') == 'oc-0040000000000002' and z.get('job') == 'GLA', str(z)[:300])
    op, p, _ = cm(34, 4, 'Aria Testwind', '', cid, 1)
    d = json.load(open(state, encoding='utf-8'))
    check('Delete -> CharaMakeReply action 4; record moved to "deleted" (soft), legacy record kept', op == 14 and p[10] == 4
          and [r['name'] for r in d['characters']] == ['Local Tester'] and [r['name'] for r in d['deleted']] == ['Aria Testwind'])
    ents, heads = service_login(c)
    check('list after Delete: only the legacy entry', [e['name'] for e in ents] == ['Local Tester'])
    c.s.close(); time.sleep(0.3); sh.stop.set(); t.join(10)
    log = open(sh.log.path, encoding='utf-8').read()
    caps = [f for f in os.listdir(tmp) if 'charamake' in f]
    check('every CharaMake request captured raw (.bin, length-prefixed) before parsing', caps and os.path.getsize(os.path.join(tmp, caps[0])) == 8 * (4 + 496))
    check('state survives a restart (reload: 1 live, 1 deleted, next content id 0x...03)',
          (lambda s: len(s.characters()) == 1 and s.d['nextContentId'] == '0x0040000000000003')(cl.CharaStore(state)) and os.path.exists(state + '.previous'))
    check('log records CREATED / DELETED / SELECTED lines', 'CREATED slot=1' in log and 'DELETED' in log and 'SELECTED name=' in log)
    shutil.rmtree(work, ignore_errors=True)
    return lp

def ports_free(ports):
    for p in ports:
        s = socket.socket()
        try: s.bind(('127.0.0.1', p))
        except OSError: return False
        finally: s.close()
    return True

if __name__ == '__main__':
    known_answers()
    sh, lp, ep = scenario_main()
    lp2 = scenario_other_candidate()
    lp3 = scenario_align8_and_encoding()
    chara_known_answers()
    lp4 = scenario_chara()
    check('all listening sockets released', ports_free([lp, ep, lp2, lp3, lp4]))
    check('default config binds loopback', lb.parse_args([]).host == '127.0.0.1')
    try:
        lb.parse_args(['--host', '0.0.0.0']); check('non-loopback host rejected', False)
    except SystemExit:
        check('non-loopback host rejected', True)
    n = sum(ok for _, ok in R)
    print('\nRESULT %d/%d passed' % (n, len(R)))
    sys.exit(0 if n == len(R) else 1)
