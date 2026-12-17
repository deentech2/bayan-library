#!/usr/bin/env python3
"""OCR the next block of pages for a book, writing chunk_<start>.jsonl. Usage: ocrnext.py <id> [pages]"""
import sys,os,subprocess,json
d=f'/downloads/work/{sys.argv[1]}'
N=int(sys.argv[2]) if len(sys.argv)>2 else 10
files=sorted(f for f in os.listdir(d+'/pages') if f.endswith('.png'))
od=d+'/ocr'; os.makedirs(od,exist_ok=True)
done=set()
for f in os.listdir(od):
    if f.startswith('chunk_') and f.endswith('.jsonl'):
        st=int(f[6:10]); cnt=sum(1 for _ in open(od+'/'+f)); done.update(range(st,st+cnt))
nxt=None
for i,f in enumerate(files):
    if i not in done: nxt=i; break
if nxt is None:
    print('ALL DONE',len(files)); sys.exit(0)
chunk=files[nxt:nxt+N]
r=subprocess.run(['/downloads/wq-venv/bin/waraqa']+[d+'/pages/'+f for f in chunk]+['--page','-o',od+f'/o_{nxt:04d}'],
                 capture_output=True,text=True)
src=od+f'/o_{nxt:04d}/book.jsonl'
if os.path.exists(src):
    os.replace(src,od+f'/chunk_{nxt:04d}.jsonl')
    print(json.dumps({'done':nxt+len(chunk),'total':len(files)}))
else:
    # per-page retry with downscaling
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
            rr=subprocess.run(['/downloads/wq-venv/bin/waraqa',inp,'--page','-o','/tmp/_one'],capture_output=True,text=True)
            if os.path.exists('/tmp/_one/book.jsonl'):
                got=open('/tmp/_one/book.jsonl').read(); break
        lines.append(got.rstrip('\n') if got else json.dumps({'page':0,'text':'','parts':{}}))
        import shutil; shutil.rmtree('/tmp/_one',ignore_errors=True)
    open(od+f'/chunk_{nxt:04d}.jsonl','w').write('\n'.join(lines)+'\n')
    print(json.dumps({'done':nxt+len(chunk),'total':len(files),'retried':True}))
