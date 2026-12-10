"""Audit of web-expanded facts (Sec. 5.7, Fig. 6). Re-applies the grounding rule
from src/rag_pipeline/agent.py to the stored excerpts and counts source authority.

    python paper/scripts/audit_expansion.py src/rag_pipeline/agent.py \
        data/rag/fact_provenance.jsonl paper/outputs/expansion_audit_sample_50.csv
"""
import json,sys,re,collections,random
from difflib import SequenceMatcher
from urllib.parse import urlparse
src=open(sys.argv[1]).read()
start=src.index('_LOCATION_QUALIFIERS'); 
# pull _WEB_STOPWORDS definition
sw_start=src.index('_WEB_STOPWORDS'); 
ns={'re':re,'SequenceMatcher':SequenceMatcher,'urlparse':urlparse}
exec(src[sw_start:src.index('def rank_web_sources')],ns)
recs=[json.loads(l) for l in open(sys.argv[2]) if l.strip()]
web=[r for r in recs if r['extraction'].get('verification_status')=='web_grounded_unverified']
print('web facts',len(web))
ok=0; maxauth=collections.Counter(); social=0; conf=collections.Counter(); dom=collections.Counter(); queries=set()
SOC=('linkedin.com','instagram.com','youtube.com','facebook.com','twitter.com','x.com','reddit.com','quora.com')
rows=[]
for r in web:
    t=r['triple']; ss=r['provenance']['sources']
    g=[s for s in ss if ns['_token_coverage'](ns['_web_tokens'](t['subject']),ns['_web_tokens'](s.get('title','')+' '+s.get('excerpt','')))>=0.6 and ns['_token_coverage'](ns['_web_tokens'](t['object']),ns['_web_tokens'](s.get('title','')+' '+s.get('excerpt','')))>=0.6]
    ok+=bool(g)
    a=max(ns['_source_authority'](s['url']) for s in ss); maxauth[a]+=1
    hosts=[(urlparse(s['url']).hostname or '').lower() for s in ss]
    allsoc=all(h.endswith(SOC) for h in hosts); social+=allsoc
    conf[r['extraction'].get('confidence')]+=1; dom[t['domain']]+=1; queries.add(r['provenance'].get('query'))
    rows.append((r['fact_id'][:12],t['domain'],t['subject'],t['relation'],t['object'],ss[0]['url'],(ss[0].get('excerpt') or '')[:400].replace('\n',' ')))
print('re-check grounding rule on stored excerpts: pass',ok,'/',len(web))
print('max authority per fact',sorted(maxauth.items())); print('facts whose sources are all social/UGC',social)
print('confidence',conf.most_common()); print('domains',dom.most_common(10)); print('distinct expansion queries',len(queries))
lens=[len(s.get('excerpt') or '') for r in web for s in r['provenance']['sources']]; print('excerpt len mean',sum(lens)/len(lens),'max',max(lens))
random.seed(42); sample=random.sample(rows,min(50,len(rows)))
import csv
with open(sys.argv[3],'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['fact_id','domain','subject','relation','object','first_source_url','first_source_excerpt','label_supported(yes/partial/no)','label_correct(yes/no/unsure)','notes'])
    for x in sample: w.writerow(list(x)+['','',''])
