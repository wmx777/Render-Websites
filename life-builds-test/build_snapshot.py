#!/usr/bin/env python3
"""Read-only, bounded public-site snapshot for a static Render test."""
import concurrent.futures as cf
import gzip, hashlib, html, json, os, re, threading, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote, quote, urlunsplit
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener
from bs4 import BeautifulSoup

BASE=Path(__file__).resolve().parent
OUT=BASE/"public"
OUT.mkdir(exist_ok=True)
manifest=json.loads((BASE/"manifest.json").read_text(encoding="utf-8"))
ORIGIN="https://life-builds.com/"
HOSTS={"life-builds.com","www.life-builds.com","lifebuilds.wordpress.com"}
ASSET_HOSTS=HOSTS|{"i0.wp.com","i1.wp.com","i2.wp.com","s0.wp.com","s1.wp.com","s2.wp.com","fonts.googleapis.com","fonts.gstatic.com","lifebuilds.files.wordpress.com"}
deadline=time.monotonic()+455
page_deadline=deadline-55
MAX_TOTAL=300*1024*1024
MAX_ASSET_BYTES=55*1024*1024
asset_bytes=0
lock=threading.Lock()
used=0
asset_cache={}
asset_failures={}
asset_candidates={}
asset_lock=threading.Lock()
page_fallbacks={}
redirected_pages={}
page_errors={}
original_count=len(manifest["entries"])
def valid(url,hosts):
    p=urlsplit(url)
    return p.scheme=="https" and p.hostname in hosts and not p.username and not p.password and p.port in (None,443)
class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not valid(newurl,ASSET_HOSTS):
            raise ValueError("redirect outside allowed hosts")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url,hosts,limit):
    global used, asset_bytes
    if not valid(url,hosts) or time.monotonic()>deadline:
        raise ValueError("URL or build budget")
    req=Request(url,headers={"User-Agent":"LifeBuilds-Owner-Test-Snapshot/1.0","Accept":"*/*","Accept-Encoding":"gzip"})
    with build_opener(Redirect()).open(req,timeout=12) as res:
        if not valid(res.geturl(),hosts):
            raise ValueError("redirect outside source")
        data=res.read(limit+1)
        if len(data)>limit: raise ValueError("resource too large")
        if res.headers.get("Content-Encoding","").lower()=="gzip":
            import io
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as gz:
                data=gz.read(limit+1)
            if len(data)>limit:raise ValueError("decompressed resource too large")
        with lock:
            if used+len(data)>MAX_TOTAL: raise ValueError("snapshot byte budget")
            if hosts is ASSET_HOSTS:
                if asset_bytes+len(data)>MAX_ASSET_BYTES:raise ValueError("asset byte budget")
                asset_bytes+=len(data)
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
original_paths=set(entries)
for route,title in [("/resource/gifts/","属灵测试题"),("/growth-journey/","成长历程"),("/daily-verse/","每日金句"),("/en/","English")]:
    entries.setdefault(route,{"url":urljoin(ORIGIN,route),"title":title,"type":"public-feature"})
def absolute(raw,base):
    if not raw:return raw
    raw=str(raw).strip()
    if raw.startswith(("#","data:","mailto:","tel:")):return raw
    url=urljoin(base,raw)
    return url if urlsplit(url).scheme in ("http","https") else ""
def cache_asset(raw,base,hint=""):
    """Register public assets during page copying, download in a separate pass."""
    url=absolute(raw,base)
    if not url or url.startswith(("data:","#")) or not valid(url,ASSET_HOSTS):return url
    p=urlsplit(url)
    ext=Path(p.path).suffix.lower()
    allowed={".css",".jpg",".jpeg",".png",".webp",".gif",".ico",".woff",".woff2",".ttf",".otf",".avif"}
    if ext not in allowed and hint!="css":return url
    key=urlunsplit((p.scheme,p.netloc,p.path,p.query,""))
    # Reject potentially sensitive query parameters, administrative paths, and executable files.
    if re.search(r"(?i)(?:token|nonce|auth|secret|signature|key)=",p.query) or re.search(r"/(?:wp-admin|wp-json|wp-login)(?:/|$)",p.path):return url
    if hint=="css":ext=".css"
    with lock:asset_candidates.setdefault(key,ext)
    return url
def mirror_asset(item):
    key,ext=item
    if time.monotonic()>deadline-15:return key,None,"asset time budget"
    try:
        data,ctype,final=fetch(key,ASSET_HOSTS,5*1024*1024)
        if ext==".css":
            if ctype!="text/css":raise ValueError("unexpected CSS MIME "+ctype)
            data=rewrite_css(data.decode("utf-8","replace"),final).encode()
        elif ctype in ("image/svg+xml","text/html","application/xhtml+xml","application/javascript","text/javascript"):
            raise ValueError("unsafe MIME "+ctype)
        elif not (ctype.startswith("image/") or ctype.startswith("font/") or ctype in ("application/octet-stream","application/font-woff","application/x-font-ttf","application/vnd.ms-fontobject")):
            raise ValueError("unexpected asset MIME "+ctype)
        dest="/__snapshot_assets/"+hashlib.sha256(key.encode()).hexdigest()[:32]+ext
        target=OUT/dest.lstrip("/")
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(data)
        return key,dest,None
    except Exception as exc:return key,None,str(exc)[:180]
def rewrite_css(css,base):
    def repl(m):
        u=m.group(2).strip()
        return 'url("'+cache_asset(u,base).replace('"','%22')+'")'
    css=re.sub(r"url\(\s*(['\"]?)(.*?)\1\s*\)",repl,css,flags=re.I)
    def import_repl(m):
        return '@import "'+cache_asset(m.group(2),base,"css").replace('"','%22')+'"'
    return re.sub(r"@import\s+(['\"])(.*?)\1",import_repl,css,flags=re.I)
def local_asset(raw):
    p=urlsplit(str(raw))
    key=urlunsplit((p.scheme,p.netloc,p.path,p.query,""))
    return asset_cache.get(key,raw)
def snapshot(entry):
    url=entry["url"]
    data,ctype,final=fetch(url,HOSTS,4*1024*1024)
    if ctype not in ("text/html","application/xhtml+xml"):raise ValueError("not HTML")
    expected=cleanpath(url)
    if cleanpath(final)!=expected:
        raise ValueError("unexpected redirect to "+final)
    soup=BeautifulSoup(data,"html.parser")
    if not soup.head or not soup.body:raise ValueError("missing document structure")
    if soup.select_one('form.post-password-form, input[name="post_password"]'):raise ValueError("protected page")
    # Restore only safe native controls. Do not execute copied WordPress scripts.
    for t in soup.select("iframe"):
        src=absolute(t.get("src",""),final)
        u=urlsplit(src)
        if u.scheme=="https" and u.hostname in ("www.youtube.com","www.youtube-nocookie.com","player.vimeo.com") and (u.path.startswith("/embed/") or u.path.startswith("/video/")):
            t.attrs={"src":src,"title":t.get("title","Video"),"loading":"lazy","sandbox":"allow-scripts allow-same-origin allow-presentation","allowfullscreen":"","referrerpolicy":"no-referrer","style":"width:100%;aspect-ratio:16/9;border:0"}
        else:
            a=soup.new_tag("a",href=src if src.startswith("https://") else url)
            a.string="在原页面查看嵌入内容 / View embedded content"
            t.replace_with(a)
    for t in soup.select("script, noscript, base, object, embed, form, #wpadminbar"):
        t.decompose()
    for t in soup.select("input,textarea,select"):
        t["disabled"]=""
        t.attrs.pop("name",None)
        t.attrs.pop("value",None)
    for t in soup.select("button"):
        t["type"]="button"
        control=t.get("aria-controls")
        if control and soup.find(id=control):
            t["data-lb-toggle"]=control
            t.attrs.pop("disabled",None)
        else:
            t["disabled"]=""
    for t in soup.select("audio,video"):
        t["controls"]=""
        t["preload"]="none"
        t.attrs.pop("autoplay",None)
    for t in soup.find_all("meta"):
        name=str(t.get("name","")).lower()
        if name in ("robots","googlebot","bingbot","google-site-verification","msvalidate.01") or t.has_attr("http-equiv"):t.decompose()
    for t in soup.find_all("link"):
        rel=t.get("rel",[])
        if "canonical" in rel or any(x in rel for x in ("pingback","preconnect","dns-prefetch","alternate","prefetch","prerender","modulepreload")):t.decompose()
        elif "stylesheet" in rel and t.get("href"):t["href"]=cache_asset(t["href"],final,"css");t.attrs.pop("integrity",None)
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
    for old in soup.select("#lb-test-notice, #lb-test-tools"):
        old.decompose()
    for old in list(soup.find_all(string=re.compile("Render 静态测试副本 · 登录、表单及动态插件已停用"))):
        if old.parent and old.parent.name in ("div","span","p"):
            old.extract()
    notice=soup.new_tag("div",id="lb-test-notice")
    notice.string="独立测试站 · 部分动态功能仍需原站 / Independent test site"
    a=soup.new_tag("a",href=url);a.string=" | 查看原站";notice.append(a);soup.body.insert(0,notice)
    soup.head.append(soup.new_tag("link",rel="stylesheet",href="/__interaction.css"))
    soup.body.append(soup.new_tag("script",src="/__interaction.js",defer=True))
    return soup
success={}
failures=[]
# Homepage first, then bounded parallel fetches. No credentials or write requests.
def priority(item):
    p,e=item
    return (0 if p=="/" else 1 if p in ("/prayer/","/spiritual-library/","/resource/gifts/","/growth-journey/","/daily-verse/","/en/") or re.search(r"/(en|zh-hant|search|assessment|growth|playlist|prayer-generator|faith-assessments)(/|$)",p) else 2 if e.get("type")=="page" else 3)
ordered=[e for p,e in sorted(entries.items(),key=priority)]
def job(e):
    try:
        if time.monotonic()>page_deadline:raise ValueError("page time budget exceeded")
        p=cleanpath(e["url"]);s=snapshot(e)
        target=output_path(p);target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(str(s),encoding="utf-8")
        return p,e,None
    except Exception as exc:return None,e,str(exc)[:160]
# Fetch home and key hubs first; discover explicit feature links before bulk content.
feature_pattern=re.compile(r"^/(?:en|zh-hant|zh-hans|zh-tw|zh-cn|traditional(?:-chinese)?|faith-assessments?|spiritual-assessments?|growth-journey|daily-verse|playlists?|prayer-generator|english-prayer|search)(?:/|$)",re.I)
feature_text=re.compile(r"信仰测评|信仰測評|属灵测评|屬靈測評|灵命成长|靈命成長|祷告生成|禱告生成|播放列表|繁體中文|繁体中文|English|faith assessment|growth journey|prayer generator|playlist",re.I)
discovered={}
def accept(result):
    p,e,error=result
    if p:success[p]=e
    else:failures.append({"url":e["url"],"reason":error})
def discover(p):
    soup=BeautifulSoup(output_path(p).read_text(encoding="utf-8"),"html.parser")
    for a in soup.select("a[href]"):
        raw=a["href"];local=cleanpath(raw)
        if not local or local in entries or len(discovered)>=40:continue
        if re.search(r"/(?:wp-admin|wp-json|wp-login|logout|cart|checkout|account|xmlrpc|wp-content|wp-includes|feed)(?:/|$)",local,re.I):continue
        if "." in local.rstrip("/").rsplit("/",1)[-1]:continue
        title=a.get_text(" ",strip=True)
        if feature_pattern.search(local) or feature_text.search(title):
            discovered[local]={"url":raw,"title":title,"type":"public-feature"}
seed=[e for e in ordered if cleanpath(e["url"]) in ("/","/prayer/","/spiritual-library/","/resource/gifts/","/growth-journey/","/daily-verse/","/en/")]
for e in seed:accept(job(e))
for p in list(success):discover(p)
for p,e in list(discovered.items()):entries[p]=e
seen_seeds={cleanpath(e["url"]) for e in seed}
remainder=list(discovered.values())+[e for e in ordered if cleanpath(e["url"]) not in seen_seeds]
with cf.ThreadPoolExecutor(max_workers=4) as pool:
    for result in pool.map(job,remainder):accept(result)
# Retry failed page URLs once within a separate reserve, then attempt public REST text fallback.
# Only published, unprotected records with matching IDs and canonical paths are eligible.
by_url={e["url"]:e for e in entries.values()}
retry=list(failures)
failures.clear()
for err in retry:
    e=by_url.get(err["url"])
    if not e or time.monotonic()>deadline-45:
        failures.append(err);continue
    try:
        p=cleanpath(e["url"]);s=snapshot(e)
        target=output_path(p);target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(str(s),encoding="utf-8");success[p]=e
        continue
    except Exception as exc:
        reason=str(exc)[:180]
    if e.get("type") not in ("page","post") or not isinstance(e.get("id"),int):
        failures.append({"url":e["url"],"reason":reason});continue
    try:
        kind="pages" if e["type"]=="page" else "posts"
        api=urljoin(ORIGIN,"/wp-json/wp/v2/"+kind+"/"+str(e["id"])+"?_fields=id,link,status,content,title")
        raw,ctype,_=fetch(api,HOSTS,4*1024*1024)
        if ctype!="application/json":raise ValueError("REST did not return JSON")
        record=json.loads(raw);content=record.get("content",{})
        if record.get("id")!=e["id"] or record.get("status")!="publish" or content.get("protected") or cleanpath(record.get("link",""))!=p:raise ValueError("REST identity/publication mismatch")
        if not content.get("rendered","").strip():raise ValueError("REST body empty")
        body=BeautifulSoup(content["rendered"],"html.parser")
        for t in body.select("script,iframe,object,embed,form,base,meta,link,svg,input,textarea,select,button"):t.decompose()
        for t in body.find_all(True):
            for attr in list(t.attrs):
                if attr.lower().startswith("on") or attr.lower() in ("srcdoc","action","formaction","ping","nonce","style"):del t.attrs[attr]
            for attr in ("href","src","poster"):
                if t.get(attr):t[attr]=cache_asset(t[attr],e["url"]) if attr!="href" else absolute(t[attr],e["url"])
        title=html.escape(str(e.get("title","")))
        target=output_path(p);target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text('<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+'</title><link rel="canonical" href="'+html.escape(e["url"],quote=True)+'"><link rel="stylesheet" href="/__interaction.css"></head><body><main class="lb-standalone"><p><a href="/">测试站首页</a></p><p>原文正文备用副本 · 原主题样式未完整复制</p><h1>'+title+'</h1>'+str(body)+'</main><script src="/__interaction.js" defer></script></body></html>',encoding="utf-8")
        success[p]=e;page_fallbacks[p]=reason
    except Exception as exc:
        failures.append({"url":e["url"],"reason":reason,"fallback_error":str(exc)[:180]})
# Mirror collected styles and images separately, with bounded retries and CSS dependencies.
for batch_number in range(3):
    pending=[(k,v) for k,v in asset_candidates.items() if k not in asset_cache and k not in asset_failures]
    pending.sort(key=lambda i:(i[1]!=".css",i[0]))
    if not pending or time.monotonic()>deadline-15:break
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        for key,dest,error in pool.map(mirror_asset,pending[:350]):
            if dest:asset_cache[key]=dest
            else:asset_failures[key]=error
for key in asset_candidates:
    if key not in asset_cache and key not in asset_failures:asset_failures[key]="not reached within asset budget"
for file in (OUT/"__snapshot_assets").glob("*.css"):
    css=file.read_text(encoding="utf-8")
    for url,dest in asset_cache.items():
        if url in css:css=css.replace(url,dest)
    file.write_text(css,encoding="utf-8")
# Rewrite links only when the destination really exists, leaving other links on the original.
search_rows=[]
for p,e in success.items():
    target=output_path(p)
    soup=BeautifulSoup(target.read_text(encoding="utf-8"),"html.parser")
    for a in soup.select("a[href],area[href]"):
        href=a["href"]
        if a.get_text(strip=True)=="| 查看原站":continue
        parsed=urlsplit(href)
        local=cleanpath(href)
        if local in success:a["href"]=local+("#"+parsed.fragment if parsed.fragment else "")
    # Index actual copied text, excluding site chrome, controls and scripts.
    main=soup.select_one("main, article, .entry-content, .wp-block-post-content") or soup.body
    for chrome in main.select("nav,header,footer,script,style,#lb-test-notice"):
        chrome.decompose()
    body=re.sub(r"\s+"," ",main.get_text(" ",strip=True))[:16000]
    search_rows.append({"path":p,"title":str(e.get("title","")),"text":body})
    # Reparse original for output so indexing does not remove visible site elements.
    soup=BeautifulSoup(target.read_text(encoding="utf-8"),"html.parser")
    for a in soup.select("a[href],area[href]"):
        href=a["href"]
        if a.get_text(strip=True)=="| 查看原站":continue
        parsed=urlsplit(href);local=cleanpath(href)
        if local in success:a["href"]=local+("#"+parsed.fragment if parsed.fragment else "")
    for t in soup.find_all(True):
        for attr in ("src","poster","data-src","data-lazy-src","href"):
            if t.get(attr):t[attr]=local_asset(t[attr])
        if t.has_attr("style"):
            t["style"]=re.sub(r'url\("([^"]+)"\)',lambda m:'url("'+str(local_asset(m.group(1)))+'")',t["style"])
        if t.name=="style" and t.string:
            t.string.replace_with(re.sub(r'url\("([^"]+)"\)',lambda m:'url("'+str(local_asset(m.group(1)))+'")',str(t.string)))
    target.write_text(str(soup),encoding="utf-8")
(OUT/"__interaction.js").write_bytes((BASE/"interaction.js").read_bytes())
(OUT/"__interaction.css").write_bytes((BASE/"interaction.css").read_bytes())
(OUT/"__search_data.json.gz").write_bytes(gzip.compress(json.dumps(search_rows,ensure_ascii=False,separators=(",",":")).encode("utf-8"),compresslevel=5))
(OUT/"__search_titles.json").write_text(json.dumps([{"path":r["path"],"title":r["title"],"text":""} for r in search_rows],ensure_ascii=False,separators=(",",":")),encoding="utf-8")
def standalone(title,body):
    return '<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(title)+'</title><link rel="stylesheet" href="/__interaction.css"></head><body><main class="lb-standalone"><p><a href="/">返回测试站首页</a></p><h1>'+html.escape(title)+'</h1>'+body+'</main><script src="/__interaction.js" defer></script></body></html>'
(OUT/"__search.html").write_text(standalone("生命建造 · 全文搜索",'<p>搜索本次成功复制的公开网页正文。每页索引最多16,000个字符；未复制页面不在索引中。</p><form id="lb-search-form"><label for="lb-query">关键词</label><input id="lb-query" required><button>搜索</button></form><p id="lb-search-status" role="status"></p><ol id="lb-results"></ol>'),encoding="utf-8")
(OUT/"__journal.html").write_text(standalone("生命建造 · 本地灵命成长记录",'<p>这是独立测试版的本地记录工具，不是原插件的完全复制。内容只存在当前浏览器，不发送给服务器。请勿在共享设备保存敏感信息。</p><form id="lb-journal-form"><label for="lb-date">日期</label><input id="lb-date" type="date" required><label for="lb-note">经文、反思与祷告记录</label><textarea id="lb-note" rows="8" maxlength="10000" required></textarea><button>保存</button></form><p id="lb-journal-status" role="status"></p><button id="lb-journal-export" type="button">导出我的记录</button><ul id="lb-journal-list"></ul>'),encoding="utf-8")
(OUT/"__prayer_ai.html").write_text(standalone("生命建造 · 本地 AI 祷告辅助",'<p>独立实验功能，不是原站 Groq 祷告插件。只有支持内置语言模型的浏览器和设备才能使用；首次可能需要下载模型。不会调用收费 API，不将祷告主题发送到本网站后台。</p><form id="lb-ai-form"><label for="lb-ai-language">语言</label><select id="lb-ai-language"><option value="zh">中文</option><option value="en">English</option></select><label for="lb-ai-topic">祷告主题</label><textarea id="lb-ai-topic" rows="5" maxlength="2000" required></textarea><button id="lb-ai-submit">使用本地 AI 生成</button></form><p id="lb-ai-status" role="status"></p><pre id="lb-ai-output" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre>'),encoding="utf-8")
(OUT/"__faith_assessments.html").write_text(standalone("生命建造 · 原有属灵测评",'<p>以下四项是从生命建造当前公开 WordPress 正文核对的原有测评入口，将在原服务上完成。测试站不收集答案，也没有改变题库和评分。</p><ul><li><a href="https://sites.google.com/view/lifebuilder/resource/leader" rel="noopener noreferrer">小组带领状态评估</a></li><li><a href="https://sites.google.com/view/lifebuilder/resource/Spiritual-Gifts?authuser=0" rel="noopener noreferrer">发掘你的属灵恩赐（中文）</a></li><li><a href="https://sites.google.com/view/lifebuilder/resource/spiritual-gifts-exploration?authuser=0" rel="noopener noreferrer">Discover Your Spiritual Gifts（英文）</a></li><li><a href="https://sites.google.com/view/lifebuilder/resource/Gospel-Meeting" rel="noopener noreferrer">茶话会带领力评估（中文）</a></li></ul><p><a href="https://life-builds.com/resource/gifts/">原网站属灵测试题目录</a></p>'),encoding="utf-8")
(OUT/"__prayer_cloud.html").write_text(standalone("生命建造 · AI 祷告接口测试",'<p>这是独立的受限测试接口，尚需管理员配置 Groq 免费账户密钥及测试访问令牌。只有您主动提交时，主题才会发送至独立 AI 后台及 Groq；请勿填写私人资料。此处需要的是测试访问令牌，不是 Groq API 密钥。</p><form id="lb-cloud-form"><label for="lb-cloud-token">测试访问令牌</label><input id="lb-cloud-token" type="password" autocomplete="off" required><label for="lb-cloud-lang">语言</label><select id="lb-cloud-lang"><option value="zh">中文</option><option value="en">English</option></select><label for="lb-cloud-topic">祷告主题</label><textarea id="lb-cloud-topic" rows="5" maxlength="2000" required></textarea><button id="lb-cloud-submit">生成祷告</button></form><p id="lb-cloud-status" role="status"></p><pre id="lb-cloud-output" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre><p><a href="/__prayer_ai.html">使用浏览器本地 AI</a></p>'),encoding="utf-8")
report={"expected_urls":len(entries),"copied_urls":len(success),"failed_urls":len(failures),"local_assets":len(asset_cache),"unmirrored_asset_attempts":len(asset_failures),"asset_candidates":len(asset_candidates),"asset_bytes":asset_bytes,"failed_assets":[{"url":k,"reason":v} for k,v in asset_failures.items()],"original_manifest_urls":len(original_paths),"original_manifest_copied":sum(p in success for p in original_paths),"rest_text_fallbacks":page_fallbacks,"download_bytes":used,"failed_pages":failures,"search_indexed":len(search_rows),"discovered_feature_routes":len(discovered),"limitations":"Independent test interactions only; original WordPress scripts, forms and server-side features disabled; allowlisted video embeds and native media restored; AI, exact quizzes and private features not restored; large media and some CSS dependencies reference original URLs."}
(OUT/"__snapshot_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
(OUT/"robots.txt").write_text("User-agent: *\nAllow: /\n",encoding="utf-8")
# A report/searchable inventory is useful even if the source denies the build.
items="".join('<li><a href="'+html.escape(p,quote=True)+'">'+html.escape(str(e.get("title","")))+'</a></li>' for p,e in success.items())
index='<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><meta name="viewport" content="width=device-width,initial-scale=1"><title>生命建造 · 静态测试复制报告</title><style>body{font:16px/1.7 system-ui;max-width:900px;margin:2rem auto;padding:1rem}input{width:95%;padding:10px}li{margin:5px 0}</style><h1>生命建造 · 静态测试复制报告</h1><p>实际复制 '+str(len(success))+' / '+str(len(entries))+' 个网址。失败 '+str(len(failures))+' 个。<a href="/__snapshot_report.json">详细报告</a></p><p><a href="https://life-builds.com/">原站</a></p><input id="q" placeholder="搜索已复制页面标题" oninput="for(const x of document.querySelectorAll(&quot;li&quot;))x.hidden=!x.textContent.toLowerCase().includes(this.value.toLowerCase())"><ul>'+items+'</ul></html>'
(OUT/"__snapshot_index.html").write_text(index,encoding="utf-8")
if "/" not in success:
    (OUT/"index.html").write_text(index,encoding="utf-8")
print("Snapshot report:",json.dumps({k:v for k,v in report.items() if k not in ("failed_pages","failed_assets","rest_text_fallbacks")},ensure_ascii=False),flush=True)
if "/" not in success or "/" in page_fallbacks:
    raise SystemExit("Homepage snapshot unavailable; keep previous live deployment.")
if sum(p in success for p in original_paths)<1657:
    raise SystemExit("Coverage below V2 baseline (1657 original URLs); keep previous live deployment.")
if len(asset_cache)<20:
    raise SystemExit("Local asset count below V2 baseline (20); keep previous live deployment.")
