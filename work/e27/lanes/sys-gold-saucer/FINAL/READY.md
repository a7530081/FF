# READY: sys-gold-saucer

Verdict: ready (inert Python rules library; zero playable content by itself)
Codex version chosen: none exists (no work/codex/takeover2/sys-gold-saucer). Source rules are Codex's work/codex/systems/gold-saucer, already moved into the lane.
Patch: FINAL/gold-saucer-final.patch, LF, regenerated against HEAD 26eea7f6. `git apply --check` from repo root: OK.

## Fix applied (must-fix found in this pass)
- check_saucer.py line 1 ended its docstring with four quote characters, a SyntaxError, so the earlier STATUS "PASS" did not hold for the file as shipped. Fixed (`" """`). Patch also normalised from CRLF to LF.

## Files the patch adds (7, all under tools/gold_saucer/)
__init__.py, saucer.py, host.py, catalog.json (449 cards), check_saucer.py, register.json, ENTRY-SPEC.md. Nothing existing is edited.

## Hooks the integrator must add
None for this patch (nothing imports host.py). Real wiring is lane wire-gold-saucer (src/Reimagined.OriginalFront/E27/GoldSaucerHost.cs + front; its HOOKS.md). Hooks for a Python caller are listed in ENTRY-SPEC.md and are all OPEN (no Triple Triad opcodes known).
Switch: OF_SAUCER=1 (host env, default off). Same name as wire-gold-saucer's switch; sys-gold-saucer is a library with no caller, so no runtime clash. Only one of them may eventually own the switch.

## Playable after integration
Quests 0, duties 0, items 0. Playable count: 0.
Would later enable (each still needs a live measurement): Triple Triad match window (opcode/sequence of the window, deck approval flow, MGP display path), MGP rewards (payout tables), mini cactpot (legal lines + payouts), special rules other than 4/6/8. Ledger is memory-only (no persistence).

## Checks run (scratch copy, real apply of FINAL patch, venv python -I -B -X utf8)
- `python -c "import sys;sys.path.insert(0,'.');import tools.gold_saucer.check_saucer"` -> PASS (before the fix it failed to parse).
- Sheet spot-check, not 10 but ALL 449 cards: catalog name and 4 sides equal TripleTriadCard / TripleTriadCardResident read via tools/store/exdio (allbad = 0). Examples: 1 渡渡鳥 [4,3,4,2]; 100 幻龍米德加爾特; 449 動力裝甲.
- Item 29 = 金碟幣 (Item sheet), Item 1 = Gil. docs/original-client-store.md:13, original-client-features.md:234, event_flow.py:77 (TripleTriad in SCENE_UNSAFE_KINDS) read and match.
- Not run: .NET, any server/game/client. Engineering check only; no client behaviour claimed.

## Conflicts with other lanes
- wire-gold-saucer/register.json: same switch OF_SAUCER, complementary (it names this lane as shared_with); no shared file paths (it adds src/.../E27/GoldSaucerHost.cs and work/original-client-run/e27_gold_saucer_*). No other lane defines tools/gold_saucer.
