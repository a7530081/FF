# Verify reference-listed instruction bytes against the project's local exe copy (read-only; no execution).
# usage: exe_check.py <local exe> <ref root> <classjob,...>
import gzip,json,sys,struct,hashlib
exe=open(sys.argv[1],'rb').read(); ref=sys.argv[2]; want=[int(x) for x in sys.argv[3].split(',')]
print('local exe sha256',hashlib.sha256(exe).hexdigest())
pe=struct.unpack_from('<I',exe,0x3c)[0]; nsec=struct.unpack_from('<H',exe,pe+6)[0]; opt=struct.unpack_from('<H',exe,pe+20)[0]
base=struct.unpack_from('<Q',exe,pe+24+24)[0]; secs=[]
o=pe+24+opt
for i in range(nsec):
    vs,va,rs,ro=struct.unpack_from('<IIII',exe,o+8); secs.append((va,vs,ro,rs)); o+=40
def rd(va,n):
    rva=va-base
    for a,vs,ro,rs in secs:
        if a<=rva<a+max(vs,rs): return exe[ro+rva-a:ro+rva-a+n]
    return None
for l in gzip.open(ref+'/modules/jobs/data/gauge_handlers.jsonl.gz','rt',encoding='utf-8'):
    r=json.loads(l)
    if r['classjob_id'] not in want: continue
    for nm in ('init_function','update_function'):
        f=r.get(nm)
        if not f: continue
        ok=bad=0
        print('--- job',r['classjob_id'],nm,f['va'])
        for ins in f['instructions']:
            b=bytes.fromhex(ins['bytes']); loc=rd(int(ins['va'],16),len(b))
            m = loc==b
            ok+=m; bad+=(not m)
            print('  ',ins['va'],ins['bytes'].ljust(22),ins['asm'],'' if m else '  <<< LOCAL DIFFERS %s'%(loc.hex() if loc else None))
        print('   bytes match local exe: %d ok, %d differ'%(ok,bad))
