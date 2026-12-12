# READY: c5-ew-duties

- **Verdict:** ready-data-only
- **Version chosen:** this lane. There is no `work/codex/takeover2/c5-ew-duties`. Codex `work/codex/ew-base/duty-results` is superseded and must not be applied, for three reasons: it has `bosses: []`, it contains private paths, and it would be a second rule set. Its 18 clear steps agree with this lane, which re-derived them from data/story/msq/quests.
- **Regeneration:** `build_e27_ew.py` was rerun at HEAD 5e744f74. The output matches the lane patch byte for byte once CRLF is ignored, and FINAL/c5-ew-duties.patch equals the lane patch.
- **Files the patch adds** (19), all under `data/original-client/duties/e27-ew/`:
  - `cfc-{786,787,789,790,792,796,802,822,823,844,869,870,886,896,949,964}.json`
  - `register.json`
  - `check_e27_ew.py`
  - `test_e27_ew.py`
- **Hooks the integrator must add:** none for the data itself. Before any duty is enabled:
  - (a) add entries to `duties/index.json`, or let DutyCatalog read `e27-ew`;
  - (b) set `finalDeathBinding` from a live death record;
  - (c) keep the stage convention (`clearSequence [quest, atSeq]`, as in DutyQuestResults `Sequences.Contains(progress.Seq)`), and align the c5-hw-duties and c5-sb-duties `replay()` before either replay is used as a reference;
  - (d) the EW quests with two duties (69985: 786 and 790; 70000: 792 and 796; 70284: 823 and 964) have different CFC ids, so CFC-only keying does not collide here. The shared (cfc, quest) key fix from WAVE5-SUMMARY 0.4 still applies to HW and SB.
- **Switch name:** none. Every file has `registered:false`, `enabled:false`, `completion.enabled:false` and `finalDeathBinding:null`, and placement is `OPEN`.
- **Playable after integration:** 0. Candidates: 16 party duties: 9 dungeons and 7 trials. Dungeons 783 and 785 are held and not counted. Each one still needs:
  - the instance-duty capability on the local server (entry, boss spawn, death to clear, chest, exit, return reward);
  - one live death record that binds the final body (first 785, 783, 787 and 796);
  - a stage-value measurement at the 5010000 todo (for example 792 at 70000 seq 1);
  - the arrival PopRange and Duty Support roster.

  The 8 solo quest battles (812, 793, 795, 804, 798, 874, 910, 960) need a quest-battle capability.
- **Checks run** (scratch, outside the repo):
  - `git apply --check FINAL/c5-ew-duties.patch` from the repo root: OK.
  - Applied in an empty git repo:
    - `check_e27_ew.py --selftest` (E27_REPO = repo, read-only): 16 files, 0 issues, 13/13 mutations;
    - with the sheets absent: 0 issues, 11/11;
    - `test_e27_ew.py`: 6/6 OK.
  - REVIEW.md (earlier) checked 58 names and values against the sheets with no mismatch.
  - `tools/job_audit/check_enemy_names.py` was not run. It reads config/dungeons and the conversion-cache spawns, not duties/, and no spawn is added.
- **Conflicts:** none found. No other lane patch adds `cfc-<id>.json` for these 16 ids. The repo has no `duties/cfc-<id>.json` for them, and no other lane's register.json lists them. x-ew-1..4 list instance-duty only as a closed capability.

- **Recheck at a later HEAD:** `git apply --check` passed again at HEAD 39ef0c3f, the newest HEAD seen during this pass.
- **Codex tables checked:** `work/codex/takeover2/{wave2,wave3,waves45}/STATUS.md` have no row for this lane. No takeover2 folder carries this lane's name.
- **Full register scan:** I parsed every other `work/e27/lanes/*/register.json` and `*/FINAL/register.json` (JSON walk, not filenames) against this lane's ids. The only numeric hits are territory ids in blocker text, such as 796 天青鬥場 in c5-shb-jobs and 886 蒼天街 in c5-hw-optional. They are coincidences, not definitions, so there is no conflict.
- **Codex xrev-markers EW 10** (`work/codex/takeover2/xrev-markers/ew`): keep ours. Those files are the entrance-marker-null replacements for Codex's `proposals/ew-duties` set (783, 787, 790, 792, 796, 802, 844, 869, 886, 964), which this lane supersedes. Our files carry no `entrance` key, and ClientDuties does not read `duties/e27-ew`, so the ClientDuties.cs:43 null-marker crash cannot arise from them.
- **Hook (d), MEASURED:** DutyQuestResults keys contracts by CFC (`Dictionary<int, Contract>`, DutyQuestResults.cs:10 and 38). A grep of `data/original-client/**/*.json` outside e27 for `"cfc": <these 16 ids>` finds only catalogue/msq.json, which is a catalogue and not a contract. No existing contract uses these CFC ids.
