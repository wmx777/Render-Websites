#!/usr/bin/env python3
"""Enhance the complete CGCI public snapshot without replacing its content."""
from pathlib import Path
import shutil, json, re, html
from urllib.parse import urlsplit, quote
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parent/"cgci-test"/"public"
OUT=ROOT/"public"
if not (SRC/"index.html").is_file(): raise RuntimeError("Missing complete snapshot")
shutil.copytree(SRC,OUT,dirs_exist_ok=True)
DESIGN=OUT/"cgci-modern"
DESIGN.mkdir(exist_ok=True)
css=r"""
:root{--cg-ink:#172e2a;--cg-green:#205c4e;--cg-gold:#bd9359;--cg-paper:#f8f6f0;--cg-line:#e4e6dc;--cg-shadow:0 12px 40px #17372b12;--cg-font:Inter,'Segoe UI','Noto Sans SC','Microsoft YaHei',system-ui,sans-serif}
html{scroll-behavior:smooth;scroll-padding-top:95px}
body.cgci-modern{font-family:var(--cg-font)!important;font-size:16px;line-height:1.75;color:var(--cg-ink);background:var(--cg-paper);-webkit-font-smoothing:antialiased}
.cgci-modern :is(h1,h2,h3,h4){letter-spacing:-.025em;line-height:1.22;text-wrap:pretty}
.cgci-modern :is(h1,h2,h3){font-family:Georgia,'Noto Serif SC','Songti SC',serif}
.cgci-modern :is(p,li){line-height:1.8}
.cgci-modern a{text-underline-offset:4px;transition:color .18s ease,background-color .18s ease,box-shadow .18s ease}
.cgci-modern a:focus-visible,.cgci-modern button:focus-visible,.cgci-modern select:focus-visible,.cgci-modern input:focus-visible{outline:3px solid #d6a64d!important;outline-offset:3px}
.cgci-modern :is(#headerwrap,#header-wrapper,.site-header){box-shadow:0 8px 32px #0e2e2210}
.cgci-modern :is(#header,#headerwrap,.site-header) :is(a,button){transition:background .2s,color .2s}
.cgci-modern :is(#main-nav,.main-nav,.main-navigation) a{font-weight:600;letter-spacing:.01em}
.cgci-modern :is(#content,.site-content,.page-content){border-radius:0 0 24px 24px}
.cgci-modern :is(.module-text,.entry-content,.post-content) :is(h2,h3){margin-block-start:1.25em;margin-block-end:.5em}
.cgci-modern :is(.module-text,.entry-content,.post-content) a:not([class]){text-decoration-thickness:1px}
.cgci-modern :is(.module-image,.wp-block-image,.gallery-item,.post-image) img{border-radius:14px;max-width:100%;height:auto;transition:filter .25s ease,transform .25s ease}
@media(hover:hover){.cgci-modern :is(.module-image,.wp-block-image,.gallery-item,.post-image) a:hover img{filter:saturate(1.09);transform:translateY(-3px)}}
.cgci-modern :is(.module-buttons a,.ui.builder_button,.wp-block-button__link,.button,button[type=submit],input[type=submit]){border-radius:999px!important;padding:.65em 1.3em!important;font-weight:650;transition:transform .2s,box-shadow .2s}
.cgci-modern :is(.module-buttons a,.ui.builder_button,.wp-block-button__link,.button):hover{transform:translateY(-2px);box-shadow:0 6px 20px #0002}
.cgci-modern :is(input[type=text],input[type=email],input[type=search],select,textarea){border-radius:10px;border:1px solid #cdd9d0;padding:.6em .8em;max-width:100%;box-sizing:border-box;font-family:inherit}
.cgci-modern table{max-width:100%;border-collapse:collapse}
.cgci-modern td,.cgci-modern th{padding:.65em;border-bottom:1px solid #ddd}
.cgci-modern :is(#footerwrap,.site-footer){border-top:1px solid #ffffff24}
.cgci-modern .cg-utility{position:relative;z-index:5;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px clamp(16px,5vw,80px);box-sizing:border-box;background:#173d33;color:#fff;font:500 13px/1.5 var(--cg-font);width:100%}
.cg-utility *,.cg-hero *,.cg-search-dialog *{box-sizing:border-box}
.cgci-modern .cg-utility a{color:#fff;text-decoration:none}
.cgci-modern .cg-utility a:hover{color:#f5d59a}
.cg-utility .cg-brand{font-weight:700;letter-spacing:.08em;text-transform:uppercase}
.cg-utility .cg-links{display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.cg-utility .cg-search-open{border:1px solid #ffffff55;border-radius:99px;background:transparent;color:#fff;padding:6px 13px;font:inherit;cursor:pointer}
.cg-hero{position:relative;isolation:isolate;overflow:hidden;padding:clamp(38px,7vw,100px) clamp(22px,6vw,90px);background:radial-gradient(ellipse at 95% 0%,#b4b99e44,transparent 58%),linear-gradient(125deg,#142f28,#2d6050);color:#fff;border-radius:22px;margin:12px 0 28px;box-shadow:0 20px 50px #173d332b}
.cg-hero:after{content:"";position:absolute;z-index:-1;right:-6%;top:-90%;width:48%;aspect-ratio:1;border:1px solid #fff3;border-radius:50%;box-shadow:0 0 0 44px #ffffff08,0 0 0 90px #ffffff08;pointer-events:none}
.cg-hero .cg-kicker{display:block;color:#ecd3a0;letter-spacing:.18em;font:600 12px/1.6 var(--cg-font);text-transform:uppercase;margin-bottom:16px}
.cgci-modern .cg-hero :is(h1,h2,h3,h4){color:white!important;font:500 clamp(29px,4.7vw,64px)/1.12 Georgia,'Noto Serif SC',serif!important;max-width:950px;margin:0 0 20px!important;text-align:left!important;text-shadow:none!important}
.cg-hero .cg-actions{display:flex;gap:12px;flex-wrap:wrap;margin-top:18px}
.cgci-modern .cg-hero .cg-action{display:inline-flex;align-items:center;gap:8px;background:#f2d5a4;color:#16382d!important;border-radius:99px;padding:12px 22px;text-decoration:none;font:650 15px/1.4 var(--cg-font);box-shadow:none}
.cgci-modern .cg-hero .cg-action:hover{background:#fff1d2;transform:translateY(-2px)}
.cgci-modern .cg-hero .cg-action.secondary{background:transparent;color:white!important;border:1px solid #ffffff80}
.cgci-modern .cg-highlight{background:#fff;border:1px solid var(--cg-line);box-shadow:var(--cg-shadow);border-radius:18px;padding:clamp(16px,3vw,30px)!important;margin-bottom:20px;transition:box-shadow .2s,transform .2s}
.cgci-modern .cg-highlight:hover{box-shadow:0 16px 40px #17372b20}
.cg-progress{position:fixed;top:0;left:0;height:3px;width:0;background:#d4a96b;z-index:100000;pointer-events:none}
.cg-top{position:fixed;right:20px;bottom:22px;z-index:10000;width:46px;height:46px;border-radius:50%;background:#205c4e;color:white;border:1px solid #fff4;box-shadow:0 5px 25px #0003;font:700 22px/1 var(--cg-font);cursor:pointer;opacity:0;visibility:hidden;transform:translateY(8px);transition:opacity .2s,transform .2s,visibility .2s}
.cg-top.cg-visible{opacity:1;visibility:visible;transform:none}
.cg-search-dialog{border:1px solid #d8e2d9;border-radius:22px;box-shadow:0 24px 90px #001a1a55;width:min(650px,calc(100% - 32px));max-height:80vh;padding:24px;color:var(--cg-ink);background:#fff;font:16px/1.5 var(--cg-font);overflow:auto;z-index:100001}
.cg-search-dialog::backdrop{background:#102c27a6;backdrop-filter:blur(4px)}
.cg-search-dialog .cg-search-head{display:flex;justify-content:space-between;gap:12px;align-items:center;margin-bottom:12px}
.cg-search-dialog .cg-search-head strong{font-size:21px}
.cg-search-dialog button{cursor:pointer;border:0;border-radius:99px;padding:8px 12px;background:#e7f0eb;color:#153b30}
.cg-search-dialog input{width:100%;padding:14px;border:1px solid #9db8a8;border-radius:12px}
.cg-search-dialog ul{list-style:none;padding:0;margin:16px 0 0}
.cg-search-dialog li{margin:0;border-bottom:1px solid #e6ede7}
.cg-search-dialog li a{display:block;padding:12px 5px;color:#205c4e;text-decoration:none}
.cg-search-dialog li a:hover{background:#f0f7f2}
.cg-form-note{display:inline-block;padding:10px 14px;border:1px solid #d8e3d8;border-radius:10px;background:#f1f8f2;color:#205c4e!important;margin:8px 0;text-decoration:none}
.cg-reveal{animation:cg-in .6s cubic-bezier(.2,.8,.2,1) both}
@keyframes cg-in{from{opacity:.55;transform:translateY(16px)}to{opacity:1;transform:none}}
@media(max-width:680px){.cgci-modern .cg-utility{padding:9px 14px;gap:8px;align-items:flex-start}.cg-utility .cg-links{gap:9px;justify-content:flex-end}.cg-utility .cg-brand{max-width:105px;font-size:11px}.cg-hero{margin:8px 0 20px;border-radius:15px}.cg-hero .cg-actions{gap:8px}.cgci-modern .cg-hero .cg-action{font-size:13px;padding:10px 15px}.cg-top{right:13px;bottom:15px}.cgci-modern :is(.module-text,.entry-content,.post-content){overflow-wrap:break-word}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto!important}.cgci-modern *,.cgci-modern *:before,.cgci-modern *:after{animation-duration:.01ms!important;transition-duration:.01ms!important;scroll-behavior:auto!important}}
"""
js=r"""
(()=>{'use strict';
const ready=()=>{const $=s=>document.querySelector(s),bar=$('.cg-progress'),top=$('.cg-top'),dialog=$('.cg-search-dialog'),input=$('.cg-search-input'),list=$('.cg-search-results'),open=$('.cg-search-open'),close=$('.cg-search-close');
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
let busy=false;const scroll=()=>{if(busy)return;busy=true;requestAnimationFrame(()=>{const h=document.documentElement.scrollHeight-innerHeight,y=scrollY; if(bar)bar.style.width=(h>0?Math.min(100,y/h*100):0)+'%'; if(top)top.classList.toggle('cg-visible',y>550);busy=false;});};
addEventListener('scroll',scroll,{passive:true});scroll();
top?.addEventListener('click',()=>scrollTo({top:0,behavior:reduced?'auto':'smooth'}));
if(!reduced&&'IntersectionObserver'in window){const obs=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('cg-reveal');obs.unobserve(e.target)}}),{threshold:.12});document.querySelectorAll('.cg-hero,.cg-highlight,.module-image,.wp-block-image').forEach(el=>{if(el.getBoundingClientRect().top>innerHeight*.65)obs.observe(el)});}
let entries=[],loaded=false;
const render=()=>{if(!list||!input)return;list.replaceChildren();let terms=input.value.trim().toLowerCase().split(/\s+/).filter(Boolean);let lang=document.body.dataset.cgLang;
let matches=entries.filter(x=>terms.every(t=>(x.title+' '+x.path).toLowerCase().includes(t))).sort((a,b)=>(a.lang===lang?0:1)-(b.lang===lang?0:1)).slice(0,30);
if(!matches.length){let li=document.createElement('li');li.textContent=document.body.dataset.cgEmpty;list.append(li);}
for(let x of matches){let li=document.createElement('li'),a=document.createElement('a');a.href=x.path;a.textContent=x.title;li.append(a);list.append(li);}};
open?.addEventListener('click',async()=>{if(!dialog)return;if(typeof dialog.showModal==='function')dialog.showModal();else dialog.setAttribute('open','');input?.focus();if(!loaded){try{let r=await fetch('/cgci-modern/search.json');if(!r.ok)throw Error();entries=await r.json();loaded=true;}catch(e){if(list)list.textContent=document.body.dataset.cgEmpty;return;}}render();});
input?.addEventListener('input',render);close?.addEventListener('click',()=>{if(typeof dialog.close==='function')dialog.close();else dialog.removeAttribute('open');open?.focus();});dialog?.addEventListener('click',e=>{if(e.target===dialog&&typeof dialog.close==='function')dialog.close();});
}; if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',ready);else ready();
})();
"""
(DESIGN/"modern.css").write_text(css,encoding="utf-8")
(DESIGN/"modern.js").write_text(js,encoding="utf-8")
labels={
"en":("Search pages","Search CGCI","Search by title…","No matching pages","Close","Back to top","A community of faith · Ireland","Weekly services","News & events","Open original website to use this form"),
"zh_cn":("搜索网页","搜索教会网站","输入网页标题…","没有找到相关网页","关闭","返回顶部","爱尔兰 · 信仰群体","每周聚会","新闻与活动","在原网站使用此表单"),
"zh":("搜尋網頁","搜尋教會網站","輸入網頁標題…","沒有找到相關網頁","關閉","返回頂部","愛爾蘭 · 信仰群體","每週聚會","新聞與活動","在原網站使用此表單")}
files=sorted(OUT.rglob("*.html"))
entries=[]; changed=0; heroes=0; forms=0
def pagepath(f):
    p=f.relative_to(OUT).as_posix()
    if p=="index.html":return "/"
    if p.endswith("/index.html"):p=p[:-10]
    return "/"+quote(p,safe="/-._~")
paths={pagepath(f) for f in files}
def frag(s):return BeautifulSoup(s,"html.parser")
for f in files:
    path=pagepath(f)
    soup=BeautifulSoup(f.read_text(encoding="utf-8"),"html.parser")
    if not soup.head or not soup.body:continue
    lang="zh_cn" if path.startswith("/zh_cn/") else "zh" if path.startswith("/zh/") else "en"
    base={"en":"","zh_cn":"/zh_cn","zh":"/zh"}[lang]
    search,stitle,placeholder,empty,close,top,kicker,weekly,news,formlabel=labels[lang]
    title=soup.title.get_text(" ",strip=True) if soup.title else ""
    if not title: title=(soup.find(["h1","h2","h3"]) or soup.body).get_text(" ",strip=True)[:110]
    title=title or path
    if not any(x in path for x in ("/author/","/tbuilder-layout/")):entries.append({"path":path,"title":title,"lang":lang})
    soup.body["class"]=list(soup.body.get("class",[]))+["cgci-modern"]
    soup.body["data-cg-lang"]=lang;soup.body["data-cg-empty"]=empty
    if not soup.find("meta",attrs={"name":"viewport"}):soup.head.append(soup.new_tag("meta",attrs={"name":"viewport","content":"width=device-width, initial-scale=1"}))
    soup.head.append(soup.new_tag("link",rel="stylesheet",href="/cgci-modern/modern.css"))
    soup.head.append(soup.new_tag("script",src="/cgci-modern/modern.js",defer="defer"))
    # Supplement the existing navigation instead of replacing its links or handlers.
    utility=frag('<div class="cg-utility" role="navigation" aria-label="CGCI"><a class="cg-brand" href="'+(base+"/")+'">CGCI · Ireland</a><div class="cg-links"><a href="/">English</a><a href="/zh_cn/">简体中文</a><a href="/zh/">繁體中文</a><button type="button" class="cg-search-open">'+search+'</button></div></div>').div
    wrap=soup.find(id="pagewrap") or soup.find(id="wrapper")
    if wrap:wrap.insert_before(utility)
    else:soup.body.insert(0,utility)
    if path in ("/","/zh_cn/","/zh/"):
        # Style the actual welcome heading in place; keep the original markup and text.
        heads=soup.find_all(["h1","h2","h3","h4"])
        welcome=next((h for h in heads if re.search(r"welcome|欢迎|歡迎",h.get_text(" ",strip=True),re.I) and len(h.get_text(strip=True))>8),None)
        if not welcome:welcome=next((h for h in heads if len(h.get_text(strip=True))>12),None)
        if welcome:
            hero=soup.new_tag("div",attrs={"class":"cg-hero"})
            label=soup.new_tag("span",attrs={"class":"cg-kicker"});label.string=kicker;hero.append(label)
            welcome.insert_before(hero);hero.append(welcome.extract())
            actions=soup.new_tag("div",attrs={"class":"cg-actions"})
            for slug,name,cls in [("/weekly-services/",weekly,"cg-action"),("/latest-news-event-page/",news,"cg-action secondary")]:
                dest=base+slug
                if dest not in paths:dest=slug
                if dest in paths:
                    a=soup.new_tag("a",href=dest,attrs={"class":cls});a.string=name+" ↗";actions.append(a)
            if actions.contents:hero.append(actions)
            heroes+=1
        for h in heads:
            if re.search(r"new here|weekly services|news\s*(?:&|and)\s*events|新朋友|每周聚会|每週聚會|新闻|新聞",h.get_text(" ",strip=True),re.I):
                module=h.find_parent(class_=lambda c:c and "module-text" in c.split())
                if module and "cg-highlight" not in module.get("class",[]):module["class"]=module.get("class",[])+["cg-highlight"]
    for form in soup.find_all("form"):
        # Existing static snapshot blocks submissions; provide the genuine original page as a safe fallback.
        a=soup.new_tag("a",href="https://cgci.ie"+path,attrs={"class":"cg-form-note","target":"_blank","rel":"noopener noreferrer"});a.string=formlabel
        form.insert_after(a);forms+=1
    soup.body.append(frag('<div class="cg-progress" aria-hidden="true"></div><button type="button" class="cg-top" aria-label="'+top+'">↑</button><dialog class="cg-search-dialog" aria-label="'+stitle+'"><div class="cg-search-head"><strong>'+stitle+'</strong><button type="button" class="cg-search-close" aria-label="'+close+'">×</button></div><input class="cg-search-input" type="search" aria-label="'+search+'" placeholder="'+placeholder+'"><ul class="cg-search-results" aria-live="polite"></ul></dialog>'))
    f.write_text(str(soup),encoding="utf-8");changed+=1
(DESIGN/"search.json").write_text(json.dumps(entries,ensure_ascii=False),encoding="utf-8")
report={"enhanced_pages":changed,"home_heroes":heroes,"search_index_pages":len(entries),"original_form_fallbacks":forms,"mode":"modern static preview; original markup and scripts retained, backend not migrated"}
(DESIGN/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("CGCI_MODERN_REPORT",json.dumps(report),flush=True)
if not changed or not heroes:raise RuntimeError("Modern layout not applied")


# Platinum editorial system: replace visual layer, keep existing DOM and event handlers.
PLAT=DESIGN/"platinum.css"
PLAT.write_text(r"""
:root{
 --metal-ink:#19232e;--metal-muted:#596675;--metal-bg:#eef1f4;--metal-panel:#fdfefe;
 --metal-line:#cbd2d9;--metal-accent:#405d76;--metal-gold:#9a7848;
 --metal-shadow:0 1px 2px #1723300b,0 12px 35px #24364b12;
 --metal-silver:linear-gradient(140deg,#fff 0%,#e0e5e9 38%,#fafbfc 62%,#bdc6cf 100%);
 --metal-font:Inter,'Segoe UI',system-ui,'Noto Sans SC','Microsoft YaHei',sans-serif;
 --cg-ink:var(--metal-ink);--cg-green:var(--metal-accent);--cg-paper:var(--metal-bg);--cg-font:var(--metal-font)
}
html.cg-dark{color-scheme:dark;--metal-ink:#e7edf3;--metal-muted:#aab8c5;--metal-bg:#131a23;--metal-panel:#202a35;--metal-line:#394654;--metal-accent:#b9d1e5;--metal-gold:#d3b17c;--metal-shadow:0 12px 36px #0004;--metal-silver:linear-gradient(140deg,#45515e,#28333f 45%,#3b4958 75%,#202831)}
body.cgci-modern{background:var(--metal-bg)!important;color:var(--metal-ink)!important;font-family:var(--metal-font)!important;font-size:clamp(15px,1.1vw,17px);line-height:1.75;letter-spacing:.002em}
.cgci-modern :is(h1,h2,h3,h4,h5,h6){font-family:var(--metal-font)!important;font-weight:650;letter-spacing:-.04em;line-height:1.22;color:var(--metal-ink);text-wrap:balance}
.cgci-modern h1{font-size:clamp(32px,5vw,62px)}
.cgci-modern h2{font-size:clamp(26px,3.3vw,42px)}
.cgci-modern h3{font-size:clamp(21px,2.4vw,32px)}
.cgci-modern :is(.entry-content,.post-content,.module-text) p{max-width:76ch;line-height:1.85;font-size:1em}
.cgci-modern :is(.entry-content,.post-content,.module-text) a:not([class]){color:var(--metal-accent);text-decoration-thickness:1px}
.cgci-modern :is(#headerwrap,#header-wrapper,.site-header){background:var(--metal-panel)!important;border-bottom:1px solid var(--metal-line);box-shadow:0 10px 24px #1723300b}
.cgci-modern :is(#header,#headerwrap,.site-header) :is(#main-nav,.main-nav,.main-navigation)>li>a{color:var(--metal-ink)!important;font-size:14px;font-weight:630;letter-spacing:0;border-radius:8px;position:relative}
.cgci-modern :is(#main-nav,.main-nav,.main-navigation)>li>a:hover{background:#8495a31b!important;color:var(--metal-accent)!important}
.cgci-modern :is(#main-nav,.main-nav,.main-navigation) ul{border:1px solid var(--metal-line);border-radius:14px;box-shadow:var(--metal-shadow);background:var(--metal-panel)!important}
.cgci-modern :is(#main-nav,.main-nav,.main-navigation) ul a{color:var(--metal-ink)!important}
.cgci-modern :is(#site-logo,.site-logo) img{max-height:88px;width:auto;object-fit:contain}
.cgci-modern .cg-utility{background:linear-gradient(110deg,#161f2b,#354453 54%,#202c39);border-bottom:1px solid #718291;min-height:44px;padding:8px clamp(16px,5vw,88px);gap:14px;box-shadow:inset 0 1px #ffffff18;color:#f1f5f8}
.cgci-modern .cg-utility .cg-brand{display:inline-flex;align-items:center;gap:8px;color:#f2f5f8;font-size:12px;letter-spacing:.12em;font-weight:700;white-space:nowrap}
.cgci-modern .cg-utility .cg-links{gap:12px}
.cgci-modern .cg-utility :is(a,button){border-radius:8px;transition:background .22s,transform .18s,color .22s}
.cgci-modern .cg-utility a:hover{color:white;background:#ffffff16}
.cgci-modern .cg-utility button{display:inline-flex;align-items:center;justify-content:center;gap:6px;border:1px solid #adbaca60;background:#ffffff0b;padding:6px 10px;color:#f5f7fb;font:600 12px/1.5 var(--metal-font);cursor:pointer}
.cgci-modern .cg-utility button:hover{background:#ffffff22;border-color:#e4e9ef}
.cg-icon{width:1.15em;height:1.15em;vertical-align:-.15em;display:inline-block;flex:none;stroke:currentColor;fill:none;stroke-width:1.65;stroke-linecap:round;stroke-linejoin:round}
.cgci-modern .cg-utility .cg-icon{width:17px;height:17px}
.cgci-modern .cg-hero{position:relative;display:grid;align-content:center;min-height:clamp(235px,34vw,470px);padding:clamp(30px,6.6vw,104px);border:1px solid #aebac84d;border-radius:clamp(15px,2.8vw,32px);margin:clamp(12px,2vw,24px) 0 clamp(22px,4vw,52px);background:radial-gradient(ellipse at 91% 4%,#e3edf155,transparent 45%),linear-gradient(124deg,#131e2a 0%,#314559 47%,#536777 74%,#202e3d 100%);box-shadow:0 22px 65px #17233027,inset 0 1px #ffffff54;overflow:hidden}
.cgci-modern .cg-hero::before{content:"";position:absolute;inset:0;z-index:-1;background:repeating-linear-gradient(105deg,transparent 0 5px,#e6eff903 5px 6px),linear-gradient(115deg,transparent 25%,#e2edf51e 44%,transparent 62%);pointer-events:none}
.cgci-modern .cg-hero::after{right:-8%;top:-54%;width:61%;border:1px solid #cfdce43b;box-shadow:0 0 0 44px #dae4ed09,0 0 0 88px #dae4ed06,0 0 0 132px #dae4ed03}
.cgci-modern .cg-hero .cg-kicker{display:flex;align-items:center;gap:12px;letter-spacing:.19em;color:#e0e8ee;margin-bottom:20px;font-size:11px;font-weight:650}
.cgci-modern .cg-hero .cg-kicker:before{content:"";width:32px;height:1px;background:linear-gradient(90deg,#c1a06b,#f2f2ef)}
.cgci-modern .cg-hero :is(h1,h2,h3,h4){color:#fff!important;font:650 clamp(32px,5.25vw,76px)/1.07 var(--metal-font)!important;letter-spacing:-.055em;max-width:850px;margin:0 0 25px!important;text-wrap:balance;text-shadow:0 2px 20px #0003!important}
.cgci-modern .cg-hero .cg-actions{gap:12px;margin:10px 0 0;align-items:center}
.cgci-modern .cg-hero .cg-action{display:inline-flex;gap:9px;justify-content:center;align-items:center;border:1px solid #fff9;border-radius:11px;background:linear-gradient(145deg,#fff,#d5dee6 55%,#aebbc9);color:#182a39!important;padding:14px 20px;font:650 14px/1.4 var(--metal-font);box-shadow:0 7px 22px #0002,inset 0 1px #fff9;text-decoration:none}
.cgci-modern .cg-hero .cg-action.secondary{background:#ffffff10;color:#fff!important;border:1px solid #d5e0e583;box-shadow:none}
.cgci-modern .cg-hero .cg-action:hover{transform:translateY(-3px);box-shadow:0 11px 26px #0004;background:linear-gradient(145deg,#fff,#e4ecf1)}
.cgci-modern .cg-hero .cg-action.secondary:hover{background:#ffffff25}
.cgci-modern :is(.cg-highlight,.cg-editorial-card){position:relative;background:var(--metal-panel)!important;border:1px solid var(--metal-line);box-shadow:var(--metal-shadow);border-radius:20px;padding:clamp(20px,3vw,38px)!important;margin-bottom:24px;overflow:hidden}
.cgci-modern :is(.cg-highlight,.cg-editorial-card):before{content:"";position:absolute;inset:0 0 auto;height:2px;background:linear-gradient(90deg,#b6c4cf,#f6f9fa,#aab8c3);pointer-events:none}
.cgci-modern :is(.cg-highlight,.cg-editorial-card) :is(h2,h3,h4){display:flex;gap:11px;align-items:center;flex-wrap:wrap;font-weight:650}
.cgci-modern .cg-heading-icon{display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;flex:none;border-radius:13px;border:1px solid var(--metal-line);background:var(--metal-silver);color:var(--metal-ink);box-shadow:inset 0 1px #ffffff5c,0 4px 12px #1723300d}
.cgci-modern .cg-heading-icon .cg-icon{width:22px;height:22px}
.cgci-modern :is(.module-image,.wp-block-image,.gallery-item,.post-image) img{border-radius:15px;box-shadow:0 5px 18px #17233018;max-width:100%;height:auto;object-fit:contain;transition:transform .32s cubic-bezier(.2,.8,.2,1),filter .3s,box-shadow .3s}
.cgci-modern :is(.module-image,.wp-block-image,.gallery-item,.post-image){margin-bottom:clamp(12px,2vw,24px)}
.cgci-modern :is(.module-image,.wp-block-image,.gallery-item,.post-image) figcaption{font-size:13px;color:var(--metal-muted);margin-top:10px}
@media(hover:hover){.cgci-modern :is(.module-image,.wp-block-image,.gallery-item,.post-image) a:hover img{transform:translateY(-3px) scale(1.015);filter:saturate(1.05);box-shadow:0 15px 32px #17233026}}
.cgci-modern :is(.module-buttons a,.ui.builder_button,.wp-block-button__link,.button,button[type=submit],input[type=submit]){background:var(--metal-silver)!important;color:var(--metal-ink)!important;border:1px solid var(--metal-line)!important;border-radius:11px!important;padding:.76em 1.25em!important;box-shadow:0 4px 14px #17233012,inset 0 1px #ffffff50;font-weight:650;text-decoration:none;transition:transform .22s,box-shadow .22s,filter .22s}
.cgci-modern :is(.module-buttons a,.ui.builder_button,.wp-block-button__link,.button):hover{transform:translateY(-2px);filter:brightness(1.04);box-shadow:0 10px 25px #17233020}
.cgci-modern :is(.cg-action,.cg-search-open,.cg-theme,.cg-top,.module-buttons a,.ui.builder_button,.wp-block-button__link,.button,button):active{transform:scale(.97)}
.cgci-modern :is(input[type=text],input[type=email],input[type=search],select,textarea){background:var(--metal-panel);color:var(--metal-ink);border:1px solid var(--metal-line);border-radius:11px;padding:.75em 1em;box-shadow:inset 0 2px 5px #17233009}
.cgci-modern :is(input,textarea,select):focus{border-color:var(--metal-accent)}
.cgci-modern :is(#footerwrap,.site-footer){background:linear-gradient(130deg,#16222e,#303f50)!important;color:#e3eaf0!important;border-top:1px solid #9aabba;box-shadow:inset 0 1px #ffffff20}
.cgci-modern :is(#footerwrap,.site-footer) :is(a,p,h2,h3,h4){color:#e6edf3!important}
.cgci-modern .cg-progress{height:3px;background:linear-gradient(90deg,#b9c9d6,#f3f5f7,#b69a72);box-shadow:0 0 10px #dce7f1}
.cgci-modern .cg-top{background:var(--metal-silver);color:var(--metal-ink);border:1px solid var(--metal-line);border-radius:14px;box-shadow:var(--metal-shadow);display:grid;place-items:center}
.cgci-modern .cg-top .cg-icon{width:22px;height:22px}
.cgci-modern .cg-search-dialog{background:var(--metal-panel);color:var(--metal-ink);border:1px solid var(--metal-line);border-radius:22px;padding:26px}
.cgci-modern .cg-search-dialog .cg-search-head strong{font-weight:650;letter-spacing:-.025em}
.cgci-modern .cg-search-dialog input,.cgci-modern .cg-search-dialog li{border-color:var(--metal-line)}
.cgci-modern .cg-search-dialog li a{color:var(--metal-accent)}
.cgci-modern .cg-search-dialog li a:hover{background:#8495a31c}
.cgci-modern .cg-search-dialog button{background:var(--metal-silver);color:var(--metal-ink)}
.cgci-modern .cg-ripple-host{position:relative;overflow:hidden}
.cg-ripple{position:absolute;pointer-events:none;z-index:3;display:block;width:var(--r);height:var(--r);left:var(--x);top:var(--y);border-radius:50%;background:#c9e2f05e;transform:translate(-50%,-50%) scale(0);animation:cg-ripple .52s cubic-bezier(.2,.7,.2,1) forwards}
@keyframes cg-ripple{to{transform:translate(-50%,-50%) scale(2.2);opacity:0}}
.cgci-modern .cg-reveal{animation:cg-precision .65s cubic-bezier(.16,1,.3,1) both}
@keyframes cg-precision{from{opacity:.55;transform:translateY(12px)}to{opacity:1;transform:none}}
html.cg-dark .cgci-modern :is(#pagewrap,#body,#layout,#content,.site-content,.page-content){background:var(--metal-bg)!important;color:var(--metal-ink)!important}
html.cg-dark .cgci-modern :is(.module-text,.entry-content,.post-content) :is(p,h1,h2,h3,h4,li){color:var(--metal-ink)}
@media(max-width:680px){
.cgci-modern .cg-utility{padding:9px 12px;gap:8px;align-items:center}
.cgci-modern .cg-utility .cg-brand{max-width:none;font-size:10px;letter-spacing:.06em}
.cgci-modern .cg-utility .cg-links{gap:7px;justify-content:flex-end}
.cgci-modern .cg-utility .cg-search-open .cg-control-label{display:none}
.cgci-modern .cg-utility button{padding:5px 8px}
.cgci-modern .cg-hero{min-height:230px;padding:28px 20px}
.cgci-modern .cg-hero .cg-action{font-size:12px;padding:11px 13px}
.cgci-modern .cg-hero .cg-kicker{font-size:10px;letter-spacing:.13em}
.cgci-modern :is(.cg-highlight,.cg-editorial-card){border-radius:15px;padding:19px!important}
.cgci-modern .cg-heading-icon{width:37px;height:37px}
.cgci-modern .cg-heading-icon .cg-icon{width:19px;height:19px}
}
@media(prefers-reduced-motion:reduce){.cg-ripple{display:none}.cgci-modern .cg-reveal{animation:none!important}}
""",encoding="utf-8")
(DESIGN/"platinum.js").write_text(r"""
(()=>{'use strict';
const doc=document.documentElement;
const key='cgci-platinum-theme';
let saved='';try{saved=localStorage.getItem(key)||''}catch(e){}
const setTheme=(dark,store)=>{doc.classList.toggle('cg-dark',dark);const b=document.querySelector('.cg-theme');if(b){b.setAttribute('aria-pressed',String(dark));b.dataset.theme=dark?'dark':'light';}if(store)try{localStorage.setItem(key,dark?'dark':'light')}catch(e){}};
setTheme(saved==='dark',false);
const ready=()=>{setTheme(doc.classList.contains('cg-dark'),false);document.querySelector('.cg-theme')?.addEventListener('click',()=>setTheme(!doc.classList.contains('cg-dark'),true));
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
if(!reduced)document.addEventListener('pointerdown',e=>{const el=e.target.closest('.cg-action,.cg-search-open,.cg-theme,.cg-top,.module-buttons a,.ui.builder_button,.wp-block-button__link,.button');if(!el||el.matches('input')||e.button!==0)return;const rect=el.getBoundingClientRect();const ripple=document.createElement('span');ripple.className='cg-ripple';ripple.setAttribute('aria-hidden','true');ripple.style.setProperty('--x',(e.clientX-rect.left)+'px');ripple.style.setProperty('--y',(e.clientY-rect.top)+'px');ripple.style.setProperty('--r',Math.max(rect.width,rect.height)+'px');el.classList.add('cg-ripple-host');el.append(ripple);ripple.addEventListener('animationend',()=>ripple.remove(),{once:true});setTimeout(()=>ripple.remove(),800);},{passive:true});
};if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',ready);else ready();
})();
""",encoding="utf-8")
ICON={
"church":'<path d="M12 2v5M9 4.5h6M3 21v-9l9-6 9 6v9H3zM10 21v-5h4v5"/><path d="M6 14h1m10 0h1"/>',
"menu":'<path d="M4 6h16M4 12h16M4 18h16"/>',
"search":'<circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 4.5 4.5"/>',
"theme":'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"/>',
"calendar":'<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18m-13 5h2m4 0h2m-8 3h2"/>',
"news":'<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/>',
"people":'<circle cx="9" cy="8" r="3"/><path d="M3 20v-2a6 6 0 0 1 12 0v2m1-15a3 3 0 0 1 0 6m2 3a5 5 0 0 1 3 4v2"/>',
"pin":'<path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0z"/><circle cx="12" cy="10" r="2.5"/>',
"arrow":'<path d="M5 12h14m-6-6 6 6-6 6"/>',
"up":'<path d="M12 20V4m-6 6 6-6 6 6"/>',
"mail":'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
"book":'<path d="M12 6C8 3 4 4 2 5v15c4-2 7-1 10 1 3-2 6-3 10-1V5c-2-1-6-2-10 1v15"/>'
}
def ico(name):
    return frag('<svg class="cg-icon" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'+ICON[name]+'</svg>').svg
def key_for(t):
    if re.search(r"weekly|service|聚会|聚會|崇拜|礼拜|禮拜",t,re.I):return "calendar"
    if re.search(r"news|event|新闻|新聞|活动|活動",t,re.I):return "news"
    if re.search(r"new here|welcome|新朋友|欢迎|歡迎|团契|團契|fellowship",t,re.I):return "people"
    if re.search(r"contact|联系|聯絡|聯繫|联络",t,re.I):return "mail"
    if re.search(r"school|schooling|课程|課程|学校|學校|bible|圣经|聖經",t,re.I):return "book"
    if re.search(r"location|address|地址|地点|地點",t,re.I):return "pin"
    return None
platinum_pages=0; icons=0; cards=0
for f in files:
    soup=BeautifulSoup(f.read_text(encoding="utf-8"),"html.parser")
    if not soup.head or not soup.body:continue
    soup.head.append(soup.new_tag("link",rel="stylesheet",href="/cgci-modern/platinum.css"))
    soup.head.append(soup.new_tag("script",src="/cgci-modern/platinum.js",defer="defer"))
    lang=soup.body.get("data-cg-lang","en")
    theme={"en":"Change colour theme","zh_cn":"切换深浅色主题","zh":"切換深淺色主題"}.get(lang,"Change colour theme")
    brand=soup.select_one(".cg-brand")
    if brand:brand.insert(0,ico("church"));icons+=1
    searchbtn=soup.select_one(".cg-search-open")
    if searchbtn:
        t=searchbtn.get_text(" ",strip=True);searchbtn.clear();searchbtn.append(ico("search"))
        span=soup.new_tag("span",attrs={"class":"cg-control-label"});span.string=t;searchbtn.append(span);searchbtn["aria-label"]=t;icons+=1
        b=soup.new_tag("button",attrs={"type":"button","class":"cg-theme","title":theme,"aria-label":theme,"aria-pressed":"false"});b.append(ico("theme"));searchbtn.insert_after(b);icons+=1
    topbutton=soup.select_one(".cg-top")
    if topbutton:topbutton.clear();topbutton.append(ico("up"));icons+=1
    for a in soup.select(".cg-action"):
        t=a.get_text(" ",strip=True).rstrip(" ↗");a.clear();a.append(ico("news" if "secondary" in a.get("class",[]) else "calendar"));a.append(t);a.append(ico("arrow"));icons+=2
    # Redesign actual content modules in place, not via a second copy of the page.
    for h in soup.select(".module-text h2,.module-text h3,.module-text h4,.entry-content h2,.entry-content h3"):
        if h.find_parent(class_="cg-hero"):continue
        t=h.get_text(" ",strip=True);name=key_for(t)
        if not name or len(t)>100:continue
        if h.find("a") or h.find("svg"):continue
        span=soup.new_tag("span",attrs={"class":"cg-heading-icon","aria-hidden":"true"});span.append(ico(name));h.insert(0,span);icons+=1
        mod=h.find_parent(class_=lambda c:c and "module-text" in c.split())
        if mod and len(mod.get_text(" ",strip=True))<1800 and not mod.find("form") and not mod.find_parent(class_="cg-editorial-card"):
            cl=mod.get("class",[])
            if "cg-editorial-card" not in cl and "cg-highlight" not in cl:mod["class"]=cl+["cg-editorial-card"];cards+=1
    f.write_text(str(soup),encoding="utf-8");platinum_pages+=1
platinum={"platinum_pages":platinum_pages,"svg_icons_added":icons,"editorial_cards_added":cards,"theme":"platinum / graphite; light and dark; reduced motion support","source_markup_retained":True}
(DESIGN/"platinum-report.json").write_text(json.dumps(platinum,ensure_ascii=False,indent=2),encoding="utf-8")
print("CGCI_PLATINUM_REPORT",json.dumps(platinum),flush=True)
if platinum_pages != changed:raise RuntimeError("Platinum page coverage mismatch")

# The mirrored theme relies on dynamically loaded WordPress menu scripts.
# Provide independent, native disclosures on touch-sized layouts instead.
(DESIGN/"mobile-menu.css").write_text(r"""
.cgci-modern .cg-mobile-menu{display:none}
@media(max-width:1200px){
  .cgci-modern.cg-has-portable-menu :is(#menu-icon-top,#menu-icon,#top-nav-mobile-menu,#mobile-menu){display:none!important}
  .cgci-modern .cg-mobile-menu{
    display:block;position:relative;background:var(--metal-panel);color:var(--metal-ink);
    border-bottom:1px solid var(--metal-line);font:500 16px/1.5 var(--metal-font)
  }
  .cg-mobile-menu *{box-sizing:border-box}
  .cg-mobile-menu :is(summary,a){
    display:flex;align-items:center;gap:12px;min-height:44px;padding:10px 16px;
    color:var(--metal-ink)!important;text-decoration:none;overflow-wrap:anywhere
  }
  .cg-mobile-menu > summary{
    list-style:none;justify-content:space-between;font-weight:650;
    padding-inline:clamp(16px,5vw,88px);border-bottom:1px solid transparent
  }
  .cg-mobile-menu > summary span{flex:1}
  .cg-mobile-menu > summary::-webkit-details-marker,
  .cg-mobile-menu details > summary::-webkit-details-marker{display:none}
  .cg-mobile-menu[open] > summary{border-color:var(--metal-line)}
  .cg-mobile-menu summary{cursor:pointer;list-style:none}
  .cg-mobile-menu summary::after{
    content:"";width:8px;height:8px;flex:none;margin-inline:2px 6px;
    border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(45deg)
  }
  .cg-mobile-menu details[open] > summary::after,
  .cg-mobile-menu[open] > summary::after{transform:rotate(225deg)}
  .cg-mobile-menu nav{max-width:760px;margin:auto;padding:8px 12px 12px}
  .cg-mobile-menu nav ul{list-style:none;margin:0;padding:0}
  .cg-mobile-menu nav li{margin:0;padding:0}
  .cg-mobile-menu nav > ul > li + li{border-top:1px solid var(--metal-line)}
  .cg-mobile-menu nav ul ul{padding-inline-start:18px;border-inline-start:1px solid var(--metal-line)}
  .cg-mobile-menu nav details > summary{justify-content:space-between}
  .cg-mobile-menu a[aria-current="page"]{font-weight:700;color:var(--metal-accent)!important}
  .cg-mobile-menu :is(summary,a):focus-visible{outline:2px solid var(--metal-accent);outline-offset:-2px;border-radius:4px}
  .cg-mobile-menu :is(summary,a):active{background:#8495a32b}
  .cg-mobile-menu nav h2{margin:14px 16px 2px;font:650 13px/1.5 var(--metal-font)}
  .cg-mobile-menu .cg-mobile-languages{display:flex;flex-wrap:wrap}
}
""",encoding="utf-8")
menu_labels={
    "en":("Menu","Main navigation","Language"),
    "zh_cn":("菜单","主导航","语言"),
    "zh":("選單","主導覽","語言")
}
def mobile_link(soup, original, label):
    target=original.get("href","").strip()
    if not target or target == "#" or target.lower().startswith("javascript:"):
        return None
    attrs={k:original[k] for k in ("target","rel","hreflang","aria-current","download") if original.has_attr(k)}
    a=soup.new_tag("a",href=target,attrs=attrs)
    a.string=label
    return a

def mobile_list(soup, source):
    out=soup.new_tag("ul")
    for item in source.find_all("li",recursive=False):
        anchor=item.find("a",recursive=False)
        if not anchor:continue
        name=anchor.get_text(" ",strip=True)
        if not name:continue
        sub=item.find("ul",recursive=False)
        nested=mobile_list(soup,sub) if sub else None
        link=mobile_link(soup,anchor,name)
        if nested is None or not nested.contents:
            if link:
                li=soup.new_tag("li");li.append(link);out.append(li)
            continue
        li=soup.new_tag("li")
        disclosure=soup.new_tag("details")
        summary=soup.new_tag("summary");summary.string=name;disclosure.append(summary)
        # Some parent items also have a real destination. Preserve it as a link.
        if link:
            landing=soup.new_tag("li");landing.append(link);nested.insert(0,landing)
        disclosure.append(nested);li.append(disclosure);out.append(li)
    return out

mobile_pages=0
for f in files:
    soup=BeautifulSoup(f.read_text(encoding="utf-8"),"html.parser")
    utility=soup.select_one(".cg-utility")
    source=soup.select_one("#top-nav")
    if not utility or not source:continue
    links=mobile_list(soup,source)
    if not links.contents:continue
    label,navlabel,language=menu_labels[soup.body["data-cg-lang"]]
    root=soup.new_tag("details",attrs={"class":"cg-mobile-menu"})
    summary=soup.new_tag("summary")
    summary.append(ico("menu"))
    name=soup.new_tag("span");name.string=label;summary.append(name)
    root.append(summary)
    nav=soup.new_tag("nav",attrs={"aria-label":navlabel});nav.append(links)
    lang_source=soup.select_one("#main-nav")
    if lang_source:
        langs=mobile_list(soup,lang_source)
        if langs.contents:
            h=soup.new_tag("h2");h.string=language;nav.append(h)
            langs["class"]=["cg-mobile-languages"];nav.append(langs)
    root.append(nav);utility.insert_after(root)
    soup.body["class"].append("cg-has-portable-menu")
    soup.head.append(soup.new_tag("link",rel="stylesheet",href="/cgci-modern/mobile-menu.css"))
    f.write_text(str(soup),encoding="utf-8");mobile_pages+=1
print("CGCI_MOBILE_MENU_PAGES",mobile_pages,flush=True)
if not mobile_pages:raise RuntimeError("No mobile navigation was generated")
