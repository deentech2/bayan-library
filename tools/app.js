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
/* search */
var sres=document.getElementById('sres');
if(sres){
  var qs=new URLSearchParams(location.search),q=(qs.get('q')||'').trim();
  document.getElementById('sq').value=q;
  var HAR=/[\u064B-\u0652\u0670\u0640\u06D6-\u06ED]/g;
  function norm(s){return s.replace(HAR,'').replace(/[أإآٱ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه').replace(/ؤ/g,'و').replace(/ئ/g,'ي')}
  if(q){
    fetch('data/search-index.json').then(function(r){return r.json()}).then(function(idx){
      var toks=norm(q).split(/\s+/).filter(function(w){return w.length>=2});
      var score={};
      toks.forEach(function(w){
        idx.v.forEach(function(v,i){
          if(v.indexOf(w)===0){var arr=idx.p[i].split(' '),acc=0;arr.forEach(function(d){acc+=parseInt(d,36);score[acc]=(score[acc]||0)+ (v===w?3:1)})}
        });
      });
      fetch('data/titles.json').then(function(r){return r.json()}).then(function(titles){
        var out=Object.keys(score).map(function(k){return {i:+k,s:score[k]}}).sort(function(a,b){return b.s-a.s}).slice(0,40);
        if(!out.length){sres.innerHTML='<p class="lead">لا نتائج.</p>';return}
        sres.innerHTML=out.map(function(o){var t=titles[o.i]||[];return '<a class="rescard" href="books/'+t[0]+'.html"><b>'+t[1]+'</b><span>الباب '+t[2]+' · '+t[5]+'</span></a>'}).join('');
      });
    }).catch(function(){sres.innerHTML='<p class="lead">تعذّر تحميل فهرس البحث.</p>'});
  }
}
if(location.hash==='#settings'){var sh0=document.getElementById('settingsSheet');if(sh0)sh0.hidden=false}
load();
})();
