import json,urllib.request,urllib.parse,time
API='https://ffxiv.consolegameswiki.com/mediawiki/api.php'
UA='Mozilla/5.0 (research-client)'
def get(params):
    url=API+'?'+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,headers={'User-Agent':UA})
    with urllib.request.urlopen(req,timeout=60) as r:
        return json.loads(r.read().decode('utf8'))
pages={}
cont={}
n=0
while True:
    p={'action':'query','generator':'embeddedin','geititle':'Template:Onlinestore','geilimit':'50','gein':'0',
       'prop':'revisions','rvprop':'content','rvslots':'main','format':'json','formatversion':'2'}
    p.update(cont)
    d=get(p)
    for pg in d.get('query',{}).get('pages',[]):
        revs=pg.get('revisions')
        if revs: pages[pg['title']]=revs[0]['slots']['main']['content']
    n+=1
    print(n,len(pages),flush=True)
    if 'continue' in d: cont=d['continue']
    else: break
    time.sleep(0.5)
json.dump(pages,open('cgw_pages.json','w',encoding='utf8'),ensure_ascii=False)
