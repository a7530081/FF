# c5-sys-grand-company hooks (integrator only; 2 one-line additions, no existing line changes)

Order: apply `work/e27/lanes/open-grand-company/open-grand-company-0001.patch` (the single GC rule set) first, then
`c5-sys-grand-company-0001.patch` (5 new files). Then add the two lines below. Anchors are what counts (each occurs exactly once in
HEAD f61df076 and in the 2026-12-12 working tree; line numbers are HEAD).
Both hooks are inert unless `OF_E27_GC=1` (read per call in `e27gc.on()`). Add `OF_E27_GC` and `OF_E27_GC_SEAL_SLOTS` to the
unset list of the suite runner together with the other OF_* switches (shared list: integrator edit, not done here).

## Front: work/original-client-run/event_flow.py

F1. BEFORE `# ---------------------------------------------------------------- constants` (line 62, after the optional-module imports;
if wire-teleport's F3 is already there, put this line next to it):
```
import e27_grand_company_wire as e27gc   # noqa: E402  (E27 c5-sys-grand-company: every hook tests e27gc.on() = OF_E27_GC=1 first)
```
F2. AFTER `            self.mirror.completed.add(q)` (line 950, inside `if msg.get('completeFlag'):` of the quest-result handler):
```
            if e27gc.on(): step.notes.extend(e27gc.on_quest_complete(self, q, step.packets))   # E27 c5-sys-grand-company (enlist 66219-66221)
```

## Host (src/)
None. Nothing in src/ is touched. The host gaps (persisted GC field, `EquipContext.GrandCompany` feed in ClientInventory, rank
display packet) are listed in STATUS.md as 先留.

## Note on the open-grand-company checker
Its `inert` check scans src/**/*.cs and work/original-client-run/*.py for its folder name. The adapter reads that folder from
`data/original-client/e27-sys-grand-company/register.json` ("rulesDir"), so the check stays green (proved: both patches applied in
scratch with repo npcs/quests/items data -> `OK 30 checks`) and the rules stay unused while OF_E27_GC is unset. This routing is an
integrator decision (STATUS.md, owner decisions). The module does no I/O at import (F1 is unconditional).

## After hooking
- `python -I -B -X utf8 work/original-client-run/test_e27_grand_company_wire.py` -> `OK 28 checks` (SKIP of the rule part if open-grand-company is absent).
- F2 was executed in scratch (hooked HEAD event_flow.py, `_apply_quest_msg` with 66220 completeFlag): switch on -> enlist note; off -> no change.
- `python -I -B -X utf8 data/original-client/e27-open-grand-company/check_open_grand_company.py` -> `OK 30 checks`.
- Existing front suites with the switch unset (not run by this lane: test_event_flow.py needs the full repo tree).

## FINAL addendum (2026-12-12, HEAD f61df076)
event_flow.py is CRLF: insert F1/F2 with CRLF (a plain LF insert makes a mixed-ending file). The F1 anchor is shared with c5-sys-leves and wire-teleport; the order of the three import lines does not matter. Anchors re-checked unique at f61df076.
