# Self-test for stage E3 (e3_exp.py + zone_c.py hooks + launch_mem.py E3.0 patches + capture_window.py PNG writer).
# Engineering check only: builders against exe-recorded sizes / measured offsets / Kawari sample packets, sheet rows,
# patch bytes, and a loopback scripted run of every experiment flag against a fabricated client. It does NOT prove the
# TC client accepts any packet.   ..\original-client-study\venv\Scripts\python.exe -B test_e3.py
import json, os, struct, sys, tempfile, threading, time, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lobby_b as lb
import zone_c as zc
import e3_exp as e3
from test_lobby_b import free_port, ports_free
from test_zone_c import ZClient, ipc_op, run_stack, check, R, OPJ, EXE, ROOT
import capture_window as cw

KAW = os.path.join(ROOT, 'work', 'original-client-study', 'web', 'kawari_d6b7f9b', 'resources', 'data', 'tests', 'zone')
REC = {e['opcode']: e for e in OPJ['server_zone']}
SLOTS = {'NpcSpawn': 272, 'DeleteActor': 274, 'ActorCast': 281, 'Effect': 231, 'AoeEffect8': 234, 'AoeEffect16': 235, 'AoeEffect24': 236,
         'AoeEffect32': 237, 'UpdateHpMpTp': 230, 'ActorControl': 227, 'ActorControlTarget': 229, 'PingReply': 5, 'QuestActiveList': 362,
         'QuestCompleteList': 364, 'DailyQuests': 522, 'DailyQuestRepeatFlags': 524, 'PartyList': 283, 'UpdateHate': 286, 'UpdateHater': 287}

# ---------------------------------------------------------------- static
def static():
    bad = []
    for name, (op, size, *_r) in e3.E3_OPS.items():
        e = REC.get(op)
        if e is None or e['vtable_slot'] != SLOTS[name] or (e.get('recorded_payload_size') not in (None, size)) or (e['obfuscated'] != (op in zc.SCRAMBLED)):
            bad.append((name, op, e and (e['vtable_slot'], e.get('recorded_payload_size'), e['obfuscated'])))
    check('E3 opcodes: present in the TC dispatcher at the expected handler slot, recorded size (if any) equal, scrambled flag consistent', not bad, str(bad))
    check('E3 packets are merged into zone_c.OPS', all(zc.OPS[k][:2] == v[:2] for k, v in e3.E3_OPS.items()))
    pos = (-140.0, -3.0, -160.0)
    built = {'NpcSpawn': e3.p_npc_spawn(0x40000001, 1, 2, 5, pos, 0, 'x', 10, 1), 'DeleteActor': e3.p_delete_actor(1, 0x40000001),
             'ActorCast': e3.p_actor_cast(142, 2.5, 1, 0, pos), 'Effect': e3.p_effect(1, 142, 1, [e3.effect_damage(1)]),
             'UpdateHpMpTp': e3.p_update_hp(1), 'ActorControl': e3.p_actor_control(2, 2), 'ActorControlTarget': e3.p_act(50),
             'PingReply': e3.p_ping_reply(5), 'PartyList': e3.p_party_list([]), 'UpdateHate': e3.p_hate_list([], 72, 8),
             'UpdateHater': e3.p_hate_list([], 264, 32)}
    for n in (8, 16, 24, 32):
        built['AoeEffect%d' % n] = e3.p_aoe_effect(n, 1, 7, 1, [(1, [e3.effect_damage(1)])])
    check('every E3 builder length equals its size (AoE: 56 + 72 n = recorded 632/1208/1784/2360)',
          all(len(v) == e3.E3_OPS[k][1] for k, v in built.items()) and [e3.aoe_size(n) for n in (8, 16, 24, 32)] == [632, 1208, 1784, 2360],
          str({k: len(v) for k, v in built.items()}))
    check('ActorControlSelf builder is 32 B (= recorded 522)', len(e3.p_acs(16, 57, 0, 250)) == 32 == REC[522]['recorded_payload_size'])
    # NpcSpawn against Kawari's captured sample (tiny mandragora) read at our offsets, and against the measured handler reads
    tm = open(os.path.join(KAW, 'server', 'tiny_mandragora.bin'), 'rb').read()
    ok = (len(tm) == 656 and struct.unpack_from('<II', tm, 0x40) == (118, 405) and struct.unpack_from('<H', tm, 0x70)[0] == 297
          and tm[0x7e] == 18 and tm[0x81] == 2 and tm[0x82] == 5 and tm[0x85] == 4 and tm[0x86] == 5 and struct.unpack_from('<II', tm, 0x5c) == (91, 91))
    check('NpcSpawn offsets read Kawari tiny_mandragora sample correctly (base 118, name 405, model 297, idx 18, kind 2/5, battalion 4, lv 5, hp 91)', ok)
    ns = e3.p_npc_spawn(0x40000009, 7, 2, 9, pos, 0, '阿莉塞', 110, 1, class_job=1, owner=0x10000001, battalion=0)
    check('NpcSpawn builder: spawn idx @0x7e, kind @0x81, subkind @0x82, owner @0x54 (MEASURED 0xa714a4/0xa714bc), name @0x242 UTF-8',
          ns[0x7e] == 7 and ns[0x81] == 2 and ns[0x82] == 9 and struct.unpack_from('<I', ns, 0x54)[0] == 0x10000001
          and lb.cstr(ns[0x242:0x262]) == '阿莉塞' and struct.unpack_from('<fff', ns, 0x200) == struct.unpack('<fff', struct.pack('<fff', *pos)))
    for bad_idx in (0, 256):
        try:
            e3.p_npc_spawn(1, bad_idx, 2, 5, pos, 0, 'x', 1, 1); check('NpcSpawn refuses spawn index %d' % bad_idx, False)
        except ValueError:
            check('NpcSpawn refuses spawn index %d' % bad_idx, True)
    # Effect against Kawari's ActionResult sample: TC 120 = Kawari 124 minus the 4-byte trailing pad
    ar = open(os.path.join(KAW, 'server', 'action_result.bin'), 'rb').read()
    ok = (len(ar) == 124 and not any(ar[120:]) and struct.unpack_from('<Q', ar, 0)[0] == 0x40070E42 and struct.unpack_from('<I', ar, 8)[0] == 31
          and struct.unpack_from('<H', ar, 0x1c)[0] == 31 and ar[0x1f] == 1 and ar[0x20] == 0 and ar[0x21] == 1 and ar[0x2a] == 3 and struct.unpack_from('<H', ar, 0x30)[0] == 22
          and struct.unpack_from('<Q', ar, 0x70)[0] == 0x40070E42)
    check('Effect offsets read Kawari action_result sample (target, action 31 @8/@0x1c, kind 1 @0x1f (Kawari "flag"), flags 0 @0x20, count @0x21, damage 22 @0x30, target @0x70; bytes 120..123 zero)', ok)
    ef = e3.p_effect(0x40000001, 142, 77, [e3.effect_damage(30)], 0.0, src_seq=9, flags=1)
    check('Effect builder: action @8, global seq @0xc, src seq @0x18, anim @0x1c, kind 1 @0x1f, count @0x21, damage 30 @0x30, target @0x70 (upper half 0)',
          struct.unpack_from('<QII', ef, 0) == (0x40000001, 142, 77) and struct.unpack_from('<H', ef, 0x18)[0] == 9 and struct.unpack_from('<H', ef, 0x1c)[0] == 142
          and ef[0x1f] == 1 and ef[0x21] == 1 and ef[0x2a] == 3 and struct.unpack_from('<H', ef, 0x30)[0] == 30 and struct.unpack_from('<Q', ef, 0x70)[0] == 0x40000001)
    ao = e3.p_aoe_effect(8, 5, 7, 1, [(5, [e3.effect_damage(4)]), (6, [e3.effect_damage(5)])])
    check('AoeEffect8 builder: target ids at +0x230 (MEASURED), second target effects at +0x6a', struct.unpack_from('<QQ', ao, 0x230) == (5, 6) and ao[0x6a] == 3)
    ac = e3.p_actor_cast(142, 2.5, 0x40000001, 0.0, pos)
    check('ActorCast builder: u16 action @0, type @2, action @4, f32 cast @8, target @0xc, interruptible @0x12, pos u16 @0x18',
          struct.unpack_from('<HBBIfI', ac, 0) == (142, 1, 0, 142, 2.5, 0x40000001) and ac[0x12] == 1 and struct.unpack_from('<H', ac, 0x18)[0] == e3.f2u16(pos[0]))
    acs = e3.p_acs(700, 1, 2, 3, 4, 5, 6)
    check('ActorControlSelf builder: cat @0, p1..p6 @4..@0x18 (p5 @0x14 read at 0x17c2292)', struct.unpack_from('<H', acs, 0)[0] == 700 and struct.unpack_from('<6I', acs, 4) == (1, 2, 3, 4, 5, 6))
    check('ActorControlTarget builder: target u64 @0x18', struct.unpack_from('<Q', e3.p_act(50, target=0x40000002), 0x18)[0] == 0x40000002)
    pl = e3.p_party_list([dict(name='Local Tester', content_id=0x40000000000001, actor_id=0x10000001, hp=100, hp_max=100, class_job=7, level=1, zone=130),
                          dict(name='阿爾菲諾', actor_id=0x40000002, hp=90, hp_max=90, class_job=6, level=2, zone=130)])
    check('PartyList builder: entry stride 456, content id @0x30, entity @0x38, pet id @0x3c INVALID (E7), class @0x55, level @0x57, count @0xE51, leader @0xE50',
          struct.unpack_from('<QII', pl, 0x30) == (0x40000000000001, 0x10000001, e3.INVALID) and struct.unpack_from('<I', pl, 456 + 0x38)[0] == 0x40000002
          and pl[456 + 0x55] == 6 and pl[456 + 0x57] == 2 and pl[0xE51] == 2 and pl[0xE50] == 0 and lb.cstr(pl[456:456 + 32]) == '阿爾菲諾')
    pm2 = e3.p_party_list([dict(name='a', actor_id=0x40000003, hp=1, hp_max=2, mp=9800, mp_max=10000, class_job=6, level=13)])
    check('PartyList builder (E7): mp @0x4c and max mp @0x4e are separate', struct.unpack_from('<HH', pm2, 0x4c) == (9800, 10000))
    pm3 = e3.p_party_list([dict(name='a', actor_id=1, hp=1, hp_max=1, class_job=6, level=1), dict(name='b', actor_id=2, hp=1, hp_max=1, class_job=3, level=1,
                                                                                                statuses=[(1191, 0, 20.0, 2)])])
    check('PartyList builder (E7): member statuses @0x5c (12 B each)', struct.unpack_from('<HHfI', pm3, 456 + 0x5c) == (1191, 0, 20.0, 2) and pm3[0x5c:0x5c + 12] == bytes(12))
    hl = e3.p_hate_list([(0x40000001, 100)], 264, 32)
    check('UpdateHater builder: count @0, id @4, percent @8', hl[0] == 1 and struct.unpack_from('<IB', hl, 4) == (0x40000001, 100))
    # client decoders against the live log samples and Kawari's ActionRequest sample
    mv = e3.decode_position(911, bytes.fromhex('000049b806000000144e10c3b0e949c0731123c338000000'))
    pg = e3.decode_position(316, bytes.fromhex('4fd0e3080000000000000000144e10c3b0e949c05c0f23c3000049b800000000'))
    check('decode 911 / 316 live samples: position near the Ul\'dah aetheryte spawn (-144.3, -3.15, -163)',
          all(abs(a - b) < 0.5 for a, b in zip(mv['pos'], (-144.305, -3.155, -163.06))) and abs(pg['pos'][0] + 144.305) < 0.01 and pg['ts'] == 0x08e3d04f)
    rq = e3.decode_action(473, open(os.path.join(KAW, 'client', 'action_request.bin'), 'rb').read())
    check('decode ActionRequest 473 with Kawari sample: action 0x1f, seq 2, target 0x400097d0',
          rq['action'] == 0x1f and rq['seq'] == 2 and rq['target'] & 0xFFFFFFFF == 0x400097d0 and rq['type'] == 1)
    check('client action opcodes 473/117 (32 B) and 115 (40 B) are send sites in the exe table',
          {(c['opcode'], c['payload_size']) for c in OPJ['client_zone'] if c['opcode'] in (473, 117, 115)} >= {(473, 32), (117, 32), (115, 40)})

def sheets():
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'job_audit'))
    try:
        from build_job_trials import TABLES, read_sheet
    except Exception as ex:
        check('sheet reader available', False, repr(ex)); return
    M = e3.MONSTER
    base = read_sheet(TABLES, 'BNpcBase', row_ids={M['bnpc_base']}).rows[M['bnpc_base']]
    name = read_sheet(TABLES, 'BNpcName', row_ids={M['bnpc_name']}).rows[M['bnpc_name']]['Column0']
    check('monster: BNpcName %d displayed name verbatim from TC sheet = %r; BNpcBase %d ModelChara = %d' % (M['bnpc_name'], M['name'], M['bnpc_base'], M['model_chara']),
          name == M['name'] and base['Column3'] == M['model_chara'], 'sheet name=%r model=%r' % (name, base['Column3']))
    fh = open(os.path.join(ROOT, 'tools', 'engine_route', 'prepare_field_hunts.py'), encoding='utf-8').read()
    check('monster binding is the existing Western Thanalan resident (prepare_field_hunts RESIDENTS[140] = 351/262)', '140:(351,262,' in fh)
    names = read_sheet(TABLES, 'BNpcName', row_ids={a['bnpc_name'] for a in e3.ALLIES}).rows
    check('ally labels verbatim from TC BNpcName rows %s' % [a['bnpc_name'] for a in e3.ALLIES], all(names[a['bnpc_name']]['Column0'] == a['name'] for a in e3.ALLIES))
    act = read_sheet(TABLES, 'Action', row_ids={142, 7}).rows
    B = e3.BLIZZARD
    check('Action 142 = %s (THM ClassJob %d, cast %d x100ms, CooldownGroup %d); Action 7 = 攻擊' % (B['name'], B['class_job'], B['cast_100ms'], B['cooldown_group']),
          act[142]['Column0'] == B['name'] and act[142]['Column36'] == B['class_job'] and act[142]['Column37'] == B['cast_100ms']
          and act[142]['Column27'] == B['cooldown_group'] and act[7]['Column0'] == '攻擊')

def exe_checks():
    try:
        import pefile, capstone
    except ImportError:
        check('exe checks need the study venv', False); return
    raw = open(EXE, 'rb').read(); pe = pefile.PE(data=raw, fast_load=True); base = pe.OPTIONAL_HEADER.ImageBase
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    def ins(rva, n=1):
        o = pe.get_offset_from_rva(rva); return list(md.disasm(raw[o:o + 16 * n], base + rva))[:n]
    def at(rva, n):
        o = pe.get_offset_from_rva(rva); return raw[o:o + n]
    i = ins(0xa714a4)[0]; j = ins(0xa714bc)[0]
    check('NpcSpawn handler reads subkind [payload+0x82] and spawn index [payload+0x7e]',
          'byte ptr [rbx + 0x82], 2' in i.op_str and 'byte ptr [rbx + 0x7e]' in j.op_str, '%s / %s' % (i.op_str, j.op_str))
    i = ins(0xa7167a)[0]
    check('DeleteActor handler reads u8 spawn index at [payload+0]', i.mnemonic == 'movzx' and 'byte ptr [rdx]' in i.op_str)
    acs = json.load(open(os.path.join(ROOT, 'work', 'original-client-study', 'e3_acs_live.json')))
    need = ['2', '4', '6', '14', '15', '16', '200', '257', '276', '521', '608', '700']
    check('ActorControl categories used by E3 exist in the TC category switch (0xa811a4)', all(k in acs for k in need), str([k for k in need if k not in acs]))
    lm = open(os.path.join(HERE, 'launch_mem.py'), encoding='utf-8').read()
    for rva, orig, new, want in ((0x4ad3c1, '7429', '6690', ('je', 'nop')), (0x4ad3c3, '440fb68719130000', '41b8010000006690', ('movzx', 'mov')),
                                 (0x4ad823, 'e924030000', 'e92f000000', ('jmp', 'jmp'))):
        o_i = ins(rva)[0]; n_i = list(md.disasm(bytes.fromhex(new), base + rva))[0]
        ok = at(rva, len(orig) // 2).hex() == orig and o_i.mnemonic == want[0] and n_i.mnemonic == want[1] and ("(0x%x,'%s','%s')" % (rva, orig, new)) in lm
        extra = ''
        if rva == 0x4ad823:
            ok = ok and int(o_i.op_str, 16) == base + 0x4adb4c and int(n_i.op_str, 16) == base + 0x4ad857 and ins(0x4ad857)[0].op_str.endswith('[rdi + 0x1179]')
            extra = ' (0x4adb4c -> 0x4ad857 login-with-selected)'
        if rva == 0x4ad3c3:
            ok = ok and n_i.op_str == 'r8d, 1'
        check('E3.0 patch %#x: %s -> %s, original bytes in exe copy, recorded in launch_mem.py%s' % (rva, o_i.mnemonic, n_i.mnemonic, extra), ok)
    # auto-Yes stub replacing 0x4b8080 (login confirm dialog, Lobby row 25)
    import re as _re
    yes = bytes.fromhex(_re.search(r"AUTO_YES='([0-9a-f]+)'", lm).group(1)); yo = bytes.fromhex(_re.search(r"AUTO_YES_ORIG='([0-9a-f]+)'", lm).group(1))
    st = list(md.disasm(yes, base + 0x4b8080))
    vt = struct.unpack_from('<Q', raw, pe.get_offset_from_rva(0x202ecf8))[0] - base
    ctor = ins(0x4a69d4, 3)
    kind3 = struct.unpack_from('<i', raw, pe.get_offset_from_rva(0x4bec98 + 2 * 4))[0]
    callers = [i for i in ins(0x4af93b, 3) if i.mnemonic == 'call'] + [i for i in ins(0x4bd5a8, 1)]
    check('E3.0 auto-Yes stub at 0x4b8080: original bytes match the exe copy, stub decodes to ReceiveEvent(agent, ret, {Int 0}, 1, kind 3) and ends in ret',
          at(0x4b8080, len(yo)) == yo and len(yes) == len(yo) and sum(i.size for i in st) == len(yes)
          and [i.mnemonic for i in st][-4:] == ['call', 'add', 'pop', 'ret'] and st[-4].op_str == 'qword ptr [rax]'
          and any(i.op_str == 'qword ptr [rsp + 0x20], 3' for i in st) and any(i.op_str == 'byte ptr [rsp + 0x30], 3' for i in st)
          and "(0x4b8080,AUTO_YES_ORIG,AUTO_YES)" in lm)
    check('E3.0 auto-Yes evidence: agent vtable 0x202ecf8 slot 0 = ReceiveEvent 0x4bb6f0 (stored by ctor at 0x4a69d4), kind 3 -> 0x4bd5d1, 0x4b8080 called only from 0x4af941/0x4bd5a8',
          vt == 0x4bb6f0 and ctor[0].mnemonic == 'lea' and ctor[2].op_str == 'qword ptr [rcx], rax' and kind3 == 0x4bd5d1 - 0
          and all(int(i.op_str, 16) == base + 0x4b8080 for i in callers) and len(callers) == 2, '%#x %#x' % (vt, kind3))
    check('E3.0 patches are default off (E3_AUTO_START / E3_AUTO_CHARA default 0)', "get('E3_AUTO_START','0')=='1'" in lm and "get('E3_AUTO_CHARA','0')=='1'" in lm)

def png():
    tmp = tempfile.mkdtemp(prefix='e3png-'); p = os.path.join(tmp, 'x.png')
    W, H = 3, 2; px = bytes([10, 20, 30, 255] * (W * H))
    cw.write_png(p, W, H, px); b = open(p, 'rb').read()
    W2, H2 = struct.unpack('>II', b[16:24]); data = zlib.decompress(b[41:41 + struct.unpack('>I', b[33:37])[0]])
    check('capture_window PNG writer: signature, size, BGRA->RGB rows', b[:8] == b'\x89PNG\r\n\x1a\n' and (W2, H2) == (3, 2) and data[:4] == bytes([0, 30, 20, 10]) and len(data) == H * (1 + 3 * W))
    check('capture_window finds no window for a dead pid without raising', cw.find_window(pid=0x7ffffff0) == (None, None))

# ---------------------------------------------------------------- loopback
def spawned(tag, extra):
    box, t, lp, zp = run_stack(tag, ['--spawn-timeout', '0'] + extra)
    actor = box['sh'].args.dummy_actor_id
    z = ZClient(zp, 1); z.setup(actor); z.recv_bundle(); z.recv_bundle()
    z.send([lb.build_segment(3, lb.build_ipc(632, bytes(120), 0), actor, actor)])
    pre = z.until(lambda h, sg: ipc_op(sg) == 916)
    z.send([lb.build_segment(3, lb.build_ipc(866, bytes(72), 0), actor, actor)])
    pre += z.until(lambda h, sg: ipc_op(sg) == 159, 20)
    return box, t, z, actor, [lp, zp], pre

def cipc(z, actor, op, payload):
    z.send([lb.build_segment(3, lb.build_ipc(op, payload, 0), actor, actor)])

def collect(z, seconds):
    z.s.settimeout(0.2); got = []; t0 = time.time()
    while time.time() - t0 < seconds:
        try:
            h, segs = z.recv_bundle(); got += [sg for sg in segs if sg['type'] == 3]
        except (socket_timeout(), EOFError):
            pass
    z.s.settimeout(8)
    return got

def socket_timeout():
    import socket; return socket.timeout

def P(sg): return sg['data'][16:]

def finish(box, t, z, ports, label):
    z.s.close(); time.sleep(0.4); box['sh'].stop.set(); t.join(10)
    log = open(box['sh'].log.path, encoding='utf-8').read()
    check('%s: E3 threads all stopped at close, no handler/thread errors' % label,
          'threads still alive: none' in log and 'THREAD ERROR' not in log and 'HANDLER ERROR' not in log
          and not [th for th in threading.enumerate() if th.name.startswith('e3')])
    return ports, log

def sc_load():
    box, t, z, actor, ports, pre = spawned('-e3load', ['--e3-load', 'all'])
    ops = [ipc_op(sg) for h, sg in pre]
    i = ops.index(916)
    check('E3.6 --e3-load all: after InitZone 398, 503, 682, 698 then ActorControlSelf 521/608, all before PlayerSpawn',
          ops[i + 1:i + 7] == [398, 503, 682, 698, 522, 522] and ops[-1] == 159, str(ops[i:]))
    cipc(z, actor, 316, bytes.fromhex('4fd0e3080000000000000000144e10c3b0e949c05c0f23c3000049b800000000'))
    cipc(z, actor, 119, struct.pack('<HxxI', 0xC9, 0x81) + bytes(24))
    got = collect(z, 1.0)
    pong = [sg for sg in got if ipc_op(sg) == 499]; zi = [sg for sg in got if ipc_op(sg) == 522 and struct.unpack_from('<H', P(sg), 0)[0] == 200]
    check('ping 316 -> PingReply 499 echoing the ms timestamp, interval 333', pong and struct.unpack_from('<II', P(pong[0]), 0) == (0x08e3d04f, 333))
    check('ClientTrigger 0xC9 -> ActorControlSelf ZoneIn (200)', bool(zi))
    ports, log = finish(box, t, z, ports, 'load')
    check('LOADWAIT logged with the active load flags', 'LOADWAIT' in log and "'daily'" in log)
    return ports

def sc_move():
    box, t, z, actor, ports, pre = spawned('-e3move', ['--e3-move'])
    cipc(z, actor, 911, bytes.fromhex('000049b806000000144e10c3b0e949c0731123c338000000'))
    collect(z, 0.4)
    ports, log = finish(box, t, z, ports, 'move')
    check('E3.1 --e3-move: 911 decoded and logged as POS move', 'POS move x=-144.305' in log)
    return ports

def sc_monster():
    box, t, z, actor, ports, pre = spawned('-e3mon', ['--e3-monster', '--e3-script', '0:spawn,2:despawn', '--e3-scale', '0.1'])
    got = collect(z, 0.6)
    sp = [sg for sg in got if ipc_op(sg) == 198]; de = [sg for sg in got if ipc_op(sg) == 706]
    ok = (len(sp) == 1 and len(de) == 1 and sp[0]['src'] == 0x40000001 and sp[0]['dst'] == actor and len(P(sp[0])) == 656
          and P(sp[0])[0x7e] == 1 and P(sp[0])[0x82] == 5 and struct.unpack_from('<II', P(sp[0]), 0x40) == (351, 262)
          and lb.cstr(P(sp[0])[0x242:0x262]) == '星點栗鼠' and de[0]['src'] == 0x40000001 and P(de[0])[0] == 1)
    check('E3.2 script spawn/despawn: NpcSpawn 198 (src = NPC 0x40000001, idx 1, enemy subkind 5, 351/262 星點栗鼠) then DeleteActor 706', ok)
    finish(box, t, z, ports, 'monster')
    return ports

def sc_party():
    box, t, z, actor, ports, pre = spawned('-e3party', ['--e3-allies', '--e3-party', 'both', '--e3-script', '0:recruit,3:disband', '--e3-scale', '0.1'])
    got = collect(z, 0.8)
    sp = [sg for sg in got if ipc_op(sg) == 198]; acs = [P(sg) for sg in got if ipc_op(sg) == 522]
    pl = [P(sg) for sg in got if ipc_op(sg) == 136]; de = [sg for sg in got if ipc_op(sg) == 706]
    c276 = [struct.unpack_from('<Hxx6I', a, 0)[:4] for a in acs if struct.unpack_from('<H', a, 0)[0] == 276]
    c257 = [struct.unpack_from('<H', a, 0) + struct.unpack_from('<6I', a, 4) for a in acs if struct.unpack_from('<H', a, 0)[0] == 257]
    check('E3.3 recruit: 2 NpcSpawn (subkind 9, owner = player, src = each NPC), ActorControlSelf 276 slot 0/1 HasHelpers 1, 257 mode 2 with NPC ids',
          len(sp) == 2 and all(P(s)[0x82] == 9 and struct.unpack_from('<I', P(s), 0x54)[0] == actor and s['src'] not in (actor, 0) and struct.unpack_from('<I', P(s), 0x10)[0] == e3.INVALID for s in sp) and sp[0]['src'] != sp[1]['src']
          and (276, 0, 1, 1) in c276 and (276, 1, 1, 1) in c276 and any(c[1] == actor and c[3] == sp[0]['src'] and c[4] == 1 and c[5] == 2 for c in c257), str(c276))
    check('E3.3 PartyList on recruit has 3 members (player + 2), on disband 0', len(pl) == 2 and pl[0][0xE51] == 3 and pl[1][0xE51] == 0)
    check('E3.3 disband: helpers cleared (276 p2=0) and both allies deleted', (276, 0, 0, 0) in c276 and len(de) == 2 and {d['src'] for d in de} == {s['src'] for s in sp})
    finish(box, t, z, ports, 'party')
    return ports

def sc_fight():
    box, t, z, actor, ports, pre = spawned('-e3fight', ['--e3-monster', '--e3-allies', '--e3-combat', '--e3-hate', '--e3-move',
                                                       '--e3-script', '0:recruit,0.5:fight', '--e3-scale', '0.05'])
    got = collect(z, 2.5)
    mon = [sg for sg in got if ipc_op(sg) == 198 and P(sg)[0x82] == 5][0]['src']
    allies = {sg['src'] for sg in got if ipc_op(sg) == 198 and P(sg)[0x82] == 9}
    casts = [sg for sg in got if ipc_op(sg) == 166]; effs = [sg for sg in got if ipc_op(sg) == 872]
    pc = [c for c in casts if c['src'] == actor]; nc = [c for c in casts if c['src'] in allies]
    check('E3.4 player ActorCast (src = player, Blizzard 142, target = monster) and an NPC ActorCast (src = ally)',
          pc and struct.unpack_from('<H', P(pc[0]), 0)[0] == 142 and struct.unpack_from('<I', P(pc[0]), 0xc)[0] == mon and nc)
    pe = [e for e in effs if e['src'] == actor]; ae = [e for e in effs if e['src'] in allies]
    check('E3.4 Effect from player (seq 0 = server initiated, action 142, damage 30) and from allies',
          pe and struct.unpack_from('<IH', P(pe[0]), 8)[0] == 142 and struct.unpack_from('<H', P(pe[0]), 0x18)[0] == 0 and struct.unpack_from('<H', P(pe[0]), 0x30)[0] == 30 and ae)
    rc = [P(sg) for sg in got if ipc_op(sg) == 522 and struct.unpack_from('<H', P(sg), 0)[0] == 16]
    check('E3.4 GCD display: ActorControlSelf 16 group %d total 250' % e3.GCD_RECAST_INDEX, rc and struct.unpack_from('<III', rc[0], 4) == (e3.GCD_RECAST_INDEX, 0, 250))
    seq = [(ipc_op(sg), sg['src']) for sg in got if ipc_op(sg) in (166, 872) or (ipc_op(sg) == 522 and struct.unpack_from('<H', P(sg), 0)[0] == 16)]
    i_c = seq.index((166, actor)); i_r = seq.index((522, actor)); i_e = seq.index((872, actor))
    check('E3.4 GCD sweep starts with the cast: ActorControlSelf 16 after the player ActorCast and before its Effect', i_c < i_r < i_e, str(seq[:6]))
    hp = [struct.unpack_from('<I', P(sg), 0)[0] for sg in got if ipc_op(sg) == 589 and sg['src'] == mon]
    check('E3.4 monster HP updates (src = monster) decrease to 0', hp and hp == sorted(hp, reverse=True) and hp[-1] == 0, str(hp))
    dc = [struct.unpack_from('<HxxI', P(sg), 0) for sg in got if ipc_op(sg) == 921 and sg['src'] == mon]
    check('E3.4 death: ActorControl 6 (killer), 14, 2 (p1 = 2) from the monster, then DeleteActor', [c[0] for c in dc] == [6, 14, 2] and dc[2][1] == 2
          and any(ipc_op(sg) == 706 and sg['src'] == mon for sg in got))
    check('E3.4 --e3-hate: ActorControl 4 on/off from the player, UpdateHater/UpdateHate sent',
          [struct.unpack_from('<HxxI', P(sg), 0) for sg in got if ipc_op(sg) == 921 and sg['src'] == actor] == [(4, 1), (4, 0)]
          and sum(ipc_op(sg) == 984 for sg in got) == 2 and sum(ipc_op(sg) == 801 for sg in got) == 2)
    scr = [sg for sg in got if ipc_op(sg) in zc.SCRAMBLED]
    check('scrambled-set packets (198/166/872/921) only after InitZone, sent plain (mode 0)', scr and all(sg['data'][0] == 0x14 for sg in scr))
    finish(box, t, z, ports, 'fight')
    return ports

def sc_actions():
    out = []
    box, t, z, actor, ports, pre = spawned('-e3rej', ['--e3-actions', 'reject'])
    req = struct.pack('<BBxxIHHHxxQII', 0, 1, 142, 5, 0, 0, 0x40000001, 0, 0)
    cipc(z, actor, 473, req)
    got = collect(z, 0.5)
    rj = [P(sg) for sg in got if ipc_op(sg) == 522 and struct.unpack_from('<H', P(sg), 0)[0] == 700]
    check('E3.5 reject: ActionRequest 473 seq 5 -> ActorControlSelf 700 (type 1, action 142, p6 = 5)', rj and struct.unpack_from('<6I', rj[0], 4) == (0, 1, 142, 0, 0, 5))
    out += finish(box, t, z, ports, 'reject')[0]
    box, t, z, actor, ports, pre = spawned('-e3hon', ['--e3-actions', 'honour', '--e3-monster', '--e3-script', '0:spawn', '--e3-scale', '0.05'])
    collect(z, 0.3)
    cipc(z, actor, 473, struct.pack('<BBxxIHHHxxQII', 0, 1, 7, 6, 0, 0, 0x40000001, 0, 0))
    got = collect(z, 0.6)
    ef = [sg for sg in got if ipc_op(sg) == 872]
    check('E3.5 honour: ActionRequest 473 seq 6 (action 7 on the monster) -> Effect echoing seq 6 at +0x18, monster HP update',
          ef and struct.unpack_from('<H', P(ef[0]), 0x18)[0] == 6 and struct.unpack_from('<Q', P(ef[0]), 0)[0] == 0x40000001 and any(ipc_op(sg) == 589 for sg in got))
    out += finish(box, t, z, ports, 'honour')[0]
    return out

def sc_control():
    tmp = tempfile.mkdtemp(prefix='e3ctl-'); ctl = os.path.join(tmp, 'ctl.txt'); open(ctl, 'w').write('spawn\n')   # stale line: ignored
    old = e3._PROC_T0 - 30; os.utime(ctl, (old, old))     # E18: 'stale' = last written before the server process started
    box, t, z, actor, ports, pre = spawned('-e3ctl', ['--e3-monster', '--e3-control', ctl])
    time.sleep(0.7); first = collect(z, 0.3)
    open(ctl, 'a').write('spawn\n'); got = collect(z, 1.2)
    check('control file: lines of a file written before the server started are skipped, a new "spawn" line spawns the monster',
          not any(ipc_op(sg) == 198 for sg in first) and sum(ipc_op(sg) == 198 for sg in got) == 1)
    out = finish(box, t, z, ports, 'control')[0]
    # E18 (e16-a4): a line written after the server started but before PlayerSpawn is NOT lost
    ctl2 = os.path.join(tmp, 'ctl2.txt'); open(ctl2, 'w').write('spawn\n')
    box, t, z, actor, ports, pre = spawned('-e3ctl2', ['--e3-monster', '--e3-control', ctl2])
    got = collect(z, 1.5)
    check('E18 control file: a line written after the server started (before PlayerSpawn) runs once',
          sum(ipc_op(sg) == 198 for sg in got) + sum(ipc_op(sg) == 198 for h, sg in pre) == 1)
    out += finish(box, t, z, ports, 'control2')[0]
    return out

def args():
    za, rest = zc.zone_args(['--e3-load', 'all', '--e3-script', '1:spawn,0.5:recruit'])
    check('--e3-load all expands; --e3-script sorted', za.e3_load == set(e3.LOAD_ITEMS) and za.e3_script == [(0.5, 'recruit'), (1.0, 'spawn')])
    for bad in (['--e3-load', 'nope'], ['--e3-script', '1:dance']):
        try:
            zc.zone_args(bad); check('rejects %s' % bad, False)
        except SystemExit:
            check('rejects %s' % bad, True)
    za, _ = zc.zone_args([])
    check('all E3 experiments are off by default', not (za.e3_move or za.e3_monster or za.e3_allies or za.e3_combat or za.e3_load or za.e3_script)
          and za.e3_actions == 'off' and za.e3_party == 'none')

def real_capture():
    import subprocess
    code = ("import tkinter as tk\nr=tk.Tk(); r.title('E3 capture selftest'); r.geometry('320x200+60+60')\n"
            "c=tk.Canvas(r,width=320,height=200); c.pack()\n"
            "for i,col in enumerate(['#ff0000','#00ff00','#0000ff','#ffff00','#00ffff','#ff00ff','#808080','#ffffff']):\n"
            "    c.create_rectangle(i*40,0,i*40+40,200,fill=col,outline=col)\n"
            "r.after(5000,r.destroy); r.mainloop()\n")
    pr = subprocess.Popen([sys.executable, '-B', '-c', code])
    try:
        hwnd = None
        for _ in range(40):
            hwnd, title = cw.find_window(title='E3 capture selftest')   # the venv python.exe is a redirector, so the window's pid differs
            if hwnd:
                break
            time.sleep(0.1)
        time.sleep(0.5)
        if not hwnd:
            check('capture_window: real capture of a throwaway Tk window', False, 'no window'); return
        W, H, px, method = cw.grab(hwnd)
        cols = {px[i:i + 3] for i in range(0, len(px), 4 * 37)}
        check('capture_window: real capture of a throwaway Tk window by title (PrintWindow, 8 colour bars visible)',
              method == 'PrintWindow' and len(cols) >= 8 and not cw.uniform(px), '%dx%d %s colours=%d' % (W, H, method, len(cols)))
        me = os.path.basename(sys.executable)
        check('capture_window: --process matching finds windows by image name only', len(cw.pids_of(me)) >= 1 and not cw.pids_of('no_such_image.exe'))
    finally:
        pr.kill(); pr.wait()

def sc_freeform_and_when():
    tmp = tempfile.mkdtemp(prefix='e3ff-'); ctl = os.path.join(tmp, 'ctl.txt'); open(ctl, 'w').close()
    box, t, z, actor, ports, pre = spawned('-e3ff', ['--e3-monster', '--e3-control', ctl, '--e3-load', 'quests,daily', '--e3-load-when', 'spawn',
                                                    '--e3-monster-rows', '351,262,26'])
    ops = [ipc_op(sg) for h, sg in pre]
    time.sleep(0.2); got0 = collect(z, 0.3)
    after = ops[ops.index(159) + 1:] + [ipc_op(sg) for sg in got0]
    check('--e3-load-when spawn: quest/daily packets only after PlayerSpawn', 398 not in ops[:ops.index(159)] and after[:4] == [398, 503, 682, 698], str(after[:6]))
    time.sleep(0.6)
    open(ctl, 'a').write('spawn\nac monster 2 2\nacs 16 57 0 250\nraw UpdateHpMpTp monster 0a000000 0000 0000\n')
    got = collect(z, 1.5)
    mon = [sg['src'] for sg in got if ipc_op(sg) == 198]
    ac = [sg for sg in got if ipc_op(sg) == 921]; acs = [P(sg) for sg in got if ipc_op(sg) == 522]; hp = [sg for sg in got if ipc_op(sg) == 589]
    check('control free-form: ac (src = monster), acs, raw UpdateHpMpTp (size-checked) all sent',
          mon and ac and ac[0]['src'] == mon[0] and struct.unpack_from('<HxxI', P(ac[0]), 0) == (2, 2)
          and acs and struct.unpack_from('<HxxIII', acs[0], 0) == (16, 57, 0, 250) and hp and hp[0]['src'] == mon[0] and struct.unpack_from('<I', P(hp[0]), 0)[0] == 10)
    sp = [P(sg) for sg in got if ipc_op(sg) == 198]
    check('NpcSpawn CommonSpawn target @0x10 = 0xE0000000 (as in both Kawari captures)', sp and struct.unpack_from('<I', sp[0], 0x10)[0] == e3.INVALID)
    return finish(box, t, z, ports, 'freeform')[0]

if __name__ == '__main__':
    static(); sheets(); exe_checks(); png()
    if '--desktop' in sys.argv[1:]:
        sys.argv.remove('--desktop')
        real_capture()
    else:
        print('SKIP desktop capture (requires explicit --desktop)')
    args()
    ports = sc_freeform_and_when() + sc_load() + sc_move() + sc_monster() + sc_party() + sc_fight() + sc_actions() + sc_control()
    check('all E3 loopback sockets released', ports_free(ports))
    n = sum(ok for _, ok in R)
    print('\nRESULT %d/%d passed' % (n, len(R)))
    sys.exit(0 if n == len(R) else 1)
