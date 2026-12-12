"""Pure matcher functions from expansion-handoff/objective-args. audit.py verifies AST parity."""
from luab_decode import decode_ins

def sym(fn,k):
    return fn.consts[k-256] if k>=256 and k-256<len(fn.consts) else None

def registered(funcs,n):
    matches=[]
    for f in funcs.values():
        ops=list(map(decode_ins,f.code))
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and a[1]==b[3] and sym(f,b[2])==n:matches.append(funcs[f"{f.path}.{a[2]}"])
    return matches

def prefix(f,ops):
    return (f.nparams==3 and len(ops)>=11 and ops[0][:3]==("SELF",3,0) and sym(f,ops[0][3])=="GetQuestId" and ops[1]==("CALL",3,2,2)
            and ops[2][:3]==("SELF",4,1) and sym(f,ops[2][3])=="GetQuestSequence" and ops[3:5]==[("MOVE",6,3,0),("CALL",4,3,2)]
            and ops[5][:3]==("GETTABLE",5,0) and sym(f,ops[5][3])=="SEQ_0" and ops[6]==("EQ",0,4,5))

def number(f,op,reg):
    if op[0]=="LOADK" and op[1]==reg and type(f.consts[op[2]]) is int:return f.consts[op[2]]

def groups(f,start):
    ops=list(map(decode_ins,f.code));pc=start;seen=set()
    while pc+1<len(ops) and ops[pc][:3]==("EQ",0,2) and ops[pc+1][0]=="JMP":
        key=sym(f,ops[pc][3]);end=pc+2+ops[pc+1][2]
        if type(key) is not int or key in seen or not pc+2<end<=len(ops):break
        seen.add(key)
        body=ops[pc+2:end]
        if body and body[-1][0]=="JMP":body=body[:-1]
        yield key,pc,body
        pc=end

def pair(f,body):
    if len(body)==3 and body[-1]==("RETURN",5,3,0):
        a=number(f,body[0],5);b=number(f,body[1],6)
        if a is not None and b is not None:return [a,b]
    if len(body)==5 and body[0][:3]==("SELF",5,1) and body[1:3]==[("MOVE",7,3,0),("CALL",5,3,2)] and body[4]==("RETURN",5,3,0):
        getter=sym(f,body[0][3]);b=number(f,body[3],6)
        if getter in {"GetQuestUI8"+a+b for a in "ABCDEF" for b in "LH"} and b is not None:return [getter[11:],b]

def complex_pair(f, body, scene, native_params):
    def getter(block,reg,field):
        return (len(block)==3 and block[0][:3]==("SELF",reg,1) and sym(f,block[0][3])=="GetQuestUI8"+field
                and block[1:]==[("MOVE",reg+2,3,0),("CALL",reg,3,2)])
    if len(body)==10 and getter(body[:3],5,"AL") and getter(body[3:6],6,"BH"):
        if (body[6][:3]==("MUL",6,6) and sym(f,body[6][3])==16 and body[7]==("ADD",5,5,6)
            and number(f,body[8],6)==0 and body[9]==("RETURN",5,3,0)):
            return [{"packed":["AL","BH"]},0]
    if len(body)==16 and getter(body[:3],5,"AH"):
        if (body[3][:3]==("LT",0,5) and type(sym(f,body[3][3])) is int and body[4]==("JMP",0,6,0)
            and getter(body[5:8],5,"AH") and getter(body[11:14],5,"AH") and body[10][0]=="JMP"
            and number(f,body[8],6)==number(f,body[14],6)==0 and body[9]==body[15]==("RETURN",5,3,0)):
            return ["AH",0]  # Both branches return exactly the same pair.
    if len(body) in (8,19) and body[0][:3]==("SELF",5,1) and sym(f,body[0][3])=="GetNumOfItems":
        if body[1][:3]!=("GETTABLE",7,0) or body[2][:3]!=("GETTABLE",8,0):return
        symbol=sym(f,body[1][3]);filter_=sym(f,body[2][3])
        if symbol not in scene["defines"] or filter_!="NUM_OF_ITEMS_FILTER_NQ_AND_HQ":return
        item=scene["defines"][symbol]["value"]
        if type(item) is not int or item<=0 or native_params.get(symbol)!=item:return
        if body[3:5]!=[("LOADBOOL",9,0,0),("LOADBOOL",10,1,0)]:return
        extra=[number(f,op,11+i) for i,op in enumerate(body[5:-3])]
        if any(v is None for v in extra) or body[-3]!=("CALL",5,6+len(extra),2) or body[-1]!=("RETURN",5,3,0):return
        last=number(f,body[-2],6)
        if last is not None:
            return [{"itemCount":[item,filter_,False,True,*extra],"symbol":symbol},last]

def getter_names(f,block):
    return sorted({sym(f,c) for op,a,b,c in block if op=="SELF" and isinstance(sym(f,c),str)})
