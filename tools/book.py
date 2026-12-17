import json,re,difflib,unicodedata,sys
Q='/downloads/quran/'
verses={}
for line in open(Q+'tanzil-uthmani.txt',encoding='utf-8'):
    p=line.rstrip('\n').split('|')
    if len(p)==3: verses[(int(p[0]),int(p[1]))]=p[2]
names={}
for tag in re.findall(r'<sura [^>]*>', open(Q+'quran-data.xml',encoding='utf-8').read()):
    i=re.search(r'index="(\d+)"',tag); n=re.search(r'name="([^"]+)"',tag)
    if i and n: names[int(i.group(1))]=n.group(1)
D='\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669'
def ai2int(s): return int(''.join(str(D.index(c)) if c in D else c for c in s))
HAR=set('\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670\u0640\u0671\u06d6\u06d7\u06d8\u06d9\u06da\u06db\u06dc\u06dd\u06de\u06df\u06e0\u06e1\u06e2\u06e3\u06e4\u06e5\u06e6\u06e7\u06e8\u06e9\u06ea\u06eb\u06ec\u06ed\u0653\u0654\u0655')
def norm(s):
    s=unicodedata.normalize('NFKC',s)
    s=''.join(c for c in s if c not in HAR)
    for a,b in [('أ','ا'),('إ','ا'),('آ','ا'),('ٱ','ا'),('ى','ي'),('ة','ه'),('ؤ','و'),('ئ','ي'),('ء','')]: s=s.replace(a,b)
    s=re.sub(r'[^\u0621-\u064a\s]',' ',s)
    return re.sub(r'\s+',' ',s).strip()
def normname(s): return norm(re.sub(r'سورة','',s)).replace(' ','')
NAMEIDX={}
for i,n in names.items(): NAMEIDX[normname(n)]=i; NAMEIDX[normname(n).replace('ال','',1)]=i
def find_sura(nm):
    k=normname(nm)
    if k in NAMEIDX: return NAMEIDX[k]
    k2=k.replace('ال','',1)
    if k2 in NAMEIDX: return NAMEIDX[k2]
    best,bs=None,0
    for nk,i in NAMEIDX.items():
        r=difflib.SequenceMatcher(None,k,nk).ratio()
        if r>bs: bs,best=r,i
    return best if bs>=0.8 else None
def build_canon(s,a1,a2):
    words=[]
    for a in range(a1,a2+1):
        v=verses.get((s,a))
        if v: words+=v.split()
    if not words: return None
    ns=' '.join(norm(w) for w in words)
    widx=[]
    for i,w in enumerate(words): widx += [i]*(len(norm(w))+1)
    return words,ns,widx[:len(ns)]
REF=re.compile(r'\[\s*([^\]:\n]{2,30}?)\s*:\s*([\u0660-\u0669\d]{1,3})(?:\s*[-–]\s*([\u0660-\u0669\d]{1,3}))?\s*\]')
pages=json.load(open('/downloads/build/pages_all.json'))
THRESH=0.82
stats={'spans':0,'matched':0,'flagged':0,'surat_resolved':0}
flags=[]
for r in pages:
    t=r['text']; out=[]; last=0
    for m in re.finditer(r'﴿(.{5,700}?)﴾', t, re.S):
        stats['spans']+=1
        span=m.group(1); rm=REF.search(t[m.end():m.end()+60])
        done=False
        if rm:
            s=find_sura(rm.group(1))
            if s:
                stats['surat_resolved']+=1
                a1=ai2int(rm.group(2)); a2=ai2int(rm.group(3)) if rm.group(3) else a1
                cb=build_canon(s,a1,a2)
                if cb:
                    words,ns,widx=cb; nsp=norm(span)
                    sm=difflib.SequenceMatcher(None,nsp,ns,autojunk=False)
                    bl=[b for b in sm.get_matching_blocks() if b.size>0]
                    cov=sum(b.size for b in bl)/max(1,len(nsp))
                    if cov>=THRESH:
                        c0=bl[0].b; c1=bl[-1].b+bl[-1].size
                        i0=widx[min(c0,len(widx)-1)]; i1=widx[min(max(c1-1,0),len(widx)-1)]
                        canon=' '.join(words[i0:i1+1])
                        out.append(t[last:m.start()]+'﴿'+canon+'﴾'); last=m.end()
                        stats['matched']+=1; done=True
                    else:
                        flags.append({'page':r['abs_page'],'ref':rm.group(0),'cov':round(cov,3),'sura':s,'aya':f'{a1}-{a2}','ocr':span[:160]})
        if not done:
            stats['flagged']+=1
            if not flags or flags[-1]['page']!=r['abs_page'] or flags[-1]['ocr']!=span[:160]:
                flags.append({'page':r['abs_page'],'ref':(rm.group(0) if rm else None),'cov':None,'sura':None,'aya':None,'ocr':span[:160]})
    out.append(t[last:]); r['text']=''.join(out)
print(json.dumps(stats,ensure_ascii=False))
json.dump({'stats':stats,'flags':flags}, open('/downloads/build/verse_report.json','w'), ensure_ascii=False, indent=1)
json.dump(pages, open('/downloads/build/pages_fixed.json','w'), ensure_ascii=False)
