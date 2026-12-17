#!/usr/bin/env python3
"""Show how the runs in a folder went, session by session.

    python3 compare_runs.py runs/batch-5-luna

For each run: how it ended, which sessions were final readings, which clauses
were agreed after each session, and what each party decided (S signs, c
continues or declines, L leaves; in the order US, China, middle powers).
MISMATCH means that the Game Master rated a topic that was not agreed, or the
other way round. Needs runs made with --log-llm-io.
"""

import json,glob,re,subprocess,sys
B=sys.argv[1]; tot=0
for r in sorted(glob.glob(B+'/run-*')):
    tot+=json.load(open(r+'/costs.json'))['total_cost_usd']
    s=json.load(open(r+'/summary.json')); ts=sorted(glob.glob(r+'/turn-*'))
    reads=[int(t[-2:]) for t in ts if any('## Final reading: the treaty' in open(f).read() for f in glob.glob(t+'/llm-io/*-actor-*.md'))]
    m=json.load(open(ts[-1]+'/4-metrics.json')); d=json.load(open(ts[-1]+'/4-world-store.json'))['records']
    print('\n#####',r[-18:],'sessions',len(ts),(s.get('termination') or {}).get('condition_id') or 'reached the last session','readings',reads,'clauses',sum(x['table']=='clauses' for x in d),'gaps',int(m['unresolved_references']))
    for t in ts:
        o=subprocess.run([sys.executable,'read_register.py',r,'--turn',str(int(t[-2:])),'--treaty'],capture_output=True,text=True).stdout
        dec=[]
        for a in ('us-government','china','middle-powers'):
            x=re.search(r'#+ *Decision\**\s*\n+(.*)',open(f'{t}/2-actors/{a}.md').read()); x=x[1] if x else '?'; dec.append('S' if x.strip('* ').startswith('We sign') else 'L' if x.strip('* ').startswith('We leave') else 'c')
        mm=json.load(open(t+'/4-metrics.json')); let={y[0] for y in re.findall(r'^\*\*(\S+)\*\*',o,re.M)}
        bad=[k for k in 'ABCDEFG' if (mm['strength_'+k.lower()]>0)!=(k in let)]
        print('  ',t[-2:],' '.join(re.findall(r'^\*\*(\S+)\*\*',o,re.M)),'| decisions US/CN/MP',''.join(dec),'MISMATCH '+str(bad) if bad else '')
    print('   ratings',{k[-1]:int(v) for k,v in m.items() if k.startswith('strength')})
print('cost',round(tot,3))
