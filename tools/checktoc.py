#!/usr/bin/env python3
"""Validate a built book's TOC: person names, topicless fragments, numbering gaps."""
import json,sys,re
sys.path.insert(0,'/downloads/tools')
from pipeline import NAME_PAT, VOC_PAT, looks_like_title
b=json.load(open(f'/downloads/work/{sys.argv[1]}/book.json'))
ch=b['chapters']; problems=[]
nums=[c['n'] for c in ch]
if nums!=list(range(1,len(ch)+1)): problems.append(f'numbering gaps: {nums[:5]}...{nums[-3:]}')
for c in ch:
    t=c.get('short') or c['title']
    if NAME_PAT.search(t): problems.append(f'name-like row {c["n"]}: {t[:40]}')
    if not looks_like_title(t): problems.append(f'fragment row {c["n"]}: {t[:40]}')
    if VOC_PAT.match(t): problems.append(f'vocative row {c["n"]}: {t[:40]}')
# near-duplicate titles (same entry repeated) 
from difflib import SequenceMatcher
seen={}
import re as _re
for c in ch:
    t=(c.get('short') or c['title']).strip()
    tn=_re.sub(r'\s*\([\u0660-\u0669\d]+\)\s*$','',t)
    for k in list(seen):
        kn=_re.sub(r'\s*\([\u0660-\u0669\d]+\)\s*$','',k)
        pm=lambda x:_re.findall(r'\(([\u0660-\u0669\d]+)\)\s*$',x)
        if pm(t) and pm(k) and pm(t)!=pm(k): continue
        if tn==kn or (len(tn)>8 and SequenceMatcher(None,kn,tn).ratio()>0.96):
            problems.append(f'duplicate row {c["n"]}: {t[:36]} ~ {k[:36]}'); break
    seen[t]=c['n']
print(json.dumps({'id':b['id'],'chapters':len(ch),'problems':problems[:12],'ok':not problems},ensure_ascii=False))
