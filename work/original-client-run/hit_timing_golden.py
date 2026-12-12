"""E26-hittiming off-state golden (generated; do not edit by hand).
Recorded 2026-12-12 with hit_timing_kit.off_script on the tree BEFORE any hit_timing hook or import existed in bridge_front.py
(bridge_front.py sha256 at recording: 2755b8d2fbbabf478b376e5a02238be800e3d1422e75bc47981b5effb526d6bd; 'hit_timing' was not an imported module).
20 scenarios, 144 records: every send / ipc (name, payload hex, source actor, opcode), every log line, each with its fake-clock time.
test_hit_timing.py replays the same script with OF_HIT_TMB / OF_HIT_RESULT / OF_MOB_CASTBAR unset and requires equality.
A .py file because /work/**/*.json and *.txt are git-ignored."""
import json
PRE_HOOK_BRIDGE_FRONT_SHA256 = '2755b8d2fbbabf478b376e5a02238be800e3d1422e75bc47981b5effb526d6bd'
GOLDEN = json.loads(r'''{
"player-hit-seq": [
[
"log",
0.0,
"HPSEND m1 hp=700 reason=effect inst=i1 held 0.60 s"
],
[
"send",
0.0,
"Effect",
"10000040000000008d000000650000009a99193f000000e00500ff7f8d000001000100000000000000000300250000002c0100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
268435461,
null
],
[
"log",
0.0,
"HIT m1 amount 300 instance i1 effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT player action 141 -> 0x40000010 amount 300 seq 5"
],
[
"log",
0.601,
"HPSEND m1 hp=700 reason=effect inst=i1 released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"bc02000000000000",
1073741840,
null
]
],
"player-instant-seq": [
[
"log",
0.0,
"HPSEND m1 hp=880 reason=effect inst=i1b held 0.60 s"
],
[
"send",
0.0,
"Effect",
"100000400000000009000000650000009a99193f000000e00600ff7f0900000100010000000000000000030025000000780000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
268435461,
null
],
[
"log",
0.0,
"HIT m1 amount 120 instance i1b effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT player action 9 -> 0x40000010 amount 120 seq 6"
],
[
"log",
0.601,
"HPSEND m1 hp=880 reason=effect inst=i1b released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"7003000000000000",
1073741840,
null
]
],
"ally-hit": [
[
"log",
0.0,
"HPSEND m1 hp=950 reason=effect inst=i2 held 0.60 s"
],
[
"send",
0.0,
"Effect",
"100000400000000009000000650000009a99193f000000e00000ff7f0900000100010000000000000000030025000000320000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
1073741841,
null
],
[
"log",
0.0,
"HIT m1 amount 50 instance i2 effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT ally 'ally' id 0x40000011 action 9 -> 0x40000010 amount 50"
],
[
"log",
0.601,
"HPSEND m1 hp=950 reason=effect inst=i2 released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"b603000000000000",
1073741840,
null
]
],
"ally-long-and-unknown": [
[
"log",
0.0,
"HPSEND m1 hp=900 reason=effect inst=i2b held 0.60 s"
],
[
"send",
0.0,
"Effect",
"100000400000000015000000650000009a99193f000000e00000ff7f1500000100010000000000000000030025000000640000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
1073741841,
null
],
[
"log",
0.0,
"HIT m1 amount 100 instance i2b effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT ally 'ally' id 0x40000011 action 21 -> 0x40000010 amount 100"
],
[
"log",
0.601,
"HPSEND m1 hp=900 reason=effect inst=i2b released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"8403000000000000",
1073741840,
null
],
[
"log",
3.0,
"HPSEND m1 hp=850 reason=effect inst=i2c held 0.60 s"
],
[
"send",
3.0,
"Effect",
"100000400000000061ea0000660000009a99193f000000e00000ff7f61ea000100010000000000000000030025000000320000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
1073741841,
null
],
[
"log",
3.0,
"HIT m1 amount 50 instance i2c effect sent; HP due +0.60 s"
],
[
"log",
3.0,
"EFFECT ally 'ally' id 0x40000011 action 60001 -> 0x40000010 amount 50"
],
[
"log",
3.601,
"HPSEND m1 hp=850 reason=effect inst=i2c released"
],
[
"send",
3.601,
"UpdateHpMpTp",
"5203000000000000",
1073741840,
null
]
],
"enemy-hits-player": [
[
"send",
0.0,
"Effect",
"050000100000000007000000650000009a99193f000000e00000ff7f0700000100010000000000000000030025000000c80000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000500001000000000",
1073741840,
null
],
[
"log",
0.0,
"HIT p1 amount 200 instance i3 effect sent; HP due +0.60 s"
],
[
"send",
0.0,
"UpdateHpMpTp",
"b80b0000c0120000",
268435461,
null
],
[
"log",
0.0,
"HPSEND p1 hp=2800 reason=effect inst=i3 held 0.60 s"
],
[
"log",
0.601,
"HPSEND p1 hp=2800 reason=effect inst=i3 released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"f00a0000c0120000",
268435461,
null
]
],
"enemy-hits-ally": [
[
"send",
0.0,
"UpdateHpMpTp",
"8403000024130000",
1073741841,
null
],
[
"log",
0.0,
"HPSEND a1 hp=800 reason=effect inst=i3b held 0.60 s"
],
[
"send",
0.0,
"Effect",
"110000400000000068030000650000009a99193f000000e00000ff7f6803000100010000000000000000030025000000640000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001100004000000000",
1073741840,
null
],
[
"log",
0.0,
"HIT a1 amount 100 instance i3b effect sent; HP due +0.60 s"
],
[
"log",
0.601,
"HPSEND a1 hp=800 reason=effect inst=i3b released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"2003000024130000",
1073741841,
null
]
],
"lethal-no-hp": [
[
"send",
0.0,
"Effect",
"100000400000000009000000650000009a99193f000000e00000ff7f0900000100010000000000000000030025000000e70300000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
1073741841,
null
],
[
"log",
0.0,
"HIT m1 amount 999 instance i4 effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT ally 'ally' id 0x40000011 action 9 -> 0x40000010 amount 999"
],
[
"log",
0.0,
"DEATH m1 held until its lethal hit lands (0.60 s)"
],
[
"send",
0.602,
"UpdateHpMpTp",
"0000000000000000",
1073741840,
null
],
[
"send",
0.602,
"ActorControl",
"060000001100004000000000000000000000000000000000",
1073741840,
null
],
[
"send",
0.602,
"ActorControl",
"0e0000000000000000000000000000000000000000000000",
1073741840,
null
],
[
"send",
0.602,
"ActorControl",
"020000000200000000000000000000000000000000000000",
1073741840,
null
],
[
"log",
0.602,
"DEATH m1 'mob' killer 0x40000011"
]
],
"lethal-with-hp": [
[
"log",
0.0,
"HPSEND m1 hp=0 reason=effect inst=i5 held 0.60 s"
],
[
"send",
0.0,
"Effect",
"100000400000000090000000650000009a99193f000000e00700ff7f9000000100010000000000000000030025000000e70300000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
268435461,
null
],
[
"log",
0.0,
"HIT m1 amount 999 instance i5 effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT player action 144 -> 0x40000010 amount 999 seq 7"
],
[
"log",
0.0,
"DEATH m1 held until its lethal hit lands (0.60 s)"
],
[
"log",
0.601,
"HPSEND m1 hp=0 reason=effect inst=i5 released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"0000000000000000",
1073741840,
null
],
[
"send",
0.601,
"UpdateHpMpTp",
"0000000000000000",
1073741840,
null
],
[
"send",
0.601,
"ActorControl",
"060000000500001000000000000000000000000000000000",
1073741840,
null
],
[
"send",
0.601,
"ActorControl",
"0e0000000000000000000000000000000000000000000000",
1073741840,
null
],
[
"send",
0.601,
"ActorControl",
"020000000200000000000000000000000000000000000000",
1073741840,
null
],
[
"log",
0.601,
"DEATH m1 'mob' killer 0x10000005"
]
],
"auto-idle": [
[
"log",
0.0,
"HPSEND m1 hp=900 reason=effect inst=None held 0.60 s"
],
[
"send",
0.0,
"Effect",
"100000400000000007000000650000009a99193f000000e00000ff7f0700000100010000000000000000030025000000640000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
268435461,
null
],
[
"log",
0.0,
"HIT m1 amount 100 instance None effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT player action 7 -> 0x40000010 amount 100 seq 0"
],
[
"log",
0.0,
"AUTO shown seq 0 -> m1 amount 100 after 0.00 s"
],
[
"log",
0.601,
"HPSEND m1 hp=900 reason=effect inst=None released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"8403000000000000",
1073741840,
null
]
],
"auto-busy-text-only": [
[
"log",
0.0,
"HPSEND m1 hp=900 reason=effect inst=None held 0.60 s"
],
[
"send",
1.5,
"ActorControl",
"170000000000000003000000640000000000000000000000",
1073741840,
null
],
[
"log",
1.5,
"HIT m1 amount 100 instance None effect sent; HP due +0.60 s"
],
[
"log",
1.5,
"AUTO suppressed -> m1 amount 100 (client busy 1.50 s): floating text from the target instead"
],
[
"log",
2.101,
"HPSEND m1 hp=900 reason=effect inst=None released"
],
[
"send",
2.101,
"UpdateHpMpTp",
"8403000000000000",
1073741840,
null
]
],
"seq0-text-only": [
[
"log",
0.0,
"HPSEND m1 hp=600 reason=effect inst=i6 held 0.60 s"
],
[
"log",
0.0,
"EFFECT i6: no client request for this rules action; NOT shown (queued request q9 outstanding: the client may be starting its cast)"
],
[
"send",
0.0,
"ActorControl",
"170000000000000003000000900100000000000000000000",
1073741840,
null
],
[
"log",
0.0,
"HIT m1 amount 400 instance i6 effect sent; HP due +0.60 s"
],
[
"log",
0.601,
"HPSEND m1 hp=600 reason=effect inst=i6 released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"5802000000000000",
1073741840,
null
]
],
"dot-tick": [
[
"log",
0.0,
"HPSEND m1 hp=970 reason=effect inst=x:dot:1 held 0.60 s"
],
[
"send",
0.0,
"ActorControl",
"1700000000000000030000001e0000000000000000000000",
1073741840,
null
],
[
"log",
0.0,
"DOT tick p1 x:dot:1 -> 0x40000010 amount 30 (ActorControl 23 from the target)"
],
[
"log",
0.601,
"HPSEND m1 hp=970 reason=effect inst=x:dot:1 released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"ca03000000000000",
1073741840,
null
]
],
"plain-hp": [
[
"send",
0.0,
"UpdateHpMpTp",
"e803000000000000",
1073741840,
null
],
[
"send",
0.0,
"UpdateHpMpTp",
"8403000050140000",
1073741841,
null
],
[
"send",
0.0,
"UpdateHpMpTp",
"b80b0000ec130000",
268435461,
null
]
],
"two-diffs-and-follow": [
[
"log",
0.0,
"HPSEND m1 hp=900 reason=effect inst=i7 held 0.60 s"
],
[
"send",
0.0,
"Effect",
"100000400000000015000000650000009a99193f000000e00000ff7f1500000100010000000000000000030025000000640000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
1073741841,
null
],
[
"log",
0.0,
"HIT m1 amount 100 instance i7 effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT ally 'ally' id 0x40000011 action 21 -> 0x40000010 amount 100"
],
[
"log",
0.3,
"HPSEND m1 hp=800 reason=effect inst=i8 held 0.60 s"
],
[
"send",
0.3,
"Effect",
"100000400000000009000000660000009a99193f000000e00900ff7f0900000100010000000000000000030025000000640000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
268435461,
null
],
[
"log",
0.3,
"HIT m1 amount 100 instance i8 effect sent; HP due +0.60 s"
],
[
"log",
0.3,
"EFFECT player action 9 -> 0x40000010 amount 100 seq 9"
],
[
"log",
0.4,
"HPSEND m1 hp=810 reason=follow inst=None held 0.50 s"
],
[
"log",
0.901,
"HPSEND m1 hp=900 reason=effect inst=i7 released"
],
[
"send",
0.901,
"UpdateHpMpTp",
"8403000000000000",
1073741840,
null
],
[
"log",
0.901,
"HPSEND m1 hp=800 reason=effect inst=i8 released"
],
[
"send",
0.901,
"UpdateHpMpTp",
"2003000000000000",
1073741840,
null
],
[
"log",
0.901,
"HPSEND m1 hp=810 reason=follow inst=None released"
],
[
"send",
0.901,
"UpdateHpMpTp",
"2a03000000000000",
1073741840,
null
]
],
"same-diff-two-effects": [
[
"log",
0.0,
"HPSEND m1 hp=600 reason=effect inst=i10 held 0.60 s"
],
[
"send",
0.0,
"Effect",
"10000040000000008d000000650000009a99193f000000e00b00ff7f8d000001000100000000000000000300250000002c0100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
268435461,
null
],
[
"log",
0.0,
"HIT m1 amount 300 instance i9 effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT player action 141 -> 0x40000010 amount 300 seq 11"
],
[
"send",
0.0,
"Effect",
"100000400000000009000000660000009a99193f000000e00000ff7f0900000100010000000000000000030025000000640000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
1073741841,
null
],
[
"log",
0.0,
"HIT m1 amount 100 instance i10 effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT ally 'ally' id 0x40000011 action 9 -> 0x40000010 amount 100"
],
[
"log",
0.601,
"HPSEND m1 hp=600 reason=effect inst=i10 released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"5802000000000000",
1073741840,
null
]
],
"ally-heal": [
[
"log",
0.0,
"HPSEND a1 hp=900 reason=effect inst=i11 held 0.60 s"
],
[
"send",
0.0,
"Effect",
"110000400000000078000000650000009a99193f000000e00000ff7f7800000100010000000000000000040000000000960000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001100004000000000",
1073741841,
null
],
[
"log",
0.0,
"HIT a1 amount 150 instance i11 effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT ally 'ally' id 0x40000011 action 120 -> 0x40000011 amount 150 heal"
],
[
"log",
0.601,
"HPSEND a1 hp=900 reason=effect inst=i11 released"
],
[
"send",
0.601,
"UpdateHpMpTp",
"8403000088130000",
1073741841,
null
]
],
"player-pending-raise": [
[
"send",
0.0,
"Effect",
"050000100000000007000000650000009a99193f000000e00000ff7f0700000100010000000000000000030025000000640000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000500001000000000",
1073741840,
null
],
[
"log",
0.0,
"HIT p1 amount 100 instance i12 effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"HPSEND p1 hp=0 reason=effect inst=i12 held 0.60 s"
],
[
"log",
0.601,
"HPSEND p1 hp=0 reason=effect inst=i12 released"
]
],
"player-native-dead": [
[
"send",
0.0,
"Effect",
"050000100000000007000000650000009a99193f000000e00000ff7f0700000100010000000000000000030025000000640000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000500001000000000",
1073741840,
null
],
[
"log",
0.0,
"HIT p1 amount 100 instance i13 effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"HPSEND p1 hp=0 reason=effect inst=i13 held 0.60 s"
],
[
"log",
0.601,
"HPSEND p1 hp=0 reason=effect inst=i13 released"
]
],
"despawn-while-held": [
[
"log",
0.0,
"HPSEND m1 hp=700 reason=effect inst=i14 held 0.60 s"
],
[
"send",
0.0,
"Effect",
"100000400000000009000000650000009a99193f000000e00000ff7f09000001000100000000000000000300250000002c0100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001000004000000000",
1073741841,
null
],
[
"log",
0.0,
"HIT m1 amount 300 instance i14 effect sent; HP due +0.60 s"
],
[
"log",
0.0,
"EFFECT ally 'ally' id 0x40000011 action 9 -> 0x40000010 amount 300"
],
[
"send",
0.2,
"DeleteActor",
"0300000010000040",
1073741840,
null
]
],
"casts": [
[
"send",
0.0,
"ActorCast",
"5f0101005f0100000000404005000010edb20100000000002080008041800000",
1073741840,
null
],
[
"log",
0.0,
"MOBCAST 'mob' id 0x40000010 action 351 3.00s cone at [1.0, 0.0, 2.0] rot 1.25 -> 0x10000005"
],
[
"send",
0.0,
"ActorCast",
"cb030100cb0300000000803f05000010edb20100000000002080008041800000",
1073741840,
null
],
[
"send",
0.0,
"ActorCast",
"5f0101005f010000cdcccc3e050000105e940100000000008380008041800000",
1073741842,
null
],
[
"log",
0.0,
"MOBCAST 'mob2' id 0x40000012 action 351 0.40s circle at [4.0, 0.0, 2.0] rot 0.50 -> 0x10000005"
],
[
"send",
0.0,
"ActorCast",
"61ea010061ea000000002040050000105e940100000000008380008041800000",
1073741842,
null
],
[
"log",
0.0,
"MOBCAST 'mob2' id 0x40000012 action 60001 2.50s circle at [4.0, 0.0, 2.0] rot 0.50 -> 0x10000005"
],
[
"send",
0.0,
"ActorCast",
"8d0001008d0000000000204010000040ff7f0100000000006280008041800000",
1073741841,
null
],
[
"log",
0.0,
"CAST ally 'ally' id 0x40000011 action 141 2.50s -> 0x40000010"
],
[
"send",
0.0,
"ActorCast",
"8d0001008d0000000000204010000040ff7f010000000000478100808f820000",
268435461,
null
],
[
"ipc",
0.0,
"ActorControlSelf",
"100000003900000000000000fa00000000000000000000000000000000000000",
null,
null
]
]
}''')
