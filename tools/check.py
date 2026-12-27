"""Check both recorded runs without downloading models or installing dependencies."""
import hashlib
from app.core import eligible
import json
from app.core import DOCS, ROOT, Lexical, validate
from tools.evaluate import cases, passes, summary

def check(path, data, count):
    report=json.loads((ROOT/path).read_text(encoding='utf8'))
    assert set(report['sha256'])=={data,'app/core.py','docs/corpus.json'}
    for file,digest in report['sha256'].items():
        assert hashlib.sha256((ROOT/file).read_bytes()).hexdigest()==digest
    rows=report['rows']
    assert len(rows)==count
    assert report['metrics']==summary(rows)
    bm=Lexical(DOCS)
    ids={d['id'] for d in DOCS}
    for case,row in zip(cases(data),rows,strict=True):
        assert all(row[k]==v for k,v in case.items())
        assert passes(row)==row['pass']
        scores=bm.scores(row['question'])
        ranking=sorted(range(len(scores)),key=lambda i:-scores[i])
        assert [DOCS[i]['id'] for i in ranking if scores[i]>0][:5]==row['top5']['bm25']
        assert set(row['cited'])<=set(row['top5']['hybrid'])
        assert set(row['refs'])<=ids
        for top in row['top5'].values():
            assert set(top)<=ids and len(top)==len(set(top))<=5
        if row['status']=='answered':
            evidence=[d for d in DOCS if d['id'] in row['top5']['hybrid']]
            pool={d['id']:d['text'] for d in eligible(row['question'],evidence)}
            assert row['answer']=='\n\n'.join(pool[k] for k in row['cited'])
            raw=json.dumps(dict(answer=row['answer'],ids=row['cited']))
            assert validate(raw,evidence,row['question'])['status']=='answered'
    return {r['question'] for r in rows}

def verify():
    for name in ['lab','site']:
        css=(ROOT/'docs'/(name+'.css')).read_text().strip()
        assert css.startswith(':root') and 'use strict' not in css and css.count('{')==css.count('}')
    assert '.workspace{display:grid' in (ROOT/'docs/lab.css').read_text()
    development=check('docs/results.json','eval/cases.tsv',64)
    challenge=check('reports/challenge.json','eval/challenge.tsv',24)
    assert len(development|challenge)==88
    print('Verified 88 distinct questions, scores, BM25 ranks, source IDs and snapshot digests.')

if __name__=='__main__':
    verify()
