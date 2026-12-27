"""Reproduce one sequential, end-to-end run on the fixed question set."""
import re
import csv
import hashlib
import json
import math
import statistics
import time
import unicodedata
from app.core import ROOT, DOCS, Index, generate, validate

def cases(path="eval/cases.tsv"):
    with (ROOT/path).open(encoding='utf8') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            yield {**row,'refs':row['refs'].split(),'anchors':row['anchors'].split('|') if row['anchors'] else []}

def normalize(s):
    return ' '.join(unicodedata.normalize('NFC',s).casefold().replace('−','-').split())

def passes(row):
    if not row['refs']:
        return row['status']=='insufficient'
    return (row['status']=='answered' and set(row['refs'])==set(row['cited'])
            and all(re.search(r'(?<!\w)'+re.escape(normalize(x))+r'(?!\w)',normalize(row['answer'])) for x in row['anchors']))

def summary(rows):
    yes=[r for r in rows if r['refs']]
    no=[r for r in rows if not r['refs']]
    results={}
    for mode in ('bm25','e5','hybrid'):
        ranks=[]
        for row in yes:
            ranking=row['top5'][mode]
            ranks.append([ranking.index(x)+1 if x in ranking else 0 for x in row['refs']])
        first=[min(filter(bool,a),default=0) for a in ranks]
        results[mode]=dict(hit1=first.count(1), hit5=sum(bool(x) for x in first),
                           all5=sum(all(a) for a in ranks),
                           mrr5=round(statistics.mean(1/x if x else 0 for x in first),4))
    times=sorted(r['ms'] for r in rows)
    return dict(retrieval=results, positive=len(yes),negative=len(no),
                answered=sum(r['status']=='answered' for r in yes),
                joint=sum(map(passes,yes)),refused=sum(map(passes,no)),
                blocked=sum(r['status']=='unverified' for r in no),
                median_ms=statistics.median(times),p95_ms=times[math.ceil(.95*len(times))-1])

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--challenge',action='store_true')
    challenge=parser.parse_args().challenge
    path='eval/challenge.tsv' if challenge else 'eval/cases.tsv'
    output='reports/challenge.json' if challenge else 'docs/results.json'
    index=Index()
    rows=[]
    for i,case in enumerate(cases(path),1):
        q=case['question']
        start=time.perf_counter()
        ranks=index.ranks(q)[0]
        evidence=[DOCS[j] for j in ranks['hybrid'][:5]]
        result=validate(generate(q,evidence),evidence,q)
        row={**case,'answer':result['answer'],'status':result['status'],
             'ms':round((time.perf_counter()-start)*1000),
             'cited':[d['id'] for d in result['sources']],
             'top5':{k:[DOCS[j]['id'] for j in v[:5]] for k,v in ranks.items()}}
        row['pass']=passes(row)
        print(i,row['pass'],row['ms'],row['answer'],flush=True)
        rows.append(row)
    files=[path,'docs/corpus.json','app/core.py']
    hashes={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files}
    report=dict(sha256=hashes,metrics=summary(rows),rows=rows)
    print(report['metrics'])
    (ROOT/output).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
