"""Build checked-only tables from native TC callback bodies. R10 serves as an independent locator."""
from pathlib import Path
from collections import Counter,defaultdict
import gzip,json,hashlib,importlib.util,struct,sys
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
ROOT=WORK.parents[1]
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
idx=module(HAND/"optional-callback-index/verify.py","locate")
patterns=module(WORK/"hw-base/optional-objectives/patterns.py","hw_patterns")
counter=module(HAND/"r10-roundcheck/objective-counters/verify.py","count_arms")
def read(p):return json.loads(p.read_bytes())
def extra(f,b,parameters):
    sym=lambda k:patterns.sym(f,k)
    if len(b)==5 and b[0][:3]==("SELF",5,1) and sym(b[0][3])=="GetQuestBitFlag8" and b[1]==("MOVE",7,3,0) and b[2][:2]==("LOADK",8) and b[3:]==[("TAILCALL",5,4,0),("RETURN",5,0,0)]:
        v=f.consts[b[2][2]]
        if type(v) is int and 1<=v<=8:return ["bit",v]
    if len(b)==5 and b[0][:3]==("SELF",5,1) and sym(b[0][3])=="GetQuestBitFlag16" and b[1]==("MOVE",7,3,0) and b[2][:2]==("LOADK",8) and b[3:]==[("TAILCALL",5,4,0),("RETURN",5,0,0)]:
        bit=f.consts[b[2][2]]
        if type(bit) is int and 1<=bit<=16:return ["bit16",bit]
    tail=[("JMP",0,1,0),("LOADBOOL",5,0,1),("LOADBOOL",5,1,0),("RETURN",5,2,0)]
    if len(b)==10 and b[0][:3]==("SELF",5,1) and sym(b[0][3])=="GetQuestUI16A" and b[1:3]==[("MOVE",7,3,0),("CALL",5,3,2)] and b[3][:3]==("SELF",6,1) and sym(b[3][3])=="GetNeedDailySupplyPoint" and b[4:6]==[("CALL",6,2,2),("LE",1,6,5)] and b[6:]==tail:
        return ["daily-supply"]
    if len(b)==11 and b[0][:3]==("SELF",5,1) and sym(b[0][3])=="GetNumOfItems" and b[1][:3]==("GETTABLE",7,0) and b[2][:3]==("GETTABLE",8,0) and b[3:6]==[("LOADBOOL",9,0,0),("LOADBOOL",10,1,0),("CALL",5,6,2)] and b[6][:2]==("LE",1) and b[6][3]==5 and b[7:]==tail:
        item=parameters.get(sym(b[1][3]));mode=sym(b[2][3]);threshold=sym(b[6][2])
        if type(item) is int and item>0 and mode=="NUM_OF_ITEMS_FILTER_NQ_OR_HQ" and type(threshold) is int:
            return ["item-count",[item,mode,False,True],threshold]
    if len(b)==13:
        for pos,reg,name in [(0,5,"GetQuestUI8AL"),(3,6,"GetQuestUI8BH")]:
            if b[pos][:3]!=("SELF",reg,1) or sym(b[pos][3])!=name or b[pos+1:pos+3]!=[("MOVE",reg+2,3,0),("CALL",reg,3,2)]:return
        if b[6][:3]!=("MUL",6,6) or sym(b[6][3])!=16 or b[7]!=("ADD",5,5,6) or b[8][:2]!=("LE",1) or b[8][3]!=5:return
        if b[9:]!=[("JMP",0,1,0),("LOADBOOL",5,0,1),("LOADBOOL",5,1,0),("RETURN",5,2,0)]:return
        v=sym(b[8][2])
        if type(v) is int:return ["packed-at-least",v]

def build():
    scope={}
    for f,v in (("arr-post",0),("hw-base",1),("sb-base",2),("shb-base",3),("ew-base",4),("dt-base",5)):
        for q in read(WORK/f/"optional-quests/inventory.json")["new"]:
            assert int(q) not in scope;scope[int(q)]=v
    assert len(scope)==3828
    five=read(HAND/"optional-callback-index/verified.json")["lookup"]
    hw=read(WORK/"hw-base/optional-objectives/sources.json")
    bound=defaultdict(list)
    for line,r in idx.records("quest_script_bindings"):
        if r["kind"]=="quest" and r["quest_id"] in scope:bound[r["quest_id"]].append((line,r["logical_path"].lower(),r["raw_sha256"]))
    contracts=defaultdict(list)
    sha={d for rs in bound.values() for _,_,d in rs}
    for line,r in idx.records("quest_callback_contracts"):
        if r["member"]=="IsTodoChecked" and r["raw_sha256"] in sha:contracts[r["raw_sha256"]].append((line,r))
    sys.path.insert(0,str(WORK/"systems/solo-round2"))
    from native import rows
    slots=[tuple(f"TodoParams[{i}].{k}" for k in ("ToDoCompleteSeq","ToDoQty","CountableNum",*(f"ToDoLocation[{j}]" for j in range(8)))) for i in range(24)]
    symbols=[(f"QuestParams[{i}].ScriptInstruction",f"QuestParams[{i}].ScriptArg") for i in range(50)]
    sheet=rows("Quest",["Name","Expansion","Id"]+[k for fields in slots+symbols for k in fields],set(scope))
    stats=defaultdict(Counter);edges={};sources={};outside=Counter()
    for q,v in sorted(scope.items()):
        st=stats[v];st["quests"]+=1;n=sheet[q];assert n["Expansion"]==v
        scene=read(ROOT/f"data/story/scenes/{q}.json");src=scene["source"]
        assert (scene["name"],scene["nativeId"],scene["questId"])==(n["Name"],n["Id"],q)
        path=(idx.RAW.parents[1]/src["raw"]).resolve();assert path.is_relative_to(idx.RAW)
        raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
        hit=[line for line,name,sha in bound[q] if name in src["gamePath"].lower().split("|") and Path(name).stem==n["Id"].lower() and sha==digest]
        assert len(hit)==1
        if v==1:assert hw[str(q)]["rawSHA"]==digest
        else:
            record=five[str(q)]
            assert hit[0]==(record[0] if isinstance(record,list) else record["bindingLine"])
        story=read(ROOT/f"data/story/quests/quests/{q}.json")
        todos={t["index"]:t for t in story["objectives"]["todos"]}
        for i,t in todos.items():
            seq,qty,count,*places=[n[k] for k in slots[i]]
            assert (seq,qty,count,[l for l in places if l])==(t["completesSeq"] or 0,t["qty"],t["countableNum"],t["levels"])
        nativeSlots=set(todos)
        funcs={f.path:f for f in idx.iter_protos(idx.parse(raw))}
        hooks=patterns.registered(funcs,"IsTodoChecked")
        srcrow=sources[q]=dict(v=v,sha=digest)
        if not hooks:
            assert not contracts[digest]
            srcrow.update(open="no-registration",openSlots=sorted(nativeSlots));st["noRegistration"]+=1;st["openNativeSlots"]+=len(nativeSlots);continue
        refs=contracts[digest]
        if len(hooks)>1 and len(hooks)==len(refs) and all(h.code==hooks[0].code and h.consts==hooks[0].consts and h.nparams==hooks[0].nparams for h in hooks):
            agrees=all(any(rr["function_prototype_path"].replace("/",".")==h.path and rr["parameter_count"]==h.nparams and rr["instruction_count"]==len(h.code) and rr["instruction_bytes_sha256"]==hashlib.sha256(struct.pack(f"<{len(h.code)}I",*h.code)).hexdigest() for _,rr in refs) for h in hooks)
            if agrees:
                srcrow["identicalRegisteredPrototypes"]=[h.path for h in hooks]
                hooks=hooks[:1];refs=[(l,r) for l,r in refs if r["function_prototype_path"].replace("/",".")==hooks[0].path]
        if len(hooks)!=1 or len(refs)!=1:
            srcrow.update(open="ambiguous-registration",nativeHooks=len(hooks),referenceHooks=len(contracts[digest]));st["ambiguousRegistration"]+=1;st["openNativeSlots"]+=len(nativeSlots);continue
        fn,=hooks;ref,=refs;line,r=ref
        words=struct.pack(f"<{len(fn.code)}I",*fn.code)
        assert (r["function_prototype_path"].replace("/","."),r["instruction_count"],r["parameter_count"],r["instruction_bytes_sha256"])==(fn.path,len(fn.code),fn.nparams,hashlib.sha256(words).hexdigest())
        if v!=1:assert five[str(q)][2]==line
        st["registered"]+=1;srcrow.update(fn=fn.path,line=line)
        ops=list(map(idx.decode_ins,fn.code))
        if fn.nparams==3 and not fn.consts and ops==[("LOADBOOL",3,0,0),("RETURN",3,2,0),("RETURN",0,1,0)]:
            edges[q]={i:["unconditional-false"] for i in sorted(nativeSlots)}
            srcrow["pcs"]={i:0 for i in sorted(nativeSlots)}
            st["arms"]+=len(nativeSlots);st["unconditional-false"]+=len(nativeSlots)
            continue
        if not patterns.prefix(fn,ops) or ops[7:10]!=[("JMP",0,2,0),("LOADBOOL",5,0,0),("RETURN",5,2,0)]:
            srcrow.update(open="unknown-prefix",openSlots=sorted(nativeSlots));st["openNativeSlots"]+=len(nativeSlots);continue
        params=defaultdict(set)
        for k,val in symbols:
            if n[k]:params[n[k]].add(n[val])
        parameters={k:next(iter(values)) for k,values in params.items() if len(values)==1 and next(iter(values))==scene["defines"].get(k,{}).get("value")}
        standard=counter.extract(fn);rec={};pcs={};unmatched={};end=10
        for k,pc,b in patterns.groups(fn,10):
            end=pc+2+ops[pc+1][2]
            if k not in nativeSlots:st["indexOutsideTodos"]+=1;continue
            if k in standard:rule,where=standard[k];assert where==pc
            else:rule=extra(fn,b,parameters)
            if rule is None:
                unmatched[k]=[pc,patterns.getter_names(fn,b)];continue
            rec[k]=rule;pcs[k]=pc;st["arms"]+=1
            kind="constant-false" if rule is False else rule[0] if rule[0] in ("bit","bit16","packed-at-least","daily-supply","item-count") else "nibble"
            st[kind]+=1
        if ops[end:]!=[("RETURN",0,1,0)]:srcrow["openTailPC"]=end
        pending=sorted(nativeSlots-rec.keys())
        if pending:srcrow.update(openSlots=pending)
        if unmatched:srcrow["unmatched"]=unmatched
        if rec:edges[q]=rec;srcrow["pcs"]=pcs
        st["openNativeSlots"]+=len(pending)
    return scope,edges,sources,stats
if __name__=="__main__":
    scope,edges,sources,stats=build()
    print(json.dumps(stats))
    print(Counter(tuple(v[1]) for r in sources.values() for v in r.get("unmatched",{}).values()).most_common(12))
