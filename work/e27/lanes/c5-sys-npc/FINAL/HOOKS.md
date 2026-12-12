# c5-sys-npc hooks
None required. Apply the patch; nothing registers and nothing calls e27_npc_service (default off, no wire).
Optional: add `python -I -B -X utf8 work/original-client-run/e27_npc_check.py` to the offline test list.
Future hook (only after the OPEN packet is measured): lobby_b/event front constructs `Service(enabled=<env switch>, name_problem=chara_lobby.name_problem, name_taken=<CharaStore.name_taken>)`.
