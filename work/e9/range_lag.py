"""E9: client-view distance (last ActorMove sent for the target vs last client POS) at each QUEUE send; read-only log analysis."""
import re,struct,math,sys
log=sys.argv[1]
def u2f(u): return (u-0x8000)/32.767
last={}; me=None; out=[]
pend={}
for l in open(log,encoding='utf-8',errors='replace'):
    m=re.match(r'([\d.]+) .*SEND ActorMove\(op 222, 16 B, src=(0x[0-9a-f]+)\).*hex=([0-9a-f]+)',l)
    if m:
        p=bytes.fromhex(m.group(3))[-16:]; r,fl,sp,_,x,y,z,_=struct.unpack('<HHBBHHHI',p)
        last[int(m.group(2),16)]=(float(m.group(1)),u2f(x),u2f(y),u2f(z)); continue
    m=re.match(r'([\d.]+) .*E3 POS \w+ x=([-\d.]+) y=([-\d.]+) z=([-\d.]+)',l)
    if m: me=tuple(map(float,m.group(2,3,4))); continue
    m=re.match(r'([\d.]+) .*E3 QUEUE send (\S+) action (\d+) target (0x[0-9a-f]+)',l)
    if m and me:
        t=int(m.group(4),16); tp=last.get(t)
        d=None if not tp else math.hypot(tp[1]-me[0],tp[3]-me[2])
        pend[m.group(2)]=(m.group(1),m.group(3),hex(t),None if d is None else round(d,2), None if not tp else round(float(m.group(1))-tp[0],2))
        continue
    m=re.match(r'.*QUEUE slot (\S+) \(action (\d+)\) got no client request',l)
    if m and m.group(1) in pend: print('REFUSED', m.group(1), pend.pop(m.group(1)))
    m=re.match(r'.*ACTIONREQ seq=\d+ is the client request for rules intent (\S+)',l)
    if m and m.group(1) in pend: print('ok     ', m.group(1), pend.pop(m.group(1)))
