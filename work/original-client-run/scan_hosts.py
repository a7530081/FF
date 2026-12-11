import re,sys,collections
p=sys.argv[1]; d=open(p,'rb').read()
tld=rb'(?:com|net|org|jp|tw|cn|io|co|info|biz|tv|gg|kr)'
pat=re.compile(rb'(?:[A-Za-z0-9\-]{1,40}\.){1,5}'+tld+rb'(?![A-Za-z0-9])(?:\.tw|\.jp|\.cn)?')
res=collections.OrderedDict()
for m in pat.finditer(d):
    s=m.group(0)
    # extend to full printable string
    a=m.start()
    while a>0 and 32<=d[a-1]<127: a-=1
    b=m.end()
    while b<len(d) and 32<=d[b]<127: b+=1
    res.setdefault(d[a:b].decode('ascii','replace'),[]).append(a)
# utf16
pat16=re.compile(rb'(?:(?:[A-Za-z0-9\-]\x00){1,40}\.\x00){1,5}(?:c\x00o\x00m\x00|n\x00e\x00t\x00|j\x00p\x00|t\x00w\x00|o\x00r\x00g\x00)')
for m in pat16.finditer(d):
    a=m.start()
    while a>1 and 32<=d[a-2]<127 and d[a-1]==0: a-=2
    b=m.end()
    while b+1<len(d) and 32<=d[b]<127 and d[b+1]==0: b+=2
    res.setdefault('U16:'+d[a:b].decode('utf-16le','replace'),[]).append(a)
for k,v in res.items(): print(hex(v[0]),len(v),k[:160])
