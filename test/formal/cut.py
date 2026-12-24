"""Turns every register into a free input (its value now) and an output (its next value)."""
import json,sys
d=json.load(open(sys.argv[1])); m=d['modules']['pin_engine']; names={}
for w,x in m['netnames'].items():
    if '$' not in w: names.setdefault(tuple(x['bits']),w)
bit={}
reg={b for c in m['cells'].values() if 'dff' in c['type'] for b in c['connections']['Q']}
# a register with several names goes by one that is only register bits and not a port, so both versions pick the same name
for w,x in sorted(m['netnames'].items(),key=lambda e:(not set(e[1]['bits'])<=reg,e[0] in m['ports'])):
    if '$' not in w:
        for i,b in enumerate(x['bits']): bit.setdefault(b,(w,i))
n=0; keep={}
top=max(b for x in m['netnames'].values() for b in x['bits'] if isinstance(b,int))+1
for p in list(m['ports']):                       # outputs that are registers: rename so ports don't clash
    if m['ports'][p]['direction']=='output': m['ports']['out_'+p]=m['ports'].pop(p)
for k,c in m['cells'].items():
    if 'dff' not in c['type']: keep[k]=c; continue
    assert c['type']=='$dff',c['type']
    q,dd=c['connections']['Q'],c['connections']['D']
    for qb,db in zip(q,dd):
        w,i=bit[qb]; m['ports'][f'now_{w}_{i}']={'direction':'input','bits':[qb]}; m['ports'][f'next_{w}_{i}']={'direction':'output','bits':[db]}; n+=1
m['cells']=keep; d['modules']={sys.argv[3]:m}; m['netnames']={k:v for k,v in m['netnames'].items() if '$' in k}; json.dump(d,open(sys.argv[2],'w')); print(sys.argv[3],n,'register bits cut')
