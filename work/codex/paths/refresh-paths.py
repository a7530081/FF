from pathlib import Path
import subprocess,json,difflib,ast,re,csv,hashlib
O=Path(__file__).resolve().parent;R=O.parents[2];BASE='a55dd3f59114adab7bce6e92b7b5fc5f2add43f7';G=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)];changes={};source_hashes={}
def source(rel):
 if rel=='work/quest-data/common.py':
  raw=(R/rel).read_bytes();assert raw==(R/rel).read_bytes(), 'concurrent local edit';s=raw.decode('utf-8-sig').replace('\r\n','\n')
 else:
  # Preserve PowerShell's UTF-8 BOM in both diff context and proposed output.
  raw=subprocess.check_output(G+['show',BASE+':'+rel])
  s=raw.decode('utf-8' if rel.endswith('.ps1') else 'utf-8-sig').replace('\r\n','\n')
 source_hashes[rel]=hashlib.sha256(s.encode()).hexdigest();return s
def change(rel,fn):
 old=source(rel);new=fn(old);assert new!=old,rel;changes[rel]=(old,new)
def replace(s,old,new):
 assert old in s,old;return s.replace(old,new)
config={'game_install':'D:/Download/FINAL FANTASY XIV TC','named_tables':'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd','asset_pack':'D:/Download/nj4h96'}
helper='''"""Project-relative external data paths; this module never opens a game or writes data."""
from pathlib import Path
import json
import os

PROJECT_ROOT = Path(__file__).resolve().parents[1]

def local_paths(config_path=None):
    selected = config_path or os.environ.get("FF_LOCAL_PATHS_CONFIG") or PROJECT_ROOT / "local-paths.json"
    path = Path(selected).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    values = json.loads(path.read_text(encoding="utf-8-sig"))
    result = {}
    for key in ("game_install", "named_tables", "asset_pack"):
        value = values.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Missing local path setting: {key}")
        target = Path(os.path.expandvars(value)).expanduser()
        result[key] = target if target.is_absolute() else PROJECT_ROOT / target
    return result
'''
changes['tools/project_paths.py']=('',helper);changes['local-paths.json']=('',json.dumps(config,ensure_ascii=False,indent=2)+'\n')
for rel in ['work/original-client-run/run_e1.ps1','work/original-client-run/run_e3.ps1']:
 def ps(s):
  s=replace(s,'$run="D:\\Download\\remake\\work\\original-client-run"','$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path\n$run=$PSScriptRoot')
  s=s.replace('D:\\Download\\remake\\work\\original-client-study\\venv\\Scripts\\python.exe','$projectRoot\\work\\original-client-study\\venv\\Scripts\\python.exe')
  s=s.replace('$root="D:\\Download\\remake"','$root=$projectRoot')
  if rel.endswith('run_e1.ps1'):s=replace(s,'UserPath=$run\\userdata','UserPath=`"$run\\userdata`"')
  return s
 change(rel,ps)
# Only quoting/path derivation changes. Neither shell script is executed here.
def quote_paths(s):
 out=[];i=0;quote=None
 while i<len(s):
  c=s[i]
  if c=='\n':quote=None;out.append(c);i+=1;continue
  if c in ('"',"'"):
   if quote==c:quote=None
   elif quote is None:quote=c
   out.append(c);i+=1;continue
  if c=='#' and quote is None:
   end=s.find('\n',i);end=len(s) if end<0 else end;out.append(s[i:end]);i=end;continue
  if c=='$' and quote is None:
   m=re.match(r'\$(?:ROOT|OUT|PY|D|J|S|R)(?![A-Za-z0-9_])(?:[/A-Za-z0-9_.$\-]*)',s[i:])
   if m:out.append('"'+m.group()+'"');i+=len(m.group());continue
  out.append(c);i+=1
 return ''.join(out)
def front_sh(s):
 s=replace(s,'cd /d/Download/remake','SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1\ncd "$SCRIPT_DIR/.." || exit 1')
 s=s.replace('> $LOG','> "$LOG"').replace(' $LOG |',' "$LOG" |');return s
change('work/original-front-build.sh',front_sh)
def e14(s):
 s=replace(s,'ROOT=/d/Download/remake\ncd $ROOT','SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1\nROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd) || exit 1\ncd "$ROOT" || exit 1')
 s=replace(s,'OUT=${1:-work/e14/suites}; WHAT=${2:-all}; mkdir -p $OUT/logs','OUT=${1:-work/e14/suites}; WHAT=${2:-all}\ncase "$OUT" in /*|[A-Za-z]:/*) ;; *) OUT="${ROOT}/$OUT" ;; esac\nmkdir -p "$OUT/logs"')
 s=s.replace('$ROOT/$OUT','$OUT').replace('$ROOT/$S','$S')
 return quote_paths(s)
change('work/e14/run-suites.sh',e14)
def local_import(root):return 'sys.path.insert(0, str('+root+' / "tools"))\nfrom project_paths import local_paths\n'
for rel,root in [('work/lane-jobquests/build_jobquests.py','ROOT'),('work/quest-data/common.py','PROJECT')]:
 change(rel,lambda s,root=root:replace(s,'EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")',local_import(root)+'EXD = local_paths()["named_tables"]'))
def level(s):
 s=replace(s,"_EXD = 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'",'# External EXD location is resolved only by the offline _regen branch.')
 return replace(s,'    exd = Path(_EXD)','    sys.path.insert(0, os.path.join(ROOT, "tools"))\n    from project_paths import local_paths\n    exd = local_paths()["named_tables"]')
change('work/original-client-run/level_packets.py',level)
def weather(s):return replace(s,"    exd = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')",'    sys.path.insert(0, os.path.join(ROOT, "tools"))\n    from project_paths import local_paths\n    exd = local_paths()["named_tables"]')
change('work/original-client-run/weather_front.py',weather)
def sheets(s):
 s=replace(s,'sys.path.insert(0, "D:/Download/remake/tools/job_audit")','ROOT = Path(__file__).resolve().parents[3]\nsys.path.insert(0, str(ROOT / "tools/job_audit"))\n'+local_import('ROOT'))
 s=replace(s,'EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")','EXD = local_paths()["named_tables"]')
 return replace(s,'SCH = Path("D:/Download/remake/tools/territory/npcs/schemas_expanded")','SCH = ROOT / "tools/territory/npcs/schemas_expanded"')
change('work/original-client-run/sheets/_s.py',sheets)
def build(s):
 s=replace(s,'STORY = Path("D:/Download/remake/state/test-work/story-schemas")','STORY = ROOT / "state/test-work/story-schemas"')
 s=replace(s,'OUT = Path("D:/Download/remake/data/original-client/appearance-tc.json")','OUT = ROOT / "data/original-client/appearance-tc.json"')
 s=replace(s,'"sources": "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (TC sheets, read-only) via tools/job_audit/local_excel.read_sheet; schemas tools/territory/npcs/schemas_expanded"','"sources": str(EXD) + " (TC sheets, read-only) via tools/job_audit/local_excel.read_sheet; schemas tools/territory/npcs/schemas_expanded"')
 s=replace(s,'glob.glob("D:/Download/remake/data/territories/npcs/*.json")','glob.glob(str(ROOT / "data/territories/npcs/*.json"))')
 return replace(s,'open("D:/Download/remake/state/conversion-cache/territories/w1f1/spawns/spawns.json", encoding="utf8")','open(ROOT / "state/conversion-cache/territories/w1f1/spawns/spawns.json", encoding="utf8")')
change('work/original-client-run/sheets/build.py',build)
def bnpc(s):
 s=replace(s,'from _s import EXD, rd as rd2','from _s import EXD, ROOT, rd as rd2')
 s=replace(s,'Path("D:/Download/remake/state/test-work/story-schemas")','(ROOT / "state/test-work/story-schemas")')
 s=replace(s,'else "D:/Download/remake/data/original-client/bnpc-models.json"','else str(ROOT / "data/original-client/bnpc-models.json")')
 s=replace(s,'open("D:/Download/remake/state/conversion-cache/territories/%s/spawns/spawns.json" % bg, encoding="utf8")','open(ROOT / ("state/conversion-cache/territories/%s/spawns/spawns.json" % bg), encoding="utf8")')
 s=replace(s,'Path("D:/Download/remake/data/original-client/spawns")','(ROOT / "data/original-client/spawns")')
 return replace(s,'Path("D:/Download/remake/data/original-client/spawns/encounters")','(ROOT / "data/original-client/spawns/encounters")')
change('work/original-client-run/sheets/gen_bnpc_models.py',bnpc)
def chara(s):
 s=replace(s,'EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")',local_import('ROOT')+'EXD = local_paths()["named_tables"]')
 return replace(s,'"sheetsRoot": "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (TC, read-only)"','"sheetsRoot": str(EXD) + " (TC, read-only)"')
change('work/original-client-run/sheets/gen_charamake.py',chara)
def health(s):return replace(s,"EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')",'sys.path.insert(0, os.path.join(ROOT, "tools"))\nfrom project_paths import local_paths\nEXD = local_paths()["named_tables"]')
change('work/original-client-run/sheets/gen_level_health.py',health)
for rel in ['tools/story/build_quest_scenes.py','tools/story/cutb_parse.py','tools/story/crosscheck_pack_quests.py']:
 def pack(s):
  s=replace(s,'PACK = Path("D:/Download/nj4h96")',local_import('PROJECT')+'PACK = local_paths()["asset_pack"]')
  return s.replace('EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")','EXD = local_paths()["named_tables"]')
 change(rel,pack)
# Stage proposed files only inside paths. No main worktree mutation.
chunks=[];local_chunks=[]
for rel,(old,new) in changes.items():
 if rel.endswith('.py'):ast.parse(new.lstrip('\ufeff'),filename=rel)
 p=O/'proposed'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(new,encoding='utf-8',newline='\n')
 if old:
  b=O/'before'/rel;b.parent.mkdir(parents=True,exist_ok=True);b.write_text(old,encoding='utf-8',newline='\n')
 target_chunks=local_chunks if rel=='work/quest-data/common.py' else chunks
 target_chunks.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+rel if old else '/dev/null',tofile='b/'+rel))
(O/'local-quest-data.patch').write_text(''.join(local_chunks),encoding='utf-8',newline='\n')
(O/'relocatable-paths.patch').write_text(''.join(chunks),encoding='utf-8',newline='\n');(O/'proposed-files.json').write_text(json.dumps(list(changes),ensure_ascii=False,indent=2),encoding='utf-8');(O/'patch-base.json').write_text(json.dumps({'base':BASE,'source_hashes_lf_utf8':source_hashes,'source_hash_policy':{'ps1':'LF UTF-8 including original BOM','other':'LF UTF-8 with leading BOM stripped; unchanged from task4'},'paths':list(changes),'applied_to_main':False,'local_untracked_source':{'work/quest-data/common.py':{'raw_sha256':hashlib.sha256((R/'work/quest-data/common.py').read_bytes()).hexdigest(),'normalized_lf_utf8_sha256':source_hashes['work/quest-data/common.py']}}},indent=2),encoding='utf-8')
print('proposed files',len(changes),'python AST',sum(x.endswith('.py') for x in changes))
