# HOOKS enc-x2-d2
Nothing reads the new folder (data/original-client/encounters/e28-x2-d2/, files <cfc>.json). All files: enabled=false, registered=false, runtimeReady=false.
Note: the real consumers are data/original-client/spawns/encounters/<territory>.json (FieldWorld.OriginalSpawns.cs:44 reads `ambient` only; Program.cs:270-291), not a folder named encounters/.
1. Trash (only 3 bound points exist, see STATUS): copy `ambient[]` of <cfc>.json into spawns/encounters/<territory>.json `ambient` (same shape, tiers kept).
2. Bosses: for each x_d2.bosses[] with a non-null bnpcName, feed bnpcName/tcName into the duty file `bosses[]` (as blk-duty-bosses HOOKS). Credit death only for bases without helper=true.
3. Abilities/fallback: x_d2.bosses[].fallback = auto-attack 870 + abilitiesOnCooldown every intervalSec (implementation_choice); abilities[] carry TC Action rows (cast, castType, effectRange).
4. Loot: x_d2.loot.fights[].items -> coffer/token tables (ids and TC names only, no rates).
