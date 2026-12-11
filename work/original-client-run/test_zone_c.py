# Self-test for stage C (lobby character + GameLoginReply, zone/chat server, Oodle-send patch bytes).
# Engineering check only: proves the builders match the sizes/offsets recorded from the TC exe and that the server
# runs the intended sequence against a fabricated client. It does NOT prove the real TC client accepts any of it.
# Run with the study venv (capstone + pefile):  ..\original-client-study\venv\Scripts\python.exe -B test_zone_c.py
import json, os, socket, struct, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lobby_b as lb
import zone_c as zc
import e3_exp as e3
from test_lobby_b import Client, login_ex, free_port, ports_free

R = []
def check(name, ok, info=''):
    R.append((name, bool(ok))); print('%s %s %s' % ('PASS' if ok else 'FAIL', name, info), flush=True)

ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OPJ = json.load(open(os.path.join(ROOT, 'data', 'original-client', 'opcodes-tc-7.3.json'), encoding='utf-8'))
EXE = os.path.join(ROOT, 'work', 'original-client-study', 'ffxiv_dx11.exe')

# ---------------------------------------------------------------- static: sizes against the exe-derived opcode table
def sizes():
    rec = {e['opcode']: e for e in OPJ['server_zone']}
    for name in ('InitZone', 'PlayerSpawn', 'ActorControlSelf', 'PrepareZoning', 'WeatherChange'):
        op, size = zc.OPS[name][:2]
        e = rec.get(op)
        check('%s opcode %d: builder size %d == exe recorded payload size' % (name, op, size),
              e is not None and e.get('recorded_payload_size') == size, str(e and (e.get('name'), e.get('recorded_payload_size'))))
    kw = {n: rec.get(zc.OPS[n][0], {}).get('recorded_payload_size') for n in ('PlayerSetup', 'PlayerStats', 'UpdateClassInfo', 'ContainerInfo')}
    check('KAWARI-sized packets: exe table has no recorded size (None) or the same size', all(v is None or v == zc.OPS[n][1] for n, v in kw.items()),
          'recorded=%s (None = unverified against the exe)' % kw)
    c = dict(name='Local Tester', content_id=1, actor_id=0x10000001, world_id=63, class_id=7, exp_index=5, level=1, race=1, tribe=1,
             gender=0, customize=lb.DEFAULT_CUSTOMIZE, hp=100, mp=10000, pos=(-144.305, -3.155, -163.06), rot=0.0)
    built = {'InitZone': zc.p_init_zone(130, 2, c['pos']), 'PlayerSpawn': zc.p_player_spawn(c), 'PrepareZoning': zc.p_prepare_zoning(130),
             'PlayerSetup': zc.p_player_setup(c), 'PlayerStats': zc.p_player_stats(100, 10000), 'UpdateClassInfo': zc.p_update_class_info(7, 1),
             'ContainerInfo': zc.p_container_info(0, 0)}
    check('every builder length equals its OPS size', all(len(v) == zc.OPS[k][1] for k, v in built.items()), str({k: len(v) for k, v in built.items()}))
    iz = built['InitZone']
    check('InitZone: territory @2 = 130, mode @0x15 != 0xFA (obfuscation off), pos @0x50',
          struct.unpack_from('<H', iz, 2)[0] == 130 and iz[0x15] != 0xFA and struct.unpack_from('<fff', iz, 0x50) == struct.unpack('<fff', struct.pack('<fff', *c['pos'])))
    try:
        zc.p_init_zone(130, 2, c['pos'], 0xFA); check('InitZone refuses mode 0xFA', False)
    except ValueError:
        check('InitZone refuses mode 0xFA', True)
    ps = built['PlayerSpawn']; o = 0x20
    check('PlayerSpawn: name @0x252, pos @0x210, customize @0x272, object kind 1, mode 1',
          lb.cstr(ps[o + 0x232:o + 0x252]) == 'Local Tester' and struct.unpack_from('<f', ps, o + 0x1f0)[0] == struct.unpack('<f', struct.pack('<f', -144.305))[0]
          and list(ps[o + 0x252:o + 0x26c]) == lb.DEFAULT_CUSTOMIZE and ps[o + 0x71] == 1 and ps[o + 0x6f] == 1)
    su = built['PlayerSetup']
    check('PlayerSetup: name @0x323, class @0x86 = 7, first class @0x87 = 7 (E20; was the exp index)', lb.cstr(su[0x323:0x343]) == 'Local Tester' and su[0x86] == 7 and su[0x87] == 7)
    check('E7 PlayerSetup byte 0x866 bit 7 (job-manual notices marked seen) by default, clear with tutorial_seen=0',
          su[0x866] & 0x80 and not zc.p_player_setup(dict(c, tutorial_seen=0))[0x866] & 0x80)
    check('E7 InitZone u16 @0x12 = login flag 0x0002 when asked (weather @0x10 unchanged), 0 by default',
          struct.unpack_from('<HH', zc.p_init_zone(130, 2, c['pos'], 0, flags=zc.INITZONE_FLAG_LOGIN), 0x10) == (2, 2) and struct.unpack_from('<H', iz, 0x12)[0] == 0)
    check('scrambled-set guard: PlayerSpawn opcode 159 is in the MEASURED scrambled list, InitZone 916 is not', 159 in zc.SCRAMBLED and 916 not in zc.SCRAMBLED)
    # segment sizes MEASURED in the client parsers
    check('Initialize segment size 0x38', len(zc.seg_initialize(1)) == 0x38)
    check('KeepAliveRequest segment size 0x18', len(zc.seg_keepalive_req()) == 0x18)

def lobby_layouts():
    js = lb.client_select_json('Local Tester', 'LocalWorld', 7, 1, 130)
    d = json.loads(js)
    check('ClientSelectData JSON: classid 116, 27 content fields, FirstClass/TerritoryType set, compact < 1024 B',
          d['classid'] == 116 and d['classname'] == 'ClientSelectData' and len(d['content']) == 27 and len(js.encode()) < 1024, '%d B' % len(js.encode()))
    e = lb.p_character_details('Local Tester', 'LocalWorld', 0x40000000000001, 0x10000001, 0, 63, js)
    check('character entry is 0x4a0 bytes (MEASURED stride), strings from +0x2c, JSON at +0x8c',
          len(e) == lb.CHAR_ENTRY == 0x4a0 and lb.cstr(e[0x2c:0x4c]) == 'Local Tester' and e[0x8c:0x8c + len(js)] == js.encode())
    s = lb.p_service_login_reply(0, 0, 1, 5, [e], (1, 2, 3))
    check('ServiceLoginReply 2472 B, expiry u64s @0x10/0x18/0x20, entry 0 at +0x50',
          len(s) == lb.SLR_SIZE == 2472 and struct.unpack_from('<QQQ', s, 0x10) == (1, 2, 3) and s[0x50:0x50 + 0x4a0] == e)
    g = lb.p_game_login_reply(5, 0x10000001, 0x40000000000001, 54995)
    check('GameLoginReply 160 B, port u16 @0x5e, host @0x60 (MEASURED swapper 0x1bf3a20)',
          len(g) == lb.GLR_SIZE == 0xa0 and struct.unpack_from('<H', g, 0x5e)[0] == 54995 and lb.cstr(g[0x60:0x80]) == '127.0.0.1')

def exe_patch():
    try:
        import pefile, capstone
    except ImportError:
        check('exe patch check (needs study venv: pefile + capstone)', False); return
    if not os.path.exists(EXE):
        check('exe copy present for patch check', False, EXE); return
    raw = open(EXE, 'rb').read(); pe = pefile.PE(data=raw, fast_load=True); base = pe.OPTIONAL_HEADER.ImageBase
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    for rva, tgt in ((0x1bed8c0, 0x1bed96b), (0x1c33960, 0x1c33a0b)):
        off = pe.get_offset_from_rva(rva)
        orig = raw[off:off + 6]
        pre = list(md.disasm(raw[off - 3:off], base + rva - 3))
        i0 = next(md.disasm(orig, base + rva)); i1 = list(md.disasm(bytes.fromhex('e9a600000090'), base + rva))
        ok = (orig.hex() == '0f84a5000000' and pre and pre[0].mnemonic == 'test' and pre[0].op_str == 'rdx, rdx'
              and i0.mnemonic == 'je' and int(i0.op_str, 16) == base + tgt and i1[0].mnemonic == 'jmp' and int(i1[0].op_str, 16) == base + tgt and i1[1].mnemonic == 'nop')
        check('Oodle-send patch %#x: test rdx,rdx; je %#x -> jmp same target + nop' % (rva, tgt), ok, orig.hex())
    lm = open(os.path.join(HERE, 'launch_mem.py'), encoding='utf-8').read()
    check('launch_mem.py carries both patch RVAs with original-byte check and E1_NO_OODLE_SEND guard',
          "(0x1bed8c0,'0f84a5000000','e9a600000090')" in lm and "(0x1c33960,'0f84a5000000','e9a600000090')" in lm and 'E1_NO_OODLE_SEND' in lm)

# ---------------------------------------------------------------- fabricated zone client
class ZClient:
    def __init__(self, port, conn_type):
        self.s = socket.create_connection(('127.0.0.1', port), timeout=8); self.buf = b''; self.ct = conn_type
    def send(self, segs, comp=0, fake_usize=None):
        b = bytearray(lb.build_bundle(segs, self.ct))
        if comp == 2:
            b[0x21] = 2
            struct.pack_into('<I', b, 0x24, fake_usize if fake_usize is not None else len(b) - lb.BUNDLE_HDR)
        self.s.sendall(bytes(b))
    def setup(self, actor):
        self.send([lb.build_segment(1, b'\0' * 4 + lb.fixed(str(actor), 36))])
    def recv_bundle(self):
        while True:
            if len(self.buf) >= lb.BUNDLE_HDR:
                n = struct.unpack_from('<I', self.buf, 0x18)[0]
                if len(self.buf) >= n:
                    b, self.buf = self.buf[:n], self.buf[n:]
                    h = lb.parse_bundle_header(b); return h, lb.split_segments(b[lb.BUNDLE_HDR:], h['count'])[0]
            d = self.s.recv(65536)
            if not d: raise EOFError
            self.buf += d
    def until(self, pred, limit=80):
        got = []
        for _ in range(limit):
            h, segs = self.recv_bundle()
            for sg in segs:
                got.append((h, sg))
                if pred(h, sg): return got
        return got

def ipc_op(sg):
    return struct.unpack_from('<H', sg['data'], 2)[0] if sg['type'] == 3 else None

def run_stack(tag, extra_argv):
    tmp = tempfile.mkdtemp(prefix='zonec-test-'); lp = free_port(); zp = free_port()
    ev = threading.Event(); box = {}
    argv = ['--lobby-port', str(lp), '--extra-ports', '', '--zone-port', str(zp), '--duration', '60', '--logdir', tmp, '--tag=' + tag] + extra_argv
    t = threading.Thread(target=lambda: box.setdefault('ret', zc.main(argv, ready=lambda sh, zs: (box.update(sh=sh, zs=zs), ev.set()))), daemon=True)
    t.start(); ev.wait(6); time.sleep(0.3)
    return box, t, lp, zp

def scenario_full():
    box, t, lp, zp = run_stack('-selftest-zone', ['--spawn-timeout', '0'])
    sh = box['sh']
    # lobby: handshake, LoginEx, ServiceLogin (character), GameLogin -> GameLoginReply
    c = Client(lp, (7201, 4, 'trim')); c.recv_bundle(); c.security_setup(); c.recv_bundle()
    c.send_ipc(5, login_ex()); c.recv_bundle()
    c.send_ipc(3, struct.pack('<QBBHIII', 8, 0, 0, 0, 0, 1, 0)); c.recv_bundle()
    slr = [c.ipc(c.recv_bundle()[1][0])[1] for _ in range(4)]
    e = slr[0][0x50:0x50 + 0x4a0]
    jtxt = lb.cstr(e[0x8c:0x8c + 0x400])
    check('lobby: first ServiceLoginReply carries the character (name, world 4033 巴哈姆特, ClientSelectData JSON), others empty',
          lb.cstr(e[0x2c:0x4c]) == 'Local Tester' and struct.unpack_from('<H', e, 0x18)[0] == 4033 and json.loads(jtxt)['classname'] == 'ClientSelectData' and '巴哈姆特' in jtxt
          and all(not any(p[0x50:0x50 + 0x4a0]) for p in slr[1:]))
    now = time.time(); ex = struct.unpack_from('<QQQ', slr[0], 0x10)
    check('lobby: expiry probe u64s are now+10/20/30 days', all(abs(ex[i] - now - d * 86400) < 120 for i, d in enumerate((10, 20, 30))), str(ex))
    c.send_ipc(4, struct.pack('<QQ', 11, 0x40000000000001) + bytes(16))
    op, p, _ = c.ipc(c.recv_bundle()[1][0])
    check('lobby: GameLogin -> GameLoginReply op 15 with zone 127.0.0.1:%d' % zp,
          op == 15 and len(p) == 160 and struct.unpack_from('<H', p, 0x5e)[0] == zp and lb.cstr(p[0x60:0x80]) == '127.0.0.1'
          and struct.unpack_from('<Q', p, 0)[0] == 11)
    actor = struct.unpack_from('<I', p, 8)[0]
    c.s.close()
    # zone
    z = ZClient(zp, 1); z.setup(actor)
    h1, s1 = z.recv_bundle(); h2, s2 = z.recv_bundle()
    check('zone Setup -> KeepAliveRequest (0x18) then Initialize (0x38, actor id) in conn-type-1 bundles',
          s1[0]['type'] == 7 and s1[0]['size'] == 0x18 and s2[0]['type'] == 2 and s2[0]['size'] == 0x38
          and struct.unpack_from('<I', s2[0]['data'])[0] == actor and h1['conn'] == 1 and h2['conn'] == 1)
    z.send([lb.build_segment(7, struct.pack('<II', 0x42, 7))])
    h, s = z.recv_bundle(); check('zone KeepAliveRequest echoed as type 8', s[0]['type'] == 8 and s[0]['data'][:4] == struct.pack('<I', 0x42))
    z.send([lb.build_segment(3, lb.build_ipc(0x123, bytes(120), 0), actor, actor)])      # stand-in InitRequest
    got = z.until(lambda h, sg: ipc_op(sg) == 916)
    ops = [ipc_op(sg) if sg['type'] == 3 else 'seg%d' % sg['type'] for h, sg in got]
    seq_ok = ops[:len(zc.CONTAINERS)] == [103] * len(zc.CONTAINERS) and ops[len(zc.CONTAINERS):] == [337, 483, 126, 474, 'seg2', 916]
    iz = [sg for h, sg in got if ipc_op(sg) == 916][0]['data'][16:]
    check('first zone IPC -> burst A: ContainerInfo x%d, PlayerStats, PlayerSetup, UpdateClassInfo, PrepareZoning, Initialize, InitZone' % len(zc.CONTAINERS),
          seq_ok and len(iz) == 112 and struct.unpack_from('<H', iz, 2)[0] == 130, str(ops[-7:]))
    sizes_ok = all(len(sg['data']) - 16 == zc.OPS[{103: 'ContainerInfo', 337: 'PlayerStats', 483: 'PlayerSetup', 126: 'UpdateClassInfo', 474: 'PrepareZoning', 916: 'InitZone'}[ipc_op(sg)]][1]
                   for h, sg in got if sg['type'] == 3)
    check('burst A payload sizes on the wire match OPS; IPC option 0 and source=target=actor',
          sizes_ok and all(struct.unpack_from('<H', sg['data'], 8)[0] == 0 and sg['src'] == actor == sg['dst'] for h, sg in got if sg['type'] == 3))
    # FinishLoading sent as the client's no-shrink Oodle fallback (comp=2, usize == raw body size)
    z.send([lb.build_segment(3, lb.build_ipc(133, bytes(72), 0), actor, actor)], comp=2)
    got = z.until(lambda h, sg: ipc_op(sg) == 159, 5)
    sp = [sg for h, sg in got if ipc_op(sg) == 159]
    check('comp=2 raw-fallback FinishLoading (op 133, 72 B) -> PlayerSpawn op 159, 664 B',
          sp and len(sp[0]['data']) - 16 == 664 and lb.cstr(sp[0]['data'][16 + 0x20 + 0x232:16 + 0x20 + 0x252]) == 'Local Tester')
    # chat on the same port
    ch = ZClient(zp, 2); ch.setup(actor)
    got = ch.until(lambda h, sg: sg['type'] == 3, 5)
    check('chat Setup (conn type 2) -> KeepAliveRequest, Initialize, chat LoginReply op 2 (8 B), conn type 2',
          [sg['type'] for h, sg in got] == [7, 2, 3] and ipc_op(got[-1][1]) == 2 and len(got[-1][1]['data']) == 24 and got[-1][0]['conn'] == 2)
    z.s.close(); ch.s.close(); time.sleep(0.3)
    sh.stop.set(); t.join(10)
    log = open(sh.log.path, encoding='utf-8').read()
    check('log has stage-C markers (LISTEN zone, SETUP, BURST-A done, raw fallback, BURST-B done)',
          'zone/chat' in log and 'SETUP conn_type=1' in log and 'BURST-A done' in log and 'raw fallback' in log and 'BURST-B done' in log)
    return [lp, zp]

def scenario_timeout_and_eager():
    box, t, lp, zp = run_stack('-selftest-zone2', ['--spawn-timeout', '1', '--eager', '--skip', 'ContainerInfo'])
    sh = box['sh']
    z = ZClient(zp, 1); z.setup(0x10000001)
    got = z.until(lambda h, sg: ipc_op(sg) == 916, 30)
    check('--eager: InitZone sent without any client IPC; --skip ContainerInfo honoured',
          any(ipc_op(sg) == 916 for h, sg in got) and not any(ipc_op(sg) == 103 for h, sg in got))
    z.send([lb.build_segment(3, b'\x99' * 40)], comp=2, fake_usize=500)            # genuinely compressed: undecodable
    t0 = time.time(); got = z.until(lambda h, sg: ipc_op(sg) == 159, 5)
    check('undecodable Oodle bundle -> PlayerSpawn after --spawn-timeout 1 s', any(ipc_op(sg) == 159 for h, sg in got) and time.time() - t0 < 4)
    z.send([lb.build_segment(3, lb.build_ipc(866, bytes(72), 0), 0x10000001, 0x10000001)])
    got = z.until(lambda h, sg: ipc_op(sg) == 159, 5)
    check('late FinishLoading after the timeout spawn -> PlayerSpawn sent once more', any(ipc_op(sg) == 159 for h, sg in got))
    z.s.close()
    z0 = ZClient(zp, 0); z0.setup(0x10000001)
    got = z0.until(lambda h, sg: sg['type'] == 2, 5)
    check('Setup with conn type 0 is handled as zone (KeepAlive + Initialize sent)', [sg['type'] for h, sg in got][:2] == [7, 2])
    z0.s.close(); time.sleep(0.3); sh.stop.set(); t.join(10)
    log = open(sh.log.path, encoding='utf-8').read()
    check('log names the timeout trigger, the undecodable bundle, the respawn and the unexpected conn type',
          'TIMEOUT 1.0s' in log and 'cannot decode' in log and 'RESPAWN' in log and 'UNEXPECTED, treated as zone' in log)
    return [lp, zp]

def args_guard():
    for bad in (['--zone-port', '17431'], ['--zone-port', '54994']):
        try:
            zc.zone_args(bad); check('zone port %s rejected' % bad[1], False)
        except SystemExit:
            check('zone port %s rejected' % bad[1], True)
    za, rest = zc.zone_args(['--opcode', 'InitResponse=632', '--world-id', '63'])
    check('--opcode NAME=N parsed; lobby args passed through', za.opcode == {'InitResponse': 632} and rest == ['--world-id', '63'])
    za, _ = zc.zone_args(['--bridge', '54996'])
    check('E12 bridge mode always sends the quest/daily load gate (e12-a3..a7 MEASURED)',
          {'quests', 'daily'} <= za.e3_load and za.load_gate_added == ['daily', 'quests'])
    za, _ = zc.zone_args(['--bridge', '54996', '--e3-load', 'all'])
    check('E12 load gate: nothing added when --e3-load already has it', za.load_gate_added == [] and za.e3_load == set(e3.LOAD_ITEMS))
    za, _ = zc.zone_args([])
    check('E12 load gate: experiments without the bridge stay off by default', za.e3_load == set() and za.load_gate_added == [])

def client_replies():
    """E12 item 4: --client-replies answers 677/386/580/510/646/479 with the travel_packets builders; unknown opcodes are logged once."""
    import types, struct as st
    import travel_packets as tp
    def conn(on):
        sent, log = [], []
        c = types.SimpleNamespace(a=types.SimpleNamespace(client_replies=on, territory=140), stage='spawned', zs=types.SimpleNamespace(),
                                  L=log.append, ipc=lambda name, payload, opcode=None, src=None: sent.append((opcode, len(payload), payload)))
        return c, sent, log
    c, sent, log = conn('on')
    req677 = st.pack('<QHBBB', 0, 0, 1, 7, 0) + bytes(3)
    for op, p in ((677, req677), (386, bytes([0, 9]) + bytes(6)), (580, bytes(8)), (510, bytes(8)), (646, bytes(8)), (479, bytes(16))):
        zc.ZoneConn.client_reply(c, op, p)
    got = [(o, n) for o, n, _ in sent]
    check('E12 client replies: 509/1136, 471/968, 376/448, 646/216, 119/80, 614/8 (Map 20 for 140)',
          got == [(509, 1136), (471, 968), (376, 448), (646, 216), (119, 80), (614, 8)] and sent[0][2][0xc] == 1 and sent[0][2][0xd] == 7
          and sent[1][2][0x3c2] == 9 and st.unpack_from('<I', sent[5][2], 4)[0] == 20, str(got))
    c, sent, log = conn('off')
    for op in (677, 9999, 9999, 911):
        zc.ZoneConn.client_reply(c, op, bytes(8))
    check('E12 replies off: nothing sent; 677 and 9999 logged once each, handled 911 not logged',
          sent == [] and sum('UNHANDLED client op=9999' in l for l in log) == 1 and sum('op=677' in l for l in log) == 1 and not any('op=911' in l for l in log), str(log))

if __name__ == '__main__':
    sizes(); lobby_layouts(); exe_patch(); args_guard(); client_replies()
    ports = scenario_full() + scenario_timeout_and_eager()
    check('all stage-C listening sockets released', ports_free(ports))
    n = sum(ok for _, ok in R)
    print('\nRESULT %d/%d passed' % (n, len(R)))
    sys.exit(0 if n == len(R) else 1)
