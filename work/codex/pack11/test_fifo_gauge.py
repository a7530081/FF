from pathlib import Path
import sys,types,threading,struct,socket,json
O=Path(__file__).resolve().parent;P=O/'proposed';sys.path.insert(0,str(P/'work/original-client-run'))
def forbidden(*a,**k):raise AssertionError('network forbidden')
socket.socket.bind=forbidden;socket.socket.listen=forbidden;socket.socket.connect=forbidden
import bridge_front as bf
import gauge_wire as gw
b=object.__new__(bf.BridgeConn);b.free=[1,2,3];b.next_id=0x40000001;b.actors={};b.models={};b.hate=set();b.status_lists={};b.status_sent={};b.sent=[];b.L=lambda *a:None;b.send=lambda name,payload,src=None:b.sent.append((name,src));b.a=types.SimpleNamespace()
m=dict(id='same-monster',kind='enemy',x=0,y=0,z=0,name='offline',hp=100,hpMax=100,bnpcBase=0)
b.r_spawn(m);first=b.actors[m['id']].copy();assert first['index']==1
b.r_despawn({'id':m['id']});assert b.free==[2,3,1]
npc=bf._SpawnAlloc(b).take();assert npc==(2,0x40000002)
b.r_spawn(m);second=b.actors[m['id']];assert second['index']==3 and second['id']!=first['id']
b.r_despawn({'id':m['id']});assert b.free==[1,3]
b.r_despawn({'id':m['id']});assert b.free==[1,3]
assert bf._SpawnAlloc(b).take()[0]==1 and bf._SpawnAlloc(b).take()[0]==3
assert bf._SpawnAlloc(b).take() is None
assert 'INDEX_COOL_S' not in (P/'work/original-client-run/bridge_front.py').read_text(encoding='utf-8')
w=gw.encode(24,{'jobId':'WHM','lilyTimerMs':12345,'resources':{'lily':[2,3]}});assert struct.unpack_from('<H',w,4)[0]==12345 and w[6]==2
for flag in (0,1,2,3):
 s=gw.encode(23,{'jobId':'BRD','songTimerMs':34567,'songFlags':flag});assert struct.unpack_from('<H',s,2)[0]==34567 and s[9]==flag
assert gw.dedupe_key(23,gw.encode(23,{'songTimerMs':1,'songFlags':1}))==gw.dedupe_key(23,gw.encode(23,{'songTimerMs':2,'songFlags':1}))
assert gw.dedupe_key(23,gw.encode(23,{'songFlags':0}))!=gw.dedupe_key(23,gw.encode(23,{'songFlags':1}))
b.a.char_class=24;b.c=types.SimpleNamespace(ipc=lambda *args:b.sent.append(args));b.sent=[]
b.r_gauge({'jobId':'WHM','lilyTimerMs':0,'lilyTimerActive':False});b.r_gauge({'jobId':'WHM','lilyTimerMs':0,'lilyTimerActive':True});assert len(b.sent)==2
b.r_gauge({'jobId':'WHM','lilyTimerMs':1000,'lilyTimerActive':True});assert len(b.sent)==2
assert 'songTimerMs = me.BardSong?.RemainingMilliseconds(snap.Tick) ?? 0' in (P/'src/Reimagined.OriginalFront/Program.cs').read_text(encoding='utf-8')
print(json.dumps({'status':'PASS','checks':18,'scope':'pure FIFO/shared allocator/respawn id/duplicate delete/pool exhaustion/gauge bytes/dedupe','network':'blocked bind/listen/connect'}))
