(()=>{"use strict";
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>Array.from(r.querySelectorAll(s));
function el(tag,txt){const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;return n;}
function button(t,fn){const b=el("button",t);b.type="button";b.addEventListener("click",fn);return b;}
function lang(){return /^en\b/i.test(document.documentElement.lang)||location.pathname.startsWith("/en/")?"en":"zh";}
const en=lang()==="en";
const t=(a,b)=>en?b:a;
for(const b of $$("[data-lb-toggle]")){
 const id=b.dataset.lbToggle;const target=document.getElementById(id);
 if(!target){b.disabled=true;continue;}
 b.addEventListener("click",()=>{const open=b.getAttribute("aria-expanded")!=="true";b.setAttribute("aria-expanded",String(open));target.hidden=!open;target.style.display=open?"block":"none";});
}
for(const media of $$("audio,video")){media.controls=true;media.autoplay=false;media.preload="none";}
for(const a of $$("a[href]")){
 try{const u=new URL(a.href);if(u.protocol!=="https:"||!/\.(mp3|m4a|ogg|wav)(?:$)/i.test(u.pathname)||a.closest("nav,header,footer"))continue;
 const player=el("audio");player.controls=true;player.preload="none";player.src=u.href;a.after(player);
 }catch{}
}
const tools=el("div");tools.id="lb-test-tools";tools.setAttribute("aria-label",t("测试站工具","Test site tools"));
const search=el("a",t("全文搜索","Search"));search.href="/__search.html";tools.append(search);
const journal=el("a",t("本地成长记录","Local journal"));journal.href="/__journal.html";tools.append(journal);
const ai=el("a",t("本地 AI 祷告辅助","Local AI prayer assistant"));ai.href="/__prayer_ai.html";tools.append(ai);
const faith=el("a",t("原有属灵测评","Original faith assessments"));faith.href="/__faith_assessments.html";tools.append(faith);
const cloud=el("a",t("AI 后台接口测试","Cloud AI test"));cloud.href="/__prayer_cloud.html";tools.append(cloud);
const share=button(t("分享此页","Share"),async()=>{try{if(navigator.share){await navigator.share({title:document.title,url:location.href});}else if(navigator.clipboard){await navigator.clipboard.writeText(location.href);share.textContent=t("链接已复制","Link copied");}else{window.prompt(t("复制链接","Copy link"),location.href);}}catch{}});tools.append(share);
const orig=$('link[rel="canonical"]');if(orig){const a=el("a",t("原站完整功能","Original site"));a.href=orig.href;tools.append(a);}
document.body.append(tools);
const searchForm=$("#lb-search-form");
if(searchForm){const input=$("#lb-query"),results=$("#lb-results"),status=$("#lb-search-status");let dataPromise=null,seq=0;
let titleOnly=false;
async function loadIndex(){if(!globalThis.DecompressionStream){titleOnly=true;const r=await fetch("/__search_titles.json",{credentials:"omit"});if(!r.ok)throw Error();return r.json();}
const r=await fetch("/__search_data.json.gz",{credentials:"omit"});if(!r.ok)throw Error();const buf=new Uint8Array(await r.arrayBuffer());if(buf[0]===31&&buf[1]===139){const stream=new Blob([buf]).stream().pipeThrough(new DecompressionStream("gzip"));return JSON.parse(await new Response(stream).text());}return JSON.parse(new TextDecoder().decode(buf));}
function load(){return dataPromise||(dataPromise=loadIndex().catch(e=>{dataPromise=null;throw e;}));}
searchForm.addEventListener("submit",async e=>{e.preventDefault();const my=++seq,q=input.value.normalize("NFKC").trim().toLowerCase();results.replaceChildren();if(!q){status.textContent=t("请输入关键词","Enter keywords");return;}status.textContent=t("正在读取全文索引…","Loading text index…");try{const rows=await load();if(my!==seq)return;const terms=q.split(/\s+/).filter(Boolean);let hits=0;for(const row of rows){const body=(row.title+" "+row.text).normalize("NFKC").toLowerCase();if(!terms.every(x=>body.includes(x)))continue;hits++;if(hits>100)continue;const item=el("li"),link=el("a",row.title||row.path);link.href=row.path;const p=el("p");const pos=Math.max(0,body.indexOf(terms[0])-row.title.length-1);p.textContent=row.text.slice(Math.max(0,pos-45),pos+150);item.append(link,p);results.append(item);}status.textContent=(titleOnly?t("浏览器仅支持标题搜索 · ","Title search only · "):"")+t("匹配 ","Matches: ")+hits+t(" 项（最多显示100项）"," (up to 100 shown)");}catch{status.textContent=t("索引暂不可用","Index unavailable");}});
}
const aiForm=$("#lb-ai-form");
if(aiForm){const status=$("#lb-ai-status"),out=$("#lb-ai-output"),topic=$("#lb-ai-topic"),language=$("#lb-ai-language"),submit=$("#lb-ai-submit");let session;
aiForm.addEventListener("submit",async e=>{e.preventDefault();out.textContent="";const model=globalThis.LanguageModel;if(!model||typeof model.availability!=="function"){status.textContent="当前浏览器不支持内置本地语言模型。未调用付费 AI 或远程接口。";return;}
submit.disabled=true;
try{const selected=language.value;const lang=selected==="en"?"en":"zh";const availability=await model.availability({expectedInputs:[{type:"text",languages:[lang]}],expectedOutputs:[{type:"text",languages:[lang]}]});if(availability==="unavailable"){status.textContent="当前设备或所选语言暂不支持本地 AI。";return;}
status.textContent="正在准备浏览器本地模型（首次可能下载模型）…";
session?.destroy?.();session=await model.create({expectedInputs:[{type:"text",languages:[lang]}],expectedOutputs:[{type:"text",languages:[lang]}],monitor(m){m.addEventListener("downloadprogress",event=>{status.textContent="本地模型下载 "+Math.round(event.loaded*100)+"%";});}});
status.textContent="正在本地生成…";const prompt=(selected==="en"?"Draft a short, gentle Christian prayer in English based on the following topic. Do not invent Bible quotations or promise outcomes. Topic: ":"请依据以下主题，生成一段简短温和的基督教祷告草稿。不要捏造经文或承诺结果。主题：")+topic.value.trim();out.textContent=await session.prompt(prompt);status.textContent="已由浏览器内置模型生成，请自行核对内容。";
}catch(err){status.textContent="本地 AI 暂不可用："+String(err.message||err).slice(0,160);}finally{submit.disabled=false;session?.destroy?.();session=null;}});
}
const cloudForm=$("#lb-cloud-form");
if(cloudForm){const status=$("#lb-cloud-status"),out=$("#lb-cloud-output"),token=$("#lb-cloud-token"),topic=$("#lb-cloud-topic"),langField=$("#lb-cloud-lang"),submit=$("#lb-cloud-submit");
cloudForm.addEventListener("submit",async e=>{e.preventDefault();out.textContent="";status.textContent="正在连接独立测试后台…";submit.disabled=true;
try{const r=await fetch("https://life-builds-prayer-api-test.onrender.com/prayer",{method:"POST",credentials:"omit",headers:{"Content-Type":"application/json","Authorization":"Bearer "+token.value},body:JSON.stringify({topic:topic.value.trim(),language:langField.value}),signal:AbortSignal.timeout(90000)});
const result=await r.json();if(!r.ok){status.textContent=r.status===503?"AI 后台尚未启用；请使用本地 AI。":r.status===401?"测试访问令牌不正确。":r.status===429?"已达到测试调用限制。":"后台暂不可用，请检查配置。";return;}
out.textContent=result.prayer||"";status.textContent="已生成，请自行核对内容。";
}catch{status.textContent="暂时无法连接后台（免费实例可能需要启动）。请使用本地 AI 或稍后重试。";}finally{submit.disabled=false;token.value="";}});
}
const journalForm=$("#lb-journal-form");
if(journalForm){const key="life-builds-test-journal-v1",date=$("#lb-date"),note=$("#lb-note"),list=$("#lb-journal-list"),status=$("#lb-journal-status");let items=[];
try{items=JSON.parse(localStorage.getItem(key)||"[]");if(!Array.isArray(items))items=[];}catch{}
date.value=new Date().toLocaleDateString("en-CA");
function save(){try{localStorage.setItem(key,JSON.stringify(items));status.textContent="已保存于当前浏览器";return true;}catch{status.textContent="本地存储不可用";return false;}}
function render(){list.replaceChildren();for(const item of items){const li=el("li"),p=el("p",item.note);li.append(el("strong",item.date),p,button("删除",()=>{items=items.filter(x=>x.id!==item.id);save();render();}));list.append(li);}}
journalForm.addEventListener("submit",e=>{e.preventDefault();if(!note.value.trim())return;items.unshift({id:globalThis.crypto?.randomUUID?.()||String(Date.now()),date:date.value,note:note.value.trim()});if(save())note.value="";render();});
$("#lb-journal-export").addEventListener("click",()=>{const a=el("a");const u=URL.createObjectURL(new Blob([JSON.stringify(items,null,2)],{type:"application/json"}));a.href=u;a.download="life-builds-journal.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);});render();
}
})();