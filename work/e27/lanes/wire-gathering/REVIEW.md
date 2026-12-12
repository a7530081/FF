# REVIEW: wire-gathering (read-only review, 2026-12-12)

Verdict: **integrate-after-fix** (one small doc fix; the code patch itself is fine to integrate after sys-gathering).

## Checks
| check | result |
|---|---|
| `git apply --check wire-gathering.patch` from repo root | OK (rc 0) |
| new files only | 4 files, all `/dev/null` -> new: `src/Reimagined.OriginalFront/E27/GatheringWire{Host,Checks}.cs`, `work/original-client-run/e27_gathering_{wire,test_wire}.py`. No existing file touched; the 7 hooks are separate (HOOKS.md, hooks-reference.patch) |
| inert / default off | Host `TryAttach` returns null unless `GatheringGate.Enabled` (OF_GATHER=1); `Handle(null, m)` answers `gathering-disabled`. Front consumes nothing unless OF_GATHER=1 and OF_GATHER_HANDLER_TYPE set; handler types owned by other flows rejected (tested). RemainingSource/YieldSource null = every open/select refused even when switched on. Nothing is live until hooks are applied |
| absolute paths / private data | Patch: none. **STATUS.md "Exactly what I ran" contains the full user scratch path `C:/Users/<user>/AppData/...`** -> fix |
| network / process | None. Python modules are pure (no sockets/subprocess); C# reads only project files under projectRoot |
| names vs local TC sheets (named_tables/exd via tools/job_audit/local_excel.read_sheet) | 18 entries checked, all match: ClassJob 16 採掘師/MIN, 17 園藝師/BTN, 18 FSH; GatheringType 0 採掘, 1 碎石, 2 採伐, 3 割草; Item 5509 乳膠, 5380 楓木原木; GatheringItem 137 -> item 5509, 133 -> 5380; GatheringPoint 30013 territory 148 base 11, 30012 territory 148 bonus col 5, 32843 territory 134; GatheringPointBase 11 type 2 with slot0 137, slot1 133 |
| nothing invented | Unknown values (handler type, scene, return params, uses, yield, respawn) are switches/null sources defaulting to closed and listed O1-O9. Job->GatheringType map labelled INFERRED. Test-only fixture handler type 0xEE is confined to the test file |
| checks assert something | C# 25 checks assert concrete reasons, bag counts, phases, persisted slot quantities, log line; Python 29 checks assert consumption, packets and switch parsing |
| STATUS.md honest | Yes: engineering checks only, nothing played, self-test with H4 NOT RUN, live OPEN, hard dependency on sys-gathering measured; hooks-reference.patch failing on dirty tree is disclosed |

## Fixes
1. (required) STATUS.md: replace the absolute scratch path in "Exactly what I ran" with `<scratch>` (no user name/home path in committed docs).
2. (nit) GatheringWireHost.cs doc comment says `FSH (釣魚)`; the TC ClassJob 18 name is 漁師. Comment only, not displayed; change to `FSH (漁師)` when convenient.

## Not verified here
No build, suite or self-test was run in this review (read-only). Integration still requires: sys-gathering applied first, the 7 hooks by anchor text, then the OriginalFront `--self-test` (H4) and `e27_gathering_test_wire.py` on the main tree.
