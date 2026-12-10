"""Benchmark A (50 questions): confidence-gate behaviour (Sec. 5.6, Fig. 5),
citation omissions (Sec. 5.3) and the public-question error list (Sec. 6.1, Fig. 7).

    python paper/scripts/analyse_benchmark_a.py eval/results/accuracy/three_model_50/results.json
"""
import json,sys,collections,statistics as st
rows=json.load(open(sys.argv[1]))['answers']
T=lambda v: str(v)=='True'
c=collections.defaultdict(collections.Counter)
for r in rows:
    k=(r['category'],r['retrieval_route']); c[k]['n']+=1; c[k]['recall']+=T(r['retrieval_contains_expected']); c[k]['kg_ok']+=T(r['kg_3b_correct']); c[k]['strict']+=T(r['kg_strict_grounded_correct'])
for k in sorted(c): print(k,dict(c[k]))
conf=[(float(r['retrieval_confidence']),T(r['retrieval_contains_expected']),T(r['kg_3b_correct']),r['category']) for r in rows]
for cat in ['public','kg-private','kg-fact']:
    v=[x[0] for x in conf if x[3]==cat]; print(cat, 'conf mean',round(st.mean(v),3),'min',min(v),'max',max(v))
hit=[x[0] for x in conf if x[1]]; miss=[x[0] for x in conf if not x[1]]
print('conf recall-hit mean',round(st.mean(hit),3),len(hit),'miss mean',round(st.mean(miss),3),len(miss))
# AUROC conf vs recall
pairs=[(h,m) for h in hit for m in miss]; auc=sum(1 if h>m else .5 if h==m else 0 for h,m in pairs)/len(pairs); print('AUROC conf->recall',round(auc,3))
# among route local, recall
loc=[x for x in conf if x[0]>=0.6]; print('local',len(loc),'recall',sum(x[1] for x in loc),'expand',50-len(loc),'recall',sum(x[1] for x in conf if x[0]<0.6))
# failures on public: categorize
for r in rows:
    if r['category']=='public':
        print(r['id'],'raw',T(r['raw_3b_correct']),'kg',T(r['kg_3b_correct']),'rec',T(r['retrieval_contains_expected']),'cit',T(r['kg_citations_valid']),r['retrieval_route'],r['expected'],'|',r['kg_3b_answer'][:110].replace('\n',' '))
# cit validity for correct
print('kg correct & cit invalid',sum(1 for r in rows if T(r['kg_3b_correct']) and not T(r['kg_citations_valid'])))
print('kg correct & recall miss',sum(1 for r in rows if T(r['kg_3b_correct']) and not T(r['retrieval_contains_expected'])))
import re
nocite=sum(1 for r in rows if not re.findall(r"\[F\d+\]",r['kg_3b_answer'])); print('no citation at all',nocite)
bad=sum(1 for r in rows if re.findall(r"\[F\d+\]",r['kg_3b_answer']) and not T(r['kg_citations_valid'])); print('cited but invalid',bad)
lat=[float(r['kg_3b_ms']) for r in rows]; print('kg ms mean',st.mean(lat))
