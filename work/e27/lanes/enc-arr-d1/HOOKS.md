# HOOKS (enc-arr-d1)

The patch only adds files. Nothing reads them until an integrator wires one of these hooks. All are optional and independent.

1. Load (data): in the duty host, when entering cfc 4, 2, 3 or 56, read `data/original-client/encounters/e28-arr-d1/<slug>.json` (slugs in `index.json`: `cfc4-sastasha`, `cfc2-tam-tara`, `cfc3-copperbell`, `cfc56-ifrit`) only if env `E28_ENC_ARR_D1=1`. The files carry `switches.registered=false`; the hook, not the file, is the switch.
2. Trash: spawn `trashPacks[].members[]` (instanceId, bnpcNameId, bnpcBase, position, level, maxHp when not null) instead of, not in addition to, the same territory's `spawns/encounters/<t>.json` ambient points (same instance ids).
3. Boss death credit: raise boss-down only for an actor whose `bnpcBase` is in `bosses[].creditBases`. `helperBases` and `helperPlacementSameName` carry the boss's BNpcName (Ifrit base 401, Kottos/Gyges helper 9020) and must never credit.
4. Boss behaviour: if `bosses[].timeline` is non-null (Ifrit only) schedule its `entries` (t, actionIds) per phase; otherwise run `fallbackRotation.entries` (auto-attack from `autoAttack` plus abilities on `intervalSec`), labelled 改編.
5. HP: use `bosses[].hp.perInstance[instanceId]` when present (Sastasha only, INFERRED); else the server's existing dungeon boss HP rule.
6. Checker: add `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e28/check_enc_arr_d1.py` and `tests/E28EncArrD1/test_enc_arr_d1.py` to the data checks (neither writes anything).
