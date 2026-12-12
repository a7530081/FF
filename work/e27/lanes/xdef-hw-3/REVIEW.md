# REVIEW xdef-hw-3 (read-only review, 2026-12-13)

Verdict: **integrate** (as inert data; apply after blk-npcs-hw).

- Applies: `git apply --check` OK on live tree; 37 files, all new (`+++ b/` only, no `--- a/`); applied once in a scratch repo, 35 files in data folder (34 + register).
- Inert: no consumer reads `data/original-client/quests/e28-xdef-hw-3/`; no registration/switch (HOOKS.md). No absolute user paths or D:/ strings in the patch.
- Sheets: re-read ENpcResident and BNpcName from the local TC exd; 211 of 214 id+name pairs in all 34 files match exactly. The 3 non-matches (2006364, 2005465, 2006610) are EObj ids my walker misread, not ENpc rows. Quest ids/names/levels spot-checked (67182 白鯨的傳說 Lv57, 67205 蒼天伊修加爾德 Lv60, 67768 星海的呼喚 Lv60) plausible and consistent with STATUS. No potency/recast/unlock data in this lane (quest defs only).
- Web: STATUS says none used; kill candidates come from AkuTrack observations, labelled `candidate`/`unbound`/`bound-script`, emote id candidate only.
- Nothing invented: 33 of 34 list exact open data; only 67204 marked complete (dispatch determined); inferred scene assignments are labelled by basis.
- Tests: test_check.py has plain asserts on a baseline plus ~18 mutations, each expecting a specific problem string; not run here (read-only brief, no suites).
- STATUS honest: states never client-tested, dispatch is the weak part, 20 quests need closed capabilities. Minor: 67181 ownership by xdef-hw-2 unverified (self-declared).
