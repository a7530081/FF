"""E10 acceptance checker (engineering read of one live run's logs; NOT a client observation by itself).

usage: accept_run.py <logs dir> <name-stamp, e.g. e10c-1796...> [--min-fight 120] [--json out.json]

Reads <tag>-rules.log (rules host TIMELINE lines) and <tag>-stdout.log (front log). Prints one line per criterion with
PASS/FAIL/INFO and the definition used, so numbers in the docs are this script's output, not hand counts.

Definitions (implementation_choice of the checker, E10):
  cancelled player casts  rules `TIMELINE cast-cancelled` of the player, by reason (each also sends ACS 700 to the client).
  fizzled / retargeted    rules `TIMELINE cast-fizzled` / `cast-retargeted` / `confirm-fizzled` of the player (E10 rules
                          client-cast-retarget-v1 / client-confirm-retarget-v1); listed separately, never folded into cancels.
  client refusals         intents the client never requested: `TIMELINE intent-failed` (front: no-request / stale) and rules
                          `intent-expired ... timeout`. The client's red log text is not in any log: frames name the message.
  rule refusals           `TIMELINE confirm ... accepted=False` (a client request the rules refused; front sends ACS 700).
  stale queue entries     intents expired in the rules after the front had sent them to the client queue
                          ("expired in the rules ... still queued here" in the front log) and E10 queue clears.
  GCD stall               inside one fight (see below): next GCD request time - (previous GCD request + max(cast, 2.5 s)).
  fight / continuous      front `COMBAT True`..`COMBAT False`; fights separated by <= --merge-gap s (default 5) are one
                          continuous fight (a pack dies and the next is already engaged).
  AF->UI->AF              the gauge columns of accepted player confirms show AF>0, later UI>0, later AF>0 again.
  ally actions            front `EFFECT ally '<name>' ... action N` per ally (auto-attacks included).
  deaths                  front DEATH lines of allies / the player, rules `actor-downed` cancels.
  test aids               rules `TIMELINE test-aid` lines (a run with any is not an acceptance run).
"""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path


def read(p):
    raw = p.read_bytes()
    try:
        return raw.decode("utf-8").splitlines()
    except UnicodeDecodeError:
        return raw.decode("cp950", "replace").splitlines()


def kv(line):
    return dict(re.findall(r"(\w+)=(\S*)", line))


def main(argv):
    d, tag = Path(argv[1]), argv[2]
    min_fight = float(argv[argv.index("--min-fight") + 1]) if "--min-fight" in argv else 120.0
    merge_gap = float(argv[argv.index("--merge-gap") + 1]) if "--merge-gap" in argv else 5.0
    rules = read(d / f"{tag}-rules.log")
    front = read(d / f"{tag}-stdout.log")
    player = "local-tester"
    for l in front:
        m = re.search(r'"characterId": "([^"]+)"', l)
        if m:
            player = m.group(1); break
    out, rows = {}, []

    def row(name, ok, value, definition):
        status = "INFO" if ok is None else ("PASS" if ok else "FAIL")
        rows.append((status, name, value, definition)); out[name] = dict(status=status, value=value)

    tl = [l for l in rules if l.startswith("TIMELINE ")]
    aids = [l for l in tl if l.startswith("TIMELINE test-aid")]
    row("test aids", None, len(aids), "rules TIMELINE test-aid lines (0 for an acceptance run)")

    cancels = Counter(l.split()[-1] for l in tl if l.startswith("TIMELINE cast-cancelled ") and l.split()[2].startswith(player + ":"))
    row("cancelled player casts", sum(cancels.values()) == 0, dict(cancels), "rules cast-cancelled of the player, by reason")
    fizz = Counter(l.split()[1] + ":" + l.split()[-1] for l in tl if re.match(r"TIMELINE (cast-fizzled|cast-retargeted|confirm-fizzled|confirm-retargeted) ", l))
    row("fizzled/retargeted (separate)", None, dict(fizz), "E10 retarget/fizzle events (not cancels; listed so they are not hidden)")
    acs700 = sum(1 for l in front if "(ACS 700)" in l or ("CANCEL player cast" in l and "seq None" not in l))
    row("ACS 700 sent to the client", acs700 == 0, acs700, "front CANCEL with a seq + CONFIRM REFUSED (each ends the client cast)")

    failed = Counter(re.sub(r"[\d.]+s$", "", l.split()[3]) for l in tl if l.startswith("TIMELINE intent-failed"))
    timeouts = sum(1 for l in tl if l.startswith("TIMELINE intent-expired") and l.split()[-2].endswith("timeout"))
    row("client refusals (no request)", sum(failed.values()) + timeouts == 0, dict(failed, timeout=timeouts),
        "front intent-failed + rules intent timeout; message text only in frames")
    refused = [kv(l) for l in tl if l.startswith("TIMELINE confirm ") and "accepted=False" in l]
    row("rule refusals of client requests", len(refused) == 0, Counter(r.get("reason") for r in refused),
        "rules confirm accepted=False")
    stale = sum(1 for l in front if "expired in the rules" in l and "still queued here" in l)
    clears = sum(1 for l in front if "QUEUE clear" in l)
    row("stale client-queue entries", None, dict(expired_while_queued=stale, queue_clears_sent=clears),
        "intent expired after its 0x750 was sent; E10 clears")

    # fights
    fights, start = [], None
    for l in front:
        m = re.match(r"([\d.]+) .*E3 COMBAT (True|False)", l)
        if not m: continue
        t = float(m.group(1))
        if m.group(2) == "True" and start is None: start = t
        elif m.group(2) == "False" and start is not None: fights.append((start, t)); start = None
    if start is not None:
        last = max(float(m.group(1)) for l in front if (m := re.match(r"([\d.]+) ", l)))
        fights.append((start, last))
    merged = []
    for a, b in fights:
        if merged and a - merged[-1][1] <= merge_gap: merged[-1] = (merged[-1][0], b)
        else: merged.append((a, b))
    longest = max((b - a for a, b in merged), default=0.0)
    row("longest continuous fight s", longest >= min_fight, round(longest, 1),
        f"COMBAT True..False merged over gaps <= {merge_gap:g} s; need >= {min_fight:g} s")
    row("fights", None, dict(raw=len(fights), merged=len(merged), merged_s=[round(b - a, 1) for a, b in merged]), "")

    # GCD stalls from the accepted confirms
    kind = {}
    for l in tl:
        if l.startswith("TIMELINE intent "):
            p = l.split(); kind[p[2]] = p[5] if len(p) > 5 else "?"
    conf = []
    for l in tl:
        if l.startswith("TIMELINE confirm ") and "accepted=True" in l:
            g = kv(l); gcd = kind.get(g.get("intent", ""), "gcd" if g.get("action") not in ("7560", "158", "7561", "7562", "149") else "ogcd")
            conf.append(dict(t=float(g["clientReqT"]), cast=float(g.get("cast", "0s").rstrip("s") or 0), gcd=gcd == "gcd",
                             af=int(re.search(r"AF(\d)", l).group(1)) if re.search(r"AF(\d)", l) else 0,
                             ui=int(re.search(r"UI(\d)", l).group(1)) if re.search(r"UI(\d)", l) else 0,
                             mp=int(g.get("mp") or 0), action=g.get("action")))
    stall, at = 0.0, None
    g = [c for c in conf if c["gcd"]]
    for a, b in zip(g, g[1:]):
        if any(fa <= a["t"] and b["t"] <= fb for fa, fb in merged):
            s = b["t"] - (a["t"] + max(a["cast"], 2.5))
            if s > stall: stall, at = s, a["t"]
    t0 = conf[0]["t"] if conf else 0
    row("longest GCD stall in a fight s", None, round(stall, 2) if conf else None,
        f"next GCD request - (previous + max(cast, 2.5)); at +{(at or t0) - t0:.1f} s from the first confirm")
    row("player GCD / oGCD confirms", None, dict(gcd=len(g), ogcd=len(conf) - len(g)), "")

    seq, phase = [], None
    for c in conf:
        p = "AF" if c["af"] > 0 else ("UI" if c["ui"] > 0 else None)
        if p and p != phase: seq.append(p); phase = p
    cyc = "".join(seq)
    row("AF->UI->AF cycle", "AFUIAF" in cyc, "->".join(seq)[:80], "gauge at accepted confirms")
    low = [c for c in conf if c["action"] == "152" and c["cast"] == 0 and c["af"] == 3]
    row("Fire III instant (Firestarter) in AF3", None, [c["mp"] for c in low], "MP at confirm; <4000 is the E9 gap")

    allies = {}
    for l in front:
        m = re.search(r"SPAWN ally \S+ '([^']+)' job (\w+)", l)
        if m: allies[m.group(1)] = m.group(2)
    acts = defaultdict(Counter)
    for l in front:
        m = re.search(r"EFFECT ally '([^']+)' id \S+ action (\d+)", l)
        if m: acts[m.group(1)][m.group(2)] += 1
    row("ally actions", all(sum(acts[n].values()) > 0 for n in allies) and bool(allies),
        {f"{n} {j}": sum(acts[n].values()) for n, j in allies.items()}, "front EFFECT ally per ally")
    deaths = Counter()
    for l in front:
        m = re.search(r"DEATH (\S+) '([^']+)'", l)
        if m and m.group(2) in allies: deaths["ally " + m.group(2)] += 1
        if "DEATH player" in l: deaths["player"] += 1
    row("party deaths", None, dict(deaths), "front DEATH lines of allies/player")
    mit = [l for l in front if re.search(r"EFFECT ally '[^']+' id \S+ action (40|43|44|3551|7531|7535|16464|25751) ", l)]
    row("tank mitigation effects", None, len(mit), "WAR/MRD mitigation ids 40/43/44/3551/7531/7535/16464/25751 (TC Action) from allies")

    # E11 movement metrics (INFO): native MoveTo segments, stuck/re-path, roam-end reasons, manual walks, and the regularity of
    # the client's own position reports while a host MoveTo runs (between a MOVETO and the next MOVESTOP)
    movetos = [l for l in front if " E3 MOVETO player" in l]
    stops = [l for l in front if " E3 MOVESTOP player" in l]
    stuck = [l for l in tl if l.startswith("TIMELINE move-stuck")]
    ends = Counter(l.split()[2] for l in tl if l.startswith("TIMELINE roam-end"))
    row("native MoveTo / stop / move-stuck", None, dict(moveto=len(movetos), stop=len(stops), stuck=len(stuck),
        routes=sum(1 for l in tl if l.startswith("TIMELINE move-route ") and "none" not in l),
        straight_fallback=sum(1 for l in tl if l.startswith("TIMELINE move-route none"))),
        "front MOVETO/MOVESTOP; rules TIMELINE move-stuck (E11 original-front-native-path-v1)")
    row("roam-end reasons", None, dict(ends), "rules TIMELINE roam-end <reason>")
    row("manual walks", None, sum(1 for l in tl if l.startswith("TIMELINE manual-walk")),
        "rules TIMELINE manual-walk start (E11 original-front-manual-move-v1; 0 without a human)")
    walking, last, samples = False, None, []
    for l in front:
        m = re.match(r"([\d.]+) ", l)
        if not m: continue
        t = float(m.group(1))
        if " E3 MOVETO player" in l: walking = True; continue
        if " E3 MOVESTOP player" in l: walking = False; last = None; continue
        p = re.search(r"E3 POS move x=(-?[\d.]+) y=(-?[\d.]+) z=(-?[\d.]+)", l)
        if not p: continue
        xyz = tuple(float(v) for v in p.groups())
        if walking and last is not None and t > last[0]:
            dt = t - last[0]; dd = ((xyz[0] - last[1][0]) ** 2 + (xyz[2] - last[1][2]) ** 2) ** 0.5
            samples.append((dt, dd))
        last = (t, xyz) if walking else None
    if samples:
        import statistics as st
        dts = [s[0] for s in samples]; dds = [s[1] for s in samples]
        moving = [s for s in samples if s[1] > 0.05]
        # the client's reports arrive in pairs ~1 ms apart (e10e), so speed is taken over windows of >= 0.3 s of moving reports
        sp, acc_t, acc_d = [], 0.0, 0.0
        for dt, dd in moving:
            acc_t += dt; acc_d += dd
            if acc_t >= 0.3: sp.append(acc_d / acc_t); acc_t = acc_d = 0.0
        row("position reports during MoveTo", None, dict(
            n=len(samples), dt_mean=round(st.mean(dts), 3), dt_sd=round(st.pstdev(dts), 3), dt_max=round(max(dts), 3),
            step_mean=round(st.mean(dds), 2), step_max=round(max(dds), 2),
            speed_mean=round(st.mean(sp), 2) if sp else None, speed_cv=round(st.pstdev(sp) / st.mean(sp), 2) if len(sp) > 1 else None,
            still_reports=len(samples) - len(moving)),
            "front E3 POS move lines between MOVETO and MOVESTOP (planar); speed CV = sd/mean of step/dt")
    w = max(len(r[1]) for r in rows)
    for status, name, value, definition in rows:
        print(f"{status:4} {name:<{w}}  {value}" + (f"   [{definition}]" if definition else ""))
    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), "utf-8")


if __name__ == "__main__":
    main(sys.argv)
