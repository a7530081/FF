"""Shared paths and helpers for the territory scene pipeline (build_scene / check_scene).

Read-only against the installed TC client: every native file is fetched through the
existing bridges (SceneBridge / AssetBridge) which use Lumina's index lookups. No
archive scans or extractions.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SQPACK = Path(os.environ.get("FFXIV_SQPACK", "D:/Download/FINAL FANTASY XIV TC/game/sqpack"))
DOTNET = ROOT / "work/engine_route/dotnet10/dotnet.exe"
DOTNET_HOME = ROOT / "work/engine_route/dotnet10-home"
SCENE_BRIDGE = ROOT / "tools/scene_bridge/bin/Release/net10.0/SceneBridge.dll"
ASSET_BRIDGE = ROOT / "tools/engine_route/AssetBridge/bin/Release/net10.0/AssetBridge.dll"
TERRITORY_CSV = ROOT / "work/map_inventory/territories.csv"
SHARED = ROOT / "state/conversion-cache/shared"
TERRITORIES = ROOT / "state/conversion-cache/territories"
EVIDENCE = ROOT / "evidence/territories"
PYTHON_TOOL_VERSION = "territory-scene/2026-12-04.1"
# Conversion profile: AssetBridge flags. Part of the shared model key, so a model
# converted with different flags never collides with this one.
PROFILE = "bg-layer-inputs"
PROFILE_FLAGS = ["--bg-layer-inputs"]
LAYER_FILES = ["bg", "planevent", "planmap", "planlive"]


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path: Path, value, indent=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=indent, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    os.replace(tmp, path)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def territory_rows():
    with open(TERRITORY_CSV, encoding="utf-8-sig", newline="") as f:
        return {row["territory_id"]: row for row in csv.DictReader(f)}


def resolve_territory(arg: str):
    """Return (bg_dir, bg_name, territory_ids) for a TerritoryType id or bg path.

    bg_dir is e.g. 'bg/ffxiv/wil_w1/twn/w1t1'. The scene cache is keyed by bg name,
    because many TerritoryType rows share one bg scene."""
    rows = territory_rows()
    if arg.isdigit():
        row = rows.get(arg)
        if row is None:
            raise SystemExit(f"TerritoryType {arg} not in {TERRITORY_CSV}")
        level = row["bg_path"]
    else:
        level = arg.removeprefix("bg/").removesuffix(".lgb")
    # bg_path in the inventory is 'ffxiv/wil_w1/twn/w1t1/level/w1t1'
    parts = level.split("/")
    if "level" in parts:
        parts = parts[:parts.index("level")]
    bg_dir = "bg/" + "/".join(parts)
    name = parts[-1]
    ids = sorted((int(k) for k, r in rows.items()
                  if r["bg_path"].split("/level/")[0] == "/".join(parts)), key=int)
    return bg_dir, name, ids


def model_dir(native_path: str) -> Path:
    """Shared per-model output folder, mirrors the native path under the profile."""
    rel = native_path.removesuffix(".mdl")
    return SHARED / "models" / PROFILE / rel


def texture_store_path(native_texture: str) -> Path:
    return SHARED / "textures" / (native_texture.removesuffix(".tex") + ".png")


def bridge_env():
    env = dict(os.environ)
    env["DOTNET_ADD_GLOBAL_TOOLS_TO_PATH"] = "false"
    env["DOTNET_CLI_HOME"] = str(DOTNET_HOME)
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    return env
