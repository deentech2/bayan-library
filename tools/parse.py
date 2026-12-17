import json,re
pages=json.load(open('/tmp/pages_all.json'))
titles=json.load(open('/tmp/titles.json'))
HAR=set('\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670\u0640\u06d6\u06d7\u06d8\u06d9\u06da\u06db\u06dc\u06dd\u06de\u06df\u06e0\u06e1\u06e2\u06e3\u06e4\u06e5\u06e6\u06e7\u06e8\u06e9\u06ea\u06eb\u06ec\u06ed')
def norm(s):
    s=''.join(c for c in s if c not in HAR)
    for a,b in [('أ','ا'),('إ','ا'),('آ','ا'),('ٱ','ا'),('ى','ي'),('ة','ه'),('ؤ','و'),('ئ','ي')]:
        s=s.replace(a,b)
    s=re.sub(r'[^\u0621-\u064a\s]',' ',s)
    return re.sub(r'\s+',' ',s).strip()
stream=[]
for r in pages:
    for i,ln in enumerate(r['text'].split('\n')):
        stream.append((r['abs_page'], i, ln.strip()))
offs=[];pos=0
for x in stream:
    n=norm(x[2]); offs.append((pos,pos+len(n),x[0])); pos+=len(n)+1
full=' '.join(norm(x[2]) for x in stream)
def locate(phrases, cursor):
    for ph in phrases:
        p=norm(ph)
        for cut in (99,7,5):
            q=' '.join(p.split()[:cut]) if cut<99 else p
            idx=full.find(q,cursor)
            if idx>=0:
                for a,b,pg in offs:
                    if a<=idx<b: return pg,idx
    return None,None
ALT={4:['دينهم واحد وشرائعهم مختلفه','دينهم واحد'],22:['والانبياء معصومون','الانبياء معصومون عليهم'],35:['ينهي عن الاخلاق المذمومه','ينهي عن الاخلاق']}
starts=[];cursor=0
for n,title in titles:
    phrases=[title]+ALT.get(n,[])
    pg,idx=locate(phrases,cursor)
    if pg is None:
        print('MISS',n,title[:50]); starts.append((n,title,None,None))
    else:
        starts.append((n,title,pg,idx)); cursor=idx+1
# build page->char offset lookup to convert start idx to (page,line)
def page_of(idx):
    for a,b,pg in offs:
        if a<=idx<b: return pg
    return None
# assemble chapter line ranges by page+line
line_owner=[]
for i,(a,b,pg) in enumerate(offs): line_owner.append(pg)
# map: for each chapter start, find (page, line index) of that line
def line_of(idx):
    for i,(a,b,pg) in enumerate(offs):
        if a<=idx<b: return i
    return None
JUNK=re.compile(r'^(ال[ِْ]?[يى]?ل?ا?ل?ه?[هةِْ]{0,4}|قَنبه|الِيلاهة|نبنة.*)$')
def is_junk(s):
    s=s.strip()
    if len(s)<=3: return True
    if JUNK.match(s) and len(s)<14: return True
    return False
chapters=[]
starts_ok=[s for s in starts if s[2]]
for k,(n,title,pg,idx) in enumerate(starts_ok):
    li=line_of(idx)
    end_li=line_of(starts_ok[k+1][3]) if k+1<len(starts_ok) else len(stream)
    blocks=[];foot=[]
    for j in range(li,end_li):
        pgj,lj,txt=stream[j]
        if not txt or is_junk(txt): continue
        if re.match(r'^\([\u0660-\u0669]{1,2}\)', txt):
            foot.append(txt); continue
        blocks.append((pgj,txt))
    # drop the chapter's own heading line remnants (the numbered start)
    chapters.append({'n':n,'title':re.sub(r'\s+',' ',title).strip(),'start_page':pg,
                     'blocks':blocks,'footnotes':foot})
print('chapters',len(chapters))
json.dump(chapters, open('/tmp/chapters_raw.json','w'), ensure_ascii=False)
for c in chapters[:4]:
    print(c['n'], c['start_page'], c['title'][:60], '| blocks',len(c['blocks']),'fn',len(c['footnotes']))
    print('   first:', c['blocks'][0][1][:90] if c['blocks'] else '-')
