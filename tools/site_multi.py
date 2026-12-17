import json,re,html,os,glob,shutil
ROOT='/downloads/library'; WORK='/downloads/work'
def esc(s): return html.escape(str(s),quote=True)
books=[]
for f in sorted(glob.glob(WORK+'/*/book.json')):
    b=json.load(open(f))
    if b.get('publishable') is False: continue
    books.append(b)
print('books',len(books),[b['id'] for b in books])
CSS=open('/downloads/build/style.css').read(); JS=open('/downloads/build/app.js').read()
os.makedirs(ROOT+'/assets',exist_ok=True); os.makedirs(ROOT+'/data',exist_ok=True)
open(ROOT+'/assets/style.css','w').write(CSS); open(ROOT+'/assets/app.js','w').write(JS)
def cover_svg(b,seed=7):
    t=re.sub(r'\s*—.*$','',b['title']).strip()
    words=t.split(); lines=[];cur=''
    for w in words:
        if len(cur)+len(w)<14: cur=(cur+' '+w).strip()
        else: lines.append(cur); cur=w
    lines.append(cur); lines=lines[:3]; y=118; txt=''
    for ln in lines:
        txt+=f'<text x="234" y="{y}" text-anchor="start" direction="rtl" font-family="Noto Kufi Arabic,serif" font-size="26" fill="#f6f2e8" font-weight="700">{esc(ln)}</text>'; y+=40
    pat=[]
    for i in range(9):
        for j in range(13):
            cx=30+i*24; cy=30+j*24
            if (i*13+j+seed)%3==0: pat.append(f'<path d="M{cx} {cy-7} L{cx+7} {cy} L{cx} {cy+7} L{cx-7} {cy} Z"/>')
    au=b.get('author') or 'دار الإسلام'
    return f'''<svg viewBox="0 0 300 450" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="غلاف {esc(t)}">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f5c4d"/><stop offset="1" stop-color="#0a4238"/></linearGradient>
<clipPath id="c"><rect width="300" height="450" rx="2"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="300" height="450" fill="url(#g)"/>
<g fill="none" stroke="#f6f2e8" stroke-opacity=".07" stroke-width="1">{''.join(pat)}</g>
<rect x="14" y="14" width="272" height="422" fill="none" stroke="#b08326" stroke-width="1.6"/>
<rect x="19" y="19" width="262" height="412" fill="none" stroke="#b08326" stroke-opacity=".55" stroke-width=".7"/>
{txt}<g fill="#e0b667" opacity=".9"><path d="M174 300 h60 v3 h-60 z"/></g>
<text x="234" y="340" text-anchor="start" direction="rtl" font-family="Noto Naskh Arabic,serif" font-size="15" fill="#e8e3d8">{esc(au[:34])}</text>
<text x="234" y="366" text-anchor="start" direction="rtl" font-family="Noto Naskh Arabic,serif" font-size="12" fill="#b9c9c2">{esc(b.get('category') or 'كتاب')}</text>
<g transform="translate(196,392)" fill="none" stroke="#e0b667" stroke-width="1.6">
<path d="M0 12 C10 4 22 4 30 10 L30 22 C22 16 10 16 0 24 Z"/><path d="M60 12 C50 4 38 4 30 10 L30 22 C38 16 50 16 60 24 Z"/><path d="M30 10 L30 22"/></g></g></svg>'''
def header(depth,sub=''):
    base='../'*depth
    return f'''<header class="hdr"><div class="hwrap">
<a class="brand" href="{base}index.html"><span class="logo"><svg viewBox="0 0 32 32" width="30" height="30" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#0f5c4d"/><g fill="none" stroke="#f6f2e8" stroke-width="1.7"><path d="M7 11c3-2 6-2 9 0v11c-3-2-6-2-9 0z"/><path d="M25 11c-3-2-6-2-9 0v11c3-2 6-2 9 0z"/></g></svg></span>
<span class="bt"><b>مكتبة بيان</b><i>{esc(sub or 'كتب عربية للقراءة')}</i></span></a>
<form class="hsearch" action="{base}search.html" method="get" role="search"><input name="q" type="search" placeholder="ابحث في الكتب…" aria-label="بحث"><button type="submit" aria-label="ابحث">بحث</button></form>
<nav class="hact"><a href="{base}search.html" class="hbtn">بحث</a><a href="{base}favorites.html" class="hbtn" aria-label="المفضلة">★</a><button class="hbtn" data-theme-toggle aria-label="الوضع الليلي">☾</button><button class="hbtn" data-open-settings aria-label="الإعدادات">⚙</button></nav></div></header>'''
FAMS=["Noto Naskh Arabic","Noto Kufi Arabic","Amiri","Scheherazade New","Lateef","Cairo","Tajawal","Almarai","Reem Kufi","Aref Ruqaa","Markazi Text","Alexandria","El Messiri","Changa","Harmattan","Mada","Readex Pro","IBM Plex Sans Arabic","Noto Sans Arabic","Rubik","Baloo Bhaijaan 2","Lemonada"]
def settings_sheet(depth):
    tiles=''.join(f'<button class="ftile" data-font="{esc(f)}" style="font-family:\'{esc(f)}\'">بِسْمِ اللَّهِ — {esc(f)}</button>' for f in FAMS)
    return f'''<div class="sheet" id="settingsSheet" hidden><div class="sheet-in" role="dialog" aria-modal="true" aria-label="الإعدادات">
<div class="sheet-h"><b>الإعدادات</b><button class="x" data-close-settings aria-label="إغلاق">✕</button></div>
<div class="srow"><span>الوضع الليلي</span><button class="switch" data-theme-toggle aria-pressed="false"><i></i></button></div>
<div class="srow"><span>حجم الخط</span><span class="stepper"><button data-font-step="-1">أ−</button><b id="fsVal">19px</b><button data-font-step="1">أ+</button></span></div>
<div class="srow"><span>تباعد الأسطر</span><span class="stepper"><button data-lh-step="-1">−</button><b id="lhVal">1.95</b><button data-lh-step="1">+</button></span></div>
<div class="srow"><span>عرض العمود</span><span class="stepper"><button data-cw-step="-1">−</button><b id="cwVal">760px</b><button data-cw-step="1">+</button></span></div>
<div class="sblock"><div class="slabel">نوع الخط</div><div class="fgrid">{tiles}</div></div>
<div class="srow"><span>إعادة الضبط</span><button class="hbtn" data-reset>استعادة الافتراضي</button></div></div></div>'''
def page(title,body,depth=0):
    base='../'*depth
    return f'''<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title>
<link rel="stylesheet" href="{base}assets/fonts.css"><link rel="stylesheet" href="{base}assets/style.css"></head>
<body data-base="{base}">{body}<script src="{base}assets/app.js" defer></script></body></html>'''
# ---- per book pages
titles=[]; docs=[]; allflags=[]
for bi,b in enumerate(books):
    bid=b['id']; d=f'{ROOT}/books/{bid}'; os.makedirs(d,exist_ok=True)
    toc=''
    for c in b['chapters']:
        toc+=f'<li><a href="{c["slug"]}.html"><span class="tnum">{c["n"]}</span><span class="ttl">{esc(c.get("short") or c["title"])}</span><span class="tlen">ص {c["pages"][0] if c["pages"] else ""}</span></a></li>'
    bp=f'''{header(2,'الكتب')}
<main class="wrap booktop"><div class="bhero"><div class="cover big"><div class="cover-in">{cover_svg(b,b.get('seed',7))}</div></div>
<div class="binfo"><nav class="crumbs"><a href="../../index.html">الرئيسية</a> / <span>{esc(b.get('category') or 'كتاب')}</span></nav>
<h1>{esc(b['title'])}</h1><p class="bauth">{esc(b.get('author') or 'دار الإسلام')}</p>
<p class="bpub">{esc(b.get('publisher') or '')}</p>
<p class="bmeta">{len(b['chapters'])} بابًا · {b.get('page_count',0)} صفحة · <a href="{esc(b['source_url'])}" rel="noopener">المصدر</a></p>
<div class="bacts"><a class="btn primary" href="{b['chapters'][0]['slug']}.html">ابدأ القراءة</a><button class="btn" data-print>طباعة / PDF</button></div>
<p class="notice">النص مستخرج آليًا (OCR) من نسخة الناشر، وصُحّحت الآيات القرآنية على نص مصحف تنزيل. الآيات: {b['quality']['verse'].get('matched',0)} مطابقة، {b['quality']['verse'].get('flagged',0)} موسومة للمراجعة. <a href="../../review.html">تقرير الجودة</a></p></div></div>
<section class="sect"><div class="sect-head"><h2>الفهرس</h2><span class="count">{len(b['chapters'])}</span></div><ol class="artlist">{toc}</ol></section></main>
<footer class="foot"><p>مكتبة بيان</p></footer>{settings_sheet(2)}'''
    open(d+'/index.html','w').write(page(b['title'],bp,2))
    for ci,c in enumerate(b['chapters']):
        side=''.join(f'<li><a href="{x["slug"]}.html"{" class=on" if x["n"]==c["n"] else ""}>{x["n"]}. {esc(x.get("short") or x["title"][:40])}</a></li>' for x in b['chapters'])
        body=''.join(f'<{"p" if bl["t"]=="p" else "div"} class="{"" if bl["t"]=="p" else "v"}" data-b="{i}">{bl["h"]}</{"p" if bl["t"]=="p" else "div"}>' for i,bl in enumerate(c['blocks']))
        fns=''
        if c['footnotes']: fns='<div class="fn"><b>الهوامش</b>'+''.join(f'<p>{x}</p>' for x in c['footnotes'])+'</div>'
        pv=b['chapters'][ci-1] if ci>0 else None; nx=b['chapters'][ci+1] if ci+1<len(b['chapters']) else None
        pn=''
        if pv: pn+=f'<a href="{pv["slug"]}.html">→ السابق: {esc(pv.get("short") or pv["title"][:40])}</a>'
        if nx: pn+=f'<a href="{nx["slug"]}.html">التالي: {esc(nx.get("short") or nx["title"][:40])} ←</a>'
        sub=f'<p class="hsub">{esc(c["title"])}</p>' if (c.get('short') and c.get('short')!=c['title']) else ''
        cp=f'''{header(2,'الكتب')}
<div class="toolbar"><div class="tbin"><a href="index.html">الفهرس</a><button id="copyBtn">نسخ</button><button id="autoBtn">تقليب</button>
<a href="../../favorites.html">المفضلة</a><button data-print>طباعة/PDF</button><button data-font-step="-1">أ−</button><button data-font-step="1">أ+</button>
<button data-theme-toggle>☾</button><button data-open-settings>نوع الخط</button></div><div class="progress"><i id="prog"></i></div></div>
<main class="readwrap"><aside class="side"><h4>فهرس الكتاب</h4><ol>{side}</ol></aside>
<article class="article" id="article" data-book="{bid}" data-chapter="{c['slug']}" data-num="{c['n']}" data-total="{len(b['chapters'])}" data-title="{esc(c.get('short') or c['title'])}">
<div class="card"><div class="print-head"><b>مكتبة بيان</b><span>{esc(b['title'])} · الباب {c['n']} من {len(b['chapters'])}</span></div>
<nav class="crumbs"><a href="../../index.html">الرئيسية</a> / <a href="index.html">الفهرس</a> / الباب {c['n']} من {len(b['chapters'])}</nav>
<h1>{esc(c.get('short') or c['title'])}</h1>{sub}<div class="abody">{body}</div>{fns}
<div class="print-foot">المصدر: {esc(b['source_url'])}</div></div>
<div class="pn">{pn}</div>
<div class="srcbox">نص مستخرج آليًا (OCR). الصفحات الأصلية: {', '.join(str(p) for p in c['pages'])}.</div></article></main>
<footer class="foot"><p>مكتبة بيان</p></footer>{settings_sheet(2)}'''
        open(d+'/'+c['slug']+'.html','w').write(page(c.get('short') or c['title'],cp,2))
        titles.append([f"{bid}/{c['slug']}",c.get('short') or c['title'],str(c['n']),b.get('category') or 'كتاب',bi,b['title'][:40]])
        docs.append((c.get('short') or c['title'])+' '+re.sub(r'<[^>]+>','',' '.join(x['h'] for x in c['blocks'])))
# ---- search index
HAR=set('\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670\u0640\u06d6\u06dc\u06dd\u06de\u06df')
def snorm(s):
    s=''.join(c for c in s if c not in HAR)
    for a,bb in [('أ','ا'),('إ','ا'),('آ','ا'),('ٱ','ا'),('ى','ي'),('ة','ه'),('ؤ','و'),('ئ','ي')]: s=s.replace(a,bb)
    return re.sub(r'[^\u0621-\u064a0-9\s]',' ',s)
def b36(n):
    dg='0123456789abcdefghijklmnopqrstuvwxyz'; out=''
    while n: out=dg[n%36]+out; n//=36
    return out or '0'
post={}
for i,t in enumerate(docs):
    for w in set(x for x in snorm(t).split() if len(x)>=3): post.setdefault(w,[]).append(i)
vocab=sorted(post); ps=[]
for w in vocab:
    ids=post[w]; out=[];prev=0
    for i in ids: out.append(b36(i-prev)); prev=i
    ps.append(' '.join(out))
json.dump({'v':vocab,'p':ps,'n':len(docs)},open(ROOT+'/data/search-index.json','w'),ensure_ascii=False)
json.dump(titles,open(ROOT+'/data/titles.json','w'),ensure_ascii=False)
json.dump({str(i):re.sub(r'\s+',' ',d)[:2200] for i,d in enumerate(docs)},open(ROOT+'/data/texts.json','w'),ensure_ascii=False)
json.dump([{'id':b['id'],'title':b['title'],'author':b.get('author') or 'دار الإسلام','category':b.get('category') or 'كتاب',
            'chapters':len(b['chapters']),'pages':b.get('page_count',0),'blurb':'رسالة من سلسلة دار الإسلام.','seed':b.get('seed',7)} for b in books],
          open(ROOT+'/data/books.json','w'),ensure_ascii=False,indent=1)
# ---- home
cards=''
for b in books:
    cards+=f'''<a class="bcard" href="books/{b['id']}/index.html"><div class="cover"><div class="cover-in">{cover_svg(b,b.get('seed',7))}</div></div>
<div class="binfo"><span class="chip">{esc(b.get('category') or 'كتاب')}</span><h3>{esc(b['title'])}</h3>
<p class="bauth">{esc(b.get('author') or 'دار الإسلام')}</p>
<p class="bmeta">{len(b['chapters'])} بابًا · {b.get('page_count',0)} صفحة · الآيات: {b['quality']['verse'].get('matched',0)} مصححة</p></div></a>'''
tp=sum(b.get('page_count',0) for b in books); tc=sum(len(b['chapters']) for b in books)
home=f'''{header(0)}
<main class="wrap"><section class="hero"><h1>مكتبة بيان</h1>
<p class="lead">كتب عربية مقروءة كما ينبغي: نصّ نظيف، وفهرس حقيقي، وقارئ يعمل دون اتصال.</p>
<div class="stats"><div class="stat"><b>{len(books)}</b><span>كتابًا</span></div><div class="stat"><b>{tc}</b><span>بابًا</span></div><div class="stat"><b>{tp}</b><span>صفحة</span></div></div>
<div class="resume" id="resumeCard" hidden><span>كمّل من حيث وقفت</span><b id="resumeTitle"></b><a class="btn" id="resumeLink" href="#">أكمل القراءة</a></div>
<form class="bigsearch" action="search.html" method="get"><input name="q" type="search" placeholder="ابحث في نصوص الكتب…" aria-label="بحث"><button type="submit">ابحث</button></form></section>
<section class="sect"><div class="sect-head"><h2>كل الكتب</h2><span class="count">{len(books)}</span></div><div class="grid">{cards}</div></section></main>
<footer class="foot"><p>مكتبة بيان — نصوص مستخرجة آليًا، والآيات مصححة على مصحف تنزيل.</p></footer>{settings_sheet(0)}'''
open(ROOT+'/index.html','w').write(page('مكتبة بيان',home,0))
# ---- search + favourites
sp=f'''{header(0,'بحث')}<main class="wrap" style="padding-top:26px"><h1 style="color:var(--brand);font-size:24px">البحث في الكتب</h1>
<form class="bigsearch" action="search.html" method="get" style="margin:14px 0 20px"><input id="sq" name="q" type="search" placeholder="كلمة أو أكثر…"><button type="submit">ابحث</button></form>
<div id="sres"></div></main><footer class="foot"><p>البحث يعمل محليًا على فهرس مولّد من نصوص الكتب.</p></footer>{settings_sheet(0)}'''
open(ROOT+'/search.html','w').write(page('البحث',sp,0))
fv=f'''{header(0,'المفضلة')}<main class="wrap" style="padding-top:24px"><h1 style="color:var(--brand);font-size:24px">المفضلة والمقتطفات</h1>
<p class="lead" style="text-align:start">كل ما تحفظه يبقى على جهازك وحده.</p><div id="favlist"></div>
<div class="fact" style="margin-top:16px"><button class="btn" id="favExport">تصدير المفضلة</button><button class="btn" id="favClear">حذف الكل</button></div></main>
<footer class="foot"><p>مكتبة بيان</p></footer>{settings_sheet(0)}'''
open(ROOT+'/favorites.html','w').write(page('المفضلة',fv,0))
# ---- review
rows=''
for b in books:
    v=b['quality']['verse']
    rows+=f'''<tr><td><a href="books/{b['id']}/index.html">{esc(b['title'][:50])}</a></td><td>{v.get('spans',0)}</td><td>{v.get('matched',0)}</td><td>{v.get('flagged',0)}</td><td>{v.get('ref_mismatch',0)}</td><td>{len(b['chapters'])}</td><td>{b['structure'].get('source','')}</td></tr>'''
rp=f'''{header(0,'الجودة')}<main class="wrap" style="padding-top:24px"><h1 style="color:var(--brand);font-size:24px">تقرير الجودة</h1>
<p class="lead" style="text-align:start">الآيات صُحّحت على نص مصحف تنزيل. «موسومة» = لم تبلغ عتبة الثقة فتُركت كما استُخرجت. «مرجع مخالف» = النص طابق آية غير التي يشير إليها الكتاب المطبوع.</p>
<div style="overflow:auto"><table style="width:100%;border-collapse:collapse;font-size:14px;background:var(--card);border:1px solid var(--line)">
<thead><tr style="background:var(--vtint)"><th style="padding:8px;text-align:start">الكتاب</th><th>آيات</th><th>مطابقة</th><th>موسومة</th><th>مرجع مخالف</th><th>أبواب</th><th>مصدر الفهرس</th></tr></thead><tbody>{rows}</tbody></table></div></main>
<footer class="foot"><p>مكتبة بيان</p></footer>{settings_sheet(0)}'''
open(ROOT+'/review.html','w').write(page('تقرير الجودة',rp,0))
json.dump({'name':'مكتبة بيان','short_name':'بيان','dir':'rtl','lang':'ar','start_url':'./index.html','display':'standalone','background_color':'#f6f2e8','theme_color':'#0f5c4d'},open(ROOT+'/manifest.webmanifest','w'),ensure_ascii=False)
open(ROOT+'/sw.js','w').write("self.addEventListener('install',e=>self.skipWaiting());self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;e.respondWith(caches.open('bayan-v1').then(c=>c.match(e.request).then(r=>r||fetch(e.request).then(res=>{c.put(e.request,res.clone());return res}).catch(()=>r))))});")
print('multi-book site written:',len(books),'books,',len(titles),'chapters')
