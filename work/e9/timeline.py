"""E9: summarise one live run (rules TIMELINE log + front stdout). Engineering read of logs only.
usage: timeline.py <logs dir> <name-stamp, e.g. e9a-1796...>"""
import re, sys
from collections import Counter
from pathlib import Path

d, tag = Path(sys.argv[1]), sys.argv[2]
rules = (d / f"{tag}-rules.log").read_text("utf-8", "replace").splitlines()
raw = (d / f"{tag}-stdout.log").read_bytes()
try: front = raw.decode("utf-8").splitlines()
except UnicodeDecodeError: front = raw.decode("cp950", "replace").splitlines()
kinds = Counter(m.group(1) for l in rules if (m := re.match(r"TIMELINE ([a-z-]+)", l)))
print("TIMELINE kinds:", dict(kinds))
confirms = [l for l in rules if l.startswith("TIMELINE confirm ")]
t0 = None
print("\n| seq | action | client req s | lag | rules cast s | MP at start | gauge |")
print("|---|---|---|---|---|---|---|")
for l in confirms:
    g = dict(re.findall(r"(\w+)=(\S+)", l))
    t = float(g["clientReqT"]); t0 = t0 or t
    gauge = re.search(r"(AF\d) (UI\d)", l)
    print(f"| {g['seq']} | {g['action']} | {t - t0:.2f} | {g['lag']} | {g.get('cast', '-')} | {g.get('mp', '-')} | {' '.join(gauge.groups()) if gauge else '-'} |"
          + ("" if g.get("accepted") == "True" else f" REFUSED {g.get('reason')}"))
print("\ncancels:", [l.split()[2:4] + [l.split()[-1]] for l in rules if l.startswith("TIMELINE cast-cancelled")])
print("intent-failed:", Counter(l.split()[3] for l in rules if l.startswith("TIMELINE intent-failed")))
print("intent-expired:", Counter(l.split()[-1].split("=")[0] if "=" in l.split()[-1] else l.split()[-2] for l in rules if l.startswith("TIMELINE intent-expired")))
print("client-refused:", [l for l in rules if l.startswith("TIMELINE client-refused")])
print("test-aid:", [l for l in rules if l.startswith("TIMELINE test-aid")])
fs = [l for l in rules if "152" in l and "cast=0.00s" in l]
print("Fire III confirms with cast 0 (Firestarter):", len(fs), [re.search(r"seq=\d+", l).group(0) + " " + re.search(r"mp=\d+", l).group(0) for l in fs])
st = [l for l in front if "STATUS player" in l and "165" in l]
print("player STATUS lines with 165:", len(st), st[:3])
ally_status = Counter(re.sub(r"^\S+ ", "", l)[:120] for l in front if "STATUS ally" in l)
print("ally STATUS lines:", sum(ally_status.values()), list(ally_status)[:8])
eff = Counter((m.group(1), m.group(2)) for l in front if (m := re.search(r"EFFECT ally '([^']+)' id \S+ action (\d+)", l)))
print("ally effects (name, action):", dict(eff))
heal = [l for l in front if re.search(r"EFFECT ally '[^']+' id \S+ action (120|135|124|131|137|125|133) ", l)]
print("ally heal/raise effects:", len(heal), [h[:170] for h in heal[:8]])
for k in ("DEATH", "RAISE", "raise", "REVIVE"):
    hits = [l[:170] for l in front if k in l and "enemy" not in l.lower()]
    if hits: print(k, len(hits), hits[:5])
times = [float(l.split()[0]) for l in front if re.match(r"\d+\.\d+ ", l) and ("EFFECT" in l)]
if times: print(f"effect span {times[0]:.1f}..{times[-1]:.1f} = {times[-1] - times[0]:.1f}s")
