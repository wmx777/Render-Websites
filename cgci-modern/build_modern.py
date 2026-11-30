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
