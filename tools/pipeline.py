#!/usr/bin/env python3
"""Per-book pipeline: fetch -> render -> OCR -> verse fix -> chapters -> book.json.
Resumable: every stage writes a marker in work/<id>/state.json and is skipped next run."""
import json,os,re,subprocess,sys,csv,urllib.request,html,unicodedata
ROOT='/downloads'; VENV=ROOT+'/wq-venv/bin/waraqa'
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122 Safari/537.36'}
D='\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669'
def ai2int(s): return int(''.join(str(D.index(c)) if c in D else c for c in s))
def state(d):
    p=d+'/state.json'
    return json.load(open(p)) if os.path.exists(p) else {}
def save_state(d,s): json.dump(s,open(d+'/state.json','w'),ensure_ascii=False,indent=1)
def run(cmd,**kw): return subprocess.run(cmd,capture_output=True,text=True,**kw)
# ---------- stage 1: fetch
def fetch(d,url):
    p=d+'/src.pdf'
    if os.path.exists(p) and os.path.getsize(p)>50000: return p
    data=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=120).read()
    open(p,'wb').write(data); return p
# ---------- stage 2: render
def render(d,pdf,pages,dpi=300):
    out=d+'/pages'
    os.makedirs(out,exist_ok=True)
    have=len([f for f in os.listdir(out) if f.endswith('.png')])
    if have>=pages: return out
    for start in range(1,pages+1,40):
        end=min(pages,start+39)
        run(['pdftoppm','-r',str(dpi),'-gray','-png','-f',str(start),'-l',str(end),pdf,out+'/p'])
    return out
# ---------- stage 3: ocr (chunks of 25, resumable)
def ocr(d,pages):
    od=d+'/ocr'; os.makedirs(od,exist_ok=True)
    files=sorted(f for f in os.listdir(d+'/pages') if f.endswith('.png'))
    CH=25
    for start in range(0,len(files),CH):
        chunk=files[start:start+CH]
        marker=od+f'/chunk_{start:04d}.jsonl'
        if os.path.exists(marker) and os.path.getsize(marker)>0: continue
        cmd=[VENV]+[d+'/pages/'+f for f in chunk]+['--page','-o',od+f'/o_{start:04d}']
        r=run(cmd,timeout=600)
        src=od+f'/o_{start:04d}/book.jsonl'
        if os.path.exists(src): os.replace(src,marker)
        else: raise RuntimeError('ocr failed chunk %d: %s'%(start,r.stderr[-300:]))
    return od
def merge(d):
    od=d+'/ocr'
    chunks=sorted(f for f in os.listdir(od) if f.startswith('chunk_') and f.endswith('.jsonl'))
    pages=[]
    for c in chunks:
        for line in open(od+'/'+c):
            r=json.loads(line); pages.append(r)
    for i,r in enumerate(pages,1): r['abs_page']=i; r['page']=i
    json.dump(pages,open(d+'/pages_all.json','w'),ensure_ascii=False)
    return pages
# ---------- stage 4: verse correction
def verses(d,pages):
    Q=ROOT+'/quran/'
    V={}
    for line in open(Q+'tanzil-uthmani.txt',encoding='utf-8'):
        p=line.rstrip('\n').split('|')
        if len(p)==3: V[(int(p[0]),int(p[1]))]=p[2]
    names={}
    for tag in re.findall(r'<sura [^>]*>',open(Q+'quran-data.xml',encoding='utf-8').read()):
        i=re.search(r'index="(\d+)"',tag); n=re.search(r'name="([^"]+)"',tag)
        if i and n: names[int(i.group(1))]=n.group(1)
    HAR=set('\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670\u0640\u0671\u06d6\u06d7\u06d8\u06d9\u06da\u06db\u06dc\u06dd\u06de\u06df\u06e0\u06e1\u06e2\u06e3\u06e4\u06e5\u06e6\u06e7\u06e8\u06e9\u06ea\u06eb\u06ec\u06ed\u0653\u0654\u0655')
    def norm(s):
        s=unicodedata.normalize('NFKC',s)
        s=re.sub(r'\(\s*[\u0660-\u0669\d]{1,3}\s*\)',' ',s)
        s=''.join(c for c in s if c not in HAR)
        for a,b in [('أ','ا'),('إ','ا'),('آ','ا'),('ٱ','ا'),('ى','ي'),('ة','ه'),('ؤ','و'),('ئ','ي'),('ء','')]: s=s.replace(a,b)
        s=re.sub(r'[^\u0621-\u064a\s]',' ',s); return re.sub(r'\s+',' ',s).strip()
    def nn(s): return norm(re.sub(r'سورة','',s)).replace(' ','')
    NIDX={}
    for i,n in names.items(): NIDX[nn(n)]=i; NIDX[nn(n).replace('ال','',1)]=i
    import difflib
    def fs(nm):
        k=nn(nm)
        if k in NIDX: return NIDX[k]
        k2=k.replace('ال','',1)
        if k2 in NIDX: return NIDX[k2]
        best,bs=None,0
        for nk,i in NIDX.items():
            r=difflib.SequenceMatcher(None,k,nk).ratio()
            if r>bs: bs,best=r,i
        return best if bs>=0.8 else None
    REF=re.compile(r'[\[\(]\s*([^\]:\n\(\)\[\]]{2,30}?)\s*:\s*([\u0660-\u0669\d]{1,3})(?:\s*[-–]\s*([\u0660-\u0669\d]{1,3}))?\s*[\]\)]')
    # global normalised verse index for content search
    ALL={k:norm(v) for k,v in V.items()}
    def best_in(cands,nsp):
        best=None;bc=0
        for k in cands:
            ns=ALL.get(k)
            if not ns: continue
            sm=difflib.SequenceMatcher(None,nsp,ns,autojunk=False)
            bl=[b for b in sm.get_matching_blocks() if b.size>0]
            cov=sum(b.size for b in bl)/max(1,len(nsp))
            if cov>bc: bc=cov; best=k
        return best,bc
    def global_search(nsp):
        w=nsp.split()
        for n in (3,2):
            probes=[' '.join(w[i:i+n]) for i in range(0,max(1,len(w)-n+1))]
            probes=[x for x in probes if len(x)>=7]
            cands=set()
            for k,ns in ALL.items():
                for pr in probes:
                    if pr and pr in ns: cands.add(k); break
            if cands: return best_in(cands,nsp)
        return None,0
    stats={'spans':0,'matched':0,'flagged':0,'ref_mismatch':0}; flags=[]
    for r in pages:
        t=r['text']; out=[]; last=0
        for m in re.finditer(r'﴿(.{5,700}?)﴾',t,re.S):
            stats['spans']+=1; span=m.group(1); rm=REF.search(t[m.end():m.end()+60]); done=False
            nsp=norm(span); hit=None; cov=0; cited=None
            if rm:
                s=fs(rm.group(1))
                if s:
                    a1=ai2int(rm.group(2)); a2=ai2int(rm.group(3)) if rm.group(3) else a1
                    cited=(s,a1,a2)
                    hit,cov=best_in([(s,a) for a in range(max(1,a1-2),min(300,a2+3))],nsp)
                    if cov<0.82:
                        h2,c2=best_in([(s,a) for a in range(1,287) if (s,a) in V],nsp)
                        if c2>cov: hit,cov=h2,c2
            if cov<0.82:
                h3,c3=global_search(nsp)
                if c3>cov: hit,cov=h3,c3
            if hit and cov>=0.82:
                v=V[hit]
                out.append(t[last:m.start()]+'﴿'+v+'﴾'); last=m.end(); done=True
                stats['matched']+=1
                if cited and hit[0]!=cited[0] or (cited and not (cited[1]<=hit[1]<=cited[2])):
                    stats['ref_mismatch']+=1
                    flags.append({'page':r['abs_page'],'ref':(rm.group(0) if rm else None),'cov':round(cov,3),
                                  'matched':f'{hit[0]}:{hit[1]}','ocr':span[:120],'kind':'reference-mismatch'})
            if not done:
                stats['flagged']+=1
                flags.append({'page':r['abs_page'],'ref':(rm.group(0) if rm else None),'cov':round(cov,3),'ocr':span[:160],'kind':'unmatched'})
        out.append(t[last:]); r['text']=''.join(out)
    json.dump({'stats':stats,'flags':flags},open(d+'/verse_report.json','w'),ensure_ascii=False,indent=1)
    return stats
print('pipeline module ok')
# ---------- stage 5: chapters
def norm_stream(pages):
    HAR=set('\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670\u0640\u06d6\u06d7\u06d8\u06d9\u06da\u06db\u06dc\u06dd\u06de\u06df\u06e0\u06e1\u06e2\u06e3\u06e4\u06e5\u06e6\u06e7\u06e8\u06e9\u06ea\u06eb\u06ec\u06ed')
    def norm(s):
        s=''.join(c for c in s if c not in HAR)
        for a,b in [('أ','ا'),('إ','ا'),('آ','ا'),('ٱ','ا'),('ى','ي'),('ة','ه'),('ؤ','و'),('ئ','ي')]: s=s.replace(a,b)
        s=re.sub(r'[^\u0621-\u064a\s]',' ',s); return re.sub(r'\s+',' ',s).strip()
    stream=[]
    for r in pages:
        for i,ln in enumerate(r['text'].split('\n')):
            stream.append((r['abs_page'],i,ln.strip()))
    offs=[];pos=0
    for x in stream:
        n=norm(x[2]); offs.append((pos,pos+len(n),x[0])); pos+=len(n)+1
    full=' '.join(norm(x[2]) for x in stream)
    return stream,offs,full,norm
def find_line(offs,full,norm,phrase,cursor=0):
    p=norm(phrase)
    for cut in (99,8,6,4):
        q=' '.join(p.split()[:cut]) if cut<99 else p
        if len(q.split())<2 and cut==4: continue
        idx=full.find(q,cursor)
        if idx>=0:
            for i,(a,b,pg) in enumerate(offs):
                if a<=idx<b: return i
    return None
IDX_LINE=re.compile(r'^\s*(.{3,90}?)\s*[.·…]{2,}\s*[\u0660-\u0669\d]{1,3}\s*$')
NUM_LINE=re.compile(r'^\s*([\u0660-\u0669\d]{1,3})\s*[-–.)]\s*(.{4,90})$')
def printed_index(pages):
    """Printed contents: a page with the word فهرس, or any page with 5+ dot-leader entries."""
    entries=[]
    for r in pages:
        t=r['text']
        lines=[ln.strip() for ln in t.split('\n')]
        got=[IDX_LINE.match(l).group(1).strip() for l in lines if IDX_LINE.match(l)]
        if not got: continue
        if re.search(r'فهرس|المحتويات|الموضوعات',t) or len(got)>=5:
            for g in got:
                g=re.sub(r'^[\[\]\s]*[\u0660-\u0669\d]{0,3}[\s\]\.-]*','',g).strip()
                if 3<=len(g)<=90 and not re.fullmatch(r'[\u0660-\u0669\d\s.]+',g): entries.append(g)
    return entries
def numbered(pages):
    """Numbered section starts: must open a page, or be followed by a long paragraph."""
    out=[];nxt=1
    for r in pages:
        lines=[l.strip() for l in r['text'].split('\n') if l.strip()]
        for i,ln in enumerate(lines):
            m=NUM_LINE.match(ln)
            if not m: continue
            n=ai2int(m.group(1))
            if n not in (nxt,nxt+1): continue
            rest=m.group(2).strip()
            at_top = i<=2
            long_next = (i+1<len(lines) and len(lines[i+1].split())>=8)
            if len(rest.split())>=1 and (at_top or long_next):
                out.append((n,rest)); nxt=n+1
    return out
def top_titles(pages):
    """Short standalone line at the top of a page that starts a new section.
    Rejects lines that continue the previous page's paragraph."""
    out=[]
    for pi,r in enumerate(pages):
        lines=[l.strip() for l in r['text'].split('\n') if l.strip()]
        if len(lines)<3: continue
        # previous page must have ended a sentence, else this is a continuation
        prev_end=''
        if pi>0:
            pl=[l.strip() for l in pages[pi-1]['text'].split('\n') if l.strip()]
            prev_end=pl[-1] if pl else ''
        continues = bool(prev_end) and not re.search(r'[.؟!:﴾\]]\s*$',prev_end)
        tagged={re.sub(r'\s+',' ',h).strip() for h in (r['parts'].get('headings') or [])}
        for i in (0,):
            if i>=len(lines): break
            cand=re.sub(r'\s+',' ',lines[i])
            if not (6<=len(cand)<=58): continue
            if cand.startswith(('﴿','[')) or re.match(r'^[\u0660-\u0669\d]',cand): continue
            if re.search(r'[.؟!،]\s*$',cand): continue
            nxt=lines[i+1] if i+1<len(lines) else ''
            if len(nxt.split())<7: continue
            if continues and cand not in tagged: break
            out.append(cand); break
    return out
def inline_questions(pages):
    """Question headings that sit at the start of a paragraph rather than on their own line.
    Either 'سؤال؟ body...' on one line, or a short question line followed by body."""
    out=[]
    for r in pages:
        lines=[l.strip() for l in r['text'].split('\n') if l.strip()]
        for i,ln in enumerate(lines):
            if '؟' not in ln: continue
            head,rest=ln.split('؟',1)
            hw=head.split()
            if not (2<=len(hw)<=14): continue
            if head.startswith(('﴿','[')) or re.match(r'^[\u0660-\u0669\d]',head): continue
            if NAME_PAT.search(head): continue
            tail=rest.strip()
            if len(tail)>=20:
                out.append(re.sub(r'\s+',' ',head.strip()+'؟'))
            elif not tail and i+1<len(lines) and len(lines[i+1].split())>=8:
                out.append(re.sub(r'\s+',' ',head.strip()+'؟'))
    return out
def headings(pages):
    """Only headings that open a page (top 4 lines) and look like titles."""
    out=[]
    for r in pages:
        lines=[l.strip() for l in r['text'].split('\n') if l.strip()]
        for h in (r['parts'].get('headings') or []):
            h=re.sub(r'\s+',' ',h).strip()
            if not (12<=len(h)<=90): continue
            if re.fullmatch(r'[\u0660-\u0669\d\s.]+',h): continue
            if h.startswith('[') or h.startswith('﴿') or re.match(r'^[\u0660-\u0669\d]',h): continue
            idx=next((i for i,l in enumerate(lines) if h[:18] in l or l[:18] in h),None)
            if idx is None or idx>3: continue
            out.append(h)
    return out
def short_title(t,maxw=10):
    t=re.sub(r'^[\u0660-\u0669\d]{1,3}\s*[-–.)]?\s*','',t).strip()
    t=re.sub(r'\s*[;؛:،,]+\s*$','',t).strip()
    t=re.sub(r'^[-–—•.\s]+','',t).strip()
    if Q_OPEN.match(t) and ':' in t:
        q=t.split(':',1)[1].strip()
        if '؟' in q: q=q.split('؟')[0].strip()+'؟'
        if len(q)>=8: return re.sub(r'\s+',' ',q)
    if '؟' in t and len(t)<=140:
        # keep every question in the row, through the last ؟
        head=t[:t.rfind('؟')]
        return re.sub(r'\s+',' ',head.strip()+'؟')
    if Q_OPEN.match(t):
        # question row: keep the question itself, drop the "س/ إذا قيل لك:" scaffolding
        if ':' in t:
            q=t.split(':',1)[1].strip()
            if '؟' in q: q=q.split('؟')[0].strip()+'؟'
            if len(q)>=8: return q
        if '؟' in t:
            q=t.split('؟')[0]
            for scaf in ('إذا قيل لك','فإذا قيل لك','سؤال','السؤال'):
                q=q.replace(scaf,'')
            q=q.strip(' :/،')+'؟'
            if len(q)>=8: return q
    if t.endswith(':'):
        return re.sub(r'\s+',' ',t.rstrip(':').strip())
    m=re.match(r'^(.{10,90}?)[:،]',t)
    if m: return m.group(1).strip()
    for sep in [' فهو ',' بل ',' وهي ',' وهو ',' حتى ',' لأن ',' كذا ']:
        i=t.find(sep)
        if 14<i<60: return t[:i].strip()
    w=t.split()
    return ' '.join(w[:maxw]) if len(w)>maxw else t
def _map_starts(entries,offs,full,norm):
    starts=[];cursor=0
    for n,title in entries:
        li=find_line(offs,full,norm,title,cursor)
        if li is None: continue
        starts.append((n,title,li)); cursor=offs[li][1]+1
    return starts
VOC_PAT=re.compile(r'^\s*(أيها|أيتها|يا\s|يا أيها|يا أيتها|أخي\s|أختي\s|أخي الكريم|أختي الكريمة)')
NAME_PAT=re.compile(r'(\bبن\b|\bابن\b|الدكتور|الأستاذ|تأليف|إعداد|جمعية|دار الإسلام|حقوق|الطبعة|ISBN|ردمك|الناشر)')
BAD_START=set('يكون يكونُ وهي وهو ثم وقد وإذا فإذا قال وقال أما لكن بل حيث بينما'.split())
def looks_like_title(t):
    t=t.strip()
    if not (4<=len(t)<=90): return False
    w=t.split()
    if not (1<=len(w)<=16): return False
    if len(w)>12 and not t.strip().endswith('؟'): return False
    if len(w)==1 and (len(t)<4 or t.endswith(':')): return False
    if NAME_PAT.search(t): return False
    if VOC_PAT.match(t): return False
    if w[0] in BAD_START: return False
    if re.search(r'[﴿﴾\[\]]',t): return False
    if re.search(r'\([^)]*[\u0621-\u064a][^)]*\)',t): return False
    if re.search(r'\bسورة\b',t): return False
    if re.fullmatch(r'[\u0660-\u0669\d\s.:\-]+',t): return False
    if len(w)==1 and t.endswith(':'): return False
    if t.count('،')>=3: return False
    if t.endswith('.'): return False                      # a sentence, not a heading
    if len(w)>=2 and re.search(r'[ِ]$',w[0]) and not t.endswith('؟'): return False  # genitive start = continuation
    if re.match(r'^الخطوة\s',t): return False
    return True
Q_OPEN=re.compile(r'^\s*(س\s*/|س\s|سؤال|السؤال)')
def refine_question(stream,li,title,maxlines=4):
    """If a row opens a question, take the question text up to ؟ (may span lines)."""
    if '؟' in title: return title
    if not Q_OPEN.match(title): return title
    parts=[title]
    for k in range(1,maxlines):
        if li+k>=len(stream): break
        parts.append(stream[li+k][2])
        joined=' '.join(parts)
        if '؟' in joined:
            q=joined.split('؟')[0].strip()+'؟'
            return re.sub(r'\s+',' ',q)
    return None
STOP_END=set('على في من عن إلى الي مع أو ثم أن التي الذي الذين ما لا نحو حول دون قبل بعد'.split())
def join_wrapped(stream,li,title,maxextra=1):
    """A heading that ends on a word which cannot end a phrase (preposition, conjunction,
    relative pronoun) has been wrapped by OCR: take the next line. Nothing else joins."""
    if re.search(r'[.؟!:؛;﴾]\s*$',title): return title
    w=title.split()
    if not w: return title
    last=re.sub(r'[\u064b-\u0652]','',w[-1]).strip('.,:;')
    strong = last in STOP_END
    if not strong:
        # a very short next line that ends the phrase is the rest of a wrapped heading
        if li+1>=len(stream): return title
        nxt=stream[li+1][2].strip()
        if not re.search(r'[\u0621-\u064a]',nxt): return title   # punctuation-only line
        nw=nxt.split()
        if not (1<=len(nw)<=4) or not re.search(r'[.:؟!]\s*$',nxt): return title
        bare={re.sub(r'[\u064b-\u0652]','',x).strip('.,:;') for x in w}
        if any(re.sub(r'[\u064b-\u0652]','',x).strip('.,:;') in bare for x in nw): return title
    out=title
    for k in range(1,maxextra+1):
        if li+k>=len(stream): break
        nxt=stream[li+k][2].strip()
        if not nxt: continue
        out=(out+' '+nxt).strip()
        if re.search(r'[.؟!:؛;﴾]\s*$',out): break
        if len(out)>110: break
    return re.sub(r'\s+',' ',out)
def _filter_starts(starts):
    keep=[]
    for i,(n,t,li) in enumerate(starts):
        if i==0 or li-keep[-1][2]>=3: keep.append((n,t,li))
    return keep
def _plausible(starts,total_lines):
    if len(starts)<3 or len(starts)>120: return False
    gaps=[starts[i+1][2]-starts[i][2] for i in range(len(starts)-1)]
    if not gaps: return False
    if max(gaps)/max(1,total_lines)>0.45: return False
    return sum(1 for g in gaps if g>=3)>=len(gaps)*0.6
def _promote_internal(starts,stream,pages,offs,full,norm,min_lines=40):
    """A long chapter can still carry headings the OCR tagged. Promote them to chapters."""
    if not starts: return starts
    known={re.sub(r'\s+',' ',t).strip()[:18] for _,t,_ in starts}
    extra=[]
    for k,(n,t,li) in enumerate(starts):
        end=starts[k+1][2] if k+1<len(starts) else len(stream)
        if end-li<min_lines: continue
        pgs=sorted({stream[j][0] for j in range(li,end)})
        for pg in pgs[1:]:
            if not (1<=pg<=len(pages)): continue
            lines=[l.strip() for l in pages[pg-1]['text'].split('\n') if l.strip()]
            for h in (pages[pg-1].get('parts',{}).get('headings') or []):
                h=re.sub(r'\s+',' ',h).strip()
                key=h[:18]
                if key in known or len(h)<8 or len(h.split())>12: continue
                if not looks_like_title(h): continue
                if not any(re.sub(r'\s+',' ',l).strip()[:18]==h[:18] for l in lines): continue  # a line of its own
                j=find_line(offs,full,norm,h,li)
                if j is not None and li+2<j<end-2:
                    extra.append((0,h,j)); known.add(key)
    if not extra: return starts
    allst=sorted(starts+extra,key=lambda x:x[2])
    return [(i+1,t,li) for i,(_,t,li) in enumerate(allst)]
def build_chapters(d,pages):
    stream,offs,full,norm=norm_stream(pages)
    total=len(stream)
    cands=[]
    pe=printed_index(pages)
    if len(pe)>=3: cands.append(('printed-index',[(i+1,t) for i,t in enumerate(pe)]))
    tt=top_titles(pages)
    if len(tt)>=3: cands.append(('page-top-titles',[(i+1,t) for i,t in enumerate(tt)]))
    hs=headings(pages)
    if len(hs)>=3: cands.append(('ocr-headings',[(i+1,t) for i,t in enumerate(hs)]))
    # inline_questions() is not yet trusted: on 22267 it produced 21 candidates,
    # many of them mid-paragraph question fragments. Keep it out of the running
    # until it can tell a paragraph start from an OCR line break.
    ne=numbered(pages)
    if len(ne)>=3: cands.append(('numbered-headings',ne))
    best=None
    for src,entries in cands:
        entries=[(n,t) for n,t in entries if looks_like_title(t)]
        starts=_filter_starts(_map_starts(entries,offs,full,norm))
        starts=[(n,join_wrapped(stream,li,t),li) for n,t,li in starts]
        # front matter is dropped in make_book (thin leading chapter on an early page);
        # do not drop every early-page start here, it removed real opening sections
        joined=[]
        for n,t,li in starts:
            if t.endswith('؟') and li>0:
                prev=stream[li-1][2]
                if Q_OPEN.match(prev) and '؟' not in prev and len(prev)<120:
                    t=re.sub(r'\s+',' ',prev.strip()+' '+t); li=li-1
            joined.append((n,t,li))
        starts=joined
        refined=[]
        for n,t,li in starts:
            nt=refine_question(stream,li,t)
            if nt: refined.append((n,nt,li))
        if refined: starts=refined
        info={'source':src,'count':len(starts),'declared':len(entries)}
        if src=='printed-index' and len(starts)>=3:
            return (starts,stream,src),info   # the book's own index wins whenever it maps
        if _plausible(starts,total) and (best is None or len(starts)>len(best[0])):
            best=(starts,info)
    if best and len(best[0])>=3:
        return (best[0],stream,best[1]['source']),best[1]
    return None,{'source':(cands[0][0] if cands else 'none'),'count':len(best[0]) if best else 0}
def make_book(d,meta,starts,stream,src):
    JUNK=re.compile(r'^(ال[ِْ]?[يى]?ل?ا?ل?ه?[هةِْ]{0,4}|قَنبه)$')
    def is_junk(s):
        s=s.strip()
        if len(s)<=2: return True
        if JUNK.match(s) and len(s)<14: return True
        if re.fullmatch(r'[\u0660-\u0669\d\s]{1,4}',s): return True
        return False
    def esc(s): return html.escape(s,quote=False)
    def verse_html(s):
        parts=[];last=0
        for m in re.finditer(r'﴿(.{3,900}?)﴾',s,re.S):
            parts.append(esc(s[last:m.start()])); parts.append('<span class="ayah">﴿'+esc(m.group(1))+'﴾</span>'); last=m.end()
        parts.append(esc(s[last:])); return ''.join(parts)
    chapters=[]
    for k,(n,title,li) in enumerate(starts):
        end=starts[k+1][2] if k+1<len(starts) else len(stream)
        blocks=[];fns=[];buf=[];pageset=set()
        def flush():
            if not buf: return
            txt=' '.join(buf).strip(); buf.clear()
            if not txt or re.fullmatch(r'[\u0660-\u0669\d\s.\-]{1,6}',txt): return
            cls='v' if txt.count('﴿')>=1 and len(re.sub(r'﴿[^﴾]*﴾','',txt).strip())<12 else 'p'
            blocks.append({'t':cls,'h':verse_html(txt)})
        for j in range(li,end):
            pg,_,txt=stream[j]
            if not txt or is_junk(txt): continue
            if j==li:
                tw=' '.join(title.split()[:6])
                if tw and txt.startswith(tw):
                    txt=txt[len(tw):].lstrip(' :،.-\u060c').strip()
                    if not txt: continue
            pageset.add(pg)
            if re.match(r'^\([\u0660-\u0669]{1,2}\)',txt): flush(); fns.append(verse_html(txt)); continue
            buf.append(txt)
            if re.search(r'[.؟!:]\s*$',txt) or txt.endswith('﴾') or re.search(r'\]\s*$',txt) or len(' '.join(buf))>700: flush()
        flush()
        if not blocks: continue
        first=re.sub(r'<[^>]+>','',blocks[0]['h'])
        m=re.match(r'^([\u0660-\u0669\d]{1,2})\s*[-–.)]?\s+',first)
        if m: blocks[0]['h']=re.sub(r'^([\u0660-\u0669\d]{1,2})\s*[-–.)]?\s+','',blocks[0]['h'],count=1)
        slug=f"{n:02d}-"+re.sub(r'[^\u0621-\u064a0-9\s-]','',title).strip()[:30].replace(' ','-')
        chapters.append({'n':n,'title':re.sub(r'\s+',' ',title).strip(),'short':short_title(title),
                         'slug':slug,'pages':sorted(pageset),'blocks':blocks,'footnotes':fns})
    # drop front-matter pseudo-chapters (title page / basmala) before the real text
    while len(chapters)>1 and len(chapters[0]['blocks'])<3 and min(chapters[0]['pages'] or [99])<=4:
        chapters.pop(0)
    for i,c in enumerate(chapters,1):
        c['n']=i
        c['slug']=re.sub(r'^-+','',c['slug'].split('-',1)[1]) if '-' in c['slug'] else c['slug']
        c['slug']=f"{i:02d}-{c['slug']}"
    book=dict(meta)
    book['chapters']=chapters
    book['page_count']=len(stream)
    return book
# ---------- driver
def process(i,limit_pages=None):
    rows=list(csv.DictReader(open(ROOT+'/byenah-arabic-inventory-dc8441a6.csv',encoding='utf-8-sig')))
    books=[r for r in rows if r['Type'].strip()=='Book']
    row=books[i]
    bid=re.search(r'/(\d+)$',row['Detail URL']).group(1)
    d=f'{ROOT}/work/{bid}'; os.makedirs(d,exist_ok=True)
    st=state(d); st.setdefault('id',bid); st.setdefault('title',row['Title (Arabic)'])
    pdf=fetch(d,row['Direct PDF URL'])
    info=run(['pdfinfo',pdf]).stdout
    npages=int(re.search(r'Pages:\s+(\d+)',info).group(1))
    st['pages']=npages; save_state(d,st)
    if not os.path.exists(d+'/pages_all.json'):
        render(d,pdf,npages)
        ocr(d,npages)
        pages=merge(d)
        vs=verses(d,pages)
        json.dump(pages,open(d+'/pages_all.json','w'),ensure_ascii=False)
        st['verse']=vs; save_state(d,st)
    pages=json.load(open(d+'/pages_all.json'))
    res,info2=build_chapters(d,pages)
    if not res:
        st['status']='no-structure'; st['structure']=info2; save_state(d,st)
        return {'id':bid,'status':'no-structure','info':info2,'pages':npages}
    starts,stream,src=res
    meta={'id':bid,'title':row['Title (Arabic)'],'author':'','category':'','source_url':row['Detail URL'],
          'publisher':'دار الإسلام — جمعية الدعوة والإرشاد وتوعية الجاليات بالربوة','seed':abs(hash(bid))%97}
    book=make_book(d,meta,starts,stream,src)
    book['structure']=info2
    json.dump(book,open(d+'/book.json','w'),ensure_ascii=False)
    st['status']='built'; st['structure']=info2; st['chapters']=len(book['chapters']); save_state(d,st)
    return {'id':bid,'status':'built','pages':npages,'chapters':len(book['chapters']),'source':info2['source'],'blocks':sum(len(c['blocks']) for c in book['chapters'])}
if __name__=='__main__':
    i=int(sys.argv[1])
    print(json.dumps(process(i),ensure_ascii=False))
