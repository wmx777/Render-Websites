#!/usr/bin/env python3
"""Public-only CGCI staging snapshot. No login, no POST, no origin writes."""
import hashlib, json, os, re, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, unquote
from collections import deque
import requests
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor

ORIGIN = "https://cgci.ie/"
OUT = Path(__file__).parent / "public"
OUT.mkdir(parents=True, exist_ok=True)
HOSTS = {"cgci.ie", "www.cgci.ie"}
DEADLINE = time.monotonic() + 430
MAX_PAGES, MAX_ASSETS, MAX_BYTES = 250, 2200, 25*1024*1024
UA = "CGCI-Staging-Migration/1.0 (public site snapshot)"
blocked = re.compile(r"/(?:wp-admin|wp-login\.php|wp-json|xmlrpc\.php|cart|checkout|my-account|logout|login|register|feed|wp-comments-post\.php)(?:/|$)",re.I)
asset_ext = re.compile(r"\.(?:css|js|mjs|png|jpe?g|gif|webp|avif|svg|ico|woff2?|ttf|otf|eot|pdf|mp[34]|wav|ogg|webm|zip|docx?|xlsx?|pptx?|json|vtt|xml)(?:$)", re.I)
pages, assets, failures, aliases = {}, {}, {}, {}
def norm(raw, base=ORIGIN):
    try:
        p = urlsplit(urljoin(base, str(raw).strip()))
        if p.scheme not in ("http","https") or not p.hostname or p.username or p.password:
            return None
        if p.hostname.lower() in HOSTS:
            p = p._replace(scheme="https", netloc="cgci.ie")
        return urlunsplit(p._replace(fragment=""))
    except ValueError:
        return None
def same(u): return u and urlsplit(u).hostname in HOSTS
def allowed(u):
    p=urlsplit(u)
    return not blocked.search(p.path) and not re.search(r"(?:^|&)(?:s|action|preview|nonce|token|password|replytocom)=",p.query,re.I)
def fetch(u):
    if time.monotonic()>DEADLINE: raise RuntimeError("snapshot time limit")
    with requests.get(u, headers={"User-Agent":UA,"Accept":"*/*"},timeout=(8,18),stream=True) as r:
        r.raise_for_status()
        end=norm(r.url)
        if same(u) and not same(end): raise ValueError("unexpected external redirect")
        chunks=[]; total=0
        for c in r.iter_content(65536):
            total+=len(c)
            if total>MAX_BYTES: raise ValueError("file too large")
            chunks.append(c)
            if time.monotonic()>DEADLINE: raise RuntimeError("snapshot time limit")
        return b"".join(chunks),r.headers.get("Content-Type",""),end
def clean_path(p):
    # Keep URL-encoded characters in references but safely decode filenames.
    parts=[unquote(x) for x in p.split("/") if x]
    if any(x in (".","..") or "/" in x or "\\" in x or "\x00" in x for x in parts):
        return "snapshot-files/"+hashlib.sha256(p.encode()).hexdigest()
    return "/".join(parts)
def target(u, is_page):
    p=urlsplit(u); path=clean_path(p.path)
    if is_page:
        if p.query:
            return "snapshot-pages/"+hashlib.sha256(u.encode()).hexdigest()[:20]+"/index.html"
        if path.endswith((".html",".htm")): return path
        return (path+"/" if path else "")+"index.html"
    if not same(u):
        path="snapshot-external/"+p.hostname+"/"+path
    if not path or p.path.endswith("/"): path=(path+"/" if path else "")+"resource"
    # Preserve path for versioned assets; hash non-version query resources.
    if p.query and not re.fullmatch(r"(?:ver|v|version)=[^&]+",p.query):
        stem,ext=os.path.splitext(path)
        path=stem+"-"+hashlib.sha256(p.query.encode()).hexdigest()[:10]+ext
    return path
def route(u, is_page):
    from urllib.parse import quote
    p=target(u,is_page)
    if is_page and p.endswith("/index.html"): p=p[:-10]
    elif is_page and p=="index.html": p=""
    return "/"+quote(p,safe="/-._~")
def put(path,data):
    f=OUT/path
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_bytes(data)
def record(u,exc): failures[u]=str(exc)[:220]
def asset_add(u):
    if not u or not same(u) or not allowed(u) or u in assets or len(assets)>=MAX_ASSETS: return
    assets[u]=None
def is_asset(u): return bool(asset_ext.search(urlsplit(u).path))
def parse_srcset(value):
    if value.startswith("data:"): return []
    return [x.strip().split(None,1) for x in value.split(",") if x.strip()]
CSS_URL=re.compile(r"url\(\s*(['\"]?)([^)'\"\n]+)\1\s*\)",re.I)
CSS_IMPORT=re.compile(r"(@import\s+)(['\"])([^'\"]+)\2",re.I)
def css_refs(css,base):
    for m in CSS_URL.finditer(css): asset_add(norm(m.group(2),base))
    for m in CSS_IMPORT.finditer(css): asset_add(norm(m.group(3),base))
def html_discover(soup,u,queue):
    for tag in soup.find_all(True):
        for attr in ("src","poster","data-src","data-lazy-src","data-original","data-background","data-bg","data-src-retina"):
            if tag.get(attr): asset_add(norm(tag[attr],u))
        for attr in ("srcset","data-srcset","data-lazy-srcset"):
            if tag.get(attr):
                for part in parse_srcset(tag[attr]): asset_add(norm(part[0],u))
        href=tag.get("href")
        if href:
            v=norm(href,u)
            if same(v) and allowed(v):
                if tag.name=="link":
                    rel=set(tag.get("rel",[]))
                    if rel.intersection({"stylesheet","icon","shortcut","apple-touch-icon","preload","modulepreload","manifest"}) or is_asset(v): asset_add(v)
                    elif rel.intersection({"alternate","canonical"}) and not tag.get("type"): queue.append(v)
                elif tag.name in ("a","area"):
                    if is_asset(v): asset_add(v)
                    else: queue.append(v)
        if tag.name=="option" and tag.get("value"):
            v=norm(tag["value"],u)
            if same(v) and (str(tag["value"]).startswith(("/", "http"))): queue.append(v)
        if tag.get("style"): css_refs(tag["style"],u)
        if tag.name=="style": css_refs(tag.get_text(),u)
seeds=["/","/zh_cn/","/zh/","/weekly-services/","/latest-news-event-page/"]
queue=deque(norm(x) for x in seeds)
# Discover publicly exposed sitemap URLs, if the origin provides them.
for name in ("sitemap.xml","wp-sitemap.xml","sitemap_index.xml"):
    try:
        data,typ,end=fetch(urljoin(ORIGIN,name))
        if "xml" not in typ.lower() and b"<urlset" not in data[:1000] and b"<sitemapindex" not in data[:1000]: continue
        xml=BeautifulSoup(data,"html.parser")
        for loc in xml.find_all("loc"):
            v=norm(loc.get_text(strip=True))
            if same(v) and allowed(v) and not is_asset(v): queue.append(v)
            elif same(v) and v.endswith(".xml"):
                try:
                    d,_,_=fetch(v)
                    for loc2 in BeautifulSoup(d,"html.parser").find_all("loc"):
                        w=norm(loc2.get_text(strip=True))
                        if same(w) and allowed(w) and not is_asset(w): queue.append(w)
                except Exception as e: record(v,e)
    except Exception: pass
seen=set()
while queue and len(pages)<MAX_PAGES and time.monotonic()<DEADLINE-60:
    u=queue.popleft()
    if not u or u in seen or not same(u) or not allowed(u): continue
    seen.add(u)
    try:
        data,typ,end=fetch(u)
        if "html" not in typ.lower() and not re.search(br"<(?:html|!doctype)",data[:1500],re.I):
            assets[u]=(data,typ,end); continue
        if end!=u: aliases[u]=end
        if end in pages: continue
        soup=BeautifulSoup(data,"html.parser")
        if not soup.find("body"): raise ValueError("not a full HTML document")
        pages[end]=soup
        html_discover(soup,end,queue)
        print("PAGE",end,flush=True)
    except Exception as e: record(u,e)
if ORIGIN not in pages:
    raise RuntimeError("CGCI home page could not be copied; refusing to publish an empty site. "+str(failures.get(ORIGIN)))
# Download assets in modest batches, discovering CSS dependencies recursively.
attempted=set()
while time.monotonic()<DEADLINE-10:
    pending=[u for u,v in assets.items() if v is None and u not in attempted]
    if not pending: break
    batch=pending[:80]; attempted.update(batch)
    def get_one(u):
        try: return u,fetch(u),None
        except Exception as e: return u,None,e
    with ThreadPoolExecutor(max_workers=6) as pool:
        for u,result,err in pool.map(get_one,batch):
            if err: record(u,err); continue
            data,typ,end=result
            if "text/html" in typ.lower(): record(u,"unexpected HTML for asset"); continue
            assets[u]=result
            if "text/css" in typ.lower() or urlsplit(u).path.endswith(".css"):
                css_refs(data.decode("utf-8","replace"),end)
    print("ASSETS",sum(v is not None for v in assets.values()),"/",len(assets),flush=True)
def rewrite(raw,base):
    if not raw or str(raw).startswith(("#","mailto:","tel:","data:","javascript:","blob:")): return raw
    u=norm(raw,base)
    if not u: return raw
    suffix=("#"+urlsplit(urljoin(base,raw)).fragment) if urlsplit(urljoin(base,raw)).fragment else ""
    canonical=aliases.get(u,u)
    if canonical in pages: return route(canonical,True)+suffix
    if assets.get(u) is not None: return route(u,False)+suffix
    return urljoin(base,raw)
def css_rewrite(css,base):
    css=CSS_URL.sub(lambda m:"url(\""+rewrite(m.group(2),base)+"\")",css)
    return CSS_IMPORT.sub(lambda m:m.group(1)+m.group(2)+rewrite(m.group(3),base)+m.group(2),css)
for u,v in assets.items():
    if v is None: continue
    data,typ,end=v
    if "text/css" in typ.lower() or urlsplit(u).path.endswith(".css"):
        data=css_rewrite(data.decode("utf-8","replace"),end).encode()
    put(target(u,False),data)
for u,soup in pages.items():
    if soup.head is None: continue
    for b in soup.find_all("base"): b.decompose()
    for old in soup.find_all("meta",attrs={"name":re.compile(r"^(robots|googlebot|bingbot)$",re.I)}): old.decompose()
    tag=soup.new_tag("meta",attrs={"name":"robots","content":"noindex, nofollow, noarchive"}); soup.head.append(tag)
    for tag in soup.find_all(True):
        for attr in ("src","href","poster","data-src","data-lazy-src","data-original","data-background","data-bg","data-src-retina"):
            if not tag.get(attr): continue
            if tag.name=="link" and "canonical" in tag.get("rel",[]): continue
            tag[attr]=rewrite(tag[attr],u)
        for attr in ("srcset","data-srcset","data-lazy-srcset"):
            if tag.get(attr):
                parts=parse_srcset(tag[attr])
                if parts: tag[attr]=", ".join(" ".join([rewrite(p[0],u)]+p[1:]) for p in parts)
        if tag.name=="option" and tag.get("value") and str(tag["value"]).startswith(("/", "http")):
            tag["value"]=rewrite(tag["value"],u)
        if tag.get("style"): tag["style"]=css_rewrite(tag["style"],u)
        if tag.name=="style" and tag.string: tag.string.replace_with(css_rewrite(str(tag.string),u))
        if tag.name=="form":
            tag["action"]="#"; tag["onsubmit"]="return false;"
    # Preserve visual appearance; staging must not submit live forms.
    guard=soup.new_tag("script"); guard.string="document.addEventListener('submit',function(e){e.preventDefault();e.stopImmediatePropagation();},true);"
    soup.head.insert(0,guard)
    put(target(u,True),str(soup).encode("utf-8"))
# Noindex pages rather than blocking all crawlers (they must see the noindex).
put("robots.txt",b"User-agent: *\nDisallow:\n")
report={"origin":ORIGIN,"pages":len(pages),"assets":sum(v is not None for v in assets.values()),"missing_assets":sum(v is None for v in assets.values()),"pages_urls":sorted(pages),"failures":failures,"limits":{"page_cap":MAX_PAGES,"asset_cap":MAX_ASSETS,"remaining_queue":len(queue)},"mode":"public static snapshot; forms disabled; backend not copied"}
put("snapshot-report.json",json.dumps(report,ensure_ascii=False,indent=2).encode())
print(json.dumps({k:v for k,v in report.items() if k not in ("pages_urls","failures")}),flush=True)
