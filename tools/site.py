import json,re,html,os,math,base64
ROOT='/downloads/library'
book=json.load(open('/downloads/build/book.json'))
vrep=json.load(open('/downloads/build/verse_report.json'))
os.makedirs(ROOT+'/books/'+book['id'],exist_ok=True)
os.makedirs(ROOT+'/data',exist_ok=True)
def esc(s): return html.escape(s,quote=True)
# ---------- cover SVG ----------
def cover_svg(b,seed=7):
    t=b['title'].split('—')[0].strip()
    words=t.split()
    lines=[];cur=''
    for w in words:
        if len(cur)+len(w)<13: cur=(cur+' '+w).strip()
        else: lines.append(cur); cur=w
    lines.append(cur); lines=lines[:3]
    y=118
    txt=''
    for ln in lines:
        txt+=f'<text x="234" y="{y}" text-anchor="start" direction="rtl" font-family="Noto Kufi Arabic,serif" font-size="27" fill="#f6f2e8" font-weight="700">{esc(ln)}</text>'
        y+=42
    # geometric lattice from seed
    pat=[]
    for i in range(9):
        for j in range(13):
            cx=30+i*24; cy=30+j*24
            if (i*13+j+seed)%3==0:
                pat.append(f'<path d="M{cx} {cy-7} L{cx+7} {cy} L{cx} {cy+7} L{cx-7} {cy} Z"/>')
    return f'''<svg viewBox="0 0 300 450" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="غلاف {esc(t)}">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f5c4d"/><stop offset="1" stop-color="#0a4238"/></linearGradient>
<clipPath id="c"><rect width="300" height="450" rx="2"/></clipPath></defs>
<g clip-path="url(#c)">
<rect width="300" height="450" fill="url(#g)"/>
<g fill="none" stroke="#f6f2e8" stroke-opacity=".07" stroke-width="1">{''.join(pat)}</g>
<rect x="14" y="14" width="272" height="422" fill="none" stroke="#b08326" stroke-width="1.6"/>
<rect x="19" y="19" width="262" height="412" fill="none" stroke="#b08326" stroke-opacity=".55" stroke-width=".7"/>
{txt}
<g fill="#e0b667" opacity=".9"><path d="M174 300 h60 v3 h-60 z"/></g>
<text x="234" y="340" text-anchor="start" direction="rtl" font-family="Noto Naskh Arabic,serif" font-size="16" fill="#e8e3d8">{esc(b['author'].replace('الأستاذ الدكتور ',''))}</text>
<text x="234" y="368" text-anchor="start" direction="rtl" font-family="Noto Naskh Arabic,serif" font-size="13" fill="#b9c9c2">{esc(b.get('category',''))}</text>
<g transform="translate(196,392)" fill="none" stroke="#e0b667" stroke-width="1.6">
<path d="M0 12 C10 4 22 4 30 10 L30 22 C22 16 10 16 0 24 Z"/><path d="M60 12 C50 4 38 4 30 10 L30 22 C38 16 50 16 60 24 Z"/><path d="M30 10 L30 22"/></g>
</g></svg>'''
# ---------- css ----------
CSS = open('/downloads/build/style.css').read()
open(ROOT+'/assets/style.css','w').write(CSS)
JS = open('/downloads/build/app.js').read()
open(ROOT+'/assets/app.js','w').write(JS)
# ---------- data ----------
cats={}
books=[{'id':book['id'],'title':book['title'],'subtitle':book['subtitle'],'author':book['author'],
 'category':book['category'],'chapters':len(book['chapters']),'pages':book['pages'],
 'blurb':'رسالة موجزة تُبيّن أصول الإسلام وتعاليمه ومحاسنه، مستمدة من القرآن الكريم والسنة النبوية، مع الأدلة.','seed':7}]
json.dump(books,open(ROOT+'/data/books.json','w'),ensure_ascii=False,indent=1)
titles=[]
for c in book['chapters']:
    titles.append([f"{book['id']}/{c['slug']}",c.get('short') or c['title'],str(c['n']),book['category'],1,book['category']])
json.dump(titles,open(ROOT+'/data/titles.json','w'),ensure_ascii=False)
# ---------- search index ----------
HAR=set('\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670\u0640\u06d6\u06dc\u06dd\u06de\u06df')
def snorm(s):
    s=''.join(c for c in s if c not in HAR)
    for a,b in [('أ','ا'),('إ','ا'),('آ','ا'),('ٱ','ا'),('ى','ي'),('ة','ه'),('ؤ','و'),('ئ','ي')]: s=s.replace(a,b)
    return re.sub(r'[^\u0621-\u064a0-9\s]',' ',s)
def b36(n):
    d='0123456789abcdefghijklmnopqrstuvwxyz'; s=''
    while n: s=d[n%36]+s; n//=36
    return s or '0'
docs=[]
for ci,c in enumerate(book['chapters']):
    body=' '.join(re.sub(r'<[^>]+>','',b['h']) for b in c['blocks'])
    docs.append((c['title']+' '+body))
post={}
for di,txt in enumerate(docs):
    toks=set(w for w in snorm(txt).split() if len(w)>=3)
    for w in toks: post.setdefault(w,[]).append(di)
vocab=sorted(post); pstrings=[]
for w in vocab:
    ids=post[w]; out=[];prev=0
    for i in ids: out.append(b36(i-prev)); prev=i
    pstrings.append(' '.join(out))
json.dump({'v':vocab,'p':pstrings,'n':len(docs)},open(ROOT+'/data/search-index.json','w'),ensure_ascii=False)
# ---------- html helpers ----------
def page(title,body,depth=0,extra_head=''):
    base='../'*depth
    return f'''<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<link rel="stylesheet" href="{base}assets/fonts.css"><link rel="stylesheet" href="{base}assets/style.css">
{extra_head}</head><body data-base="{base}">
{body}
<script src="{base}assets/app.js" defer></script></body></html>'''
def header(depth,sub=''):
    base='../'*depth
    return f'''<header class="hdr"><div class="hwrap">
<a class="brand" href="{base}index.html"><span class="logo"><?xml version="1.0"?><svg viewBox="0 0 32 32" width="30" height="30" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#0f5c4d"/><g fill="none" stroke="#f6f2e8" stroke-width="1.7"><path d="M7 11c3-2 6-2 9 0v11c-3-2-6-2-9 0z"/><path d="M25 11c-3-2-6-2-9 0v11c3-2 6-2 9 0z"/></g></svg></span>
<span class="bt"><b>مكتبة بيان</b><i>{esc(sub or 'كتب عربية للقراءة')}</i></span></a>
<form class="hsearch" action="{base}search.html" method="get" role="search"><input name="q" type="search" placeholder="ابحث في الكتب…" aria-label="بحث"><button type="submit" aria-label="ابحث">بحث</button></form>
<nav class="hact"><a href="{base}search.html" class="hbtn" aria-label="بحث">بحث</a><button class="hbtn" data-theme-toggle aria-label="الوضع الليلي">☾</button><button class="hbtn" data-open-settings aria-label="الإعدادات">⚙</button></nav>
</div></header>'''
def settings_sheet(depth):
    fams=["Noto Naskh Arabic","Noto Kufi Arabic","Amiri","Scheherazade New","Lateef","Cairo","Tajawal","Almarai","Reem Kufi","Aref Ruqaa","Markazi Text","Alexandria","El Messiri","Changa","Harmattan","Mada","Readex Pro","IBM Plex Sans Arabic","Noto Sans Arabic","Rubik","Baloo Bhaijaan 2","Lemonada"]
    tiles=''.join(f'<button class="ftile" data-font="{esc(f)}" style="font-family:\'{esc(f)}\'">بِسْمِ اللَّهِ — {esc(f)}</button>' for f in fams)
    return f'''<div class="sheet" id="settingsSheet" hidden><div class="sheet-in" role="dialog" aria-modal="true" aria-label="الإعدادات">
<div class="sheet-h"><b>الإعدادات</b><button class="x" data-close-settings aria-label="إغلاق">✕</button></div>
<div class="srow"><span>الوضع الليلي</span><button class="switch" data-theme-toggle aria-pressed="false"><i></i></button></div>
<div class="srow"><span>حجم الخط</span><span class="stepper"><button data-font-step="-1" aria-label="أصغر">أ−</button><b id="fsVal">19px</b><button data-font-step="1" aria-label="أكبر">أ+</button></span></div>
<div class="srow"><span>تباعد الأسطر</span><span class="stepper"><button data-lh-step="-1">−</button><b id="lhVal">1.95</b><button data-lh-step="1">+</button></span></div>
<div class="srow"><span>عرض العمود</span><span class="stepper"><button data-cw-step="-1">−</button><b id="cwVal">760px</b><button data-cw-step="1">+</button></span></div>
<div class="sblock"><div class="slabel">نوع الخط</div><div class="fgrid">{tiles}</div></div>
<div class="srow"><span>إعادة الضبط</span><button class="hbtn" data-reset>استعادة الافتراضي</button></div>
</div></div>'''
# ---------- home ----------
bcards=''
for b in books:
    bcards+=f'''<a class="bcard" href="books/{b['id']}/index.html">
<div class="cover"><div class="cover-in">{cover_svg(b,b['seed'])}</div></div>
<div class="binfo"><span class="chip">{esc(b['category'])}</span>
<h3>{esc(b['title'])}</h3><p class="bauth">{esc(b['author'])}</p>
<p class="bblurb">{esc(b['blurb'])}</p>
<p class="bmeta">{b['chapters']} بابًا · {b['pages']} صفحة</p></div></a>'''
home=f'''{header(0)}
<main class="wrap">
<section class="hero"><h1>مكتبة بيان</h1>
<p class="lead">كتب عربية مقروءة كما ينبغي: نصّ نظيف، وفهرس حقيقي، وقارئ يعمل دون اتصال.</p>
<div class="stats"><div class="stat"><b>1</b><span>كتاب</span></div><div class="stat"><b>{len(book['chapters'])}</b><span>بابًا</span></div><div class="stat"><b>{book['pages']}</b><span>صفحة</span></div></div>
<div class="resume" id="resumeCard" hidden><span>كمّل من حيث وقفت</span><b id="resumeTitle"></b><a class="btn" id="resumeLink" href="#">أكمل القراءة</a></div>
<form class="bigsearch" action="search.html" method="get"><input name="q" type="search" placeholder="ابحث في نصوص الكتب…" aria-label="بحث في النصوص"><button type="submit">ابحث</button></form>
</section>
<section class="sect"><div class="sect-head"><h2>الأقسام</h2><span class="count">1</span></div>
<div class="chips"><a class="chip" href="books/{book['id']}/index.html">{esc(book['category'])} <i>1</i></a></div></section>
<section class="sect"><div class="sect-head"><h2>كل الكتب</h2><span class="count">{len(books)}</span></div>
<div class="grid">{bcards}</div></section>
</main>
<footer class="foot"><p>مكتبة بيان — نموذج تجريبي. النصوص مستخرجة آليًا من نسخة الناشر ثم صُحّحت آياتها على مصحف تنزيل.</p></footer>
{settings_sheet(0)}'''
open(ROOT+'/index.html','w').write(page('مكتبة بيان',home,0))
# ---------- book page ----------
toc=''
for c in book['chapters']:
    n=len(re.sub(r'<[^>]+>','',c['blocks'][0]['h'])) if c['blocks'] else 0
    toc+=f'<li><a href="{c["slug"]}.html"><span class="tnum">{c["n"]}</span><span class="ttl">{esc(c.get("short") or c["title"])}</span><span class="tlen">ص {c["pages"][0] if c["pages"] else ""}</span></a></li>'
bpage=f'''{header(2,'الكتب')}
<main class="wrap booktop">
<div class="bhero"><div class="cover big"><div class="cover-in">{cover_svg(books[0],7)}</div></div>
<div class="binfo"><nav class="crumbs"><a href="../../index.html">الرئيسية</a> / <span>{esc(book['category'])}</span></nav>
<h1>{esc(book['title'])}</h1><p class="sub">{esc(book['subtitle'])}</p>
<p class="bauth">{esc(book['author'])}</p><p class="bpub">{esc(book['publisher'])}</p>
<p class="bmeta">{len(book['chapters'])} بابًا · {book['pages']} صفحة · <a href="{esc(book['source_url'])}" rel="noopener">المصدر</a></p>
<div class="bacts"><a class="btn primary" href="{book['chapters'][0]['slug']}.html">ابدأ القراءة</a>
<button class="btn" data-print>طباعة / PDF</button></div>
<p class="notice">النص مستخرج آليًا (OCR) من نسخة الناشر، وصُحّحت الآيات القرآنية على نص مصحف تنزيل. راجع <a href="../../review.html">تقرير الجودة</a> قبل الاعتماد على أي صفحة.</p>
</div></div>
<section class="sect"><div class="sect-head"><h2>الفهرس</h2><span class="count">{len(book['chapters'])}</span></div>
<ol class="artlist">{toc}</ol></section>
</main>
<footer class="foot"><p>مكتبة بيان</p></footer>
{settings_sheet(2)}'''
open(ROOT+f'/books/{book["id"]}/index.html','w').write(page(book['title'],bpage,2))
print('home+book ok')

# ---------- chapter pages ----------
def chapter_page(ci):
    c=book['chapters'][ci]; depth=2; base='../../'
    prevc=book['chapters'][ci-1] if ci>0 else None
    nextc=book['chapters'][ci+1] if ci+1<len(book['chapters']) else None
    side=''
    for x in book['chapters']:
        cls=' class="on"' if x['n']==c['n'] else ''
        side+=f'<li><a href="{x["slug"]}.html"{cls}>{x["n"]}. {esc(x.get("short") or x["title"][:40])}</a></li>'
    body=''
    for i,b in enumerate(c['blocks']):
        body+=f'<{ "p" if b["t"]=="p" else "div" } class="{"v" if b["t"]=="v" else ""}" data-b="{i}">{b["h"]}</{ "p" if b["t"]=="p" else "div" }>'
    fns=''
    if c['footnotes']:
        fns='<div class="fn"><b>الهوامش</b>'+''.join(f'<p>{f}</p>' for f in c['footnotes'])+'</div>'
    pn=''
    if prevc: pn+=f'<a href="{prevc["slug"]}.html">→ السابق: {esc(prevc.get("short") or prevc["title"][:40])}</a>'
    if nextc: pn+=f'<a href="{nextc["slug"]}.html">التالي: {esc(nextc.get("short") or nextc["title"][:40])} ←</a>'
    flags=[f for f in vrep['flags'] if f['page'] in c['pages']]
    flagline=''
    if flags:
        flagline=f'<p class="notice">في هذا الباب {len(flags)} آية لم تُطابق النص القرآني بثقة، وتُركت كما استخرجها المحرّك موسومة للمراجعة. <a href="{base}review.html">التفاصيل</a></p>'
    main=f'''{header(depth,'الكتب')}
<div class="toolbar"><div class="tbin">
<a href="index.html">الفهرس</a>
<button id="copyBtn">نسخ</button>
<button data-print>طباعة/PDF</button>
<button data-font-step="-1">أ−</button><button data-font-step="1">أ+</button>
<button data-theme-toggle>☾</button>
<button data-open-settings>نوع الخط</button>
<button data-toc>الإعدادات</button>
</div><div class="progress"><i id="prog"></i></div></div>
<main class="readwrap">
<aside class="side"><h4>فهرس الكتاب</h4><ol>{side}</ol></aside>
<article class="article" id="article" data-book="{book['id']}" data-chapter="{c['slug']}" data-num="{c['n']}" data-total="{len(book['chapters'])}" data-title="{esc(c['title'])}">
<div class="card">
<div class="print-head"><b>مكتبة بيان</b><span>{esc(book['title'])} · الباب {c['n']} من {len(book['chapters'])}</span></div>
<nav class="crumbs"><a href="{base}index.html">الرئيسية</a> / <a href="index.html">الفهرس</a> / الباب {c['n']} من {len(book['chapters'])}</nav>
<h1>{esc(c['title'])}</h1>
{flagline}
<div class="abody">{body}</div>
{fns}
<div class="print-foot">المصدر: {esc(book['source_url'])} — طُبع في: <span id="pd"></span></div>
</div>
<div class="pn">{pn}</div>
<div class="srcbox">النص مستخرج آليًا من نسخة الناشر (OCR) ثم صُحّحت الآيات القرآنية على نص مصحف تنزيل. الصفحات الأصلية: {', '.join(str(p) for p in c['pages'])}.</div>
</article>
</main>
<footer class="foot"><p>مكتبة بيان</p></footer>
{settings_sheet(depth)}
<script>document.getElementById('pd').textContent=new Date().toLocaleDateString('ar-EG')</script>'''
    return page(c['title'],main,depth)
for ci,c in enumerate(book['chapters']):
    open(ROOT+f'/books/{book["id"]}/{c["slug"]}.html','w').write(chapter_page(ci))
# ---------- search page ----------
sp=f'''{header(0,'بحث')}
<main class="wrap" style="padding-top:26px">
<h1 style="color:var(--brand);font-size:24px">البحث في الكتب</h1>
<form class="bigsearch" action="search.html" method="get" style="margin:14px 0 20px"><input id="sq" name="q" type="search" placeholder="كلمة أو أكثر…" aria-label="بحث"><button type="submit">ابحث</button></form>
<div id="sres"></div>
</main>
<footer class="foot"><p>البحث يعمل محليًا على فهرس مولّد من نصوص الكتب.</p></footer>
{settings_sheet(0)}'''
open(ROOT+'/search.html','w').write(page('البحث',sp,0))
# ---------- review page ----------
rows=''
for f in vrep['flags']:
    rows+=f'''<tr><td>{f['page']}</td><td>{esc(f.get('ref') or '—')}</td><td>{'' if f.get('cov') is None else round(f['cov'],2)}</td><td class="q">{esc(f['ocr'][:180])}</td></tr>'''
rp=f'''{header(0,'الجودة')}
<main class="wrap" style="padding-top:24px">
<h1 style="color:var(--brand);font-size:24px">تقرير جودة الاستخراج</h1>
<p class="lead" style="text-align:start">آيات القرآن في هذا الكتاب صُحّحت على نص مصحف تنزيل (tanzil.net، رواية حفص، الرسم العثماني). الجدول التالي يعرض كل آية لم تبلغ عتبة الثقة، وقد تُركت كما استخرجها المحرّك بدلًا من تخمينها.</p>
<div class="stats" style="justify-content:flex-start"><div class="stat"><b>{vrep['stats']['spans']}</b><span>آية مستخرجة</span></div><div class="stat"><b>{vrep['stats']['matched']}</b><span>طوبقت وصُحّحت</span></div><div class="stat"><b>{vrep['stats']['flagged']}</b><span>موسومة للمراجعة</span></div></div>
<div style="overflow:auto"><table style="width:100%;border-collapse:collapse;font-size:14px;background:var(--card);border:1px solid var(--line);border-radius:12px">
<thead><tr style="background:var(--vtint)"><th style="padding:8px;text-align:start">صفحة</th><th style="padding:8px;text-align:start">المرجع</th><th style="padding:8px;text-align:start">الثقة</th><th style="padding:8px;text-align:start">النص كما استُخرج</th></tr></thead>
<tbody>{rows}</tbody></table></div>
</main>
<footer class="foot"><p>مكتبة بيان</p></footer>
{settings_sheet(0)}'''
open(ROOT+'/review.html','w').write(page('تقرير الجودة',rp,0))
# ---------- manifest/sw ----------
open(ROOT+'/manifest.webmanifest','w').write(json.dumps({'name':'مكتبة بيان','short_name':'بيان','dir':'rtl','lang':'ar','start_url':'./index.html','display':'standalone','background_color':'#f6f2e8','theme_color':'#0f5c4d'},ensure_ascii=False))
open(ROOT+'/sw.js','w').write("self.addEventListener('install',e=>self.skipWaiting());self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;e.respondWith(caches.open('bayan-v1').then(c=>c.match(e.request).then(r=>r||fetch(e.request).then(res=>{c.put(e.request,res.clone());return res}).catch(()=>r))))});")
print('site files written')
