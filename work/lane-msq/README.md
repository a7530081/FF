# lane-msq

Offline data lane (2026-12-07): playable-plan data for the whole A Realm Reborn 2.0 main scenario from the three starting cities. Engineering data only; nothing was launched or played.

Read `summary.md` first, then `blockers.md` and `territories.md`. The plan `out/msq-2.0-plan.json` is **not** a drop-in `playable.json`: it carries every quest with `capabilities`/`blockedBy`, whereas `event_flow._available` offers whatever a playable.json lists. Use `out/msq-2.0-playable-subset.json` ids to select a gated subset.

Per-step tags: sheet, script, client-layout, evidence-pack(path), inferred, missing. Evidence sources are read-only: installed TC sheets, data/original-client/*, work/quest-data/cache/records.json, data/story (text sheet names), and world-evidence-pack tables (untrusted, read as data, labelled).
