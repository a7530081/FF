"""Targeted TC Toto-Rak action presentation audit; no archive scan or export."""
from __future__ import annotations

import json
import sqlite3
import sys
import zlib
from pathlib import Path

from local_excel import read_sheet, fingerprint

PROJECT = Path(__file__).resolve().parents[2]
TABLES = Path(r"D:\Download\FINAL FANTASY XIV TC\素材提取\named_tables\exd")
SCHEMAS = Path(__file__).parent / "schemas"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sheets = {name: read_sheet(TABLES, name, SCHEMAS) for name in
              ["Action", "ActionTimeline", "ActionCastTimeline", "ActionCastVFX"]}
    vfx = read_sheet(TABLES, "VFX")
    actions = sheets["Action"].rows
    db = sqlite3.connect("file:" + (PROJECT / "state/assets.sqlite").resolve().as_posix() + "?mode=ro", uri=True)

    def asset(path):
        key = f"{zlib.crc32(path.lower().encode()) ^ 0xffffffff:08x}"
        rows = db.execute("SELECT id FROM assets WHERE path_hash=?", (key,)).fetchall()
        refs = [{"path": row[0], "assetId": row[1]} for row in db.execute(
            "SELECT target_path,target_asset_id FROM dependencies WHERE source_asset_id=?", (rows[0][0],))] if len(rows) == 1 else []
        return {"nativePath": path, "hash": key, "matches": len(rows), "assetIds": [row[0] for row in rows],
                "status": "unique-hash-match" if len(rows) == 1 else "missing-or-ambiguous",
                "observedReferences": refs, "referenceScope": "Existing indexed prefix strings; not full semantic TMB/PAP/AVFX decoding."}

    def timeline(row_id):
        row = sheets["ActionTimeline"].rows.get(row_id)
        key = row.get("Key", "") if row else ""
        paths = [asset("chara/action/" + key + ".tmb")] if key and "[" not in key else []
        return {"rowId": row_id, "key": key, "assetCandidates": paths,
                "playbackVerified": False, "papEventBinding": "Requires semantic TMB C010 decoding; native animation name not inferred from action number."}

    def vfx_info(row_id):
        row = vfx.rows.get(row_id)
        key = row.get("Column0", "") if row else ""
        return {"rowId": row_id, "key": key,
                "asset": asset("vfx/common/eff/" + key + ".avfx") if key else None, "playbackVerified": False}

    def record(action_id):
        row = actions[action_id]
        start = sheets["ActionCastTimeline"].rows.get(row["AnimationStart"])
        cast_vfx = sheets["ActionCastVFX"].rows.get(row["VFX"])
        return {"sourceActionId": action_id, "nameTc": row["Name"],
                "isPlayerAction": row["IsPlayerAction"], "isPvP": row["IsPvP"],
                "sourceClassJobId": row["ClassJob"], "sourceUnlockLevel": row["ClassJobLevel"],
                "timing": {"cast100ms": row["Cast100ms"], "recast100ms": row["Recast100ms"]},
                "targeting": {"castType": row["CastType"], "range": row["Range"], "effectRange": row["EffectRange"]},
                "dependencies": {
                    "castTimeline": {"rowId": row["AnimationStart"], "data": start,
                        "timeline": timeline(start["Name"]) if start else None,
                        "vfx": vfx_info(start["VFX"]) if start else None},
                    "castVfx": {"rowId": row["VFX"], "data": cast_vfx,
                        "vfx": vfx_info(cast_vfx["VFX"]) if cast_vfx else None},
                    "animationEnd": timeline(row["AnimationEnd"]), "animationHit": timeline(row["ActionTimelineHit"]),
                    "sound": {"status": "TMB sound-event interpretation pending"}},
                "ownershipStatus": "Presentation candidate; local row/model family is not a modern instance action-use log."}

    groups = [
        {"id": "totorak.acid_mist", "englishLabel": "Acid Mist", "nameTc": "酸霧", "preferredPresentationCandidates": [364, 1014],
         "modelFamily": "m0005", "runtimeAttackIds": ["acid-mist"],
         "rationale": "Both rows share m0005 mon_sp001 end/hit timelines, matching the verified flower model family. Exact current boss variant not established."},
        {"id": "totorak.realm_shaker", "englishLabel": "Realm Shaker", "nameTc": "震撼領域", "preferredPresentationCandidates": [697, 2670],
         "modelFamily": "m0001", "runtimeAttackIds": ["realm-shaker"],
         "rationale": "m0001 mon_sp005; candidates have native castType5/effectRange6. Edited video narration and guide damage targeting disagree."},
        {"id": "totorak.sticky_web", "englishLabel": "Sticky Web", "nameTc": "黏網", "preferredPresentationCandidates": [698],
         "modelFamily": "m0001", "runtimeAttackIds": ["sticky-web-pod"],
         "rationale": "m0001 mon_sp006 appears in the native 697-704 spider boss/gimmick cluster. Shared name also covers ordinary diremite attacks."},
        {"id": "totorak.silkscreen", "englishLabel": "Silkscreen", "nameTc": "蛛網幕", "preferredPresentationCandidates": [701, 2671],
         "modelFamily": "m0001", "runtimeAttackIds": ["silkscreen"],
         "rationale": "Both map to m0001 mon_sp007; raw castType4/effectRange15. Knockback magnitude and modern ownership are not established by this row."},
        {"id": "totorak.deadly_thrust", "englishLabel": "Deadly Thrust", "nameTc": "致命尾刺", "preferredPresentationCandidates": [702],
         "modelFamily": "m0001", "runtimeAttackIds": ["tail-poison-circle"],
         "rationale": "m0001 mon_sp008 in boss cluster, native ground-target castType2/range60. Row2672 shares animation but uses different range/shape and remains an alternative, not a substitute."},
        {"id": "totorak.pod_burst", "englishLabel": "Pod Burst", "nameTc": "毒液飛散", "preferredPresentationCandidates": [730],
         "modelFamily": "gimmick/f1r1", "runtimeAttackIds": ["pod-poison-burst"],
         "rationale": "Exact native end timeline mon_sp/gimmick/f1r1_boss_shigaibakuha directly names the dungeon. English-label equivalence is a functional candidate, not an exported English row."},
    ]
    chosen = set()
    for group in groups:
        group["sameNameActionIds"] = [row_id for row_id, row in actions.items() if row["Name"] == group["nameTc"]]
        chosen.update(group["sameNameActionIds"])
    chosen.update([699, 700, 703, 704])
    records = [record(row_id) for row_id in sorted(chosen)]
    by_id = {row["sourceActionId"]: row for row in records}
    for group in groups:
        group["sourceActions"] = [by_id[row_id] for row_id in group["preferredPresentationCandidates"]]
        native = set()
        def visit(value):
            if isinstance(value, dict):
                if value.get("status") == "unique-hash-match" and "nativePath" in value: native.add(value["nativePath"])
                for child in value.values(): visit(child)
            elif isinstance(value, list):
                for child in value: visit(child)
        visit(group["sourceActions"])
        group["nativePaths"] = sorted(native)

    bindings_path = PROJECT / "tools/engine_route/evidence/enemies/enemy-bindings.json"
    bindings = json.loads(bindings_path.read_text("utf-8"))
    models = [{key: row.get(key) for key in ["bnpcNameId", "nameTc", "bnpcBaseId", "modelCharaId", "nativePath", "variant", "materialVariant", "modelScale"]}
              for row in bindings["bindings"]]
    pap_candidates = []
    for model in ["m0001", "m0005"]:
        for name in ["move", "monster", "normal"]:
            path = f"chara/monster/{model}/animation/a0001/bt_common/resident/{name}.pap"
            pap_candidates.append({"asset": asset(path), "semanticMapping": "Unverified candidate name; idle/attack/death entries require PAP/TMB decoding and skeleton compatibility."})

    result = {"schemaVersion": 1, "sourceClientVersion": "2026.11.05.0000.0000",
        "scope": "Targeted local presentation/source audit only. No enemy action exported, animation played, or exact boss script established.",
        "sourceFiles": [source for sheet in [*sheets.values(), vfx] for source in sheet.sources],
        "columnMappings": {name: sheet.columns for name, sheet in sheets.items()},
        "actionSchemaAdaptation": sheets["Action"].adaptation, "groups": groups, "actions": records,
        "relatedGimmickActionIds": [699, 700, 703, 704],
        "modelIdentityEvidence": {"manifest": str(bindings_path), "fingerprint": fingerprint(bindings_path),
            "bindings": models, "caveat": bindings["externalVersionCaveat"]},
        "papCandidates": pap_candidates,
        "webEvidence": [
            {"url": "https://www.icy-veins.com/ffxiv/the-thousand-maws-of-toto-rak-dungeon-guide", "published": "2022-04-25",
             "observedClaims": "6.1 redesign; adds70%/30%, tail40%. Secondary guide, no TC version proof."},
            {"url": "https://ffxiv.consolegameswiki.com/wiki/The_Thousand_Maws_of_Toto-Rak",
             "observedClaims": "Four adds and tail at50%. Conflicts with other guides; no TC version proof."},
            {"url": "https://www.youtube.com/watch?v=kspZoQSqCm0", "observedBy": "Root agent through browser and transcript",
             "observations": ["5:21 no initial pods visible", "5:37 two adds visible", "5:37 forward line described", "5:47 tail/pool demonstrated", "5:54 tail break/vulnerability described"],
             "limits": "Edited footage does not establish exact health thresholds. Realm Shaker narration conflicts with other sources."},
            {"url": "https://ff14.huijiwiki.com/wiki/监狱废墟托托·拉克千狱", "observedBy": "Root agent",
             "observedClaims": "Current page interpreted as adds80%/30%, tail50%. Retain as conflicting reference, not definitive script."}],
        "unresolved": ["Modern instance use of same-name Action variants", "Thresholds and exact target semantics across conflicting guides",
            "Tail BNpcBase/model and pod Type4 visual path", "PAP idle/attack/death names and correct monster skeleton variant",
            "TMB C010 PAP binding, C192/C197 AVFX timing/attachment, particles/sound and original playback",
            "Enemy damage potency and server-only AI timing are not supplied by Action presentation rows"]}
    out = PROJECT / "data/jobs/totorak-enemy-presentation-audit.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), "utf-8")
    unique = {path for group in groups for path in group["nativePaths"]}
    assert len(groups) == 6 and all(group["sourceActions"] for group in groups)
    assert by_id[730]["dependencies"]["animationEnd"]["key"] == "mon_sp/gimmick/f1r1_boss_shigaibakuha"
    assert all(by_id[row_id]["dependencies"]["animationEnd"]["assetCandidates"][0]["matches"] == 1
               for group in groups for row_id in group["preferredPresentationCandidates"])
    print(json.dumps({"groups": len(groups), "actionsAudited": len(records), "preferredNativePaths": len(unique),
        "papHashMatches": sum(row["asset"]["matches"] == 1 for row in pap_candidates),
        "path": str(out), "status": "source-presentation-candidates-only"}, ensure_ascii=False))
    db.close()


if __name__ == "__main__":
    main()
