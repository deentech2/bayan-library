(function(){
'use strict';
var FS=[16,17,18,19,20,22,24], LH=[1.7,1.85,1.95,2.1], CW=[640,760,1080];
var S={fs:3,lh:2,cw:1,font:''};
function store(k,v){try{localStorage.setItem(k,v)}catch(e){}}
function read(k){try{return localStorage.getItem(k)}catch(e){return null}}
function toast(msg){var t=document.createElement('div');t.className='toast';t.textContent=msg;document.body.appendChild(t);requestAnimationFrame(function(){t.classList.add('on')});setTimeout(function(){t.classList.remove('on');setTimeout(function(){t.remove()},250)},1600)}
function load(){
  S.fs=+(read('fs')||3);S.lh=+(read('lh')||2);S.cw=+(read('cw')||1);S.font=read('font')||'';
  var th=read('theme');
  var q=new URLSearchParams(location.search).get('theme');
  if(q==='dark'||q==='light') th=q;
  if(th==='dark') document.documentElement.setAttribute('data-theme','dark');
  apply();
}
function apply(){
  var r=document.documentElement;
  r.style.setProperty('--reading',FS[S.fs]+'px');
  r.style.setProperty('--lh',LH[S.lh]);
  r.style.setProperty('--col',CW[S.cw]+'px');
  if(S.font){r.style.setProperty('--font-body',"'"+S.font+"',serif");r.style.setProperty('--font-head',"'"+S.font+"',sans-serif")}
  else{r.style.removeProperty('--font-body');r.style.removeProperty('--font-head')}
  var a=document.getElementById('fsVal'),b=document.getElementById('lhVal'),c=document.getElementById('cwVal');
  if(a)a.textContent=FS[S.fs]+'px'; if(b)b.textContent=LH[S.lh].toFixed(2); if(c)c.textContent=CW[S.cw]+'px';
  document.querySelectorAll('.ftile').forEach(function(el){el.classList.toggle('on',el.getAttribute('data-font')===S.font)});
  document.querySelectorAll('[data-theme-toggle]').forEach(function(el){
    var dark=document.documentElement.getAttribute('data-theme')==='dark';
    el.setAttribute('aria-pressed',dark?'true':'false'); if(el.textContent.trim()==='☾')el.textContent=dark?'☀':'☾';
  });
}
function stepFont(d){S.fs=Math.max(0,Math.min(FS.length-1,S.fs+d));store('fs',S.fs);apply();toast('حجم الخط: '+FS[S.fs]+'px')}
function stepLh(d){S.lh=Math.max(0,Math.min(LH.length-1,S.lh+d));store('lh',S.lh);apply()}
function stepCw(d){S.cw=Math.max(0,Math.min(CW.length-1,S.cw+d));store('cw',S.cw);apply()}
function toggleTheme(){var r=document.documentElement,d=r.getAttribute('data-theme')==='dark';r.setAttribute('data-theme',d?'light':'dark');store('theme',d?'light':'dark');apply()}
document.addEventListener('click',function(e){
  var t=e.target.closest('[data-font-step],[data-lh-step],[data-cw-step],[data-theme-toggle],[data-open-settings],[data-close-settings],[data-reset],[data-font],[data-print],[data-toc]');
  if(!t)return;
  if(t.hasAttribute('data-font-step'))stepFont(+t.getAttribute('data-font-step'));
  else if(t.hasAttribute('data-lh-step'))stepLh(+t.getAttribute('data-lh-step'));
  else if(t.hasAttribute('data-cw-step'))stepCw(+t.getAttribute('data-cw-step'));
  else if(t.hasAttribute('data-theme-toggle'))toggleTheme();
  else if(t.hasAttribute('data-open-settings')){var s=document.getElementById('settingsSheet');if(s)s.hidden=false}
  else if(t.hasAttribute('data-close-settings')){var s2=document.getElementById('settingsSheet');if(s2)s2.hidden=true}
  else if(t.hasAttribute('data-reset')){S={fs:3,lh:2,cw:1,font:''};store('fs',3);store('lh',2);store('cw',1);store('font','');apply();toast('تمت استعادة الإعدادات')}
  else if(t.hasAttribute('data-font')){var f=t.getAttribute('data-font');S.font=(S.font===f?'':f);store('font',S.font);apply()}
  else if(t.hasAttribute('data-print'))window.print();
  else if(t.hasAttribute('data-toc')){var sh=document.getElementById('settingsSheet');if(sh)sh.hidden=false}
});
document.addEventListener('click',function(e){
  var s=document.getElementById('settingsSheet');
  if(s&&!s.hidden&&e.target===s)s.hidden=true;
});
/* reading position: per book + chapter */
var art=document.getElementById('article');
if(art){
  var bookId=art.getAttribute('data-book'),chId=art.getAttribute('data-chapter'),chNum=+art.getAttribute('data-num'),chTotal=+art.getAttribute('data-total');
  var key='pos:'+bookId, timer=null;
  function save(){
    var blocks=[].slice.call(document.querySelectorAll('.abody [data-b]'));
    var y=window.scrollY||document.documentElement.scrollTop, cur=0;
    blocks.forEach(function(b){if(b.getBoundingClientRect().top<120)cur=+b.getAttribute('data-b')});
    var rec={chapter:chId,n:chNum,y:y,block:cur,title:art.getAttribute('data-title'),t:Date.now()};
    store(key,JSON.stringify(rec));
  }
  window.addEventListener('scroll',function(){clearTimeout(timer);timer=setTimeout(save,600)},{passive:true});
  window.addEventListener('beforeunload',save);
  /* restore */
  var raw=read(key);
  if(raw){
    try{var rec=JSON.parse(raw);
      if(rec.chapter===chId&&Date.now()-rec.t<120*864e5){
        var el=document.querySelector('.abody [data-b="'+rec.block+'"]');
        if(el){setTimeout(function(){el.scrollIntoView({block:'start'});el.classList.add('hl');setTimeout(function(){el.classList.remove('hl')},4200);toast('رجعت للمكان اللي وقفت عنده')},120)}
        else if(rec.y){setTimeout(function(){window.scrollTo(0,rec.y)},120)}
      }
    }catch(e){}
  }
  /* deep link ?h=block */
  var h=new URLSearchParams(location.search).get('h');
  if(h){var el2=document.querySelector('.abody [data-b="'+h+'"]');if(el2){el2.scrollIntoView({block:'center'});el2.classList.add('hl')}}
  /* progress */
  var bar=document.getElementById('prog');
  function prog(){var doc=document.documentElement,h=doc.scrollHeight-window.innerHeight,p=h>0?Math.min(100,Math.max(0,(window.scrollY/h)*100)):0;if(bar)bar.style.width=p+'%'}
  window.addEventListener('scroll',prog,{passive:true});prog();
  /* copy */
  var cp=document.getElementById('copyBtn');
  if(cp)cp.addEventListener('click',function(){var txt=art.innerText;navigator.clipboard.writeText(txt).then(function(){toast('تم نسخ نص الباب')},function(){toast('تعذّر النسخ')})});
}
/* resume card on home */
var rc=document.getElementById('resumeCard');
if(rc){
  for(var i=0;i<localStorage.length;i++){
    var k=localStorage.key(i);
    if(k&&k.indexOf('pos:')===0){
      try{var rec=JSON.parse(localStorage.getItem(k));
        if(rec&&Date.now()-rec.t<120*864e5&&rec.title){
          document.getElementById('resumeTitle').textContent=rec.title;
          document.getElementById('resumeLink').setAttribute('href','books/'+k.slice(4)+'/'+rec.chapter+'.html');
          rc.hidden=false;break;
        }
      }catch(e){}
    }
  }
}
load();
})();
/* ============ reader extras: search UX, auto-scroll, favourites ============ */
(function(){
'use strict';
var HAR=/[\u064B-\u0652\u0670\u0640\u06D6-\u06ED]/g;
function toast2(m){var t=document.createElement('div');t.className='toast';t.textContent=m;document.body.appendChild(t);requestAnimationFrame(function(){t.classList.add('on')});setTimeout(function(){t.classList.remove('on');setTimeout(function(){t.remove()},250)},1800)}

/* ---------- search page ---------- */
/*==SEARCHCORE-START==*/
function nrm(s){return (s||'').replace(HAR,'').replace(/[أإآٱ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/ؤ/g,'و').replace(/ئ/g,'ي')}
function esc(s){return s.replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function cls(ch){
  var A='[أإآٱا]',Y='[يى]',H='[ةه]',W='[ؤو]',I='[ئي]';
  var m={'ا':A,'أ':A,'إ':A,'آ':A,'ٱ':A,'ي':Y,'ى':Y,'ة':H,'ه':H,'ؤ':W,'و':'[ؤو]','ئ':I,'ء':'[ء]'};
  return m[ch]||ch.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
}
function rx(term){return new RegExp(term.split('').map(cls).join('[\\u064B-\\u0652\\u0670\\u0640]*'),'g')}
function phraseRe(raw){
  var w=(raw||'').trim().split(/\s+/).filter(function(x){return x.length});
  if(w.length<2) return null;
  var body=w.map(function(x){return x.split('').map(cls).join('[\\u064B-\\u0652\\u0670\\u0640]*')})
            .join('[\\s\\u064B-\\u0652\\u0670\\u0640\\u06D6-\\u06ED]+');
  return new RegExp(body,'g');
}
  function lev(a,b,max){
    if(Math.abs(a.length-b.length)>max) return max+1;
    var prev=new Array(b.length+1),cur=new Array(b.length+1),i,j;
    for(j=0;j<=b.length;j++) prev[j]=j;
    for(i=1;i<=a.length;i++){
      cur[0]=i; var best=cur[0];
      for(j=1;j<=b.length;j++){
        cur[j]=Math.min(prev[j]+1,cur[j-1]+1,prev[j-1]+(a[i-1]===b[j-1]?0:1));
        if(cur[j]<best) best=cur[j];
      }
      if(best>max) return max+1;
      var tmp=prev; prev=cur; cur=tmp;
    }
    return prev[b.length];
  }
  function gramsOf(w){
    var g=[],i;
    if(w.length<=4){for(i=0;i<w.length-1;i++)g.push(w.substr(i,2))}
    else{for(i=0;i<w.length-2;i++)g.push(w.substr(i,3))}
    return g;
  }
  function fuzzyCandidates(w,fzi,vocab){
    if(!fzi||!Object.keys(fzi).length) return [];
    var gs=gramsOf(w), seen={}, shared={}, i, k;
    for(i=0;i<gs.length;i++){
      var enc=fzi[gs[i]]; if(!enc) continue;
      var arr=enc.split(' '),acc=0;
      for(k=0;k<arr.length;k++){acc+=parseInt(arr[k],36);shared[acc]=(shared[acc]||0)+1}
    }
    var maxd=w.length<=3?0:(w.length<=5?1:2);   // short words are too easy to confuse
    var need=Math.max(1,Math.min(2,gs.length-1));
    var cands=[];
    Object.keys(shared).forEach(function(id){
      if(shared[id]<need) return;
      var v=vocab[id]; if(!v) return;
      if(maxd>0 && v.substr(0,2)!==w.substr(0,2)) return;   // OCR rarely changes the opening letters
      var d=lev(w,v,maxd);
      if(d<=maxd) cands.push({i:+id,w:v,d:d,s:shared[id]});
    });
    cands.sort(function(a,b){return a.d-b.d||b.s-a.s});
    return cands.slice(0,40);
  }
function searchRun(q, idx, titles, texts, fzi, tidx){
  tidx=tidx||{};
  var t0=(typeof performance!=='undefined'&&performance.now)?performance.now():Date.now();
  texts=texts||{};
  var terms=nrm(q).split(/\s+/).filter(function(w){return w.length>=2});
  var score={},hitExact={},hits={},ti=0,fuzzyUsed=[];
  function addDoc(i,w,weight,term){score[i]=(score[i]||0)+weight;
    if(term!==undefined){hits[i]=hits[i]||{};hits[i][term]=1}}
  terms.forEach(function(w){
    var found=false, tix=ti++;
    idx.v.forEach(function(v,i){
      if(v.indexOf(w)===0){var arr=idx.p[i].split(' '),acc=0;
        arr.forEach(function(d){acc+=parseInt(d,36);addDoc(acc,w,v===w?4:2,tix)});
        found=true}
    });
    hitExact[w]=found;
  });
  terms.forEach(function(w){
    if(hitExact[w] && Object.keys(score).length>200) return;
    var cand=fuzzyCandidates(w,fzi,idx.v).filter(function(c){return c.w!==w});
    if(!cand.length) return;
    fuzzyUsed.push(w+'\u2192'+cand[0].w);
    var tix2=ti++;
    cand.forEach(function(c){
      var arr=idx.p[c.i].split(' '),acc=0;
      arr.forEach(function(d){acc+=parseInt(d,36);addDoc(acc,c.w,c.d===0?3:c.d===1?1.6:0.8,tix2)});
    });
  });
  // words that appear in a chapter title or in the book's own title carry more weight
  // than the same words buried in the body, so a book name finds that book first
  function docsFor(map,w){
    if(!map||!map[w]) return [];
    var out=[],acc=0,arr=map[w].split(' ');
    for(var i=0;i<arr.length;i++){acc+=parseInt(arr[i],36);out.push(acc)}
    return out;
  }
  terms.forEach(function(w){
    docsFor(tidx.ct,w).forEach(function(i){ if(score[i]) score[i]+=8 });
    docsFor(tidx.bt,w).forEach(function(i){ if(score[i]) score[i]+=6 });
  });
  var phr=phraseRe(q);
  if(phr){
    Object.keys(score).forEach(function(k){
      var tx=texts[k]||''; phr.lastIndex=0;
      if(phr.test(tx)) score[k]+=60;
      var tt=(titles[k]||[])[1]||''; phr.lastIndex=0;
      if(phr.test(tt)) score[k]+=40;
      var bt=(titles[k]||[])[5]||''; phr.lastIndex=0;
      if(phr.test(bt)) score[k]+=220;         // the query is the book's own name: that book wins
    });
  }
  var corrected=[];
  terms.forEach(function(w){ if(!hitExact[w]){ var c=fuzzyCandidates(w,fzi,idx.v); if(c.length) corrected.push(c[0].w) } });
  if(corrected.length) Object.keys(score).forEach(function(k){
    var tt=(titles[k]||[])[1]||'';
    for(var z=0;z<corrected.length;z++) if(tt.indexOf(corrected[z])>=0){score[k]+=2;break}
  });
  var need={};Object.keys(hits).forEach(function(k){need[k]=Object.keys(hits[k]).length});
  var maxNeed=Math.max.apply(null,[1].concat(Object.keys(need).map(function(k){return need[k]})));
  // covering every query word beats any title bonus for covering one of them
  Object.keys(score).forEach(function(k){ if(maxNeed>1 && need[k]===maxNeed) score[k]+=80*(need[k]-1); });
  // explicit tiers, as the parent asked: a chapter title carrying the phrase, then a book
  // title, then the body, then plain word coverage, then fuzzy. Inside a tier the shorter
  // title wins and then the denser match.
  function nz(x){return (x||'').replace(/[\u064B-\u0652\u0670\u0640\u0653-\u0655]/g,'').replace(/\s+/g,' ').trim()}
  var qn=nz(q);
  var ranked=Object.keys(score).map(function(k){
    var t=titles[k]||[], tt=t[1]||'', bt=t[5]||'', tx=texts[k]||'';
    var tier=5;
    if(qn){
      var inTitle=nz(tt).indexOf(qn)>=0;
      var inBook=nz(bt).indexOf(qn)>=0;
      var inText=tx?nz(tx).indexOf(qn)>=0:false;
      if(inTitle) tier=1; else if(inBook) tier=2; else if(inText) tier=3;
    }
    if(tier===5 && need[k]===terms.length) tier=4;
    return {i:+k,s:score[k],tier:tier,tl:tt.length||999,dens:score[k]/Math.max(1,tt.length)};
  });
  ranked.sort(function(a,b){
    if(a.tier!==b.tier) return a.tier-b.tier;
    if(a.tier===1||a.tier===2){ if(a.tl!==b.tl) return a.tl-b.tl; }
    if(Math.abs(a.dens-b.dens)>0.001) return b.dens-a.dens;
    return b.s-a.s;
  });
  var out=ranked.map(function(x){return {i:x.i,s:x.s}}).slice(0,60);
  var ms=Math.round(((typeof performance!=='undefined'&&performance.now)?performance.now():Date.now())-t0);
  return {out:out,ms:ms,fuzzyUsed:fuzzyUsed,terms:terms,phr:phr,score:score,hits:hits,need:need,maxNeed:maxNeed};
}
/*==SEARCHCORE-END==*/

var box=document.getElementById('sres');
if(box){
  if('scrollRestoration' in history) history.scrollRestoration='manual';
  var q=(new URLSearchParams(location.search).get('q')||'').trim();
  var inp=document.getElementById('sq'); if(inp) inp.value=q;
  var skey='search:'+q;
  function snippet(text,terms,phr){
    var best=-1,blen=0;
    if(phr){phr.lastIndex=0;var pm=phr.exec(text);if(pm){best=pm.index;blen=pm[0].length}}
    if(best<0){
      terms.forEach(function(t){
        var r=rx(t); r.lastIndex=0; var m=r.exec(text);
        if(m&&(best<0||m.index<best)){best=m.index;blen=m[0].length}
      });
    }
    if(best<0) return esc(text.slice(0,180))+(text.length>180?'…':'');
    var start=Math.max(0,best-80), end=Math.min(text.length,best+blen+160);
    return (start>0?'…':'')+hl(text.slice(start,end),terms,phr)+(end<text.length?'…':'');
  }
  function hl(raw,terms,phr){
    var parts=[],last=0,m;
    if(phr){phr.lastIndex=0;
      while((m=phr.exec(raw))!==null){
        if(m.index>last) parts.push({t:raw.slice(last,m.index),p:false});
        parts.push({t:m[0],p:true}); last=m.index+m[0].length;
        if(m.index===phr.lastIndex) phr.lastIndex++;
      }
    }
    if(last<raw.length) parts.push({t:raw.slice(last),p:false});
    if(!parts.length) parts.push({t:raw,p:false});
    return parts.map(function(x){
      if(x.p) return '<mark class="hl-q">'+esc(x.t)+'</mark>';
      var s2=esc(x.t);
      terms.forEach(function(t){
        if(t.length<2)return;
        s2=s2.replace(rx(t),function(mm){return '<mark class="hl-q">'+mm+'</mark>'});
      });
      return s2;
    }).join('');
  }
  if(q){
    // never leave the result area blank while the index loads: a cold first paint
    // must not look like "no results"
    box.innerHTML='<p class="lead" id="sloading">جارٍ البحث…</p>';
    document.body.setAttribute('data-search-ready','0');
    var t0=(window.performance&&performance.now)?performance.now():Date.now();
    var tFetch=(window.performance&&performance.now)?performance.now():Date.now();
    Promise.all([
      fetch('data/search-index.json').then(function(r){return r.json()}),
      fetch('data/titles.json').then(function(r){return r.json()}),
      fetch('data/search-fz.json').then(function(r){return r.json()}).catch(function(){return {}}),
      fetch('data/search-titles.json').then(function(r){return r.json()}).catch(function(){return {}})
    ]).then(function(res){
      var idx=res[0],titles=res[1],fzi=res[2],tidx=res[3],texts={};
      var R=searchRun(q,idx,titles,texts,fzi,tidx);
      var out=R.out, fuzzyUsed=R.fuzzyUsed, terms=R.terms, phr=R.phr;
      var ms=R.ms;
      document.body.setAttribute('data-search-ready','1');
      if(!out.length){box.innerHTML='<p class="lead">لا نتائج عن «'+esc(q)+'».</p>';return}
      document.body.setAttribute('data-search-ms',ms);   // measurement, not furniture
      document.body.setAttribute('data-search-load-ms',Math.round(((window.performance&&performance.now)?performance.now():Date.now())-tFetch));
      var shown=out.slice(0,20), rest=out.slice(20);
      box.innerHTML='<p class="rcount">'+out.length+' نتيجة عن «'+esc(q)+'»</p>'+shown.map(function(o){
        var t=titles[o.i]||[], txt=(texts[o.i]||'');
        var sn=txt?snippet(txt,terms,phr):'';
        return '<a class="rescard" href="books/'+t[0]+'.html?q='+encodeURIComponent(q)+'">'
          +'<b>'+esc(t[1]||'')+'</b>'
          +'<span class="rmeta">'+(t[5]?esc(t[5])+' · ':'')+'الباب '+esc(t[2]||'')+'</span>'
          +(sn?'<p class="rsnip">'+sn+'</p>':'')+'</a>';
      }).join('')+(rest.length?'<button id="moreRes" class="btn">المزيد ('+rest.length+')</button><div id="moreBox"></div>':'');
      var mb=document.getElementById('moreRes');
      if(mb) mb.addEventListener('click',function(){
        document.getElementById('moreBox').innerHTML=rest.map(function(o){
          var t=titles[o.i]||[];
          return '<a class="rescard" href="books/'+t[0]+'.html?q='+encodeURIComponent(q)+'">'
            +'<b>'+esc(t[1]||'')+'</b>'
            +'<span class="rmeta">'+(t[5]?esc(t[5])+' · ':'')+'الباب '+esc(t[2]||'')+'</span></a>';
        }).join('');
        mb.parentNode.removeChild(mb);
      });
      if(window.console&&console.log) console.log('[search] '+q+' → '+out.length+' results in '+ms+' ms', fuzzyUsed);
      // snippets need the chapter text; fetch it after the results are on screen
      fetch('data/texts.json').then(function(r){return r.json()}).then(function(tx){
        var snips=box.querySelectorAll('.rsnip');
        out.forEach(function(o,n){
          var t=titles[o.i]||[], raw=tx[o.i]||'';
          if(!raw) return;
          var el=box.querySelectorAll('a.rescard')[n];
          if(!el) return;
          var p=el.querySelector('.rsnip');
          if(!p){p=document.createElement('p');p.className='rsnip';el.appendChild(p)}
          p.innerHTML=snippet(raw,terms,phr);
        });
      }).catch(function(){});
      var y=sessionStorage.getItem(skey);
      if(y) setTimeout(function(){window.scrollTo(0,+y)},60);
    }).catch(function(){
      document.body.setAttribute('data-search-ready','error');
      box.innerHTML='<p class="lead">تعذّر تحميل فهرس البحث. <button id="sretry" class="btn">إعادة المحاولة</button></p>';
      var rb=document.getElementById('sretry');
      if(rb) rb.addEventListener('click',function(){location.reload()});
    });
  }
  var st=null;
  window.addEventListener('scroll',function(){clearTimeout(st);st=setTimeout(function(){sessionStorage.setItem(skey,window.scrollY)},200)},{passive:true});
  document.addEventListener('click',function(e){
    var a=e.target.closest('a.rescard');
    if(a){sessionStorage.setItem(skey,window.scrollY);sessionStorage.setItem('searchq',q)}
  });
}

/* ---------- highlight query inside a chapter ---------- */
var art=document.getElementById('article');
if(art){
  var qq=new URLSearchParams(location.search).get('q');
  if(qq){
    var terms=nrm(qq).split(/\s+/).filter(function(w){return w.length>=2});
    var roots=[art.querySelector('h1'),art.querySelector('.hsub'),art.querySelector('.abody')].filter(Boolean);
    if(!roots.length) roots=[art];
    var nodes=[];
    roots.forEach(function(root){
      var walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,null);
      while(walker.nextNode())nodes.push(walker.currentNode);
    });
    var first=null;
    nodes.forEach(function(node){
      var raw=node.nodeValue;
      var hit=false;
      terms.forEach(function(t){ var r=rx(t); r.lastIndex=0; if(r.test(raw)) hit=true });
      if(!hit)return;
      var frag=document.createDocumentFragment(), i=0;
      var pre=(terms.length>1)?terms.map(function(t){return t.split('').map(cls).join('[\\u064B-\\u0652\\u0670\\u0640]*')}).join('[\\s\\u064B-\\u0652\\u0670\\u0640]+'):null;
      var alts=(pre?[pre]:[]).concat(terms.map(function(t){return t.split('').map(cls).join('[\\u064B-\\u0652\\u0670\\u0640]*')}));
      var re=new RegExp('('+alts.join('|')+')','g');
      var m,last=0;
      while((m=re.exec(raw))!==null){
        frag.appendChild(document.createTextNode(raw.slice(last,m.index)));
        var mk=document.createElement('mark');mk.className='hl-q';mk.textContent=m[0];frag.appendChild(mk);
        if(!first)first=mk; last=m.index+m[0].length;
        if(m[0].length===0)break;
      }
      frag.appendChild(document.createTextNode(raw.slice(last)));
      node.parentNode.replaceChild(frag,node);
    });
    if(first)setTimeout(function(){first.scrollIntoView({block:'center'})},150);
  }

  /* ---------- copy: selection first, else chapter ---------- */
  var cp=document.getElementById('copyBtn');
  if(cp)cp.addEventListener('click',function(){
    var sel=window.getSelection().toString().trim();
    var txt=sel||art.innerText;
    navigator.clipboard.writeText(txt).then(function(){toast2(sel?'تم نسخ المقطع':'تم نسخ نص الباب')},function(){toast2('تعذّر النسخ')});
  });

  /* ---------- save selection to favourites ---------- */
  var fbar=document.createElement('button');
  fbar.className='favfloat';fbar.type='button';fbar.textContent='أضف للمفضلة';
  document.body.appendChild(fbar);
  var lastSel='';
  document.addEventListener('selectionchange',function(){
    var sel=window.getSelection().toString().trim();
    if(sel.length>12&&art.contains(window.getSelection().anchorNode)){lastSel=sel;fbar.classList.add('on')}
    else if(!sel){fbar.classList.remove('on')}
  });
  fbar.addEventListener('click',function(){
    var sel=(window.getSelection().toString().trim()||lastSel);
    if(!sel)return;
    var blocks=[].slice.call(document.querySelectorAll('.abody [data-b]'));
    var cur=0,node=window.getSelection().anchorNode;
    var el=node&&(node.nodeType===1?node:node.parentElement);
    if(el){var b=el.closest('[data-b]');if(b)cur=+b.getAttribute('data-b')}
    var favs=[];try{favs=JSON.parse(localStorage.getItem('favs')||'[]')}catch(e){}
    favs.unshift({id:Date.now(),book:art.getAttribute('data-book'),chapter:art.getAttribute('data-chapter'),
      chapterTitle:art.getAttribute('data-title'),n:art.getAttribute('data-num'),block:cur,text:sel,t:Date.now()});
    favs=favs.slice(0,300);
    localStorage.setItem('favs',JSON.stringify(favs));
    fbar.classList.remove('on');toast2('حُفظ في المفضلة');
  });

  /* ---------- auto-scroll ---------- */
  var SPEEDS=22, running=false, raf=null, speed=+(localStorage.getItem('speed')||4), acc=0, prev=0;
  var bar=document.createElement('div');
  bar.className='autobar';bar.innerHTML='<span>تقليب</span><input type="range" min="1" max="10" step="1" value="'+speed+'" aria-label="سرعة التقليب"><b>'+speed+'</b><button type="button" aria-label="إيقاف">✕</button>';
  document.body.appendChild(bar);
  var range=bar.querySelector('input'), lab=bar.querySelector('b');
  range.addEventListener('input',function(){speed=+range.value;lab.textContent=speed;localStorage.setItem('speed',speed)});
  bar.querySelector('button').addEventListener('click',stop);
  function tick(ts){
    if(!running)return;
    if(!prev)prev=ts;
    var dt=(ts-prev)/1000;prev=ts;acc+=speed*SPEEDS*dt;
    if(acc>=1){window.scrollBy(0,Math.floor(acc));acc-=Math.floor(acc)}
    if((window.innerHeight+window.scrollY)>=(document.documentElement.scrollHeight-2)){stop();toast2('وصلت إلى آخر الباب');return}
    raf=requestAnimationFrame(tick);
  }
  function start(){running=true;prev=0;bar.classList.add('on');raf=requestAnimationFrame(tick)}
  function stop(){running=false;if(raf)cancelAnimationFrame(raf);bar.classList.remove('on')}
  var ab=document.getElementById('autoBtn'); if(ab)ab.addEventListener('click',function(){running?stop():start()});
  ['wheel','touchstart','keydown'].forEach(function(ev){window.addEventListener(ev,function(){if(running)stop()},{passive:true})});
}
})();
/* ---------- favourites page ---------- */
(function(){
var box=document.getElementById('favlist'); if(!box) return;
function esc(s){return (s||'').replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function get(){try{return JSON.parse(localStorage.getItem('favs')||'[]')}catch(e){return []}}
function render(){
  var favs=get();
  if(!favs.length){box.innerHTML='<p class="lead" style="text-align:start">لا مفضلة بعد. ظلّل مقطعًا في أي باب واضغط «أضف للمفضلة».</p>';return}
  box.innerHTML=favs.map(function(f){
    var href='books/'+f.book+'/'+f.chapter+'.html?h='+f.block;
    return '<div class="fav"><span class="fmeta">'+esc(f.chapterTitle||'')+' · الباب '+esc(f.n||'')+'</span>'
      +'<p>'+esc(f.text)+'</p>'
      +'<div class="fact"><a href="'+href+'">اذهب إلى الموضع</a><button data-del="'+f.id+'">حذف</button></div></div>';
  }).join('');
}
box.addEventListener('click',function(e){
  var b=e.target.closest('[data-del]'); if(!b)return;
  var favs=get().filter(function(f){return String(f.id)!==b.getAttribute('data-del')});
  localStorage.setItem('favs',JSON.stringify(favs));render();
});
var ex=document.getElementById('favExport');
if(ex)ex.addEventListener('click',function(){
  var txt=get().map(function(f){return f.chapterTitle+' (الباب '+f.n+')\\n'+f.text+'\\n—'}).join('\\n\\n');
  var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([txt],{type:'text/plain;charset=utf-8'}));
  a.download='bayan-favourites.txt';a.click();
});
var cl=document.getElementById('favClear');
if(cl)cl.addEventListener('click',function(){if(confirm('حذف كل المفضلة؟')){localStorage.removeItem('favs');render()}});
render();
})();
