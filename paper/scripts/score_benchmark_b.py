"""Benchmark B (100 questions): Table 6, Fig. 4 counts, McNemar tests.
Concept-containment accuracy, valid citation, strict grounding and refusals.

    python paper/scripts/score_benchmark_b.py \
        eval/results/accuracy/four_model_100/results.json \
        eval/results/accuracy/four_model_100/test_100.jsonl
"""
import json,re,sys,collections
d=json.load(open(sys.argv[1])); rows=d['answers']
test={}
for l in open(sys.argv[2]):
    r=json.loads(l); test[r['id']]=r
REF="i do not have enough verified evidence to answer"
def toks(s): return re.findall(r"[a-z0-9]+", s.lower())
def strip_cit(s): return re.sub(r"\[F\d+\]","",s)
def contain(exp,ans):
    e=toks(strip_cit(exp)); a=set(toks(ans))
    return bool(e) and all(t in a for t in e)
def nfacts(r):
    ev=test[r['id']]['messages'][1]['content']
    return len(re.findall(r"^\[F\d+\]",ev,re.M))
keys=["raw_3b","raw_3b_kg","fine_tuned_3b_kg","cloud_120b"]
out={}
for k in keys:
    c=collections.Counter(); bykind=collections.defaultdict(collections.Counter)
    for r in rows:
        ans=r[k] or ""; exp=r['expected']; kind=r['kind']
        unans = REF in exp.lower(); refused = REF in ans.lower()
        if unans: ok = refused
        else: ok = (not refused) and contain(exp,ans)
        cits=[int(x) for x in re.findall(r"\[F(\d+)\]",ans)]
        n=nfacts(r)
        valid = bool(cits) and all(1<=x<=n for x in cits)
        # strict: correct and (refusal or valid citation)
        strict = ok and (unans or valid)
        empty = not ans.strip()
        for cc in (c,bykind[kind]):
            cc['n']+=1; cc['correct']+=ok; cc['cited']+=bool(cits); cc['valid_cit']+=valid; cc['strict']+=strict; cc['empty']+=empty
            cc['refused']+=refused; cc['refused_correct']+= (refused and unans); cc['false_ref']+=(refused and not unans)
        r.setdefault('_ok',{})[k]=ok
    out[k]=(c,bykind)
    print(k, dict(c)); 
    for kind,cc in sorted(bykind.items()): print("   ",kind,dict(cc))
# answerable-only valid citation rate
for k in ["raw_3b_kg","fine_tuned_3b_kg"]:
    ans=[r for r in rows if REF not in r['expected'].lower()]
    v=0
    for r in ans:
        cits=[int(x) for x in re.findall(r"\[F(\d+)\]",r[k])]; n=nfacts(r)
        v+= bool(cits) and all(1<=x<=n for x in cits)
    print(k,"valid cit on answerable",v,len(ans))
# mcnemar pairs
from math import comb
def mc(a,b):
    b01=sum(1 for r in rows if r['_ok'][a] and not r['_ok'][b]); b10=sum(1 for r in rows if r['_ok'][b] and not r['_ok'][a])
    n=b01+b10; k=min(b01,b10); p=min(1,2*sum(comb(n,i) for i in range(k+1))/2**n) if n else 1
    return b01,b10,round(p,4)
for a,b in [("raw_3b_kg","raw_3b"),("fine_tuned_3b_kg","raw_3b_kg"),("raw_3b_kg","cloud_120b"),("cloud_120b","raw_3b")]:
    print(a,b,mc(a,b))
print('---cited precision')
for k in ["fine_tuned_3b_kg"]:
    vc=[r for r in rows if re.findall(r"\[F\d+\]",r[k])]
    print(k,'cited',len(vc),'correct among cited',sum(r['_ok'][k] for r in vc))
    unc=[r for r in rows if not re.findall(r"\[F\d+\]",r[k])]
    print('uncited',len(unc),'correct',sum(r['_ok'][k] for r in unc), [ (r['kind'],r[k][:60]) for r in unc if r['kind']!='unanswerable'])
    wrong=[r for r in vc if not r['_ok'][k]]
    for r in wrong[:8]: print('  W',r['kind'],'|exp:',r['expected'][:50],'|got:',r[k][:80])
