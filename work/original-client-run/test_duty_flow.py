"""Engineering checks for duty_flow.py. Run: python -I -B test_duty_flow.py  (from this directory; reads the changed/ data copy)."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "..", "data", "original-client", "duties"))
sys.path.insert(0, HERE)
import duty_flow as df  # noqa: E402
import travel_packets as tp  # noqa: E402

n = ok = 0
def check(name, cond, extra=""):
    global n, ok
    n += 1
    ok += bool(cond)
    print(("PASS " if cond else "FAIL ") + name + (" " + str(extra) if not cond else ""))

D = {c: df.load_duty(c, DATA) for c in (4, 2, 3, 56, 66)}
# party plans by total players (sheet), leader slot taken
for total, exp in ((4, (1, 1, 2)), (8, (2, 2, 4))):
    p = df.party_plan(total, "damage")
    roles = [s["role"] for s in p[0]]
    tank, heal = roles.count("tank"), roles.count("healer")
    dmg = roles.count("melee") + roles.count("ranged")
    check("party %d roles %s" % (total, exp), (tank, heal, dmg) == exp and sum(s["player"] for s in p[0]) == 1)
p24 = df.party_plan(24, "tank")
check("24 = three parties of 8", len(p24) == 3 and all(len(r) == 8 for r in p24) and sum(s["player"] for r in p24 for s in r) == 1)
check("24 per party 1T/2H/3M/2R (sheet)", [s["role"] for s in p24[1]].count("healer") == 2 and [s["role"] for s in p24[1]].count("melee") == 3)
check("recruit counts", df.recruit_count(4) == 3 and df.recruit_count(8) == 7 and df.recruit_count(24) == 23)
check("helper slots: 8 fits, 24 does not", df.helper_slots_needed(8)["fits"] and not df.helper_slots_needed(24)["fits"])
check("alliance list needs unknown packets", df.alliance_party_list_blocks(24)["status"] == "unknown" and df.alliance_party_list_blocks(8)["status"] == "documented")
try:
    df.party_plan(6); check("party 6 refused", False)
except ValueError:
    check("party 6 refused", True)

# InitZone instanced fields at the documented offsets
z = df.zone_into_duty_steps(1036, 4, (1.0, 2.0, 3.0), instance_id=7)
iz = z[1].payload
check("PrepareZoning then InitZone", z[0].opcode == 474 and z[1].opcode == 916 and len(iz) == 112)
t, inst, cfc = struct.unpack_from("<HHH", iz, 2)
flags, = struct.unpack_from("<H", iz, 0x12)
check("InitZone territory/instance/CFC", (t, inst, cfc) == (1036, 7, 4))
check("InitZone instanced flag 0x80 and not login", flags & 0x80 and not flags & 0x3)
check("InitZone pos", struct.unpack_from("<fff", iz, 0x50) == (1.0, 2.0, 3.0))
base = bytes(112)
iz2 = df.instance_init_zone(1037, 2, 3, (0, 0, 0), pop_range=5, init_base=base)
check("InitZone from base patch keeps offsets", struct.unpack_from("<HHH", iz2, 2) == (1037, 3, 2) and struct.unpack_from("<I", iz2, 0xc)[0] == 5)

# ObjectSpawn door
s = df.door_object_spawn(1, 2000700, 0x40000001, (10.0, 2.0, 3.0), 1.5, layout_id=99, event_state=2)
import e3_exp
check("ObjectSpawn kind EventObj 7 and rotation = e3.quant_rot", s.payload[1] == 7 and struct.unpack_from("<H", s.payload, 0x22)[0] == e3_exp.quant_rot(1.5))
c4 = df.door_object_spawn(2, 2000700, 0x40000002, (0.0, 0.0, 0.0), 0.0, kind="Treasure")
check("kind parameter Treasure = 4", c4.payload[1] == 4)
check("ObjectSpawn 786 64 bytes with event state and position", s.opcode == 786 and len(s.payload) == 64 and s.payload[0x26] == 2 and struct.unpack_from("<fff", s.payload, 0x34) == (10.0, 2.0, 3.0))

# helper steps
hs = df.party_helper_steps(0x10000001, [{"slot": i, "id": 0x40000000 + i} for i in range(9)])
check("helper steps capped at 7 slots x 2", len(hs) == 14 and all(h.opcode == 522 for h in hs))

# whole flow for each data file
for c, d in D.items():
    steps = df.build_flow(d)
    phases = [s.phase for s in steps]
    seen = []
    for p in phases:
        if p not in seen:
            seen.append(p)
    check("cfc %d phases in order" % c, seen == df.PHASES, seen)
    check("cfc %d every step labelled" % c, all(s.status in df.STATUSES and s.tier and s.note for s in steps))
    check("cfc %d unknown steps carry no payload" % c, all(s.payload is None for s in steps if s.status == "unknown"))
    iz_step = [s for s in steps if s.name.startswith("InitZone")][0]
    check("cfc %d InitZone carries CFC and territory" % c, struct.unpack_from("<HH", iz_step.payload, 2)[0] == d["duty"]["territoryType"] and struct.unpack_from("<H", iz_step.payload, 6)[0] == c)
sm = df.summarize(df.build_flow(D[4]))
nrules = sum(v["rules"] for v in sm.values())
check("7 rules-host steps are not counted as packets", nrules == 7 and all(s.direction == "rules" for s in df.build_flow(D[4]) if s.status == "rules") and all(s.status != "rules" for s in df.build_flow(D[4]) if s.direction != "rules"), nrules)
check("arrival comes from the entrance marker", all(df._arrival_candidate(d) == tuple(d["entrance"]["marker"]["position"]) for d in D.values()))
check("summary has documented and unknown", sum(v["documented"] for v in sm.values()) >= 10 and sum(v["unknown"] for v in sm.values()) >= 8, sm)
check("no step claims MEASURED for an unknown packet", all("MEASURED" not in s.tier for s in df.build_flow(D[3]) if s.status == "unknown"))
check("4-man trial and 8-man trial sizes", D[56]["duty"]["totalPlayers"] == 4 and D[66]["duty"]["totalPlayers"] == 8)
check("cfc 66 has no DawnContent row (flow says so)", D[66]["duty"]["dawnContentRow"] is None and "NO DawnContent" in D[66]["duty"]["dawnNote"])
check("measurement list ids unique", len({m[0] for m in df.MEASUREMENT_LIST}) == len(df.MEASUREMENT_LIST) == 10)
print("%d/%d" % (ok, n))
sys.exit(0 if ok == n else 1)
