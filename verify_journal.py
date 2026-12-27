"""Run the production journal path and check its decisions against the seeded cohort."""
import base64,json,zlib
from pathlib import Path
from sentinel import Meko,evaluate,stats

if __name__=='__main__':
    store=Meko()
    cases=evaluate(True,store,journal=True)
    assert len(cases)==120 and len(store.confirmed)==2
    decisions=lambda rows:[(c['account'],d['step'],d['action'],d['prior']) for c in rows for d in c['trace']]
    assert decisions(cases)==decisions(evaluate())
    report=dict(packs=[store.signals,store.library],confirmed=store.confirmed,cases=cases)
    print('LIVE JOURNAL',stats(cases))
    print('JOURNAL='+base64.b64encode(zlib.compress(json.dumps(report).encode(),9)).decode())
    Path('journal-proof.json').write_text(json.dumps(report,separators=(',',':')))
