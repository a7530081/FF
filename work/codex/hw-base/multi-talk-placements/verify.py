"""Generate evidence, isolated patch and deterministic replay results; never start a game or host."""
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from collect import build,HERE


def output(path,content):
    if not isinstance(content,str):
        content=json.dumps(content,ensure_ascii=False,sort_keys=True,indent=1)+"\n"
    target=HERE/path
    if not target.exists():
        with target.open("xb") as stream:stream.write(content.encode())
    if target.read_bytes()!=content.encode():raise ValueError("Review changes to "+path)


def replay(probe,catalog):
    checks=Counter()
    for target in catalog["targets"]:
        keys=("quest","sequence","territory","npc","instance")
        args=tuple(target[k] for k in keys)
        assert probe(catalog,*args,enabled=True)==tuple(target[k] for k in ("todo","counter","marker","actor","effect"))
        checks["matched"]+=1
        for options in ({},{"enabled":1}):
            assert probe(catalog,*args,**options) is None
            checks["disabled"]+=1
        for i in range(5):
            for bad in (None,True,float(args[i]),0,args[i]+100000):
                altered=list(args)
                altered[i]=bad
                assert probe(catalog,*altered,enabled=True) is None
                checks["badField"]+=1
        if target["markerType"]==51:
            assert probe(catalog,*args[:-1],target["marker"],enabled=True) is None
            checks["rangeSubstitution"]+=1
        for other in catalog["targets"]:
            if other["npc"]==target["npc"]:continue
            assert probe(catalog,*args[:-1],other["instance"],enabled=True) is None
            checks["foreignInstance"]+=1
        duplicate={"targets":[target,target]}
        assert probe(duplicate,*args,enabled=True) is None
        checks["ambiguous"]+=1
    assert checks["rangeSubstitution"]==4 and checks["matched"]==36
    return dict(checks)


def summary(catalog):
    result=["# 逐一擺位與計數欄","",
            "Level 為實際 NPC 的 Type 8 編號，原 ToDo 的標點欄保留不變。R10 距離是作者位置與 TC Level 的三維差距。原生 LGB 路徑、位移、圖層組、雜湊及所用快取詳見 verified.json。","",
            "|任務／階段|ToDo|NPC|區域|標點|Level|欄位|LGB 圖層|快取|R10 行／距離|",
            "|---|---:|---|---:|---:|---:|---|---|---|---|"]
    for t in catalog["targets"]:
        loc=t["lgb"]
        cache=loc["converted"]
        status="無索引對照" if not cache else "分層" if "/layers/" in cache else "彙總"
        result.append(f"|{t['quest']} / {t['sequence']}|{t['todo']}|{t['npc']} {t['npcName']}|{t['territory']}|"
                      f"{t['marker']}|{t['instance']}|{t['counter']}|{loc['layer']}|{status}|"
                      f"{t['r10Line']} / {t['r10Distance']:.5f}|")
    return "\n".join(result)+"\n"


def main():
    if not __debug__:raise RuntimeError("Enable assertions")
    catalog=build()
    name="tools/quest-multi-talk/placements.py"
    script=(HERE/"rule.py").read_text(encoding="utf8").splitlines()
    output("placements.patch","\n".join([f"diff --git a/{name} b/{name}","new file mode 100644",
          "--- /dev/null","+++ b/"+name,f"@@ -0,0 +1,{len(script)} @@",*["+"+line for line in script]])+"\n")
    with TemporaryDirectory(dir=HERE) as t:
        subprocess.run(["git","apply","--no-index",str(HERE/"placements.patch")],cwd=t,
            env=os.environ|{"GIT_CEILING_DIRECTORIES":str(HERE)},check=True)
        spec=importlib.util.spec_from_file_location("placements",Path(t)/name)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        catalog["replay"]=replay(module.identify,catalog)
    output("verified.json",catalog)
    output("targets.md",summary(catalog))
    files=Counter(Path(r["lgb"]["converted"]).name if r["lgb"]["converted"] else "none"
                  for r in catalog["targets"])
    print("Static only. Cache sources",dict(files),"synthetic cases",catalog["replay"])


if __name__=="__main__":main()
