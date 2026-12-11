import gzip,json,sys
want=set(int(x) for x in sys.argv[2].split(','))
for l in gzip.open(sys.argv[1],'rt',encoding='utf-8'):
    r=json.loads(l)
    if r['opcode'] in want:
        print('OPCODE',r['opcode'],r['branch_va'])
        for i in r['instructions']: print('   ',i['va'],i['bytes'].ljust(20),i['asm'])
