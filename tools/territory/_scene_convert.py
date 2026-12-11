"""Parallel, resumable conversion of native BG models into the shared store.

Reuses the verified AssetBridge model/material path unchanged (profile flags in
_scene_common.PROFILE_FLAGS, i.e. --bg-layer-inputs so NativeBgMaterial.gd can apply
the source-verified bg.shpk dual-layer adapter). After each model the decoded PNGs are
moved into state/conversion-cache/shared/textures/<native texture path>.png, so every
native texture is stored once and referenced by every model (relative URIs in
model.gltf and bg-materials.json). Per-model record: conversion.json in the model
folder plus one JSON line in conversion-log.jsonl.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _scene_common import (ASSET_BRIDGE, DOTNET, PROFILE, PROFILE_FLAGS, SHARED, SQPACK, bridge_env,
                           model_dir, read_json, sha256_bytes, sha256_file, texture_store_path, write_json)

_store_lock = threading.Lock()
_log_lock = threading.Lock()
LOG = SHARED / "models" / PROFILE / "conversion-log.jsonl"


def _rel(target: Path, start: Path) -> str:
    return os.path.relpath(target, start).replace("\\", "/")


def _store_texture(local: Path, native: str | None, final_dir: Path):
    """Move one decoded PNG into the shared store. Returns (relative uri, record)."""
    digest = sha256_file(local)
    if native is None:
        target = SHARED / "textures" / "_derived" / (digest + ".png")
    else:
        target = texture_store_path(native)
    with _store_lock:
        variant = False
        if target.exists():
            if sha256_file(target) != digest:
                # Same native path but different decoded bytes: keep both, never overwrite.
                target = target.with_name(target.stem + "." + digest[:12] + ".png")
                variant = True
                if target.exists():
                    local.unlink()
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(local, target)
            else:
                local.unlink()
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(local, target)
    return _rel(target, final_dir), {"native": native, "sha256": digest, "store": _rel(target, SHARED),
                                     "bytes": target.stat().st_size, "variant": variant}


def _postprocess(work: Path, final_dir: Path):
    evidence = read_json(work / "evidence.json")
    native_of = {}
    for dep in evidence.get("dependencies", []):
        if isinstance(dep, dict) and isinstance(dep.get("converted"), str) and dep.get("path", "").endswith(".tex"):
            native_of[dep["converted"]] = dep["path"]
    bgm_path = work / "bg-materials.json"
    bgm = read_json(bgm_path) if bgm_path.exists() else None
    if bgm:
        for m in bgm["materials"]:
            for t in m.get("textures", []):
                native_of[t["file"]] = t["nativePath"]
    uris, textures = {}, {}
    for png in sorted(work.glob("*.png")):
        uri, record = _store_texture(png, native_of.get(png.name), final_dir)
        uris[png.name] = uri
        textures[png.name] = record
    gltf = read_json(work / "model.gltf")
    # One image per unique stored texture; textures[] re-pointed accordingly.
    images, index_of, remap = [], {}, {}
    for i, image in enumerate(gltf.get("images", [])):
        uri = uris.get(image["uri"], image["uri"])
        if uri not in index_of:
            index_of[uri] = len(images)
            images.append({"uri": uri})
        remap[i] = index_of[uri]
    gltf["images"] = images
    for t in gltf.get("textures", []):
        t["source"] = remap[t["source"]]
    write_json(work / "model.gltf", gltf, indent=1)
    if bgm:
        for m in bgm["materials"]:
            for t in m.get("textures", []):
                t["file"] = uris.get(t["file"], t["file"])
        write_json(bgm_path, bgm, indent=1)
    raw = work / "native-lumina.mdl"
    source = {"bytes": raw.stat().st_size, "sha256": sha256_file(raw)} if raw.exists() else None
    for scratch in ("native-lumina.mdl", "skin-data.json"):
        # Raw MDL copy (hash kept) and skin weights are not used by static BG.
        if (work / scratch).exists():
            (work / scratch).unlink()
    return evidence, source, textures


def convert_one(native: str, timeout: int = 300, retry_failed: bool = False, force: bool = False):
    final_dir = model_dir(native)
    record_path = final_dir / "conversion.json"
    if record_path.exists() and not force:
        record = read_json(record_path)
        if record.get("status") == "converted" and (final_dir / "model.gltf").exists():
            return record, True
        if record.get("status") == "failed" and not retry_failed:
            return record, True
    work = final_dir.with_name(final_dir.name + ".partial")
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    start = time.time()
    command = [str(DOTNET), str(ASSET_BRIDGE), str(SQPACK), native, str(work), *PROFILE_FLAGS]
    record = {"nativePath": native, "profile": PROFILE, "flags": PROFILE_FLAGS, "bridge": str(ASSET_BRIDGE.relative_to(ASSET_BRIDGE.parents[6])).replace("\\", "/"),
              "bridgeSha256": sha256_file(ASSET_BRIDGE)}
    try:
        r = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, env=bridge_env(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        ok = r.returncode == 0 and (work / "model.gltf").exists() and (work / "evidence.json").exists()
        if not ok:
            tail = (r.stderr or r.stdout or "").strip().splitlines()
            reason = next((line.strip() for line in tail if "Exception" in line), tail[0].strip() if tail else f"exit {r.returncode}")
            record.update(status="failed", exitCode=r.returncode, reason=reason[:400],
                          stderrTail="\n".join(tail[-6:])[:2000])
    except subprocess.TimeoutExpired:
        ok = False
        record.update(status="failed", reason=f"timeout after {timeout}s")
    if ok:
        evidence, source, textures = _postprocess(work, final_dir)
        gltf_bytes = (work / "model.gltf").read_bytes() + (work / "model.bin").read_bytes()
        record.update(status="converted", source=source, outputSha256=sha256_bytes(gltf_bytes),
                      vertices=evidence.get("vertices"), triangles=evidence.get("triangles"),
                      mainMeshes=evidence.get("mainMeshes"), textures=textures,
                      materials=[d["path"] for d in evidence.get("dependencies", []) if isinstance(d, dict) and str(d.get("path", "")).endswith(".mtrl")])
    record["seconds"] = round(time.time() - start, 3)
    record["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    if final_dir.exists():
        shutil.rmtree(final_dir)
    if ok:
        os.replace(work, final_dir)
    else:
        # Keep only the failure record (the partial output is not useful).
        shutil.rmtree(work, ignore_errors=True)
        final_dir.mkdir(parents=True, exist_ok=True)
    write_json(record_path, record, indent=1)
    with _log_lock:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({k: v for k, v in record.items() if k not in ("textures", "stderrTail")}, ensure_ascii=False) + "\n")
    return record, False


def convert_all(paths, workers=10, timeout=300, retry_failed=False, progress=True, reconvert_prefixes=()):
    """reconvert_prefixes: native path prefixes (e.g. "bgcommon/") whose models are converted again
    even when a converted record exists (after an AssetBridge change). Other models stay cached."""
    results = {}
    prefixes = tuple(reconvert_prefixes)
    todo = sorted(set(paths))
    done = 0
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(convert_one, p, timeout, retry_failed, bool(prefixes) and p.startswith(prefixes)): p for p in todo}
        for future in as_completed(futures):
            native = futures[future]
            try:
                record, cached = future.result()
            except Exception as error:  # pipeline bug: record, keep going
                record, cached = {"nativePath": native, "status": "failed", "reason": f"pipeline: {error!r}"}, False
            results[native] = record
            done += 1
            if progress and (not cached or done % 50 == 0):
                print(f"[{done}/{len(todo)} {time.time()-t0:.0f}s] {record['status']} {native} {record.get('seconds','')}"
                      + (f" :: {record.get('reason')}" if record["status"] != "converted" else ""), flush=True)
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("list", type=Path, help="JSON array of native .mdl paths")
    p.add_argument("--workers", type=int, default=10)
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--retry-failed", action="store_true")
    a = p.parse_args()
    res = convert_all(read_json(a.list), a.workers, a.timeout, a.retry_failed)
    print(json.dumps({"converted": sum(r["status"] == "converted" for r in res.values()),
                      "failed": sum(r["status"] != "converted" for r in res.values())}))
