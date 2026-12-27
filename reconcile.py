"""Reconcile ranked hits with a per-account journal of acknowledged writes."""
import json
from pathlib import Path
from sentinel import Agent, AGENTS, stats

def reconcile(cases):
    result=[]
    for case in cases:
        journal=[]
        rows=[]
        for event in case['trace']:
            d=event.copy()
            d['recovered']=[]
            if d['signal']:
                channel=AGENTS.index(d['agent'])
                used=set(d['prior'])
                assert used.issubset({s for s,_ in journal})
                d['recovered']=[s for s,_ in journal if s not in used]
                d['prior']=[s for s,_ in journal]
                d['action'],d['why'],d['patterns']=Agent(channel).assess(journal,['P01','P02'])
                journal.append((d['step'],channel))
            rows.append(d)
        first=next((d['step'] for d in rows if d['action']!='Allow'),None)
        result.append(dict(case,trace=rows,first=first,early=10-first if first and case['attack'] else None))
    return result

if __name__=='__main__':
    data=json.loads(Path('live.json').read_text())
    data['ranked']=data['shared']
    data['shared']=reconcile(data['ranked'])
    data['mode']='Meko + journal replay'
    print(stats(data['shared']))
    print('restored',sum(len(d['recovered']) for c in data['shared'] for d in c['trace']))
    Path('results.json').write_text(json.dumps(data,separators=(',',':')))
