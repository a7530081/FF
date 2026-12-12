# READY kit-WHM
Verdict: ready as an opt-in patch (data + one class + checks); nothing changes until the one-line hook in HOOKS.md is added.
Switch: `E28WhmKit.Apply(catalog, jobsDirectory)` (suggested env gate `OF_E28_WHM_KIT=1`); revert = remove the line.
Unblocks: WHM Lv54-100 has a real damage chain (Stone III, IV, Glare, Glare III, Dia, Holy III, Glare IV with the 閃颯預備 gauge); the generated spec had empty single-target lists from Lv72 and no filler at Lv54+. Also the full kit inventory and gaps for the integrator (`kit.json`).
Conflicts: lane rotation-CNJ (`CnjSpecOverlay`, WHM Lv30-50): call it first, then this lane, which replaces WHM Lv30-100 (its TTK/DoT gates are the same formula; Holy range condition `enemies.near.self(8)` is the same). Lane blk-level-cap: only matters if WHM above its cap is wanted. Does not touch curated/whm*.json, job-promotions.json or any existing file; `whm.presence` is swapped inside the loaded catalog only.
