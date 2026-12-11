"""Export the time-of-day keyframes of the global ENVB of w1t1, w1t2, w1f1 (fair weather = owner 1) for the client WorldClock.

    py -I tools/territory/export_daynight.py [w1t1 w1t2 w1f1]

Reads the territory's LVB (one file, via AssetBridge --raw, cached under <bg>/lighting/raw/) for the single
bgcommon/env/global/*.envb reference (as tools/engine_route/town_daylight.py does), decodes it with
tools/asset_formats/inspect_environment.py and writes config/towns/daynight.json:
  lighting (kind 0 GlobalLighting): sunlight / moonlight colour+intensity, ambient_light_scale, ambient_attenuation
  fog (kind 13), cloud (kind 2 Cloud diffuse/ambient colours, meaning per Physis), starfield (kind 12, raw)
  ambient: L0 of the AMB probe of the EnvLocation with the highest sky visibility, slot 1, all keyframes (SH L0 red/green/blue)
Every keyframe is source data; interpolation is done by the client and is a candidate (see docs "Time of day").
"""
import json, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "asset_formats"))
from _scene_common import ASSET_BRIDGE, DOTNET, SQPACK, TERRITORIES, bridge_env, read_json  # noqa: E402
from inspect_environment import inspect  # noqa: E402
ROOT = HERE.parents[1]

def fetch(native, folder):
    file = folder / "native-lumina.mdl"
    if not file.is_file():
        folder.mkdir(parents=True, exist_ok=True)
        r = subprocess.run([str(DOTNET), str(ASSET_BRIDGE), str(SQPACK), native, str(folder), "--raw"], capture_output=True, text=True, env=bridge_env())
        if r.returncode != 0 or not file.is_file():
            raise SystemExit("fetch failed: " + native + r.stderr[:200])
    return file

def col(c):
    return {"rgba": c["rgba"], "intensity": c["intensity"]}

def build(bg):
    base = ROOT / "state/conversion-cache/territories" / bg
    manifest = read_json(base / "scene/manifest.json")
    native = manifest["bg"]
    raw = base / "lighting/raw"
    lvb = fetch(f"{native}/level/{bg}.lvb", raw / ("lvb-" + bg)).read_bytes()
    refs = re.findall(rb'bgcommon/env/global/[a-z0-9_/]+\.envb\x00', lvb)
    if len(refs) != 1:
        raise SystemExit(f"{bg}: expected one global envb, found {len(refs)}")
    env_path = refs[0][:-1].decode()
    env_file = fetch(env_path, raw / ("genv-" + bg))
    data = inspect(env_file)
    # Owner choice: the section id is the weather id (inferred, research-sources.md). Owner 1 (fair) when it has a kind 0 timeline;
    # otherwise the lowest owner that has one (indoor/dungeon files carry owners such as 2 or 19 only). The choice is recorded.
    sections = {s["owner_id"]: s for s in data["sections"]}
    def has0(sec): return any(t["kind"] == 0 and t["frames"] for t in sec["timelines"])
    if 1 in sections and has0(sections[1]):
        owner, reason = 1, "owner 1 (fair weather, inferred)"
    else:
        cands = sorted(o for o, sec in sections.items() if has0(sec))
        if not cands:
            raise SystemExit(f"{bg}: no owner with a kind 0 timeline")
        owner, reason = cands[0], f"owner 1 absent or without kind 0; lowest owner with kind 0 (owners {sorted(sections)})"
    section = sections[owner]
    tl = {t["kind"]: t["frames"] for t in section["timelines"]}
    out = {"envb": env_path, "envbSha256": data["sha256"], "lvb": f"{native}/level/{bg}.lvb", "owner": owner, "ownerReason": reason,
           "cycleSeconds": section["cycle_seconds"], "owners": sorted(sections),
           "lighting": [{"t": f["time_seconds"], "sun": col(f["sunlight"]), "moon": col(f["moonlight"]), "ambientScale": f["ambient_light_scale"],
                         "ambientSaturation": f["ambient_light_saturation"], "ambientAttenuation": f["ambient_attenuation"],
                         "extraAmbient": col(f["extra_ambient"]), "extraWeight": f["extra_ambient_weight"], "extraParameter": f["extra_parameter"],
                         "parameters": f["parameters"]} for f in tl[0]]}
    if 13 in tl:
        out["fog"] = [{"t": f["time_seconds"], "rgba": f["fog_color"]["rgba"], "intensity": f["fog_color"]["intensity"], "start": f["start_distance"],
                       "fade": f["fade_distance"], "blend": f["blend"]} for f in tl[13]]
    if 9 in tl:   # kind 9 ToneMapping (Physis names; field meaning unproven, candidate only)
        out["tonemap"] = [{"t": f["time_seconds"], "w": f["adapted_luminance_w"], "x": f["adapted_luminance_x"], "y": f["adapted_luminance_y"],
                           "tonemapY": f["tonemap_y"], "tonemapX": f["tonemap_x"], "adaptationRate": f["adaptation_rate"]} for f in tl[9]]
    if 10 in tl:  # kind 10 ColorFilter
        out["colorFilter"] = [{"t": f["time_seconds"], "saturation": f["saturation"], "brightness": f["brightness"], "contrast": f["contrast"],
                               "hue": f["hue"], "filterIntensity": f["filter_intensity"]} for f in tl[10]]
    # kind 2 Cloud and kind 12 Starfield are not decoded by inspect_environment: read their raw frames here (offsets are in the frame list)
    import struct
    blob = env_file.read_bytes()
    R = lambda fmt, o: struct.unpack_from("<" + fmt, blob, o)
    size, version, offset, sc, aux = R("IIiIi", 16)
    for i in range(sc):
        sec = 20 + offset + i * 16
        rel, tc, own, foot = R("4I", sec)
        if own != owner:
            continue
        for j in range(tc):
            t = sec + rel + j * 12
            ft, fc, kind = R("iII", t)
            if kind not in (2, 12):
                continue
            frames = []
            for o in R("i" * fc, t + ft):
                at = t + ft + o
                if kind == 2:
                    time, main, alt, mi, ai, d_off, a_off = R("fIIffii", at)
                    frames.append({"t": time, "mainCloud": main, "altCloud": alt, "mainIntensity": mi, "altIntensity": ai,
                                   "diffuse": list(R("4Bf", at + d_off)), "ambient": list(R("4Bf", at + a_off))})
                else:
                    # fields a, b, c, unk5, unk7, procedural are floats (a 0x40200000 = 2.5, b 5.0, c 1.8/0.7/1.0): the first version read a, b, c as u32
                    time, a, b, c, u5, m_off, u7, proc = R("fffffiff", at)
                    frames.append({"t": time, "a": a, "b": b, "c": c, "unk5": u5, "unk7": u7, "procedural": proc, "moon": list(R("4Bf", at + m_off))})
            out["cloud" if kind == 2 else "starfield"] = frames
    # outdoor AMB probe: highest sky visibility
    side = read_json(base / "lighting/lights.json")
    out["lightsSummary"] = {"lights": side["stats"]["lights"], "volumes": side["stats"]["volumes"], "envLocations": side["stats"]["envLocations"]}
    best = None
    for loc in side["envLocations"]:
        name = Path(loc["amb"]).stem
        f = raw / name / "native-lumina.mdl"
        if not f.is_file():
            continue
        a = inspect(f)
        sv = a["sky_visibility_sh"][0]
        if best is None or sv > best[0]:
            best = (sv, name, a)
    if best:
        sv, name, a = best
        out["ambient"] = {"probe": name, "skyVisibilityL0": sv, "slot": 1,
                          "frames": [{"t": f["time_seconds"], "l0": [f["red"][0], f["green"][0], f["blue"][0]]} for f in a["frames"] if f["weather_slot"] == 1]}
    out["kinds"] = sorted(tl)
    return out

if __name__ == "__main__":
    names = sys.argv[1:]
    if names == ["--served"] or not names:
        names = list(json.loads((ROOT / "data/territories/served-index.json").read_text(encoding="utf-8"))["territories"])
    path = ROOT / "config/towns/daynight.json"
    result = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    report = {}
    for bg in names:
        try:
            result[bg] = build(bg)
            r = result[bg]
            report[bg] = {"parsed": True, "owner": r["owner"], "ownerReason": r["ownerReason"], "kinds": r["kinds"], "lightingKeys": len(r["lighting"]),
                          "ambientProbe": r.get("ambient", {}).get("probe"), **r.get("lightsSummary", {})}
        except SystemExit as e:
            report[bg] = {"parsed": False, "error": str(e)}
        except Exception as e:  # noqa: BLE001
            report[bg] = {"parsed": False, "error": repr(e)}
        print(bg, report[bg], flush=True)
    path.write_text(json.dumps(result, indent=1) + chr(10), encoding="utf-8")
    (ROOT / "evidence/territories/lighting/daynight/export-report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
