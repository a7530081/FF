from pathlib import Path
import difflib,json,subprocess
O=Path(__file__).resolve().parent;R=O.parents[2];base=json.loads((O/'base.json').read_text())['base'];G=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)];patch=''
for rel in ['work/e25d/tools/build_playable_e25d.py','data/original-client/quests/kill-bindings.json']:
 old=subprocess.check_output(G+['show',base+':'+rel]).decode('utf-8').replace('\r\n','\n');new=(O/'replay'/rel).read_text(encoding='utf-8')
 for p in difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel):patch+=p if p.endswith('\n') else p+'\n\\ No newline at end of file\n'
(O/'counter-policy.patch').write_text(patch,encoding='utf-8',newline='\n')
