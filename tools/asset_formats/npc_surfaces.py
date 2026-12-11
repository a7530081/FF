"""Bake native face, iris and hair masks with a resident's own TC customization colors."""
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image

from inspect_native import material
from npc_palette import model_color


def shader_parameters(raw):
    header = material(raw)
    keys, constants, samplers, values = (header[k] for k in
        ("shader_keys", "constants", "samplers", "shader_value_bytes"))
    data = len(raw) - values
    start = data - samplers * 12 - constants * 8
    flags = dict(struct.iter_unpack("<II", raw[start - keys * 8:start]))
    parameters = {key: struct.unpack_from("<" + "f" * (size // 4), raw, data + offset)
                  for key, offset, size in struct.iter_unpack("<IHH", raw[start:start + constants * 8])}
    return flags, parameters


def register_texture(folder, model, filename, pixels):
    rgba = (np.clip(pixels, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(rgba).save(folder / filename, compress_level=2)
    model["images"].append({"uri": filename})
    model["textures"].append({"source": len(model["images"]) - 1})
    return {"index": len(model["textures"]) - 1}


def bake(folder, model, surface, shader, maps, keys, params, palette, tag):
    # Sampler semantics follow ModelTexture.GetShaderMapper in xivModdingFramework.
    with Image.open(folder / maps["normal"]) as image:
        size = image.size
        normal = np.asarray(image.convert("RGBA"), dtype=np.float32) / 255

    def sample(channel):
        if channel not in maps:
            return np.ones_like(normal)
        with Image.open(folder / maps[channel]) as image:
            return np.asarray(image.convert("RGBA").resize(size, Image.Resampling.BILINEAR), dtype=np.float32) / 255

    mask = sample("mask")
    base = sample("base")
    rgb = base[:, :, :3] ** 2
    influence = normal[:, :, 2:3]
    alpha = base[:, :, 3:4]
    roughness = mask[:, :, 1]
    ao = np.ones_like(roughness)
    if shader == "hair.shpk":
        bonus = palette["mark"] if keys.get(0x24826489) == 0x6E5B8F10 else palette["highlight"]
        rgb = palette["hair"] * (1 - influence) + bonus * influence
        alpha = normal[:, :, 3:4]
        ao = mask[:, :, 3] ** 2
    elif shader == "charactertattoo.shpk":
        mole = (np.array([56, 24, 8], np.float32) / 255) ** 2
        rgb = mole * (1 - influence) + palette["mark"] * influence
        alpha = normal[:, :, 3:4]
    elif shader == "skin.shpk":
        rgb *= 1 - influence + palette["skin"] * influence
        if "_fac_" in surface["name"] and palette["lip"] is not None:
            blend = normal[:, :, 3:4] * palette["lip"][3]
            rgb = rgb * (1 - blend) + palette["lip"][:3] * blend
    else:  # The blue channel selects the iris; the sclera retains its MTRL color.
        iris = mask[:, :, 2:3]
        sclera = np.array(params.get(0x11C90091, (1, 1, 1)), np.float32)[:3] ** 2
        rgb *= sclera * (1 - iris) + palette["eyes"] * iris
        alpha = np.ones_like(alpha)
        roughness = np.zeros_like(roughness)
    if shader != "skin.shpk":
        rgb *= np.array(params.get(0x2C2A34DD, (1, 1, 1)), np.float32)[:3]
    pbr = surface["pbrMetallicRoughness"]
    pbr.pop("baseColorFactor", None)
    pbr["baseColorTexture"] = register_texture(folder, model, tag + "-color.png",
        np.concatenate((np.sqrt(np.maximum(rgb, 0)), alpha), axis=2))
    pbr.update(roughnessFactor=1, metallicFactor=0)
    orm = np.stack((ao, roughness, np.zeros_like(roughness)), axis=2)
    orm_tex = register_texture(folder, model, tag + "-orm.png", orm)
    pbr["metallicRoughnessTexture"] = orm_tex
    surface["occlusionTexture"] = orm_tex
    nx, ny = normal[:, :, 0] * 2 - 1, normal[:, :, 1] * 2 - 1
    nz = np.sqrt(np.maximum(0, 1 - nx * nx - ny * ny))
    surface["normalTexture"] = register_texture(folder, model, tag + "-normal.png",
        np.stack((normal[:, :, 0], normal[:, :, 1], nz * .5 + .5), axis=2))
    if shader == "iris.shpk" or (shader == "skin.shpk" and alpha.min() >= 1):
        surface["alphaMode"] = "OPAQUE"
        surface.pop("alphaCutoff", None)
    else:
        surface["alphaMode"] = "MASK"
        surface["alphaCutoff"] = max(1 / 255, min(1, params.get(699138595, (.5,))[0]))


def prepare_parts(parts, base, resident_id, cmp_path, source):
    native = Path(cmp_path).read_bytes()

    def swatch(channel, index):
        rgba = model_color(native,base["Tribe"],base["Gender"],channel,index)
        value = np.frombuffer(rgba, dtype=np.uint8).astype(np.float32) / 255
        value[:3] **= 2
        return value

    hair = swatch("hair", base["HairColor"])[:3]
    palette = {"hair": hair, "skin": swatch("skin", base["SkinColor"])[:3],
               "eyes": swatch("eyes", base["EyeColor"])[:3], "mark": swatch("mark", base["FacialFeatureColor"])[:3],
               "highlight": swatch("highlight", base["HairHighlightColor"])[:3] if base["HairHighlight"] & 128 else hair,
               "lip": swatch("lip", base["LipColor"]) if base["Mouth"] & 128 else None}
    for part in parts:
        original = Path(part["model"])
        folder = original.parent
        model = json.loads(original.read_text(encoding="utf-8-sig"))
        evidence = json.loads((folder / "evidence.json").read_text(encoding="utf-8-sig"))
        by_material = {s["name"]: s for s in model["materials"]}
        maps = {}
        count = 0
        for dep in evidence["dependencies"]:
            name = dep.get("path", "")
            if name.endswith(".tex"):
                channel = next((c for suffix, c in (("_norm.tex", "normal"), ("_n.tex", "normal"),
                    ("_mask.tex", "mask"), ("_s.tex", "mask"), ("_base.tex", "base"), ("_d.tex", "base"))
                    if name.endswith(suffix)), None)
                if channel: maps[channel] = dep["converted"]
            elif name.endswith(".mtrl"):
                shader = dep["shader"]
                if shader in ("hair.shpk", "charactertattoo.shpk", "skin.shpk", "iris.shpk") and "normal" in maps:
                    keys, params = shader_parameters(source.read(name))
                    bake(folder, model, by_material[name], shader, maps, keys, params, palette,
                         f"npc-{resident_id}-{count}")
                    count += 1
                maps = {}
        if count:
            target = folder / f"npc-{resident_id}.gltf"
            target.write_text(json.dumps(model), encoding="utf-8")
            part["model"] = str(target)
            part.pop("colors", None)  # The source swatches are already in the baked maps.
