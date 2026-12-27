"""Synthetic account protection benchmark. No account operations or external events."""
import argparse, base64, json, random, subprocess, uuid, zlib
from pathlib import Path
from collections import Counter

AGENTS = ('Login','Device','Reset','Payment')
SIGNALS = ('Location change','Unfamiliar device','Recovery anomaly','Payment anomaly')
PATTERNS = {(1,2):'P01', (0,3):'P02'}

def stream(seed=73):
    rng=random.Random(seed)
    # Each group describes observed risk flags, independent of final scoring.
    templates=[(True,[1,2,3])]*8+[(True,[0,3,2])]*6+[(True,[0,1,2])]*4
    templates += [(True,[2,2])]*3+[(True,[0])]*2+[(True,[])]
    templates += [(False,[1,2]),(False,[0,3]),(False,[2,2])]
    templates += [(False,[0,1])]*6+[(False,[1])]*18+[(False,[3])]*9+[(False,[])]*60
    rng.shuffle(templates)
    for n,(attack,flags) in enumerate(templates):
        events=[(rng.randrange(4),False) for _ in range(10)]
        for step,agent in zip(sorted(rng.sample(range(1,9),len(flags))),flags):
            events[step-1]=(agent,True)
        yield f'A{n+101}',events,attack

class Agent:
    def __init__(self,channel):
        self.channel=channel
    def assess(self,prior,confirmed):
        sequence=[x[1] for x in prior]+[self.channel]
        matches=[pid for pair,pid in PATTERNS.items()
                 if tuple(sequence[-2:])==pair and pid in confirmed]
        if len(set(sequence))>=3:
            return 'Block','Three distinct channels reported risk',matches
        if matches:
            return 'Step up','Confirmed pattern '+matches[0],matches
        if sequence.count(self.channel)>=2:
            return 'Step up','Repeated risk in one channel',[]
        return 'Allow','Insufficient corroboration',[]

class Meko:
    def __init__(self):
        prefix='sentinel-'+uuid.uuid4().hex[:8]
        self.signals=prefix+'-signals'
        self.library=prefix+'-patterns'
        for pack in [self.signals,self.library]:
            subprocess.run(['meko-cli','create_datapack',pack],check=True)
        self.notes={pid:f'SentinelIQ confirmed {pid} {SIGNALS[a]} then {SIGNALS[b]}'
                    for (a,b),pid in PATTERNS.items()}
        for note in self.notes.values():
            self.call(self.library,'add_memory',note)
        self.confirmed=[]
        for pid,note in self.notes.items():
            if note in self.search(self.library,note):
                self.confirmed.append(pid)
        assert len(self.confirmed)==2
    def call(self,pack,op,text):
        args=['meko-cli',op,text,'--datapack',pack,'--json']
        if op=='search':
            args+=['--limit','20']
        return json.loads(subprocess.check_output(args,text=True,timeout=60))
    def search(self,pack,query):
        return [m['memory'] for m in self.call(pack,'search',query)['results'].get('memory') or []]
    def remember(self,acct,step,channel):
        self.call(self.signals,'add_memory',self.note(acct,step,channel))
    def note(self,acct,step,channel):
        return f'SentinelIQ {acct} risk {step} {AGENTS[channel]} {SIGNALS[channel]}'
    def recall(self,acct,prior):
        if not prior: return []
        hits=self.search(self.signals,'SentinelIQ '+acct+' risk')
        # Prior event IDs bound the search to this account and to past events.
        return [(s,c) for s,c in prior if self.note(acct,s,c) in hits]

def evaluate(shared=True,backend=None,seed=73,journal=False):
    cases=[]
    for acct,events,attack in stream(seed):
        history=[]
        decisions=[]
        for step,(channel,risk) in enumerate(events,1):
            prior=[]
            recovered=[]
            action,why,patterns='Allow','No risk signal',[]
            if risk:
                if shared:
                    prior=backend.recall(acct,history) if backend else history[:]
                else:
                    prior=[p for p in history if p[1]==channel]
                if journal and shared:
                    recovered=[s for s,c in history if (s,c) not in prior]
                    prior=history[:]
                action,why,patterns=Agent(channel).assess(prior,backend.confirmed if backend else PATTERNS.values())
                if backend:
                    backend.remember(acct,step,channel)
                history.append((step,channel))
            decisions.append(dict(recovered=recovered,step=step,agent=AGENTS[channel],signal=SIGNALS[channel] if risk else '',
                        action=action,why=why,prior=[s for s,c in prior],patterns=patterns))
        first=next((d['step'] for d in decisions if d['action']!='Allow'),None)
        cases.append(dict(account=acct,attack=attack,first=first,early=10-first if attack and first else None,
                          trace=decisions))
    return cases

def stats(cases):
    return dict(events=sum(len(c['trace']) for c in cases),attacks=sum(c['attack'] for c in cases),
        caught=sum(bool(c['early']) for c in cases),false_positives=sum(bool(c['first']) and not c['attack'] for c in cases),
        lead=dict(Counter(c['early'] for c in cases if c['early'])))

def run(live=False):
    store=Meko() if live else None
    report=dict(mode='Meko' if live else 'Offline',shared=evaluate(True,store),isolated=evaluate(False))
    for mode in ('shared','isolated'):print(mode,stats(report[mode]))
    if live:
        report['packs']=[store.signals,store.library]
        print('EVIDENCE='+base64.b64encode(zlib.compress(json.dumps(report).encode(),9)).decode())
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--journal',action='store_true',help='Run online journal-assisted detection in a fresh Meko sandbox')
    args=parser.parse_args()
    if args.journal:
        store=Meko()
        cases=evaluate(True,store,journal=True)
        print(stats(cases))
        Path('online-journal.json').write_text(json.dumps(cases))
        raise SystemExit(0)
    data=run(args.live)
    if args.live:
        Path('live.json').write_text(json.dumps(data,separators=(',',':')))
        from reconcile import reconcile
        data['ranked']=data['shared']
        data['shared']=reconcile(data['ranked'])
        data['mode']='Meko + journal replay'
    Path('results.json').write_text(json.dumps(data,separators=(',',':')))
