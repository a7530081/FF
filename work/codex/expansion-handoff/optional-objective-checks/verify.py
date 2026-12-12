"""Apply the checked-only proposal in a private directory; verify each objective and archived scenarios."""
from collections import Counter
from tempfile import TemporaryDirectory
import importlib.util,json,subprocess
from audit import HERE,HAND,idx,counter,build,read

def add(name,text):
    name="tools/optional-objective-checks/"+name
    lines=text.splitlines()
    return f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines)

def main():
    scope,table,sources,stats=build()
    patch=HERE/"checks.patch"
    patch.write_text(add("optional_checks.py",(HERE/"rule.py").read_text("utf-8-sig"))+add("optional-checks.json",json.dumps(table,separators=(",",":"))),"utf8",newline="\n")
    tests=Counter()
    with TemporaryDirectory(dir=HERE) as td:
        from pathlib import Path
        tree=Path(td);subprocess.run(["git","init","-q"],cwd=tree,check=True);subprocess.run(["git","apply",patch],cwd=tree,check=True)
        spec=importlib.util.spec_from_file_location("optional_checks",tree/"tools/optional-objective-checks/optional_checks.py")
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        for q,rs in table.items():
            for i,rule in rs.items():
                def snapshot(values):return m.Snapshot(17,3,q,12,values)
                def query(values):return m.checked(17,3,q,12,i,snapshot(values),seq_zero=0,enabled=True)
                blank=snapshot({})
                assert m.checked(17,3,q,12,i,blank,seq_zero=0) is None
                assert m.checked(17,3,q,12,i,blank,enabled=True) is (False if rule==["unconditional-false"] else None)
                assert m.checked(17,3,q,12,i,blank,seq_zero=12,enabled=True) is False
                for identity in [(18,3,q,12),(17,4,q,12),(17,3,q+1,12),(17,3,q,11)]:
                    assert m.checked(*identity,i,blank,seq_zero=0,enabled=True) is None
                tests["identityAndGuard"]+=7
                if rule is False or rule==["unconditional-false"]:
                    assert query({}) is False;tests["constantFalse"]+=1;continue
                assert query({}) is None
                k=rule[0]
                if k=="item-count":
                    sig=("GetNumOfItems",*rule[1]);limit=rule[2]
                    for n in (0,limit-1,limit,limit+1):
                        assert query({sig:n}) is (n>=limit);tests["inventory"]+=1
                    assert query({(*sig[:3],0,1):99}) is None and query({(*sig,0):99}) is None
                elif k in ("bit","bit16"):
                    sig=("GetQuestBitFlag8" if k=="bit" else "GetQuestBitFlag16",rule[1])
                    for val in (True,False):assert query({sig:val}) is val;tests["flags"]+=1
                    assert query({sig:1}) is None and query({(sig[0],True):True}) is None
                elif k=="packed-at-least":
                    for v in range(256):
                        assert query({("GetQuestUI8AL",):v%16,("GetQuestUI8BH",):v//16}) is (v>=rule[1]);tests["packed"]+=1
                elif k=="daily-supply":
                    for a,b in [(0,0),(0,1),(999,1000),(1000,1000),(65535,65534)]:
                        assert query({("GetQuestUI16A",):a,("GetNeedDailySupplyPoint",):b}) is (a>=b);tests["supply"]+=1
                else:
                    sig=("GetQuestUI8"+k,)
                    for v in range(16):
                        assert query({sig:v}) is (v>=rule[1]);tests["nibble"]+=1
                    assert query({sig:16}) is None
                vals={("GetQuestUI8AL",):0};snap=snapshot(vals);vals[("GetQuestUI8AL",)]=9
                assert snap.query("GetQuestUI8AL")==0
        archive=Counter()
        for suite in ("arr_predicate_cases","arr_predicate_cases_seq_zero_candidate","arr_predicate_cases_asymmetric"):
            for line,r in idx.records(suite):
                q=r["quest_id"]
                if q not in table or r["callback"]!="IsTodoChecked":continue
                d=r["input"];i,=d["args"]
                if i not in table[q]:continue
                arm=table[q][i]
                if arm and arm[0] not in counter.GETTERS.values():continue
                assert sources[q]["sha"]==r["raw_sha256"] and r["engine_reads_are_scenario_inputs"] is True
                seq=d["sequence"]
                if "SEQ_0" in r.get("field_overrides",{}):
                    guard=r["field_overrides"]["SEQ_0"];assert "not_native" in r["field_profile_evidence"]
                else:
                    assert r["missing_field_policy"]=="explicit nil" and "SEQ_0" in r["missing_fields_read"]
                    guard=(seq+1)%256
                state={(method,):d.get("counters",{}).get(method,d["counter_default"]) for method in counter.GETTERS}
                snap=m.Snapshot(17,3,q,seq,state)
                answer=m.checked(17,3,q,seq,i,snap,seq_zero=guard,enabled=True)
                if answer is None:
                    assert arm and not 0<=state[("GetQuestUI8"+arm[0],)]<=15
                    archive[suite+"-outside-nibble"]+=1
                else:
                    assert r["original_return_values"]==[answer];archive[suite]+=1
        for q,r in sources.items():
            for i in r.get("openSlots",[]):
                snap=m.Snapshot(17,3,q,12,{})
                assert m.checked(17,3,q,12,i,snap,seq_zero=0,enabled=True) is None
    (HERE/"sources.json").write_text(json.dumps(sources,separators=(",",":"))+"\n","utf8")
    result=dict(scope=len(scope),byVersion=stats,verifiedInputs=tests,archivedOverlap=archive,emitted=sum(map(len,table.values())))
    (HERE/"verified.json").write_text(json.dumps(result,indent=1)+"\n","utf8")
    print(result["emitted"],tests,archive)
if __name__=="__main__":main()
