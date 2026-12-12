# Review enc-x2-d1 (read-only)
Verdict: integrate-after-fix (minor, non-blocking for the data itself).
- Patch: `git apply --check` OK from repo root; applied to a fresh scratch repo. 11 new files only, no edits to existing files.
- Checker and tests re-run from the applied scratch tree (with tools/job_audit local_excel and schemas copied in): 9 files, 0 issues; 9 tests OK. The tests assert real conditions (default-off, helper base 434, name mutation, held final, foreign fallback id, HP stays OPEN, 365 empty, action-name drift).
- Inert: every file registered:false, enabled:false; nothing reads data/original-client/encounters/.
- No user paths, no URLs in code or tests beyond the web-source labels in the data. The only absolute path is the TC install default (E27_EXD overrides it). No network access.
- Names: 10 boss names spot-checked (checker asserts equality with BNpcName Column0 and passes). Samples looked plausible, e.g. 2282 百臂主腦巨人, 2564 迪亞布羅斯, 2265 賽蓮, 2341 阿修.
- Web values are labelled "web-sourced, to verify". HP is OPEN and the fallback is labelled implementation_choice. Nothing is invented.
- STATUS is honest: engineering-only, nothing seen in the client.
Fix needed: `.gitignore` ignores /data/** (HOOKS.md item 1), so a plain `git add` would skip the nine JSON files. Add the three negation lines before integrating. The checker also imports local_excel from tools/job_audit at runtime, which is fine inside the repo.
