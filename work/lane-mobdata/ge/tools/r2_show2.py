import json,sys
sys.stdout.reconfigure(encoding='utf-8')
h=json.load(open('hp-ge.json',encoding='utf8'))
for b,v in h['comparisonByBand'].items():
    print(b,v['exactOrdinarySamples'],'exact; med',v['ratioMedian'],'| endpoints',v['endpointSamples'],'med',v['endpointRatioMedian'])
    for r in v['endpointRows']: print('    ',r['monster'],r['level'],r['ge'],r['ours'],r['ratio'])
