"""Check six short IsAcceptEvent branches in two pinned TC Lua 5.1 bytecodes without running Lua."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'tools/story'))
from luab_decode import decode_ins, iter_protos, parse

SOURCES = {
    66002: ('29212fdc6f3d941ded51ec1807f9eb3f2bc44426afeaa4b9dcd0f7f46cdb939e', 2,
            [(37, 'ACTOR2', 'AL', 3, 1), (58, 'ACTOR3', 'AL', 3, 2), (79, 'ACTOR4', 'AL', 3, 3)]),
    66154: ('8762b06a8c72cd33c3859b1b4e26971800450b36506c1a6889f8f0d66e7ecfce', 1,
            [(8, 'ACTOR1', 'BL', 1, 1), (29, 'ACTOR2', 'AL', 1, 2), (50, 'ACTOR3', 'BH', 1, 3)]),
}


def check_block(fn, start, actor, counter, minimum, bit):
    code = [decode_ins(w) for w in fn.code[start:start + 20]]
    def constant(value):
        return 256 + next(i for i,v in enumerate(fn.consts) if type(v) is type(value) and v == value)
    # LE with A=0 skips the following JMP when threshold <= counter. Its other
    # path computes (GetQuestBitFlag8(questId, bit) == false) via EQ and two LOADBOOLs.
    expected = [
        ('GETTABLE',7,0,constant(actor)), ('EQ',0,3,7), ('JMP',0,18,0),
        ('LOADK',7,constant(minimum)-256,0), ('SELF',8,1,constant('GetQuestUI8'+counter)),
        ('MOVE',10,5,0), ('CALL',8,3,2), ('LE',0,7,8), ('JMP',0,2,0),
        ('LOADBOOL',9,0,0), ('RETURN',9,2,0), ('SELF',9,1,constant('GetQuestBitFlag8')),
        ('MOVE',11,5,0), ('LOADK',12,constant(bit)-256,0), ('CALL',9,4,2),
        ('EQ',1,9,constant(False)), ('JMP',0,1,0), ('LOADBOOL',9,0,1),
        ('LOADBOOL',9,1,0), ('RETURN',9,2,0)]
    if code != expected:
        raise ValueError(f'unexpected opcode or operand at {fn.path}/{start}: {code}')
    return {'counter':'UI8'+counter,'minimum':minimum,'atOrAboveReturns':False,
            'belowRequiresBitFalse':bit,'belowBitFalseReturns':True,'belowBitTrueReturns':False,
            'actorTestPC':start,'thresholdComparePC':start+7,'thresholdReturnPC':start+10,
            'bitReadPC':start+11,'bitReturnPC':start+19}


def inspect(pack):
    files, rows = [], []
    for quest, (digest, seq, blocks) in SOURCES.items():
        scene=json.loads((ROOT/f'data/story/scenes/{quest}.json').read_bytes())
        rel=scene['source']['raw']
        raw=(pack/rel).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError(f'bytecode digest mismatch for {quest}')
        funcs={f.path:f for f in iter_protos(parse(raw))}
        parent=funcs['0.1']
        assign=decode_ins(parent.code[7])
        if decode_ins(parent.code[6])!=('CLOSURE',1,1,0) or assign[:2]!=('SETTABLE',0) or assign[3]!=1 or parent.consts[assign[2]-256]!='IsAcceptEvent':
            raise ValueError(f'unexpected hook registration in {quest}')
        fn=funcs['0.1.1']
        files.append(dict(quest=quest,path=rel,sha256=digest,hook='IsAcceptEvent',prototype=fn.path,
                          sourceLines=[fn.line,fn.lastline]))
        for start, actor, counter, minimum, bit in blocks:
            rows.append(dict(quest=quest,seq=seq,actor=scene['defines'][actor]['value'],symbol=actor,
                             **check_block(fn,start,actor,counter,minimum,bit)))
    return {'sources':files,'rows':rows}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack',type=Path,default=Path('D:/Download/nj4h96'))
    args=parser.parse_args()
    print(json.dumps(inspect(args.pack),ensure_ascii=False,indent=2))

