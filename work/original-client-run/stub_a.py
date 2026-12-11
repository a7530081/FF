# Stage A: loopback-only listeners that accept and hex-dump. No replies.
import socket,threading,time,sys,os
PORTS=[54994,80,443,54992,54993]
LOG=open(os.path.join('logs','stub-a-%d.log'%int(time.time())),'w',encoding='utf-8',buffering=1)
def log(s):
    line='%.3f %s'%(time.time(),s); LOG.write(line+'\n'); print(line,flush=True)
def handle(c,addr,port):
    log('ACCEPT port=%d from=%s'%(port,addr)); c.settimeout(60); total=0
    try:
        while True:
            b=c.recv(65536)
            if not b: break
            total+=len(b); log('RECV port=%d len=%d hex=%s'%(port,len(b),b[:4096].hex()))
    except Exception as e: log('END port=%d %r'%(port,e))
    log('CLOSE port=%d total=%d'%(port,total)); c.close()
def serve(port):
    s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    try: s.bind(('127.0.0.1',port))
    except Exception as e: log('BINDFAIL %d %r'%(port,e)); return
    s.listen(8); log('LISTEN %d'%port)
    while True:
        c,a=s.accept(); threading.Thread(target=handle,args=(c,a,port),daemon=True).start()
for p in PORTS: threading.Thread(target=serve,args=(p,),daemon=True).start()
time.sleep(int(sys.argv[1]) if len(sys.argv)>1 else 400); log('EXIT')
