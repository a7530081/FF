# Native UI exports

Run `prepare_ability_icons.py --project <project> --tables <named_tables/exd>`
from the workspace. It resolves ability-to-source IDs through the local TC
Action and Trait sheets. The THM/BLM, starter CNJ and starter MRD catalogs
currently produce 71 bindings and 55 distinct TEX requests. Fourteen project
passives explicitly borrow an original icon. The starter CNJ uses icons
403, 405 and 401. The MRD and tank role skills use 260, 255, 261, 2551 and 801.

AssetBridge `<sqpack> <requests.json> <output-folder> --texture-batch` uses
Lumina TEX decoding. It selects a source_hr1 only when present, performs the
documented BGRA→RGBA byte reorder, writes native-resolution PNG with an sRGB
chunk, and records hashes. It does not tint or apply a gamma transform.
Use `verify_ui_exports.py <icons-folder> <evidence.json>` for PNG integrity,
RGBA/sRGB and binding coverage checks. This does not prove client card behavior.

AssetBridge `<sqpack> ui/uld/jobhudblm0.uld <output-folder> --uld` and the
jobhudblm1 equivalent use mature Lumina ULD parsing. All declared atlas assets
are decoded at standard source resolution, preserving UVscale1. The layout
JSON includes original parts rectangles and widget/component data. Native
semantic state selection, timelines and client behavior remain separate work.

Do not display the complete atlas as a substitute for the assembled gauge.
Source gauge outputs remain local in state/conversion-cache/ui/gauges.
