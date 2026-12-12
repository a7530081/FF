# kit-AST READY

Verdict: READY to integrate as an engineering kit (rules side only). Not client-verified: no claim about what the original client shows.

- Install: `git apply work/e27/lanes/kit-AST/kit-AST.patch` (12 NEW files, `git apply --check` exit 0 from the repo root), then the 7
  one-line hooks in HOOKS.md (helper: `apply_hooks.py <root>`, used for the test run on a scratch copy).
- Switch: AST exists only while H1 (manifest entry `e28-kits/AST/astrologian.json`) is present; remove it to switch AST off.
  `RULES_E28_KITS=0` returns default paths where they exist (AST has none, so it still loads). H5-H7 are inert without `astRules` /
  `castSecondsReduction` data.
- Evidence: raw-sheet data check 0 failures (47 abilities, 21 traits, 22 statuses, 71 levels); planner checks K1-K12 `AST KIT 95/95` at 28 levels
  30-100 (single target, three-target AoE, client-timed and rules-timed AI, quest-free, damage-taking heal runs), see STATUS.md.
- Unblocks: AST as a selectable job on the rules host from Lv30 (after CNJ 30 + jobquest.67548) with automatic combat that uses the
  owned 7.3 kit per level (星極/靈極抽卡 alternation, six arcana, 王冠 from 70, 占卜, 神諭 from 92, 光速, 凶星 family, 燒灼 family,
  重力 family, 大宇宙 from 90); a template for other healer kits with card-like resources.
- Not unblocked (OPEN, STATUS.md list): AI companion AST (no CompanionWeaponId), front gauge wire for the cards, ground star, channels,
  HP-scaled / mirrored / delayed heals, crits, party card targeting by role.
- Conflicts (surveyed HOOKS.md / apply_hooks.py / stage .cs of every kit-*, rotation-GLA/MRD/PGL):
  - kit-DRG E28Kits H2-H4 replace the JobData lines that AST H2/H4 anchor on. If DRG lands first, skip AST H2/H4: Resolve finds the same
    file names (`<abbr>.json`, `<abbr>.kit.json`, `<abbr>.spec.json`). AST H3 (strategy) is still needed.
  - kit-WAR, kit-SAM and rotation-MRD insert after the same anchors as AST H2/H4/H5/H6. Anchored insertion lets them coexist in any
    order.
  - kit-SAM H7b replaces `seconds=SpeedScaled(...)`, so AST H7 anchors on the next line.
  - kit-SCH and kit-WAR read a kit key `e28Rules` and define `E28*` members in the shared partial CombatWorld. AST therefore uses
    `astRules` and `Ast*` names (no compile clash, no cross-reading).
  - catalog-manifest.json: several lanes append to `files`; append, never reorder.
  - No file name is shared with another lane.
