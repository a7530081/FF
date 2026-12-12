# Review job-WAR: INTEGRATE
- git apply --check OK; applied to scratch copy; checker OK (11 quests, playableAdds=[]). Only new files under data/original-client/quests/e27-job-WAR/ and tools/e27-job-war/.
- Inert: register.json enabled:false, playableAdds empty, nothing wired. No network/process code, no absolute paths.
- 14 names spot-checked (威爾恩茲恩, 居里斯・高吉, 巨型沙蠕蟲, 草速龍, 興奮的鷂鷹, 無管角石, 翡翠火焰蜥蜴, 海奎特, 紅螳螂, 博爾頓, 烏・葛洛姆麗, 禿鷲, 蓋羅爾特, 西蓋爾德) found in local TC data files.
- Checker asserts real cross-file consistency; STATUS.md honest (not run: .NET, live). Caveat: checker compares against repo JSON, not raw sheets directly; needs `py -3` on this machine (python is a Store stub).
