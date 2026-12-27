"""Combine independent benchmark runs after verifying identical event streams."""
import json
from pathlib import Path
from sentinel import stats
a=json.loads(Path('live.json').read_text())
b=json.loads(Path('journal-proof.json').read_text())
def features(rows):
    return [(c['account'],c['attack'],d['step'],d['agent'],d['signal']) for c in rows for d in c['trace']]
assert features(a['shared'])==features(a['isolated'])==features(b['cases'])
assert set(b['confirmed'])=={'P01','P02'}
report=dict(mode='Two live Meko runs',ranked=a['shared'],shared=b['cases'],isolated=a['isolated'],packs=[a['packs'],b['packs']])
for k in ('ranked','shared','isolated'):
    print(k,stats(report[k]))
Path('results.json').write_text(json.dumps(report,separators=(',',':')))
