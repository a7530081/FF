
## Ranked differences with reasons
**THM casts-to-kill (owner's memory: about 4 casts ≈ 10 s).** With the starter or typical weapon the engine gives 4 casts / 9.5 s at Lv5-7 and 2-3 casts / 4.5-7 s at Lv1-4. From Lv8 to Lv15 a level-typical weapon gives 5-6 casts / 12-14.5 s. The cast count excludes 星靈移位, and the 雷電 DoT ticks can land the kill. If the starter staff (WD 8) is kept to Lv15, this rises to 10 casts / 24.5 s. Assumptions: Mappy-mode HP (T3), weapon-only gear, no auto-attack. Lv5-7 matches the owner's memory, and later levels are within about 1.5x of it.

**v2 note.** pps figures include the party window (INF ×1.15 for 20 s every 120 s), so they are higher than v1. Comparisons below were made under the same engine for derived and guide.

The auto-generated table above lists every bracket where the guide is "runnable" and the two differ by more than 1%. Most of those rows are **translation artefacts**, as the job-module work showed:
- Guide atoms such as `mudra_sequence`, `combo.branch.*`, `burst.window`, `coda.count`, `cooldown.remaining:*`, card/`mp.pct`, Sen and canvas atoms, and demi steps cannot be read. The entries that use them are disabled, so the guide runs degraded.
- Examples: NIN without ninjutsu, DRG Lv64+, MNK never Blitzing (button 25764), SMN Lv80+ without demis, SAM/VPR/RDM/PCT, BRD/MCH/DNC/RPR, and WHM/CNJ, where `target.boss` became unconditional DoT spam.

Those rows are **not** corrections. Only the rows below were checked against the guide source (every list in the bracket) or re-run with a hand-corrected translation of the guide.

### Differences, ranked
Labels used below:
- **verified-structure:** the guide source lacks the entry, or orders it after an unconditional filler. This was checked by searching every list in the bracket or by printing the translated guide list.
- **agent-reported:** a job-module agent re-translated the guide by hand. Whether that run used the same party-window setting (×1.15) as the derived run was not re-verified, so treat the percentage as indicative only.

Rows marked verified-structure are flagged `status: verified` in `guide-differences.json`. Percentages are v2, windowed, from the table above.
1. **DRG Lv60-63 (+29.5%), verified-structure.** Bracket DRG.b5 has no 直刺 step and no 跳躍 (it says "Chain rules as DRG.b4" but does not include them).
2. **GNB Lv60-100 (+17 to +43%), verified-structure for the order.** 猛獸爪 and 凶禽爪 come after the unconditional 利刃斬, so they are never reached. Part of the gap may come from the guide's `gauge:晶壤` atom not reading the module's cartridge gauge; this is not traced.
3. **DRK Lv68-85 (+17 to +24%), verified-structure.** 血濺 comes after the unconditional 重斬.
4. **SCH Lv54-100 (+12 to +47%), verified-structure.** The guide has no Lucid Dreaming and idles for MP. At Lv70-71 its DoT name does not resolve, so the guide scores 0.
5. **NIN Lv70 (+93% vs the stored guide; +16% agent-reported vs a re-translation), verified-structure.** The guide has no 天地人 at Lv70.
6. **DRG Lv40-44 (+10.4%), verified-structure.** Bracket DRG.b2 has no 跳躍.
7. **MCH Lv30-31, verified-structure.** Bracket MCH.b1 has no 虹吸彈.
8. **RDM Lv6-9 (+5.3%), verified-structure.** The guide never uses 短兵相接 (Action 7506: potency 130, 2 charges).
9. **Agent-reported, not re-verified:**
   - WHM Lv70: +11.8%; lilies spent on 安慰之心.
   - AST Lv70/90: +11.0% / +7.4%. AST Lv100 +15.1% is unexplained, possibly a settings mismatch.
   - NIN Lv50/90/100: +4 to +7%; 水遁 is prepared before Trick.
   - ACN: about +3%; the Ruin window is wasted.
   - SMN Lv45: the Garuda summon is potency 100.
   - SCH Lv30: +1.3%; early DoT recast.
10. **BLM (+2 to +5%) and THM Lv6-25 (+2 to +3.5%), from v1 runs.**
    - Earlier phase switches and more 大暴雪.
    - The guide re-casts 魔紋步 far more often.
    - BLM now ships both Umbral-Ice orderings in `ui_order_variants`. Example Lv44: after 196.3 vs before 189.0 pps, each with its own list.
11. **Reclassified as translation artefacts:**
    - ROG Lv18-29: the guide has 攻其不備 only in its untranslated opener.
    - MNK: the Blitz button 25764 is never resolved.
    - WAR Lv96+: cooldown-group mismatch on 7389.
    - DRG Lv64+: `combo.branch.*` atoms.
    - SMN Lv80+: demi steps.
    - BRD/MCH/DNC/RPR/SAM/VPR/RDM/PCT higher levels.
    - WHM/CNJ: `target.boss`.
12. **Not traced:** WAR Lv35-50 and 70-78 (1-2%), GNB Lv50-56 (5%), and the 91 "unreviewed" rows in `guide-differences.json`.
