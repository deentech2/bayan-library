import json,re,difflib,unicodedata
Q='/downloads/quran/'
# --- canonical text
verses={}
for line in open(Q+'tanzil-uthmani.txt',encoding='utf-8'):
    p=line.rstrip('\n').split('|')
    if len(p)==3: verses[(int(p[0]),int(p[1]))]=p[2]
# --- sura names
names={}
for tag in re.findall(r'<sura [^>]*>', open(Q+'quran-data.xml',encoding='utf-8').read()):
    idx=re.search(r'index="(\d+)"',tag); nm=re.search(r'name="([^"]+)"',tag)
    if idx and nm: names[int(idx.group(1))]=nm.group(1)
D='\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669'
def ai2int(s): return int(''.join(str(D.index(c)) if c in D else c for c in s))
HAR=set('\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670\u0640\u0671\u06d6\u06d7\u06d8\u06d9\u06da\u06db\u06dc\u06dd\u06de\u06df\u06e0\u06e1\u06e2\u06e3\u06e4\u06e5\u06e6\u06e7\u06e8\u06e9\u06ea\u06eb\u06ec\u06ed\u0653\u0654\u0655')
def norm(s):
    s=unicodedata.normalize('NFKC',s)
    s=''.join(c for c in s if c not in HAR)
    for a,b in [('أ','ا'),('إ','ا'),('آ','ا'),('ٱ','ا'),('ى','ي'),('ة','ه'),('ؤ','و'),('ئ','ي'),('ء','')]:
        s=s.replace(a,b)
    s=re.sub(r'[^\u0621-\u064a\s]',' ',s)
    return re.sub(r'\s+',' ',s).strip()
def normname(s):
    s=re.sub(r'سورة|سُورَة','',s)
    return norm(s).replace(' ','')
NAMEIDX={}
for i,n in names.items():
    NAMEIDX[normname(n)]=i
    NAMEIDX[normname(n).replace('ال','',1)]=i
def find_sura(nm):
    k=normname(nm)
    if k in NAMEIDX: return NAMEIDX[k]
    k2=k.replace('ال','',1)
    if k2 in NAMEIDX: return NAMEIDX[k2]
    best=None;bs=0
    for nk,i in NAMEIDX.items():
        r=difflib.SequenceMatcher(None,k,nk).ratio()
        if r>bs: bs,best=r,i
    return best if bs>=0.8 else None
pages=json.load(open('/downloads/build/pages_all.json'))
REF=re.compile(r'\[\s*([^\]:\n]{2,30}?)\s*:\s*([\u0660-\u0669\d]{1,3})(?:\s*[-–]\s*([\u0660-\u0669\d]{1,3}))?\s*\]')
stats={'spans':0,'matched':0,'flagged':0,'replaced_chars':0}
flags=[]; report=[]
for r in pages:
    t=r['text']; out=[]; last=0
    for m in re.finditer(r'﴿(.{5,600}?)﴾', t, re.S):
        stats['spans']+=1
        span=m.group(1)
        tail=t[m.end():m.end()+60]
        rm=REF.search(tail)
        best=None; bestscore=0; sura=aya=None
        if rm:
            s=find_sura(rm.group(1))
            if s:
                a1=ai2int(rm.group(2)); a2=ai2int(rm.group(3)) if rm.group(3) else a1
                cands=[(s,a) for a in range(max(1,a1-1), min(300,a2+2))]
                ns=norm(span)
                for c in cands:
                    v=verses.get(c)
                    if not v: continue
                    sc=difflib.SequenceMatcher(None,ns,norm(v)).ratio()
                    if sc>bestscore: bestscore,best,=(sc,c)
                if best and bestscore>=0.75:
                    a1c,a2c=a1,a2
                    canon=' '.join(verses[(s,a)] for a in range(a1c,a2c+1) if (s,a) in verses)
                    if canon:
                        out.append(t[last:m.start()]+'﴿'+canon+'﴾')
                        last=m.end(); stats['matched']+=1; stats['replaced_chars']+=len(canon)
                        report.append({'page':r['abs_page'],'sura':s,'aya':f"{a1}-{a2}",'score':round(bestscore,3),'status':'matched'})
                        continue
        stats['flagged']+=1
        flags.append({'page':r['abs_page'],'text':span[:120],'ref':(rm.group(0) if rm else None),'score':round(bestscore,3)})
        report.append({'page':r['abs_page'],'sura':sura,'aya':None,'score':round(bestscore,3),'status':'flagged'})
    out.append(t[last:])
    r['text_orig']=t
    r['text']=''.join(out)
print(json.dumps(stats,ensure_ascii=False))
json.dump(pages, open('/downloads/build/pages_fixed.json','w'), ensure_ascii=False)
json.dump({'stats':stats,'flags':flags}, open('/downloads/build/verse_report.json','w'), ensure_ascii=False, indent=1)
sc=sorted([x['score'] for x in report if x['status']=='matched'])
print('matched score min/median:', sc[0] if sc else None, sc[len(sc)//2] if sc else None)
for f in flags[:12]: print('FLAG p%s score=%s ref=%s | %s'%(f['page'],f['score'],f['ref'],f['text'][:70]))
