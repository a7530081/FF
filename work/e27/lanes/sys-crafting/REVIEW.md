# Review: sys-crafting
Verdict: integrate (as inert pack; register.json queued_for_integration=false stays until requires_first is met).
- git apply --check at repo root: OK; 6 new files only, under tools/systems_pack/crafting and tests/Reimagined.Crafting.Checks.
- Gated by OF_CRAFT=1, returns "crafting-disabled" otherwise; not under src/, no shared list edited.
- No absolute user paths, no network/process code (only Environment.GetEnvironmentVariable).
- Names spot-checked against data/original-client/items/items.json: 銅礦5106, 錫礦5107, 火之碎晶2, 土之碎晶5, 楓木木材5361, 骨片5432, 青銅錠5056, 青銅手斧2546, 變種劍1602 all match verbatim; ids match.
- Tests assert 12 concrete outcomes (disabled, unknown, level, materials, settle, repeat, cancel, full bag). Not re-run by reviewer (read-only).
- STATUS.md honest: lists open items and what was not run. Note: only 3 sample recipes; 鍛造 craft name not verified by me.
