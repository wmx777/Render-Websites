#!/usr/bin/env python3
"""Read-only, bounded public-site snapshot for a static Render test."""
import concurrent.futures as cf
import hashlib, html, json, os, re, threading, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote, quote, urlunsplit
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener
from bs4 import BeautifulSoup

BASE=Path(__file__).resolve().parent
OUT=BASE/"public"
OUT.mkdir(exist_ok=True)
manifest=json.loads((BASE/"manifest.json").read_text(encoding="utf-8"))
ORIGIN="https://life-builds.com/"
HOSTS={"life-builds.com","www.life-builds.com"}
ASSET_HOSTS=HOSTS|{"i0.wp.com","i1.wp.com","i2.wp.com","s0.wp.com","s1.wp.com","s2.wp.com","fonts.googleapis.com","fonts.gstatic.com"}
deadline=time.monotonic()+420
MAX_TOTAL=180*1024*1024
lock=threading.Lock()
used=0
asset_cache={}
asset_failures=set()
def valid(url,hosts):
    p=urlsplit(url)
    return p.scheme=="https" and p.hostname in hosts and not p.username and not p.password and p.port in (None,443)
class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not valid(newurl,ASSET_HOSTS):
            raise ValueError("redirect outside allowed hosts")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url,hosts,limit):
    global used
    if not valid(url,hosts) or time.monotonic()>deadline:
        raise ValueError("URL or build budget")
    req=Request(url,headers={"User-Agent":"LifeBuilds-Owner-Test-Snapshot/1.0","Accept":"*/*"})
    with build_opener(Redirect()).open(req,timeout=12) as res:
        if not valid(res.geturl(),hosts):
            raise ValueError("redirect outside source")
        data=res.read(limit+1)
        if len(data)>limit: raise ValueError("resource too large")
        with lock:
            if used+len(data)>MAX_TOTAL: raise ValueError("snapshot byte budget")
            used+=len(data)
        return data,res.headers.get_content_type(),res.geturl()
def cleanpath(url):
    p=urlsplit(url)
    if p.query or not valid(url,HOSTS): return None
    parts=[unquote(s) for s in p.path.split("/") if s]
    if any(s in (".","..") or "/" in s or "\\" in s or "\x00" in s for s in parts):return None
    return "/"+"/".join(quote(s,safe="-._~") for s in parts)+("/" if parts else "")
def output_path(path):
    parts=[unquote(x) for x in path.split("/") if x]
    return OUT.joinpath(*parts,"index.html")
entries={cleanpath(e["url"]):e for e in manifest["entries"] if cleanpath(e["url"])}
entries.setdefault("/",{"url":ORIGIN,"title":"生命建造","type":"home"})
def absolute(raw,base):
    if not raw:return raw
    raw=str(raw).strip()
    if raw.startswith(("#","data:","mailto:","tel:")):return raw
    url=urljoin(base,raw)
    return url if urlsplit(url).scheme in ("http","https") else ""
def cache_asset(raw,base):
    url=absolute(raw,base)
    if not url or url.startswith(("data:","#")) or not valid(url,ASSET_HOSTS):return url
    p=urlsplit(url); ext=Path(p.path).suffix.lower()
    if ext not in (".css",".jpg",".jpeg",".png",".webp",".gif",".svg",".ico",".woff",".woff2",".ttf",".otf",".avif",".pdf",".mp3",".mp4",".ogg",".wav",".m4a"):return url
    if ext in (".pdf",".mp3",".mp4",".ogg",".wav",".m4a"):return url
    if ext==".svg":return url # avoid active SVG on test origin
    key=urlunsplit((p.scheme,p.netloc,p.path,p.query,""))
    with lock:
        if key in asset_cache:return asset_cache[key]
    dest="/__snapshot_assets/"+hashlib.sha256(key.encode()).hexdigest()[:32]+ext
    try:
        data,ctype,final=fetch(key,ASSET_HOSTS,3*1024*1024)
        if ext==".css":
            if ctype!="text/css":raise ValueError("not stylesheet")
            data=rewrite_css(data.decode("utf-8","replace"),final).encode()
        elif not (ctype.startswith("image/") or ctype.startswith("font/") or ctype in ("application/octet-stream","application/font-woff","application/x-font-ttf")):
            raise ValueError("unexpected asset type")
        target=OUT/dest.lstrip("/")
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(data)
        with lock:asset_cache[key]=dest
        return dest
    except Exception:
        with lock:asset_failures.add(key)
        return url
def rewrite_css(css,base):
    # Keep CSS fidelity, resolve relative paths; nested resources stay on origin.
    def repl(m):
        u=m.group(2).strip()
        return 'url("'+absolute(u,base).replace('"','%22')+'")'
    return re.sub(r"url\(\s*(['\"]?)(.*?)\1\s*\)",repl,css,flags=re.I)
def snapshot(entry):
    url=entry["url"]
    data,ctype,final=fetch(url,HOSTS,4*1024*1024)
    if ctype not in ("text/html","application/xhtml+xml"):raise ValueError("not HTML")
    expected=cleanpath(url)
    if cleanpath(final)!=expected:raise ValueError("unexpected redirect")
    soup=BeautifulSoup(data,"html.parser")
    if not soup.head or not soup.body:raise ValueError("missing document structure")
    if soup.select_one('form.post-password-form, input[name="post_password"]'):raise ValueError("protected page")
    for t in soup.select("script, noscript, base, iframe, object, embed, form, input, textarea, select, button, #wpadminbar"):
        t.decompose()
    for t in soup.find_all("meta"):
        name=str(t.get("name","")).lower()
        if name in ("robots","googlebot","bingbot","google-site-verification","msvalidate.01") or t.has_attr("http-equiv"):t.decompose()
    for t in soup.find_all("link"):
        rel=t.get("rel",[])
        if "canonical" in rel or any(x in rel for x in ("pingback","preconnect","dns-prefetch","alternate","prefetch","prerender","modulepreload")):t.decompose()
        elif "stylesheet" in rel and t.get("href"):t["href"]=cache_asset(t["href"],final);t.attrs.pop("integrity",None)
        elif t.get("href"):t["href"]=absolute(t["href"],final)
    for t in soup.find_all(True):
        for attr in list(t.attrs):
            if attr.lower().startswith("on") or attr.lower() in ("action","formaction","srcdoc","ping","nonce"):del t.attrs[attr]
        if t.has_attr("style"):t["style"]=rewrite_css(t["style"],final)
        if t.name=="style" and t.string:t.string.replace_with(rewrite_css(str(t.string),final))
        for attr in ("src","poster","data-src","data-lazy-src"):
            if t.get(attr):
                if t.name in ("img","source","video","audio","track") or attr=="poster":t[attr]=cache_asset(t[attr],final)
                else:t[attr]=absolute(t[attr],final)
        if t.name=="img":
            if not t.get("src") and t.get("data-src"):t["src"]=t["data-src"]
            t.attrs.pop("loading",None)
        for attr in ("srcset","data-srcset","data-lazy-srcset"):
            if t.has_attr(attr):
                # Prefer the source image over ambiguous srcset parsing.
                if not t.get("src") and t.name=="img":
                    first=str(t[attr]).split(",")[0].strip().split(" ")[0]
                    t["src"]=cache_asset(first,final)
                del t.attrs[attr]
        if t.has_attr("href") and t.name!="link":
            href=absolute(t["href"],final)
            t["href"]=href
    soup.head.append(soup.new_tag("meta",attrs={"name":"robots","content":"noindex, nofollow"}))
    soup.head.append(soup.new_tag("link",rel="canonical",href=url))
    notice=soup.new_tag("div",attrs={"style":"padding:8px 16px;background:#fff3cd;color:#453700;font:14px/1.5 system-ui,sans-serif;text-align:center;position:relative;z-index:9999"})
    notice.string="Render 静态测试副本 · 登录、表单及动态插件已停用"
    a=soup.new_tag("a",href=url);a.string=" | 查看原站";notice.append(a);soup.body.insert(0,notice)
    return soup
success={}
failures=[]
# Homepage first, then bounded parallel fetches. No credentials or write requests.
ordered=[entries["/"]]+[e for p,e in entries.items() if p!="/"]
def job(e):
    try:
        if time.monotonic()>deadline:raise ValueError("build time budget exceeded")
        p=cleanpath(e["url"]);s=snapshot(e)
        target=output_path(p);target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(str(s),encoding="utf-8")
        return p,e,None
    except Exception as exc:return None,e,str(exc)[:160]
with cf.ThreadPoolExecutor(max_workers=4) as pool:
    for p,e,error in pool.map(job,ordered):
        if p:success[p]=e
        else:failures.append({"url":e["url"],"reason":error})
# Rewrite links only when the destination really exists, leaving other links on the original.
for p,e in success.items():
    target=output_path(p)
    soup=BeautifulSoup(target.read_text(encoding="utf-8"),"html.parser")
    for a in soup.select("a[href],area[href]"):
        href=a["href"]
        if a.get_text(strip=True)=="| 查看原站":continue
        parsed=urlsplit(href)
        local=cleanpath(href)
        if local in success:a["href"]=local+("#"+parsed.fragment if parsed.fragment else "")
    target.write_text(str(soup),encoding="utf-8")
report={"expected_urls":len(entries),"copied_urls":len(success),"failed_urls":len(failures),"local_assets":len(asset_cache),"unmirrored_asset_attempts":len(asset_failures),"download_bytes":used,"failed_pages":failures,"limitations":"Public anonymous HTML only; scripts, forms, embeds, server-side features removed; large media and some CSS dependencies reference original URLs."}
(OUT/"__snapshot_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
(OUT/"robots.txt").write_text("User-agent: *\nAllow: /\n",encoding="utf-8")
# A report/searchable inventory is useful even if the source denies the build.
items="".join('<li><a href="'+html.escape(p,quote=True)+'">'+html.escape(str(e.get("title","")))+'</a></li>' for p,e in success.items())
index='<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><meta name="viewport" content="width=device-width,initial-scale=1"><title>生命建造 · 静态测试复制报告</title><style>body{font:16px/1.7 system-ui;max-width:900px;margin:2rem auto;padding:1rem}input{width:95%;padding:10px}li{margin:5px 0}</style><h1>生命建造 · 静态测试复制报告</h1><p>实际复制 '+str(len(success))+' / '+str(len(entries))+' 个网址。失败 '+str(len(failures))+' 个。<a href="/__snapshot_report.json">详细报告</a></p><p><a href="https://life-builds.com/">原站</a></p><input id="q" placeholder="搜索已复制页面标题" oninput="for(const x of document.querySelectorAll(&quot;li&quot;))x.hidden=!x.textContent.toLowerCase().includes(this.value.toLowerCase())"><ul>'+items+'</ul></html>'
(OUT/"__snapshot_index.html").write_text(index,encoding="utf-8")
if "/" not in success:
    (OUT/"index.html").write_text(index,encoding="utf-8")
print("Snapshot report:",json.dumps({k:v for k,v in report.items() if k!="failed_pages"},ensure_ascii=False),flush=True)
if not success: raise SystemExit("No public pages fetched; refusing to publish an empty clone.")
