import os,sys,subprocess
stage,out=sys.argv[1],sys.argv[2]
fs=[]
for dp,_,fn in os.walk(stage):
    for f in fn:
        fs.append(os.path.relpath(os.path.join(dp,f),stage).replace(os.sep,'/'))
fs.sort()
o=[]
for rel in fs:
    data=open(os.path.join(stage,rel),'rb').read().replace(b'\r\n',b'\n').decode('utf8')
    lines=data.split('\n')
    if lines and lines[-1]=='': lines.pop()
    o.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n'%(rel,rel,rel,len(lines))+''.join('+'+l+'\n' for l in lines))
open(out,'w',encoding='utf8',newline='\n').write(''.join(o))
print(len(fs),'files')
