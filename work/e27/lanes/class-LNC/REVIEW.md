# Review class-LNC
Checked: git apply --check passes for both; files only tools/e27-class-lnc/{class_lnc,test_class_lnc}.py and data/original-client/quests/e27-class-LNC/*.json (8 files); all enabled/registered/live false, register.json registered=[]; no network/process code; no user-home paths (one hard-coded TC install default D:/Download/FINAL FANTASY XIV TC/... TC_TABLES in class_lnc.py, overridable via ctor, matches project convention).
Ran in scratch (outside repo): checker with real sheets 0 failures/14 INFO; 13 unit tests OK (1 skipped); 18 asserts. Spot-checked 19 names (10 BNpcName, 6 quest, 3 ENpcResident) verbatim in TC exd. STATUS.md is honest (nothing run in client/server).
Verdict 01-class-lnc-tools: integrate (nit: optional TC_TABLES env override).
Verdict 02-class-lnc-data: integrate (inert; blocked set with measured blockers; many INFERRED/OPEN items are labelled, not invented).
