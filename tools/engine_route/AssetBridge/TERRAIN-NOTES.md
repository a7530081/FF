# Native terrain compatibility

The local GPL3+ xivModdingFramework dependency is patched with `vertex-stride.patch`.
Its vertex reader assumed attributes were contiguous and exhausted each native
stride. Totorak terrain MDLs contain declared gaps/padding and raised a size
mismatch. Seeking each declared native DataOffset within each vertex stride
preserves mature field decoders while allowing padding. Source assets are never
modified. Keep this patch when restoring the dependency from upstream.

Actual bgplate0023 conversion passed finite positions/index checks: 2153vertices,
1842triangles,16meshes, native material and ground TEX dependencies resolved.
The rebuilt framework emitted89warnings and AssetBridge12warnings, zeroerrors;
the dependency warning inventory still applies. This is not a shader or scene
quality acceptance.

`tools/asset_formats/terrain_manifest.py` follows Lumina TeraFile layout and
GetPlatePosition. Its native table for Totorak contains142plates of32world units.
Do not substitute the LGB decorations for these terrain plates.
