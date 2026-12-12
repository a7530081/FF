"""Regenerate the observation-only identity filter, including adversarial checks."""
from collections import Counter
import gzip
import importlib.util
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from collect_identity import collect,HERE,R10,cp,settings


def spawn_scope(rows):
    zones={r["territory"] for r in rows}
    source=R10/"modules/enemies/data/spawn_candidates.jsonl.gz"
    titan,=[r for r in cp.read(HERE.parent/"duty-return/verified.json")["bindings"] if r["cfc"]==60]
    local=settings.local_proposal(titan)[1]
    observed={(r["bnpcNameId"],r["bnpcBase"]) for r in local["observedOnlyNames"]}
    relevant=[]
    with gzip.open(source,"rt",encoding="utf8") as stream:
        for n,line in enumerate(stream,1):
            r=json.loads(line)
            territories=json.loads(r["tw_territory_candidates_json"])
            if not zones.intersection(territories):
                continue
            assert territories==[293] and r["territory_code"]=="s1fa_2"
            assert r["nonpop"]==1 and r["tw_runtime_verified"]==0
            pair=int(r["bnpc_name_id"]),int(r["bnpc_base_id"])
            assert pair in observed
            relevant.append([n,r["instance_id"],*pair])
    assert len(relevant)==32 and len({r[1] for r in relevant})==32
    return dict(scanned=n,cfc=60,nonpop=1,twVerified=False,fields=["line","id","name","base"],candidates=relevant)


def main():
    data,keys=collect()
    data["spawnScope"]=spawn_scope(data["rows"])
    lines=[]
    for name,text in [("identity.py",(HERE/"identity.py").read_text(encoding="utf8")),
                      ("identities.json",json.dumps(sorted(keys),separators=(",",":")))]:
        path=f"tools/duty-candidate-review/{name}"
        body=text.rstrip().splitlines()
        lines.extend([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                      f"@@ -0,0 +1,{len(body)} @@",*["+"+s for s in body]])
    patch=HERE/"identity.patch"
    patch.write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    checks=Counter()
    with TemporaryDirectory(dir=HERE) as tmp:
        for option in (["--check"],[]):
            subprocess.run(["git","apply","--no-index",*option,patch],check=True,cwd=tmp,
                           env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        spec=importlib.util.spec_from_file_location("identity",Path(tmp)/"tools/duty-candidate-review/identity.py")
        m=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        assert len(m._matches())==191
        for r in data["rows"]:
            for p in r["pairs"]:
                key=(r["cfc"],r["territory"],p["nameId"],p["baseId"],p["model"])
                expected=True if p["source"]=="global73" else None
                assert m.has_reference(*key) is None
                assert m.has_reference(*key,enabled=True) is expected
                checks[p["source"]]+=1
                checks["off"]+=1
                for i in range(5):
                    for bad in (True,None,-1,999999999):
                        assert m.has_reference(*key[:i],bad,*key[i+1:],enabled=True) is None
                        checks["invalid"]+=1
        for swapped in [(38,1110,3823,9020,480),(38,1110,3823,3823,1359),(90,437,3632,4211,1067),
                        (90,437,3632,4228,480),(38,437,3823,15783,1047)]:
            assert m.has_reference(*swapped,enabled=True) is None
            checks["focus"]+=1
    data["checks"]=dict(total=sum(checks.values()),**checks)
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    table=["# 副本身分核對清單","",
           "7.3 與後版欄都要求同區觀察對上名稱和實體編號。後版欄只列缺 7.3 同組證據者。模型、出處和未對上者見 [verified.json](verified.json)。",
           "各欄僅供身分審查，不能當作出現點、出場順序或勝利條件。名稱後的數字是 BNpcName／BNpcBase。","",
           "|CFC 與名稱|R10 行|內容欄 13 當作名稱的候選|7.3 時期相符|只有後版相符|未對上組數|",
           "|---|---:|---|---|---|---:|"]
    for r in data["rows"]:
        def group(source):
            return "、".join(f'{p["tcName"]} {p["nameId"]}／{p["baseId"]}' for p in r["pairs"] if p["source"]==source) or "—"
        gap=sum(p["source"]=="noLocalPair" for p in r["pairs"])
        table.append(f'|{r["cfc"]} {r["name"]}|{r["r10EvidenceLine"]}|{r["field13AsName"] or "—"}|'
                     f'{group("global73")}|{group("laterOnly")}|{gap}|')
    (HERE/"candidates.md").write_text("\n".join(table)+"\n",encoding="utf8",newline="\n")
    print(data["checks"],data["spawnScope"]["scanned"])


if __name__=="__main__":
    main()
