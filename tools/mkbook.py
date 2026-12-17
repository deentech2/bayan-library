import json,re,html,unicodedata
pages=json.load(open('/downloads/build/pages_fixed.json'))
titles=json.load(open('/downloads/build/titles.json'))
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
    n=norm(x[2]); offs.append((pos,pos+len(n),x[0],len(stream))); pos+=len(n)+1
full=' '.join(norm(x[2]) for x in stream)
def line_of(idx):
    for i,(a,b,pg,_) in enumerate(offs):
        if a<=idx<b: return i
    return None
ALT={4:['دينهم واحد وشرائعهم مختلفه','دينهم واحد'],22:['والانبياء معصومون'],35:['ينهي عن الاخلاق المذمومه','ينهي عن الاخلاق']}
def locate(phrases,cursor):
    for ph in phrases:
        p=norm(ph)
        for cut in (99,7,5):
            q=' '.join(p.split()[:cut]) if cut<99 else p
            idx=full.find(q,cursor)
            if idx>=0:
                li=line_of(idx)
                if li is not None: return li
    return None
starts=[];cursor=0
for n,title in titles:
    li=locate([title]+ALT.get(n,[]),cursor)
    starts.append((n,title,li)); cursor=(offs[li][1]+1) if li is not None else cursor
missing=[s for s in starts if s[2] is None]
if missing: print('UNLOCATED',[m[0] for m in missing])
JUNK=re.compile(r'^(ال[ِْ]?[يى]?ل?ا?ل?ه?[هةِْ]{0,4}|قَنبه|نبنة\s*[^\s]*)$')
def is_junk(s):
    s=s.strip()
    if len(s)<=2: return True
    if JUNK.match(s) and len(s)<14: return True
    if re.fullmatch(r'[\u0660-\u0669\d\s]{1,4}',s): return True
    return False
D='\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669'
def esc(s): return html.escape(s,quote=False)
def verse_html(s):
    parts=[];last=0
    for m in re.finditer(r'﴿(.{3,900}?)﴾',s,re.S):
        parts.append(esc(s[last:m.start()]))
        parts.append('<span class="ayah">﴿'+esc(m.group(1))+'﴾</span>')
        last=m.end()
    parts.append(esc(s[last:]))
    return ''.join(parts)
def slugify(t):
    t=re.sub(r'[^\u0621-\u064a0-9\s-]','',t).strip()
    return re.sub(r'\s+','-',t)[:40] or 'bab'
chapters=[]
for k,(n,title,li) in enumerate(starts):
    end=starts[k+1][2] if k+1<len(starts) and starts[k+1][2] else len(stream)
    blocks=[];fns=[];buf=[];pageset=set()
    def flush():
        if not buf: return
        txt=' '.join(buf).strip(); buf.clear()
        if not txt: return
        if re.fullmatch(r'[\u0660-\u0669\d\s\.\-]{1,6}',txt): return
        cls='v' if txt.count('﴿')>=1 and len(re.sub(r'﴿[^﴾]*﴾','',txt).strip())<12 else 'p'
        blocks.append({'t':cls,'h':verse_html(txt)})
    for j in range(li,end):
        pg,_,txt=stream[j]
        if not txt or is_junk(txt): continue
        pageset.add(pg)
        if re.match(r'^\([\u0660-\u0669]{1,2}\)',txt):
            flush(); fns.append(verse_html(txt)); continue
        buf.append(txt)
        if re.search(r'[.؟!:]\s*$',txt) or txt.endswith('﴾') or re.search(r'\]\s*$',txt) or len(' '.join(buf))>700:
            flush()
    flush()
    if blocks:
        first=re.sub(r'<[^>]+>','',blocks[0]['h'])
        m=re.match(r'^([\u0660-\u0669\d]{1,2})\s+',first)
        if m:
            blocks[0]['h']=re.sub(r'^([\u0660-\u0669\d]{1,2})\s+','',blocks[0]['h'],count=1)
    chapters.append({'n':n,'title':re.sub(r'\s+',' ',title).strip(),'slug':f"{n:02d}-"+slugify(title)[:32],
                     'pages':sorted(pageset),'blocks':blocks,'footnotes':fns})
print('chapters',len(chapters),'blocks total',sum(len(c['blocks']) for c in chapters))
shorts=json.load(open('/downloads/build/short_titles.json'))
for c in chapters: c['short']=shorts.get(str(c['n']), c['title'][:40])
book={'id':'islam-nubtha','title':'الإسلام — نبذة موجزة عن الإسلام كما جاء في القرآن الكريم والسنة النبوية',
 'subtitle':'نسخة مشتملة على الأدلة من القرآن الكريم والسنة النبوية',
 'author':'الأستاذ الدكتور محمد بن عبد الله السحيم',
 'publisher':'جمعية الدعوة والإرشاد وتوعية الجاليات بالربوة — دار الإسلام',
 'category':'العقيدة','pages':145,'source_url':'https://byenah.com/ar/discover-islam/21224',
 'chapters':chapters}
json.dump(book,open('/downloads/build/book.json','w'),ensure_ascii=False)
tot=sum(len(re.sub(r'<[^>]+>','',b['h'])) for c in chapters for b in c['blocks'])
print('total chars in blocks',tot)
for c in chapters[:3]: print(c['n'],c['slug'],len(c['blocks']),len(c['footnotes']),c['blocks'][0]['h'][:70])
