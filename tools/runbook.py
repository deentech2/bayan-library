#!/usr/bin/env python3
"""End-to-end for one book id: render -> OCR chunks -> merge/verses/chapters.
Usage: runbook.py <id> [budget_seconds] [chunk_pages]
Resumable via work/<id>/state.json."""
import sys,os,json,time,subprocess,re,shutil
sys.path.insert(0,'/downloads/tools')
import pipeline as P
from PIL import Image
D=lambda i:f'/downloads/work/{i}'
def ocr_one(d,f,od,tag):
    for scale in (1.0,0.6,0.4):
        tmp='/tmp/_pg.png'
        if scale<1.0:
            im=Image.open(d+'/pages/'+f); im.resize((int(im.width*scale),int(im.height*scale)),Image.LANCZOS).save(tmp); inp=tmp
        else: inp=d+'/pages/'+f
        subprocess.run([P.VENV,inp,'--page','-o','/tmp/_one'],capture_output=True,text=True)
        if os.path.exists('/tmp/_one/book.jsonl'):
            got=open('/tmp/_one/book.jsonl').read(); shutil.rmtree('/tmp/_one',ignore_errors=True); return got.rstrip('\n')
        shutil.rmtree('/tmp/_one',ignore_errors=True)
    return json.dumps({'page':0,'text':'','parts':{}})
def main():
    bid=sys.argv[1]; budget=float(sys.argv[2]) if len(sys.argv)>2 else 90; CH=int(sys.argv[3]) if len(sys.argv)>3 else 10
    d=D(bid); st=P.state(d); t0=time.time()
    pdf=d+'/src.pdf'
    if 'pages' not in st:
        info=P.run(['pdfinfo',pdf]).stdout; st['pages']=int(re.search(r'Pages:\s+(\d+)',info).group(1)); P.save_state(d,st)
    # render
    os.makedirs(d+'/pages',exist_ok=True)
    have=len([f for f in os.listdir(d+'/pages') if f.endswith('.png')])
    while have<st['pages'] and time.time()-t0<budget:
        s=have+1; e=min(st['pages'],have+30)
        P.run(['pdftoppm','-r','200','-gray','-png','-f',str(s),'-l',str(e),pdf,d+'/pages/p'])
        have=len([f for f in os.listdir(d+'/pages') if f.endswith('.png')])
    # ocr
    files=sorted(f for f in os.listdir(d+'/pages') if f.endswith('.png'))
    od=d+'/ocr'; os.makedirs(od,exist_ok=True)
    done=set()
    for f in os.listdir(od):
        if f.startswith('chunk_') and f.endswith('.jsonl'):
            s0=int(f[6:10]); n=sum(1 for _ in open(od+'/'+f)); done.update(range(s0,s0+n))
    while time.time()-t0<budget:
        nxt=next((i for i in range(len(files)) if i not in done),None)
        if nxt is None: break
        chunk=files[nxt:nxt+CH]
        r=subprocess.run([P.VENV]+[d+'/pages/'+f for f in chunk]+['--page','-o',od+f'/o_{nxt:04d}'],capture_output=True,text=True)
        src=od+f'/o_{nxt:04d}/book.jsonl'
        if os.path.exists(src):
            os.replace(src,od+f'/chunk_{nxt:04d}.jsonl')
        else:
            lines=[ocr_one(d,f,od,nxt) for f in chunk]
            open(od+f'/chunk_{nxt:04d}.jsonl','w').write('\n'.join(lines)+'\n')
        done.update(range(nxt,nxt+len(chunk)))
        if time.time()-t0>budget-15: break
    # build if all pages done
    if len(done)>=len(files):
        pages=P.merge(d)
        st['verse']=P.verses(d,pages)
        json.dump(pages,open(d+'/pages_all.json','w'),ensure_ascii=False)
        res,info=P.build_chapters(d,pages)
        if res:
            starts,stream,src=res
            meta={k:st.get(k,'') for k in ('id','title','author','category')}
            meta.update({'id':bid,'source_url':st.get('url_page',''),'publisher':'دار الإسلام — جمعية الدعوة والإرشاد وتوعية الجاليات بالربوة','seed':abs(hash(bid))%97})
            book=P.make_book(d,meta,starts,stream,src)
            book['structure']=info; book['page_count']=len(pages)
            chs=book['chapters']; tot=sum(len(c['blocks']) for c in chs) or 1
            share=max((len(c['blocks'])/tot for c in chs),default=1)
            thin=sum(1 for c in chs if len(c['blocks'])<2)
            book['quality']={'max_chapter_share':round(share,3),'thin_chapters':thin,'chapters':len(chs),'verse':st['verse']}
            book['publishable']= share<=0.35 and len(chs)>=3 and thin<=max(2,len(chs)//5)
            info['publishable']=book['publishable']
            json.dump(book,open(d+'/book.json','w'),ensure_ascii=False)
            st['status']='built'; st['chapters']=len(chs); st['structure']=info
        else:
            st['status']='no-structure'; st['structure']=info
        P.save_state(d,st)
    P.save_state(d,st)
    print(json.dumps({'id':bid,'pages':st['pages'],'ocr_done':len(done),'status':st.get('status'),'chapters':st.get('chapters')},ensure_ascii=False))
main()
