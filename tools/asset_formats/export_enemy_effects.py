"""Export targeted original enemy TMB/AVFX/sound dependency data.

Separate cache; common VFX normalization/playback remains owned by its exporter.
No source archive is changed and no unknown timing or binder behavior is guessed.
"""
from pathlib import Path
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import zipfile
import zlib

from native_vfx import avfx, tmb

PROJECT = Path(__file__).resolve().parents[2]
WORKSPACE = PROJECT.parents[1]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cache = PROJECT / "state/conversion-cache/enemies/animated-effects"
    native_dir = cache / "native"
    decoded_dir = cache / "decoded"
    for directory in [native_dir, decoded_dir]:
        directory.mkdir(parents=True, exist_ok=True)
    source_animation = json.loads((PROJECT / "evidence/enemy-motion/source-bindings.json").read_text("utf-8"))
    bindings = {}
    for family in source_animation["families"].values():
        for attack, key in family["actions"].items():
            bindings[attack] = {"releaseTimeline": "chara/action/" + key + ".tmb"}
    bindings["pod-poison-burst"] = {"releaseTimeline": "chara/action/mon_sp/gimmick/f1r1_boss_shigaibakuha.tmb",
        "sourceIdentity": "Functional Pod Burst candidate; exact f1r1 native timeline, modern script ownership not established."}
    bindings["acid-mist"]["hitTimeline"] = "chara/action/mon_sp/m0005/mon_sp001_hit.tmb"
    queue = [(row[key], None) for row in bindings.values() for key in ["releaseTimeline", "hitTimeline"] if key in row]
    db = sqlite3.connect("file:" + (PROJECT / "state/assets.sqlite").resolve().as_posix() + "?mode=ro", uri=True)
    archives = {}
    files, decoded, errors, links, emitter_sounds = {}, {}, [], [], []

    def enqueue(path, parent, relation):
        links.append({"source": parent, "target": path, "relation": relation})
        queue.append((path, parent))

    while queue:
        path, parent = queue.pop(0)
        if path in files:
            continue
        if len(files) >= 512:
            raise RuntimeError("Targeted dependency graph exceeded bound")
        key = f"{zlib.crc32(path.lower().encode()) ^ 0xffffffff:08x}"
        matches = db.execute("SELECT assets.id,archives.path,assets.member FROM assets JOIN archives ON assets.archive_id=archives.id WHERE path_hash=?", (key,)).fetchall()
        if len(matches) != 1:
            errors.append({"nativePath": path, "parent": parent, "status": "missing-or-ambiguous", "matches": len(matches)})
            continue
        identifier, archive, member = matches[0]
        if archive not in archives:
            archives[archive] = zipfile.ZipFile(archive)
        data = archives[archive].read(member)
        output = native_dir / (hashlib.sha256(path.encode()).hexdigest()[:12] + "-" + Path(path).name)
        output.write_bytes(data)
        references = sorted(set(raw.decode("ascii") for raw in re.findall(
            rb"(?:vfx|chara|sound)/[A-Za-z0-9_./-]+\.(?:avfx|atex|tex|tmb|scd|mdl|pap|sklb)", data)))
        files[path] = {"nativePath": path, "catalogAssetId": identifier, "path": str(output),
            "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "references": references,
            "archive": archive, "member": member}
        if path.endswith((".tmb", ".avfx")):
            try:
                report = tmb(data) if path.endswith(".tmb") else avfx(data)
                decoded_path = decoded_dir / (output.name + ".json")
                decoded_path.write_text(json.dumps(report, indent=2), "utf-8")
                decoded[path] = str(decoded_path)
                if report["format"] == "tmb":
                    for event in report["entries"]:
                        if event["tag"] == "C002" and event.get("path"):
                            nested = event["path"]
                            if not nested.startswith("chara/action/"):
                                nested = "chara/action/" + nested
                            if not nested.endswith(".tmb"):
                                nested += ".tmb"
                            event["resolvedNativeTimeline"] = nested
                            enqueue(nested, path, "native-C002-nested-timeline")
                        elif event["tag"] in ["C012", "C063"] and event.get("path"):
                            enqueue(event["path"], path, "native-" + event["tag"])
                    decoded_path.write_text(json.dumps(report, indent=2), "utf-8")
                elif report["format"] == "avfx":
                    for emitter_index, node in enumerate(node for node in report['tree'] if node['tag'] == 'Emit'):
                        name = next((field.get('string', '') for field in node.get('children', []) if field['tag'] == 'SdNm'), '')
                        index = next((field.get('i32', -1) for field in node.get('children', []) if field['tag'] == 'SdNo'), -1)
                        if name and index >= 0:
                            emitter_sounds.append({'nativeEffect': path, 'emitterIndex': emitter_index,
                                'nativePath': name, 'soundIndex': index,
                                'timingStatus': 'Exact source/index; emitter scheduling is not independently verified. Not scheduled as a C063 release sound.'})
                            enqueue(name, path, 'native-AVFX-SdNm-SdNo')
            except Exception as error:
                errors.append({"nativePath": path, "status": "decode-failed", "error": str(error)})
        for reference in references:
            enqueue(reference, path, "native-declared-string-reference")
        print(path, len(data), flush=True)

    sound_reports = {}
    bridge = PROJECT / "tools/audio_bridge/bin/Release/net10.0/AudioBridge.dll"
    dotnet = WORKSPACE / "work/engine_route/dotnet10/dotnet.exe"
    for path, source in files.items():
        if not path.endswith(".scd"):
            continue
        output = cache / "audio" / hashlib.sha256(path.encode()).hexdigest()[:12]
        result = subprocess.run([str(dotnet), str(bridge), r"D:\Download\FINAL FANTASY XIV TC\game\sqpack", path, str(output)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW, timeout=90)
        if result.returncode or not (output / "audio-evidence.json").exists():
            sound_reports[path] = {"status": "audio-bridge-failed", "exitCode": result.returncode,
                "stdout": result.stdout, "stderr": result.stderr}
        else:
            report = json.loads((output / "audio-evidence.json").read_text("utf-8"))
            if report["sourceSha256"] != source["sha256"]:
                raise ValueError("Archive and live SqPack SCD hashes disagree")
            sound_reports[path] = {"evidencePath": str(output / "audio-evidence.json"), **report}

    def timeline_events(path, stack=None):
        stack = [] if stack is None else stack
        if path in stack:
            return {"nativeTimeline": path, "status": "nested-cycle"}
        if path not in decoded:
            return {"nativeTimeline": path, "status": "not-decoded"}
        report = json.loads(Path(decoded[path]).read_text("utf-8"))
        events = []
        for event in report.get("entries", []):
            if event["tag"] not in ["C002", "C010", "C012", "C063"]:
                continue
            item = dict(event)
            item["sourceTimeline"] = path
            if event["tag"] == "C002":
                item["nested"] = timeline_events(event["resolvedNativeTimeline"], stack + [path])
            elif event["tag"] in ["C012", "C063"]:
                item["source"] = files.get(event["path"])
                if event["tag"] == "C063":
                    audio = sound_reports.get(event["path"], {})
                    item["audioEvidence"] = audio.get("evidencePath")
                    item["audioSection"] = next((row for row in audio.get("outputs", []) if row["index"] == event["soundIndex"]), None)
            events.append(item)
        return {"nativeTimeline": path, "events": events,
            "scope": "Unflattened original event time/duration/actor/track offsets and attachment data; no seconds conversion or combat hit-time assumption."}

    for binding in bindings.values():
        binding["release"] = timeline_events(binding["releaseTimeline"])
        if "hitTimeline" in binding:
            binding["hit"] = timeline_events(binding["hitTimeline"])
    clock_proof = []
    for model, family in source_animation['families'].items():
        variant = 'animated-m0005b0001-v0001.json' if model == 'm0005' else 'animated-m0001b0003-v0002.json'
        clip_evidence = json.loads((PROJECT / 'evidence/enemy-motion' / variant).read_text())
        for binding in family['bindings']:
            if binding['timelineBinding'] is None:
                continue
            event = next(row for row in binding['timelineBinding']['decodedTimeline']['entries'] if row['tag'] == 'C010')
            seconds = clip_evidence['clips'][binding['clip']]['duration']
            frames = event['animationFrameRange'][1] - event['animationFrameRange'][0]
            ratio = frames / seconds
            if abs(ratio - 30) > 0.001:
                raise ValueError('Enemy PAP/TMB clock proof disagrees with 30 Hz')
            clock_proof.append({'nativeTimeline': binding['timelineBinding']['nativeTimeline'],
                'nativeClip': binding['clip'], 'nativeFrameRange': event['animationFrameRange'],
                'evaluatedClipSeconds': seconds, 'framesPerSecond': ratio})
    (cache / "source-manifest.json").write_text(json.dumps({"files": files, "errors": errors}, indent=2), "utf-8")
    (cache / "decoded-manifest.json").write_text(json.dumps({"files": decoded}, indent=2), "utf-8")
    (cache / "enemy-effects.json").write_text(json.dumps({"schemaVersion": 1, "bindings": bindings,
        "dependencyLinks": links, "soundReports": sound_reports, "avfxSoundBindings": emitter_sounds, "unresolved": errors,
        "presentationClock": {'framesPerSecond': 30, 'independentPapProof': clock_proof,
            'limits': 'C063 source times use this native action presentation clock. Pod Burst has no independent PAP clock proof. Combat damage timing and AVFX emitter clocks are separate.'},
        "scope": "Original enemy VFX/audio sources and event bindings only. Common VFX contract/rendering, codec conversion, attenuation and complete event synchronization remain separate validation."}, indent=2), "utf-8")
    summary = {"bindingCount": len(bindings), "nativeFileCount": len(files), "decodedCount": len(decoded),
        "nestedTimelineCount": sum(link["relation"] == "native-C002-nested-timeline" for link in links),
        "soundCount": len(sound_reports), "audioSectionsDecoded": sum(row.get("status") == "container-decoded" for report in sound_reports.values() for row in report.get("outputs", [])),
        "unresolved": errors, "manifest": str(cache / "enemy-effects.json")}
    (PROJECT / "evidence/enemy-motion/effects-audit.json").write_text(json.dumps(summary, indent=2), "utf-8")
    print(json.dumps(summary, indent=2))
    for archive in archives.values():
        archive.close()
    db.close()


if __name__ == "__main__":
    main()
