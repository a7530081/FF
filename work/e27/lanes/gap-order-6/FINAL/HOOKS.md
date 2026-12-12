# HOOKS gap-order-6 (2026-12-12, HEAD 875044fd)
The patch is new-file-only data under `data/original-client/quests/e27-gap-order-6/`. No loader reads it.
- H1. Definition files keep every `confidence` as in `definitions-e25d.json` and only drop the order-dp gate; promotion to rank 2 is the integrator's call and needs a live pass. `scenes/<id>.json` is NOT changed; corrected heads are in each definition (`e27Basis.use`, `headScene`) and `register.json`.
- H2. 67096 is also in `side-shroud` (it defines 67096.json) and listed in gap-unlock-2 / open-chocobo registers. One lane registers a quest id: register the quest from open-chocobo (side-shroud is verified to ship a 67096.json too; do not merge two) and use this lane only as order evidence; if open-chocobo is not integrated use this lane's file.
- H3. 66522 appears in `gap-cap-1/FINAL/register.json` (as a `previous` link). Not a duplicate definition.
- H4. 66003 side finding: scene 5 (NpcTrade by PFREWAHL) is bound to no interaction and no `GetNpcTradeItemInfo` hook exists for ACTOR2; unresolved, not an order-dp row.
