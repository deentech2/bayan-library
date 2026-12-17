import re,urllib.request,os,json
FAMS=["Noto Naskh Arabic","Noto Kufi Arabic","Amiri","Scheherazade New","Lateef","Cairo","Tajawal","Almarai","Reem Kufi","Aref Ruqaa","Markazi Text","Alexandria","El Messiri","Changa","Harmattan","Mada","Readex Pro","IBM Plex Sans Arabic","Noto Sans Arabic","Rubik","Baloo Bhaijaan 2","Lemonada"]
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
out=['/* self-hosted Arabic families */']
man={}
os.makedirs('/downloads/library/assets/fonts',exist_ok=True)
for fam in FAMS:
    q=fam.replace(' ','+')
    url=f"https://fonts.googleapis.com/css2?family={q}:wght@400;700&display=swap"
    try:
        css=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=30).read().decode()
    except Exception as e:
        print('skip',fam,e); continue
    blocks=re.findall(r'/\*\s*([\w-]+)\s*\*/\s*@font-face\s*\{(.*?)\}', css, re.S)
    got=0
    for sub,body in blocks:
        if sub!='arabic': continue
        w=re.search(r'font-weight:\s*(\d+)',body).group(1)
        u=re.search(r'url\((https://[^)]+\.woff2)\)',body)
        if not u: continue
        fn=f"{fam.replace(' ','')}-{w}.woff2"
        p='/downloads/library/assets/fonts/'+fn
        if not os.path.exists(p):
            try:
                open(p,'wb').write(urllib.request.urlopen(urllib.request.Request(u.group(1),headers=UA),timeout=30).read())
            except Exception as e: print('dl fail',fn,e); continue
        got+=1
        out.append(f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{w};font-display:swap;src:url('fonts/{fn}') format('woff2');unicode-range:U+0600-06FF,U+0750-077F,U+0870-088E,U+0890-0891,U+0898-08E1,U+08E3-08FF,U+200C-200E,U+2010-2011,U+204F,U+2E41,U+FB50-FDFF,U+FE70-FE74,U+FE76-FEFC;}}")
    man[fam]=got
open('/downloads/library/assets/fonts.css','w').write('\n'.join(out))
print(json.dumps(man,ensure_ascii=False))
