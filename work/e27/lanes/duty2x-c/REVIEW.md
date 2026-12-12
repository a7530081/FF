# Review duty2x-c (read-only)
Verdict: integrate (minor notes only).
- git apply --check passes; 19 NEW files, all under data/original-client/duties/e27-2x-c/; no existing file touched.
- Inert: registered=false / enabled=false / clear.trigger OPEN, checker enforces it. Note: a cfc-N.json glob loader must skip the subfolder (STATUS says unchecked).
- No user-profile paths; only the repo's usual read-only TC table path (D:/Download/FINAL FANTASY XIV TC/...) is hardcoded in generator/checker (TABLES, not overridable by env; E27_REPO is). No network/process code.
- Names: 75 bnpcName/tcName pairs in the patch re-read against BNpcName sheet (52 unique, e.g. 706 骸骨龍, 887 奧汀, 1185 伊弗利特, 1459 自衛系統): 0 mismatches. CFC tcName/territory checked by the lane checker.
- Nothing invented: bosses unbound where uncorroborated (OPEN); checker has 8 negative controls + unittest; STATUS honest about not running in-repo path after apply.
- Optional fix: allow TABLES override by env var.
