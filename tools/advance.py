#!/usr/bin/env python3
"""Do as much pipeline work as fits in a time budget, then exit. Resumable."""
import sys,time,json,os
sys.path.insert(0,'/downloads/tools')
import pipeline as P
ROOT='/downloads'
def one_unit(d,st,pdf,pages):
    stage=st.get('stage','fetch')
    if stage=='fetch':
        P.fetch(d,st['url']); st['stage']='render'; return True
    if stage=='render':
        got=len([f for f in os.listdir(d+'/pages')]) if os.path.isdir(d+'/pages') else 0
        start=got+1
        if start>pages: st['stage']='ocr'; return True
        end=min(pages,start+39)
        os.makedirs(d+'/pages',exist_ok=True)
        P.run(['pdftoppm','-r','200','-gray','-png','-f',str(start),'-l',str(end),pdf,d+'/pages/p'])
        if end>=pages: st['stage']='ocr'
        return True
    if stage=='ocr':
        files=sorted(f for f in os.listdir(d+'/pages') if f.endswith('.png'))
        od=d+'/ocr'; os.makedirs(od,exist_ok=True)
        CH=22
        for s in range(0,len(files),CH):
            marker=od+f'/chunk_{s:04d}.jsonl'
            if os.path.exists(marker) and os.path.getsize(marker)>0: continue
            chunk=files[s:s+CH]
            cmd=[P.VENV]+[d+'/pages/'+f for f in chunk]+['--page','-o',od+f'/o_{s:04d}']
            P.run(cmd,timeout=600)
            src=od+f'/o_{s:04d}/book.jsonl'
            if os.path.exists(src):
                os.replace(src,marker); return True
            # ---- per-page retry with downscaling (OOM guard) ----
            import shutil
            from PIL import Image
            lines=[]
            for f in chunk:
                got=None
                for scale in (1.0,0.6,0.4):
                    tmp='/tmp/_pg.png'
                    if scale<1.0:
                        im=Image.open(d+'/pages/'+f)
                        im.resize((int(im.width*scale),int(im.height*scale)),Image.LANCZOS).save(tmp)
                        inp=tmp
                    else: inp=d+'/pages/'+f
                    r=P.run([P.VENV,inp,'--page','-o','/tmp/_one'],timeout=600)
                    if os.path.exists('/tmp/_one/book.jsonl'):
                        got=open('/tmp/_one/book.jsonl').read(); shutil.rmtree('/tmp/_one',ignore_errors=True); break
                    shutil.rmtree('/tmp/_one',ignore_errors=True)
                if got: lines.append(got.rstrip('\n'))
                else: lines.append(json.dumps({'page':0,'text':'','parts':{}}))
            open(marker,'w').write('\n'.join(lines)+'\n')
            return True
        st['stage']='merge'; return True
    if stage=='merge':
        pages=P.merge(d); st['verse']=P.verses(d,pages)
        json.dump(pages,open(d+'/pages_all.json','w'),ensure_ascii=False)
        st['stage']='build'; return True
    if stage=='build':
        pages=json.load(open(d+'/pages_all.json'))
        res,info=P.build_chapters(d,pages)
        if not res:
            st['status']='no-structure'; st['structure']=info; st['stage']='done'; return False
        starts,stream,src=res
        meta={'id':st['id'],'title':st['title'],'author':'','category':'',
              'source_url':st['url_page'],'publisher':'دار الإسلام — جمعية الدعوة والإرشاد وتوعية الجاليات بالربوة',
              'seed':abs(hash(st['id']))%97}
        book=P.make_book(d,meta,starts,stream,src)
        book['structure']=info; book['page_count']=len(pages)
        # quality gate
        chs=book['chapters']; tot=sum(len(c['blocks']) for c in chs) or 1
        share=max((len(c['blocks'])/tot for c in chs), default=1)
        thin=sum(1 for c in chs if len(c['blocks'])<2)
        vs=P.state(d).get('verse',{})
        book['quality']={'max_chapter_share':round(share,3),'thin_chapters':thin,
                         'chapters':len(chs),'verse':vs}
        publish = share<=0.35 and len(chs)>=3 and thin<=max(2,len(chs)//5)
        book['publishable']=publish
        info['publishable']=publish; info['max_share']=round(share,3); info['thin']=thin
        json.dump(book,open(d+'/book.json','w'),ensure_ascii=False)
        st['status']='built'; st['structure']=info; st['chapters']=len(book['chapters'])
        st['stage']='done'; return False
    return False
def main():
    i=int(sys.argv[1]); budget=float(sys.argv[2]) if len(sys.argv)>2 else 100
    import csv,re
    rows=list(csv.DictReader(open(ROOT+'/byenah-arabic-inventory-dc8441a6.csv',encoding='utf-8-sig')))
    books=[r for r in rows if r['Type'].strip()=='Book']
    row=books[i]; bid=re.search(r'/(\d+)$',row['Detail URL']).group(1)
    d=f'{ROOT}/work/{bid}'; os.makedirs(d,exist_ok=True)
    st=P.state(d)
    st.setdefault('id',bid); st.setdefault('title',row['Title (Arabic)']); st['url']=row['Direct PDF URL']; st['url_page']=row['Detail URL']
    st.setdefault('stage','fetch'); st.setdefault('status','pending')
    pdf=d+'/src.pdf'
    t0=time.time()
    while time.time()-t0<budget:
        if st.get('stage')=='done' or st.get('status')=='no-structure': break
        if st.get('stage')=='fetch':
            P.fetch(d,st['url']); st['stage']='render'
            info=P.run(['pdfinfo',pdf]).stdout
            st['pages']=int(re.search(r'Pages:\s+(\d+)',info).group(1))
            P.save_state(d,st); continue
        if not os.path.exists(pdf): P.save_state(d,st); break
        if 'pages' not in st:
            info=P.run(['pdfinfo',pdf]).stdout; st['pages']=int(re.search(r'Pages:\s+(\d+)',info).group(1))
        if not one_unit(d,st,pdf,st['pages']): P.save_state(d,st); break
        P.save_state(d,st)
    P.save_state(d,st)
    print(json.dumps({'id':bid,'stage':st.get('stage'),'status':st.get('status'),'pages':st.get('pages'),
                      'done_pngs':len([f for f in os.listdir(d+'/pages')]) if os.path.isdir(d+'/pages') else 0,
                      'chunks':len([f for f in os.listdir(d+'/ocr') if f.startswith('chunk_')]) if os.path.isdir(d+'/ocr') else 0,
                      'chapters':st.get('chapters')},ensure_ascii=False))
main()
