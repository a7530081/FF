# c5-sys-collections hooks
None. Apply the patch; nothing registers. Sightseeing-log wiring would need an emote/adventure packet pair that no docs/original-client-*-packets.md describes (only AC 994 "emote start?" layout, event-packets.md:155), so no host/front hook is written. Orchestrion rolls need no hook: the store lane (OF_STORE, item-use -> StoreRules.Use, ACS 919) already covers all 772.
Integrator step (optional): add `python -I -B -X utf8 work/original-client-run/e27_collections_check.py` to the offline test list.
