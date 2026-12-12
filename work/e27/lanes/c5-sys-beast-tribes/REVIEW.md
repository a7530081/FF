# REVIEW c5-sys-beast-tribes (read-only review, 2026-12-12)

Verdict: **integrate**

| Check | Result |
|---|---|
| `git apply --check` at current HEAD 6834b1cc (dirty tree) | OK. STATUS cites HEAD 7174330a; still applies. |
| New files only | 8 `--- /dev/null` files: data/original-client/e27-sys-beast-tribes/*, src/Reimagined.OriginalFront/E27/BeastTribeHost.cs, work/original-client-run/e27_beast_tribes_*. Nothing existing edited. |
| Inert / default-off | `SwitchOn` needs OF_TRIBE=="1"; `Attach` returns null otherwise; nothing in src references BeastTribe until HOOKS H1-H5 are applied; register.json enabled:false, capabilities:[]; front `on()` tested off for {} and "0". No tribe quest in quests/playable.json (grep empty). |
| HOOKS anchors | All 5 Program.cs anchors and 2 bridge_front.py anchors occur exactly once in the current working tree. |
| Paths / private data | Only absolute path is the read-only TC export `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` as DEFAULT_EXD and in `sources.exd` (same convention as tools/job_audit/build_job_trials.py, tools/check_duty_data.py). No user-profile paths. |
| Network / process | None: no socket/Http/Process/subprocess in patch; C# reads only the table and replay fixture via File.ReadAllText. |
| Names verbatim (spot-check, independent reader run) | 19/19 tribe Name + NameRelation found in flat BeastTribe rows; 9/9 BeastReputationRank Name + RequiredReputation; 16/16 quest Name/BeastTribe/ReputationReward (15 random + 66758 收集占卜凶吉之物); 19/19 currency item names (e.g. 21076 白鋼刀幣, 22525 鯰魚小判, 48084 青蕉幣). All match. |
| Codex material | work/codex tribe rules judged 要改 and not applied; only sheet values re-measured. No unverified copy found. |
| Duplicate rule set | None: BeastTribeHost.cs is the only tribe ledger; codex tribe.py not applied. |
| Multi-human | None (single ledger per host, no party/sync features). |
| Tests assert | Front test uses check() with FAIL accumulation (switch on/off, front log cases); replay fixture has 84 expectations; checker 31 checks incl. rebuild-equal. Not rerun here (review rule: no suites). |
| STATUS honesty | Clear MEASURED/INFERRED/OPEN labels; states no client behaviour claimed and what was not run. |

Nits (no fix required before integrating):
1. HOOKS.md says SELFTEST grows by 86 (2 attach + 84 replay); STATUS reports scratch harness 87/87. Reconcile the expected count after H5 is applied.
2. STATUS/HOOKS cite HEAD 7174330a; refresh to the integration HEAD.
3. Inferred defaults (reset 15 UTC, bar cap/reset on rank-up, global previous-day block) stay owner decisions; keep them labelled when tribe content opens.
