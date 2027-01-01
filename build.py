#!/usr/bin/env python3
"""Generate the News.Lunduke.com static site from content/stories JSON."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote, urlparse
from xml.sax.saxutils import escape as xml_escape
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
STORIES_DIR = CONTENT / "stories"
IMAGES_DIR = CONTENT / "images"
TOPICS_PATH = ROOT / "topics.json"
STYLE_PATH = ROOT / "static" / "style.css"
SEARCH_JS_PATH = ROOT / "static" / "search.js"
VIDEO_JS_PATH = ROOT / "static" / "video.js"
DEFAULT_OUT = ROOT / "output"
ASSET_HREFS = {
    "style": "/style.css",
    "video": "/video.js",
    "search": "/search/search.js",
}

SITE_NAME = "News.Lunduke.com"
SITE_URL = "https://news.lunduke.com"
TAGLINE = "Tech News.  No Weird Politics.  Powered by The Lunduke Journal."
CT = ZoneInfo("America/Chicago")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PAGE_SIZE = 50
STORIES_INDEX_LIMIT = 1000

RSS_ICON = (
    '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">'
    '<circle cx="5" cy="19" r="2.5"/>'
    '<path d="M3 10.5v3.2A7.3 7.3 0 0 1 10.3 21h3.2A10.5 10.5 0 0 0 3 10.5z"/>'
    '<path d="M3 3v3.2A14.8 14.8 0 0 1 17.8 21H21A18 18 0 0 0 3 3z"/>'
    "</svg>"
)

THEME_SCRIPT = r"""(function(){
var root=document.documentElement;
root.setAttribute("data-js","");
function tfCookie(k){
try{var m=document.cookie.match(new RegExp("(?:^|; )"+k+"=([^;]*)"));return m?decodeURIComponent(m[1]):null;}catch(e){return null;}
}
function tfParse(v){return v?Array.from(new Set(v.split(",").filter(function(t){return /^[a-z0-9-]+$/.test(t);} ))):[];}
function tfRead(k){
var c=tfCookie(k);
if(c!==null)return tfParse(c);
try{return tfParse(localStorage.getItem(k));}catch(e){return [];}
}
function tfDeleteCookie(k){document.cookie=k+"=; path=/; max-age=0; SameSite=Lax";}
function tfSave(k,list){
var v=list.join(",");
try{
if(list.length)localStorage.setItem(k,v);else localStorage.removeItem(k);
tfDeleteCookie(k);
}catch(e){
document.cookie=k+"="+encodeURIComponent(v)+"; path=/; max-age=31536000; SameSite=Lax";
}
}
var tfTopics=__TF_TOPICS__;
var tfPage=(location.pathname.match(/^\/topics\/([^\/]+)/)||[])[1]||"";
if(tfTopics.indexOf(tfPage)<0)tfPage="";
var tfListing=location.pathname==="/"||/^\/page\/[0-9]+\/?$/.test(location.pathname)||/^\/topics\/[^\/]+\/(?:page\/[0-9]+\/?)?$/.test(location.pathname)||/^\/[0-9]{4}\/[0-9]{2}\/[0-9]{2}\/?$/.test(location.pathname);
var tfBlocked=[],tfSelected=[];

function tfLoad(){
tfBlocked=tfRead("topics_blocked").filter(function(t){return tfTopics.indexOf(t)>-1;});
tfSelected=(tfPage?[tfPage]:tfRead("topics_selected")).filter(function(t){return tfTopics.indexOf(t)>-1&&tfBlocked.indexOf(t)<0;});
}
function tfRoot(){
if(!tfListing){
if(tfBlocked.length)root.setAttribute("data-topics-blocked",tfBlocked.join(" "));else root.removeAttribute("data-topics-blocked");
return;
}
if(tfBlocked.length)root.setAttribute("data-topics-blocked",tfBlocked.join(" "));else root.removeAttribute("data-topics-blocked");
if(tfSelected.length||tfPage)root.setAttribute("data-topics-selected",tfSelected.join(" "));
else root.removeAttribute("data-topics-selected");
}
function tfClean(list){
var out=[];
list.forEach(function(t){
if(t==="age-verification")t="legal";
else if(t==="rust")t="open-source";
if(tfTopics.indexOf(t)>-1&&out.indexOf(t)<0)out.push(t);
});
return out;
}
function tfParseSaved(v){
if(!v)return [];
if(v.charAt(0)==="["){
try{var a=JSON.parse(v);return Array.isArray(a)?tfClean(a.filter(function(t){return typeof t==="string";})): [];}catch(e){return [];}
}
return tfClean(tfParse(v));
}
function tfLegacy(k){
var c=tfCookie(k);
if(c!==null)return c;
try{return localStorage.getItem(k);}catch(e){return null;}
}
var tfOldOff=tfLegacy("topics_off"),tfOldSel=tfLegacy("nl_topics"),tfOldHidden=tfLegacy("topics_hidden");
var tfHasLegacy=tfOldOff!==null||tfOldSel!==null||tfOldHidden!==null||document.cookie.indexOf("topics_off=")>=0||document.cookie.indexOf("nl_topics=")>=0;
var tfBlocks=tfParseSaved((function(){var c=tfCookie("topics_blocked");if(c!==null)return c;try{return localStorage.getItem("topics_blocked");}catch(e){return null;}})());
var tfSavedSelected=tfParseSaved((function(){var c=tfCookie("topics_selected");if(c!==null)return c;try{return localStorage.getItem("topics_selected");}catch(e){return null;}})());
if(tfOldHidden){
tfParseSaved(tfOldHidden).forEach(function(t){if(tfBlocks.indexOf(t)<0)tfBlocks.push(t);});
}
if(tfHasLegacy&&!tfSavedSelected.length){
if(tfOldOff){
var tfOff=tfParseSaved(tfOldOff);
tfSavedSelected=tfTopics.filter(function(t){return tfOff.indexOf(t)<0;});
/* The old All Topics button could turn every topic off. */
var tfOldKnown=["linux-bsd","open-source","foundations","security","ai","politics","legal","big-tech","retro"];
if(tfOldKnown.every(function(t){return tfOff.indexOf(t)>-1;}))tfSavedSelected=[];
}else if(tfOldSel){tfSavedSelected=tfParseSaved(tfOldSel);}
}
tfSavedSelected=tfSavedSelected.filter(function(t){return tfBlocks.indexOf(t)<0;});
/* Migrate old negative toggles to All when every available topic remains selected. */
if(tfHasLegacy&&tfOldOff&&tfSavedSelected.length&&tfTopics.filter(function(t){return tfBlocks.indexOf(t)<0;}).every(function(t){return tfSavedSelected.indexOf(t)>-1;}))tfSavedSelected=[];
if(!tfHasLegacy||!tfOldOff){
if(tfSavedSelected.length===tfTopics.length)tfSavedSelected=[];
}
function tfPersistClean(k,list){
var local=null,canLocal=true;
try{local=localStorage.getItem(k);}catch(e){canLocal=false;}
var rawCookie=document.cookie.match(new RegExp("(?:^|; )"+k+"=([^;]*)"));
var cookie=tfCookie(k),value=list.join(",");
if(rawCookie){
if(!canLocal){
if(cookie!==value)document.cookie=value?k+"="+encodeURIComponent(value)+"; path=/; max-age=31536000; SameSite=Lax":k+"=; path=/; max-age=0; SameSite=Lax";
else if(cookie===null)tfDeleteCookie(k);
return;
}
tfSave(k,list);
}else if((local||"")!==value){
tfSave(k,list);
}
}
tfPersistClean("topics_blocked",tfBlocks);
tfPersistClean("topics_selected",tfSavedSelected);
if(tfHasLegacy){
["topics_off","nl_topics","topics_hidden"].forEach(function(k){
tfDeleteCookie(k);
try{localStorage.removeItem(k);}catch(e){}
});
}
tfLoad();tfRoot();

/* Filtered story lists: one compact index, rendered in place. */
var tfIndexVer="__TF_INDEX_VER__";
var tfIndexUrl="/stories-index.json?v="+tfIndexVer;
var tfCacheKey="stories_index_"+tfIndexVer;
var tfDay=/^\/[0-9]{4}\/[0-9]{2}\/[0-9]{2}\/?$/.test(location.pathname);
var tfArchive=!!tfPage&&/[?&]archive=1(?:&|$)/.test(location.search);
var tfIndexMode=!tfArchive&&tfListing&&!tfDay&&(tfBlocked.length>0||(!tfPage&&tfSelected.length>0)||(!!tfPage&&!tfSelected.length));
var tfIndexData=null,tfIndexError=false,tfFallback=false,tfRendered=false,tfFetchStart=0,tfWaiters=[],tfFetching=false,tfUserRequested=false;
function tfWantedPage(){
var q=location.search.match(/[?&]p=([0-9]+)/);
if(q)return Math.max(1,parseInt(q[1],10));
var m=location.pathname.match(/\/page\/([0-9]+)\/?$/);
return m?Math.max(1,parseInt(m[1],10)):1;
}
function tfValidIndex(d){
if(!d||!Array.isArray(d.s)||!Array.isArray(d.t))return false;
if(d.t.join(",")!==tfTopics.join(","))return false;
return d.s.every(function(s){
return Array.isArray(s)&&s.length>=8&&typeof s[0]==="string"&&Array.isArray(s[3])&&s[3].every(function(i){return typeof i==="number"&&i>=0&&i<d.t.length&&Math.floor(i)===i;});
});
}
function tfCacheClear(){
try{
var remove=[];
for(var i=0;i<sessionStorage.length;i++){
var k=sessionStorage.key(i);
if(k&&(k==="stories_index"||k.indexOf("stories_index_")===0)&&k!==tfCacheKey)remove.push(k);
}
remove.forEach(function(k){sessionStorage.removeItem(k);});
}catch(e){}
}
function tfCacheDrop(){
try{sessionStorage.removeItem(tfCacheKey);}catch(e){}
}
function tfCacheGet(){
try{
tfCacheClear();
var raw=sessionStorage.getItem(tfCacheKey);
if(!raw)return null;
var obj=JSON.parse(raw);
if(obj&&obj.v===tfIndexVer&&tfValidIndex(obj.d))return obj.d;
tfCacheDrop();return null;
}catch(e){tfCacheDrop();return null;}
}
function tfCacheSet(d){
try{sessionStorage.setItem(tfCacheKey,JSON.stringify({v:tfIndexVer,d:d}));}catch(e){tfCacheDrop();}
}
function tfNotify(){
var w=tfWaiters;tfWaiters=[];w.forEach(function(f){
try{f();}catch(e){setTimeout(function(){throw e;},0);}
});
}
function tfLoadIndex(low){
if(tfIndexData||tfFetching)return;
var cached=tfCacheGet();
if(cached){tfIndexData=cached;tfIndexError=false;return;}
if(!window.fetch){tfIndexError=true;return;}
tfFetching=true;tfIndexError=false;
tfFetchStart=performance.now();
try{
var opts={credentials:"same-origin"};
if(low)opts.priority="low";
fetch(tfIndexUrl,opts).then(function(r){
if(!r.ok)throw new Error("index "+r.status);
return r.json();
}).then(function(d){
if(!tfValidIndex(d))throw new Error("index format");
tfFetching=false;tfIndexError=false;
tfIndexData=d;tfCacheSet(d);
tfNotify();
}).catch(function(){
tfFetching=false;tfIndexError=true;
tfNotify();
});
}catch(e){
tfFetching=false;tfIndexError=true;
tfNotify();
}
}
if(tfIndexMode){
root.setAttribute("data-filter-wait","");
tfLoadIndex();
setTimeout(function(){
if(tfRendered||tfIndexData||tfUserRequested)return;
tfFallback=true;
root.removeAttribute("data-filter-wait");
tfNotify();
},800);
}
var saved=document.cookie.match(/(?:^|; )nl_theme=(light|dark)(?:;|$)/);
if(saved)root.setAttribute("data-theme",saved[1]);
document.addEventListener("DOMContentLoaded",function(){
var toggle=document.querySelector(".theme-toggle");
var media=window.matchMedia("(prefers-color-scheme: dark)");
function isDark(){var t=root.getAttribute("data-theme");return t?t==="dark":media.matches;}
function label(){if(toggle)toggle.setAttribute("aria-label",isDark()?"Switch to light mode":"Switch to dark mode");}
if(toggle)toggle.addEventListener("click",function(){
var t=isDark()?"light":"dark";
root.setAttribute("data-theme",t);
document.cookie="nl_theme="+t+"; path=/; max-age=31536000; SameSite=Lax";
label();
});
media.addEventListener("change",label);
label();
window.addEventListener("pageshow",function(e){if(e.persisted){
var c=document.cookie.match(/(?:^|; )nl_theme=(light|dark)(?:;|$)/);
if(c)root.setAttribute("data-theme",c[1]);else root.removeAttribute("data-theme");
label();
}});
});
document.addEventListener("DOMContentLoaded",function(){
var bar=document.querySelector("[data-topic-filter]");
if(!bar)return;
var panel=document.getElementById("topic-block-panel");
var opener=bar.querySelector(".topic-block-open");
var done=panel.querySelector(".topic-block-done");
var note=document.getElementById("topic-status");
var empty=document.querySelector(".no-topics");
var boxes=[].slice.call(panel.querySelectorAll("input[type=checkbox]"));
var chips=[].slice.call(bar.querySelectorAll("a[data-topic]"));
var labels={};
boxes.forEach(function(b){labels[b.value]=b.dataset.label;});
function has(list,t){return list.indexOf(t)>-1;}
function names(list){return list.map(function(t){return labels[t];}).join(", ");}

function paintChips(){
tfRoot();
chips.forEach(function(a){
var t=a.dataset.topic,b=has(tfBlocked,t);
var on=t==="all"?!tfSelected.length&&!tfPage:has(tfSelected,t);
a.classList.toggle("on",on);
a.classList.toggle("topic-blocked",b);
a.setAttribute("role","button");
a.setAttribute("aria-pressed",String(on&&!b));
if(t!=="all"){
var label=a.querySelector(".topic-chip-label");
label.textContent=labels[t];
}
if(b){
a.setAttribute("aria-disabled","true");
a.setAttribute("aria-label",labels[t]+" — blocked. Unblock it in Block topics.");
a.title="Blocked. Unblock it in Block topics.";
}else{
a.removeAttribute("aria-disabled");a.removeAttribute("aria-label");a.removeAttribute("title");
}
});
boxes.forEach(function(b){b.checked=has(tfBlocked,b.value);});
}
function paint(){
paintChips();
function visible(r){
var ts=(r.dataset.topics||"").split(" ");
if(ts.some(function(t){return has(tfBlocked,t);}))return false;
if(tfPage&&!tfSelected.length)return false;
return !tfSelected.length||ts.some(function(t){return has(tfSelected,t);});
}
var rows=[].slice.call(document.querySelectorAll("main .row[data-topics]"));
var hidden=0;
rows.forEach(function(r){if(!visible(r))hidden++;});
[].forEach.call(document.querySelectorAll("main .day"),function(d){
var dayRows=[].slice.call(d.querySelectorAll(".row[data-topics]"));
if(dayRows.length&&!dayRows.some(visible))d.setAttribute("data-filter-empty","");
else d.removeAttribute("data-filter-empty");
});
var active=tfSelected.length||tfBlocked.length||tfPage;
if(note){
note.hidden=!active;
var parts=[];
parts.push("Showing: "+(tfSelected.length?names(tfSelected):tfPage?"No topics":"All topics"));
if(tfBlocked.length)parts.push("Blocking: "+names(tfBlocked));
parts.push(hidden+(hidden===1?" story hidden":" stories hidden"));
note.querySelector(".topic-status-text").textContent=parts.join(" · ");
}
if(empty)empty.hidden=!(rows.length&&hidden===rows.length);
}

var listBox=document.getElementById("story-list");
var tfStaticHTML=listBox?listBox.innerHTML:"";
var tfIndexView=false;
function tfHas(list,t){return list.indexOf(t)>-1;}
function tfMatches(ts){
if(ts.some(function(t){return tfHas(tfBlocked,t);}))return false;
if(tfPage&&!tfSelected.length)return false;
return !tfSelected.length||ts.some(function(t){return tfHas(tfSelected,t);});
}
function tfEsc(s){return String(s).replace(/[&<>"']/g,function(ch){return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[ch];});}
function tfBare(text){
var re=/https?:\/\/[^\s<]+/g,out="",pos=0,m;
while((m=re.exec(text))){
out+=tfEsc(text.slice(pos,m.index));
var raw=m[0],url=raw.replace(/[.,;:)!?'"\u201d\u2019]+$/,"");
if(url)out+='<a href="'+tfEsc(url)+'">'+tfEsc(url)+"</a>"+tfEsc(raw.slice(url.length));
else out+=tfEsc(raw);
pos=m.index+raw.length;
}
return out+tfEsc(text.slice(pos));
}
function tfSummary(text){
var re=/\[([^\]\n]+)\]\((https?:\/\/[^)\s]+)\)/g,out="",pos=0,m;
while((m=re.exec(text))){
out+=tfBare(text.slice(pos,m.index));
out+='<a href="'+tfEsc(m[2])+'">'+tfEsc(m[1])+"</a>";
pos=m.index+m[0].length;
}
return out+tfBare(text.slice(pos));
}
var tfFmt=null;
function tfParts(sec){
if(!tfFmt)tfFmt=new Intl.DateTimeFormat("en-US",{timeZone:"America/Chicago",weekday:"short",month:"short",day:"numeric",year:"numeric",hour:"numeric",minute:"2-digit",hour12:true});
var p={},parts=tfFmt.formatToParts(new Date(sec*1000));
for(var i=0;i<parts.length;i++)p[parts[i].type]=parts[i].value;
return p;
}
function tfIso(sec,off){
var d=new Date((sec+off*60)*1000);
function z(n){return (n<10?"0":"")+n;}
var a=Math.abs(off);
return d.getUTCFullYear()+"-"+z(d.getUTCMonth()+1)+"-"+z(d.getUTCDate())+"T"+z(d.getUTCHours())+":"+z(d.getUTCMinutes())+":"+z(d.getUTCSeconds())+(off<0?"-":"+")+z(Math.floor(a/60))+":"+z(a%60);
}
function tfRow(s,d){
var t=d.t,tags="";
s[3].forEach(function(i){tags+='<a class="tag" href="/topics/'+tfEsc(t[i])+'/">'+tfEsc(labels[t[i]]||t[i])+"</a>";});
var thumb='<div class="thumb"></div>';
if(s[6])thumb='<div class="thumb"><a href="'+tfEsc(s[0])+'" tabindex="-1" aria-hidden="true"><img src="/'+tfEsc(s[6])+'" alt="" loading="lazy" width="164" height="101"></a></div>';
var p=tfParts(s[4]);
var clock=p.hour+":"+p.minute+" "+String(p.dayPeriod).toUpperCase();
return '<article class="row" data-topics="'+tfEsc(s[3].map(function(i){return t[i];}).join(" "))+'"><time class="when" datetime="'+tfIso(s[4],s[5])+'">'+tfEsc(clock)+'</time><div class="content"><h2><a href="'+tfEsc(s[0])+'">'+tfEsc(s[1])+'</a></h2><p>'+tfSummary(s[2])+'</p><div class="tags">'+tags+'<span class="src">'+tfEsc(s[7]||"")+"</span></div></div>"+thumb+"</article>";
}
function tfPageUrl(n){
var base=tfPage?"/topics/"+tfPage+"/":"/";
return n<=1?base:base+"?p="+n;
}
function tfPageNumbers(cur,total){
if(total<=7){var a=[];for(var i=1;i<=total;i++)a.push(i);return a;}
var set={1:1,2:1};
set[total]=1;set[total-1]=1;
for(var j=cur-1;j<=cur+1;j++)if(j>=1&&j<=total)set[j]=1;
var nums=Object.keys(set).map(Number).sort(function(a,b){return a-b;}),out=[];
nums.forEach(function(n,i){if(i&&n-nums[i-1]>1)out.push(0);out.push(n);});
return out;
}
function tfPager(cur,total){
if(total<=1)return "";
var h='<nav class="pager pages" aria-label="Story pages"><span class="pager-side prev">';
if(cur>1)h+='<a rel="prev" href="'+tfEsc(tfPageUrl(cur-1))+'">← Newer</a>';
h+='</span><span class="pager-nums">';
tfPageNumbers(cur,total).forEach(function(n){
if(!n)h+='<span class="pager-gap" aria-hidden="true">…</span>';
else if(n===cur)h+='<span class="pager-num current" aria-current="page">'+n+"</span>";
else h+='<a class="pager-num" href="'+tfEsc(tfPageUrl(n))+'" aria-label="Page '+n+'">'+n+"</a>";
});
h+='</span><span class="pager-side next">';
if(cur<total)h+='<a rel="next" href="'+tfEsc(tfPageUrl(cur+1))+'">Older →</a>';
return h+"</span></nav>";
}
function tfStatus(matches){
if(!note)return;
note.hidden=false;
var parts=["Showing: "+(tfSelected.length?names(tfSelected):tfPage?"No topics":"All topics")];
if(tfBlocked.length)parts.push("Blocking: "+names(tfBlocked));
parts.push(matches+(matches===1?" story":" stories"));
note.querySelector(".topic-status-text").textContent=parts.join(" · ");
}
function tfRenderIndex(){
if(tfRendered||tfFallback||!listBox||!tfIndexData)return;
var d=tfIndexData,t0=performance.now();
var matches=d.s.filter(function(s){return tfMatches(s[3].map(function(i){return d.t[i];}));});
var size=d.n||50,total=Math.max(1,Math.ceil(matches.length/size));
var cur=Math.min(tfWantedPage(),total);
var slice=matches.slice((cur-1)*size,cur*size);
var html="",dayKey="",open=false;
slice.forEach(function(s){
var p=tfParts(s[4]);
var key=p.year+"-"+p.month+"-"+p.day;
if(key!==dayKey){
if(open)html+="</div></section>";
var mm=("0"+p.month).slice(-2), dd=("0"+p.day).slice(-2);
var months={Jan:"01",Feb:"02",Mar:"03",Apr:"04",May:"05",Jun:"06",Jul:"07",Aug:"08",Sep:"09",Oct:"10",Nov:"11",Dec:"12"};
mm=months[p.month]||mm;
html+='<section class="day"><div class="dayh"><div class="dayname"><h2><a href="/'+p.year+"/"+mm+"/"+dd+'/">'+tfEsc(p.weekday+", "+p.month+" "+p.day+", "+p.year)+'</a></h2><span class="dayinfo">Times in CT</span></div></div><div class="list">';
dayKey=key;open=true;
}
html+=tfRow(s,d);
});
if(open)html+="</div></section>";
if(!matches.length)html+='<p class="filter-message">No stories match these topics. <button type="button" class="filter-reset">Reset</button></p>';
html+=tfPager(cur,total);
if(d.a&&cur===total){
var archiveHref=tfSelected.length===1?"/topics/"+tfSelected[0]+"/"+(tfBlocked.length?"?archive=1":""):d.a;
html+='<p class="older-stories">Older matching stories are in the <a href="'+tfEsc(archiveHref)+'">topic archives</a>.</p>';
}
listBox.innerHTML=html;
tfIndexView=true;tfRendered=true;
paintChips();
tfStatus(matches.length);
if(!tfVisibleCount()){
var indexedMatches=d.s.some(function(s){return tfMatches(s[3].map(function(i){return d.t[i];}));});
var savedStatic=tfStaticHasMatches();
if(indexedMatches||savedStatic){tfRestoreStatic();return;}
}
root.setAttribute("data-filter-view","index");
root.removeAttribute("data-filter-wait");
try{root.setAttribute("data-filter-render-ms",String(Math.round((performance.now()-t0)*10)/10));
if(tfFetchStart)root.setAttribute("data-filter-fetch-ms",String(Math.round(performance.now()-tfFetchStart)));}catch(e){}
}
function tfVisibleCount(){
if(!listBox)return 0;
var rows=listBox.querySelectorAll("article.row");
for(var i=0;i<rows.length;i++){
var r=rows[i];
if(!r.hidden&&tfMatches((r.dataset.topics||"").split(" "))&&getComputedStyle(r).display!=="none"){
var day=r.closest(".day");
if(!day||getComputedStyle(day).display!=="none")return 1;
}
}
return 0;
}
function tfStaticHasMatches(){
if(!tfStaticDoc){
tfStaticDoc=document.createElement("div");
tfStaticDoc.innerHTML=tfStaticHTML;
}
return [].some.call(tfStaticDoc.querySelectorAll("article.row[data-topics]"),function(r){
return tfMatches((r.dataset.topics||"").split(" "));
});
}
var tfStaticDoc=null;
function tfMessage(html){
if(!listBox)return;
listBox.innerHTML=html;
tfIndexView=true;
empty=listBox.querySelector(".no-topics");
}
function tfEmptyHTML(){
return '<p class="filter-message">No stories match these topics. <button type="button" class="filter-reset">Reset</button></p>';
}
function tfShowEmptyIfNeeded(){
if(!listBox||!tfIndexMode||tfDay)return;
if(!tfSelected.length&&!tfBlocked.length&&!tfPage)return;
if(listBox.querySelector(".filter-message,.filter-loading"))return;
if(!tfVisibleCount()){
var oldPager=listBox.querySelector("nav.pager");
var pager=oldPager&&!tfIndexView?oldPager.outerHTML:"";
tfMessage(tfEmptyHTML()+pager);
}
}
function tfRestoreStatic(){
tfCacheDrop();
tfIndexData=null;
tfMessage(tfStaticHTML);
tfIndexView=true;
tfFallback=true;tfRendered=true;
root.setAttribute("data-filter-view","fallback");
root.removeAttribute("data-filter-wait");
paint();
tfShowEmptyIfNeeded();
}
function tfUseFallback(){
if(tfRendered)return;
tfFallback=true;tfRendered=true;
root.setAttribute("data-filter-view","fallback");
root.removeAttribute("data-filter-wait");
paint();
tfShowEmptyIfNeeded();
}
function tfShowError(){
tfMessage('<p class="filter-message filter-error" role="alert">Could not load stories. <a href="#" class="filter-retry">Retry</a></p>');
tfRendered=true;tfFallback=false;
root.setAttribute("data-filter-view","error");
root.removeAttribute("data-filter-wait");
paintChips();
if(note){
note.hidden=false;
note.querySelector(".topic-status-text").textContent="Showing: "+(tfSelected.length?names(tfSelected):tfPage?"No topics":"All topics")+(tfBlocked.length?" · Blocking: "+names(tfBlocked):"");
}
}
var tfGeneration=0;
function tfRenderSafely(){
try{tfRenderIndex();}
catch(e){tfRestoreStatic();}
}
function tfUserLoad(){
var gen=++tfGeneration;
tfMessage('<p class="filter-message filter-loading" role="status">Loading stories…</p>');
tfRendered=false;tfFallback=false;
root.removeAttribute("data-filter-wait");
if(note){
note.hidden=false;
note.querySelector(".topic-status-text").textContent="Showing: "+(tfSelected.length?names(tfSelected):tfPage?"No topics":"All topics")+(tfBlocked.length?" · Blocking: "+names(tfBlocked):"");
}
var done=function(){
if(gen!==tfGeneration)return;
if(tfIndexData){
tfRendered=false;tfFallback=false;
if(tfWantedPage()>1){history.replaceState(null,"",tfPage?"/topics/"+tfPage+"/":"/");}
tfRenderSafely();
window.scrollTo(0,0);
}else tfShowError();
};
tfLoadIndex();
if(tfIndexData||!tfFetching)done();
else tfWaiters.push(done);
}
function tfStartFiltered(){
if(!tfIndexMode||!listBox){paint();return;}
paintChips();
if(tfIndexData){tfRenderSafely();return;}
if(tfIndexError||tfFallback){tfUseFallback();return;}
if(!tfFetching){tfLoadIndex();}
if(tfIndexData){tfRenderSafely();return;}
if(!tfFetching){tfUseFallback();return;}
var gen=tfGeneration;
tfWaiters.push(function(){
if(gen!==tfGeneration||tfRendered)return;
if(tfIndexData&&!tfFallback)tfRenderSafely();
else tfUseFallback();
});
}
function tfRefilter(){
/* A reader action: re-render the filtered list, or restore the static list. */
if(tfArchive){paint();return;}
var active=tfSelected.length>0||tfBlocked.length>0||(!!tfPage&&!tfSelected.length);
if(!active||tfDay||!listBox){
tfGeneration++;
if(tfIndexView||location.search){location.href=tfPage&&!tfSelected.length&&tfBlocked.length?location.pathname:"/";return;}
tfIndexMode=false;paint();return;
}
tfUserRequested=true;
tfIndexMode=true;
paintChips();
if(!tfIndexData){
var cached=tfCacheGet();
if(cached)tfIndexData=cached;
}
if(tfIndexData){
tfGeneration++;
tfRendered=false;tfFallback=false;
if(tfWantedPage()>1){history.replaceState(null,"",tfPage?"/topics/"+tfPage+"/":"/");}
tfRenderSafely();
window.scrollTo(0,0);
return;
}
tfUserLoad();
}
if(listBox)listBox.addEventListener("click",function(e){
var reset=e.target.closest(".filter-reset");
if(reset){
e.preventDefault();
var b=note&&note.querySelector(".topic-reset");
if(b)b.click();else location.href="/";
return;
}
var retry=e.target.closest(".filter-retry");
if(retry){
e.preventDefault();
tfIndexError=false;
tfCacheDrop();
tfUserRequested=true;
tfUserLoad();
}
});
function openPanel(){
panel.hidden=false;opener.setAttribute("aria-expanded","true");
if(boxes[0])boxes[0].focus({preventScroll:true});
}
function closePanel(){
panel.hidden=true;opener.setAttribute("aria-expanded","false");
opener.focus({preventScroll:true});
}
function saveSelected(){tfSave("topics_selected",tfSelected);}
function toggle(a){
var t=a.dataset.topic;
if(has(tfBlocked,t))return;
if(t==="all")tfSelected=[];
else{
var i=tfSelected.indexOf(t);
if(i>-1)tfSelected.splice(i,1);else tfSelected.push(t);
tfSelected=tfTopics.filter(function(x){return has(tfSelected,x);});
}
saveSelected();
if(tfPage||tfDay){location.href="/";return;}
tfRefilter();
}
bar.addEventListener("click",function(e){
var a=e.target.closest("a[data-topic]");
if(!a)return;
if(!has(tfBlocked,a.dataset.topic)&&(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey))return;
e.preventDefault();toggle(a);
});
bar.addEventListener("keydown",function(e){
var a=e.target.closest("a[data-topic]");
if(a&&e.key===" "){e.preventDefault();toggle(a);}
});
opener.addEventListener("click",function(e){
e.preventDefault();if(panel.hidden)openPanel();else closePanel();
});
done.addEventListener("click",function(e){e.preventDefault();closePanel();});
document.addEventListener("keydown",function(e){if(e.key==="Escape"&&!panel.hidden)closePanel();});
panel.addEventListener("change",function(){
tfBlocked=boxes.filter(function(b){return b.checked;}).map(function(b){return b.value;});
tfSave("topics_blocked",tfBlocked);
tfSelected=tfSelected.filter(function(t){return !has(tfBlocked,t);});
if(!tfPage)if(tfPage){
var stored=tfRead("topics_selected");
tfSave("topics_selected",stored.filter(function(t){return !has(tfBlocked,t);}));
}else saveSelected();
if(tfDay){paint();return;}
tfRefilter();
});
if(note)note.querySelector(".topic-reset").addEventListener("click",function(){
tfGeneration++;
tfSelected=[];tfBlocked=[];
saveSelected();tfSave("topics_blocked",[]);
if(tfPage){location.href="/";return;}
if(tfIndexView||/[?&]p=/.test(location.search)){location.href=location.pathname;return;}
tfIndexMode=false;paint();
});
window.addEventListener("storage",function(e){
if(e.key==="topics_blocked"||e.key==="topics_selected"||e.key===null){tfLoad();if(tfDay)paint();else tfRefilter();}
});
window.addEventListener("pageshow",function(e){if(e.persisted){
tfLoad();
if(tfDay)paint();
else if(tfIndexMode||tfSelected.length||tfBlocked.length)tfRefilter();
else paint();
}});
if(tfArchive&&listBox){
[].forEach.call(listBox.querySelectorAll("nav.pager a[href]"),function(a){
a.setAttribute("href",a.getAttribute("href")+"?archive=1");
});
}
if(listBox&&tfListing&&!tfDay&&!tfArchive){
var tfWarmed=false;
var tfWarmEvents=["pointerdown","focusin","mouseover"];
function tfWarm(){
if(!tfWarmed){
tfCacheClear();
tfWarmed=true;
}
if(tfIndexData||tfFetching)return;
tfLoadIndex(true);
}
function tfIntent(e){
var target=e.target;
if(target&&target.closest&&(bar.contains(target)||panel.contains(target)||target.closest(".topic-block-open"))){
if(tfIndexData||tfFetching)return;
tfWarm();
}
}
tfWarmEvents.forEach(function(name){document.addEventListener(name,tfIntent,{passive:true});});
function tfIdleWarm(){
if(window.requestIdleCallback)window.requestIdleCallback(function(){tfWarm();},{timeout:3000});
else setTimeout(tfWarm,1000);
}
if(document.readyState==="complete")setTimeout(tfIdleWarm,0);
else window.addEventListener("load",tfIdleWarm,{once:true});
}
tfStartFiltered();
});
})();"""


class BuildError(Exception):
    pass


def e(text: object) -> str:
    return html.escape(str(text), quote=True)


def asset_version(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def refresh_asset_hrefs(out: Path | None = None) -> None:
    style = (out / "style.css") if out is not None else STYLE_PATH
    ASSET_HREFS["style"] = f"/style.css?v={asset_version(style)}"
    ASSET_HREFS["video"] = f"/video.js?v={asset_version(VIDEO_JS_PATH)}"
    ASSET_HREFS["search"] = f"/search/search.js?v={asset_version(SEARCH_JS_PATH)}"


def load_topics() -> list[dict]:
    data = json.loads(TOPICS_PATH.read_text(encoding="utf-8"))
    topics = data.get("topics")
    if not isinstance(topics, list) or not topics:
        raise BuildError("topics.json must contain a non-empty topics list")
    seen = set()
    cleaned = []
    for i, topic in enumerate(topics):
        if not isinstance(topic, dict):
            raise BuildError(f"topics.json entry {i} must be an object")
        slug = topic.get("slug")
        label = topic.get("label")
        if not isinstance(slug, str) or not SLUG_RE.match(slug):
            raise BuildError(f"topics.json entry {i} has an invalid slug")
        if not isinstance(label, str) or not label.strip():
            raise BuildError(f"topics.json entry {i} is missing a label")
        if slug in seen:
            raise BuildError(f"duplicate topic slug: {slug}")
        seen.add(slug)
        cleaned.append({"slug": slug, "label": label.strip()})
    return cleaned


def parse_published(value: object, where: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise BuildError(f"{where}: published must be an ISO timestamp with timezone")
    try:
        dt = datetime.fromisoformat(value)
    except ValueError as exc:
        raise BuildError(f"{where}: published is not a valid ISO timestamp") from exc
    if dt.tzinfo is None:
        raise BuildError(f"{where}: published must include a timezone")
    return dt


def require_str(story: dict, key: str, where: str) -> str:
    value = story.get(key)
    if not isinstance(value, str) or not value.strip():
        raise BuildError(f"{where}: missing {key}")
    return value.strip()



YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
BARE_URL_RE = re.compile(r"https?://[^\s<]+")
URL_TRAIL_RE = re.compile(r"""[.,;:)!?'"”’]+$""")


def validate_video(raw: object, where: str, content_root: Path) -> dict | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise BuildError(f"{where}: video must be an object")
    extra = set(raw) - {"youtube", "thumbnail", "alt"}
    if extra:
        raise BuildError(f"{where}: video has unknown fields: {', '.join(sorted(extra))}")
    youtube = raw.get("youtube")
    if not isinstance(youtube, str) or not YOUTUBE_ID_RE.match(youtube.strip()):
        raise BuildError(f"{where}: video.youtube must be a YouTube video id")
    rel = raw.get("thumbnail")
    if not isinstance(rel, str) or not rel.strip():
        raise BuildError(f"{where}: video is missing thumbnail")
    rel = rel.strip().lstrip("/")
    if ".." in Path(rel).parts:
        raise BuildError(f"{where}: video thumbnail path is invalid")
    if not (content_root / rel).is_file():
        raise BuildError(f"{where}: missing video thumbnail {rel}")
    alt = raw.get("alt")
    if not isinstance(alt, str) or not alt.strip():
        raise BuildError(f"{where}: video is missing alt text")
    return {"youtube": youtube.strip(), "thumbnail": rel, "alt": alt.strip()}


def validate_watch(raw: object, where: str) -> list[dict]:
    if raw is None:
        return []
    if not isinstance(raw, list) or not raw:
        raise BuildError(f"{where}: watch must be a non-empty list")
    cleaned = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise BuildError(f"{where}: watch[{i}] must be an object")
        url = item.get("url")
        label = item.get("label")
        if not isinstance(url, str) or not url.strip():
            raise BuildError(f"{where}: watch[{i}] is missing url")
        parsed = urlparse(url.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise BuildError(f"{where}: watch[{i}] url must be http(s)")
        if not isinstance(label, str) or not label.strip():
            raise BuildError(f"{where}: watch[{i}] is missing label")
        cleaned.append({"url": url.strip(), "label": label.strip()})
    return cleaned


INLINE_LINK_RE = re.compile(r"\[([^\]\n]+)\]\((https?://[^)\s]+)\)")


def link_bare_urls(text: str) -> str:
    """Render [words](https://url) as links on those words, then autolink any bare URLs."""
    out = []
    pos = 0
    for match in INLINE_LINK_RE.finditer(text):
        out.append(_link_bare_only(text[pos:match.start()]))
        out.append(f'<a href="{e(match.group(2))}">{e(match.group(1))}</a>')
        pos = match.end()
    out.append(_link_bare_only(text[pos:]))
    return "".join(out)


def _link_bare_only(text: str) -> str:
    parts = []
    pos = 0
    for match in BARE_URL_RE.finditer(text):
        parts.append(e(text[pos:match.start()]))
        raw = match.group(0)
        url = URL_TRAIL_RE.sub("", raw)
        trail = raw[len(url):]
        if url:
            parts.append(f'<a href="{e(url)}">{e(url)}</a>{e(trail)}')
        else:
            parts.append(e(raw))
        pos = match.end()
    parts.append(e(text[pos:]))
    return "".join(parts)


def render_plain_body(body: str, link_urls: bool = False) -> tuple[str, str]:
    blocks = re.split(r"\n\s*\n", body.strip())
    parts = []
    first_p = True
    opening = ""
    fmt = link_bare_urls if link_urls else e
    for block in blocks:
        lines = [line.rstrip() for line in block.splitlines() if line.strip()]
        if lines and all(re.match(r"^[•\-\*]\s+", line) for line in lines):
            items = []
            for line in lines:
                item = re.sub(r"^[•\-\*]\s+", "", line)
                items.append(f"<li>{fmt(item)}</li>")
            parts.append("<ul>\n" + "\n".join(items) + "\n</ul>")
            continue
        if link_urls:
            text = "<br>".join(fmt(line.strip()) for line in lines)
        else:
            text = " ".join(line.strip() for line in lines)
            text = fmt(text)
        if first_p:
            opening = f'<p class="opening">{text}</p>'
            first_p = False
            continue
        parts.append(f"<p>{text}</p>")
    return opening, "\n".join(parts)


def validate_story(raw: object, path: Path, topic_slugs: set[str], content_root: Path) -> dict:
    where = path.name
    if not isinstance(raw, dict):
        raise BuildError(f"{where}: story must be a JSON object")

    story_id = require_str(raw, "id", where)
    if not SLUG_RE.match(story_id):
        raise BuildError(f"{where}: id must be a lowercase slug")
    if path.stem != story_id:
        raise BuildError(f"{where}: filename must match id ({story_id}.json)")

    title = require_str(raw, "title", where)
    summary = require_str(raw, "summary", where)
    published = parse_published(raw.get("published"), where)

    topics = raw.get("topics")
    if not isinstance(topics, list) or not topics:
        raise BuildError(f"{where}: story must have at least one topic")
    cleaned_topics = []
    seen_topics = set()
    for topic in topics:
        if not isinstance(topic, str) or not topic.strip():
            raise BuildError(f"{where}: topics must be a list of slugs")
        slug = topic.strip()
        if slug not in topic_slugs:
            raise BuildError(f"{where}: unknown topic '{slug}'")
        if slug in seen_topics:
            raise BuildError(f"{where}: duplicate topic '{slug}'")
        seen_topics.add(slug)
        cleaned_topics.append(slug)

    body = raw.get("body")
    if not isinstance(body, str) or not body.strip():
        raise BuildError(f"{where}: missing body")
    if re.search(r"<[^>]+>", body):
        raise BuildError(f"{where}: body must be plain text, not HTML")

    sources = raw.get("sources")
    if not isinstance(sources, list) or not sources:
        raise BuildError(f"{where}: missing primary source")
    cleaned_sources = []
    for i, source in enumerate(sources):
        if not isinstance(source, dict):
            raise BuildError(f"{where}: sources[{i}] must be an object")
        url = source.get("url")
        label = source.get("label")
        if not isinstance(url, str) or not url.strip():
            raise BuildError(f"{where}: missing primary source" if i == 0 else f"{where}: sources[{i}] is missing url")
        parsed = urlparse(url.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise BuildError(f"{where}: sources[{i}] url must be http(s)")
        if not isinstance(label, str) or not label.strip():
            raise BuildError(f"{where}: sources[{i}] is missing label")
        cleaned_sources.append({"url": url.strip(), "label": label.strip()})

    screenshots = raw.get("screenshots", [])
    if screenshots is None:
        screenshots = []
    if not isinstance(screenshots, list):
        raise BuildError(f"{where}: screenshots must be a list")
    cleaned_shots = []
    for i, shot in enumerate(screenshots):
        if not isinstance(shot, dict):
            raise BuildError(f"{where}: screenshots[{i}] must be an object")
        rel = shot.get("path")
        alt = shot.get("alt")
        credit = shot.get("credit")
        if not isinstance(rel, str) or not rel.strip():
            raise BuildError(f"{where}: screenshots[{i}] is missing path")
        rel = rel.strip().lstrip("/")
        if ".." in Path(rel).parts:
            raise BuildError(f"{where}: screenshots[{i}] path is invalid")
        image_path = content_root / rel
        if not image_path.is_file():
            raise BuildError(f"{where}: missing screenshot file {rel}")
        if not isinstance(alt, str) or not alt.strip():
            raise BuildError(f"{where}: screenshots[{i}] is missing alt text")
        if not isinstance(credit, str) or not credit.strip():
            raise BuildError(f"{where}: screenshots[{i}] is missing credit")
        cleaned_shots.append({"path": rel, "alt": alt.strip(), "credit": credit.strip()})

    video = validate_video(raw.get("video"), where, content_root)
    watch = validate_watch(raw.get("watch"), where)
    if watch and not video:
        raise BuildError(f"{where}: watch links require a video")
    if video and "op-ed" not in cleaned_topics:
        raise BuildError(f"{where}: video stories must include the op-ed topic")

    extra = set(raw) - {
        "id",
        "title",
        "published",
        "topics",
        "summary",
        "body",
        "sources",
        "screenshots",
        "video",
        "watch",
    }
    if extra:
        raise BuildError(f"{where}: unknown fields: {', '.join(sorted(extra))}")

    ct = published.astimezone(CT)
    return {
        "id": story_id,
        "title": title,
        "published": published,
        "published_ct": ct,
        "topics": cleaned_topics,
        "summary": summary,
        "body": body.strip(),
        "sources": cleaned_sources,
        "screenshots": cleaned_shots,
        "video": video,
        "watch": watch,
        "url_path": f"/{ct.year:04d}/{ct.month:02d}/{ct.day:02d}/{story_id}/",
        "source_host": urlparse(cleaned_sources[0]["url"]).netloc.removeprefix("www."),
    }


def load_stories(topics: list[dict], content_root: Path) -> list[dict]:
    stories_dir = content_root / "stories"
    if not stories_dir.is_dir():
        raise BuildError(f"{stories_dir} is missing")
    topic_slugs = {t["slug"] for t in topics}
    stories = []
    ids = set()
    paths = sorted(stories_dir.glob("*.json"))
    if not paths:
        raise BuildError(f"{stories_dir} has no story JSON files")
    for path in paths:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise BuildError(f"{path.name}: invalid JSON ({exc})") from exc
        story = validate_story(raw, path, topic_slugs, content_root)
        if story["id"] in ids:
            raise BuildError(f"duplicate story id: {story['id']}")
        ids.add(story["id"])
        stories.append(story)
    stories.sort(key=lambda s: (s["published"], s["id"]), reverse=True)
    return stories


def topic_map(topics: list[dict]) -> dict[str, dict]:
    return {t["slug"]: t for t in topics}


def rss_name(slug: str | None) -> str:
    return "rss.xml" if not slug else f"rss-{slug}.xml"


def topic_href(slug: str) -> str:
    return f"/topics/{slug}/"


def day_href(dt: datetime) -> str:
    return f"/{dt.year:04d}/{dt.month:02d}/{dt.day:02d}/"


def page_href(base: str, number: int) -> str:
    if number <= 1:
        return base
    if base == "/":
        return f"/page/{number}/"
    return f"{base.rstrip('/')}/page/{number}/"


def page_count(total: int) -> int:
    if total <= 0:
        return 1
    return (total + PAGE_SIZE - 1) // PAGE_SIZE


def page_slice(stories: list[dict], number: int) -> list[dict]:
    start = (number - 1) * PAGE_SIZE
    return stories[start : start + PAGE_SIZE]


def format_day(dt: datetime) -> str:
    return f"{dt.strftime('%a, %b')} {dt.day}{dt.strftime(', %Y')}"


def format_clock(dt: datetime) -> str:
    hour = dt.strftime("%I").lstrip("0") or "12"
    return f"{hour}:{dt.strftime('%M %p')}"


def render_body(body: str) -> tuple[str, str]:
    return render_plain_body(body, link_urls=True)


def rss_link(href: str, label: str, title: str | None = None) -> str:
    title_attr = f' title="{e(title)}"' if title else ""
    aria = f' aria-label="{e(title)}"' if title else ""
    return f'<a class="rss" href="{e(href)}"{title_attr}{aria}>{RSS_ICON}{e(label)}</a>'


def topic_toggle_css(topics: list[dict]) -> str:
    rules = [
        "html[data-js][data-topics-selected] main .row[data-topics]{display:none!important}",
    ]
    for topic in topics:
        slug = topic["slug"]
        rules.append(
            f'html[data-js][data-topics-selected~="{slug}"] main .row[data-topics][data-topics~="{slug}"]{{display:grid!important}}'
        )
    for topic in topics:
        slug = topic["slug"]
        rules.append(
            f'html[data-js][data-js][data-topics-blocked~="{slug}"] main .row[data-topics][data-topics~="{slug}"]{{display:none!important}}'
        )
    rules.append("html[data-js] main .day[data-filter-empty]{display:none!important}")

    # Match the saved state before the body is parsed, avoiding a flash.
    selected_css = "background:#1F3A5F!important;border-color:#1F3A5F!important;color:#fff!important;font-weight:600"
    normal_css = "background:var(--bg)!important;border-color:var(--control-line)!important;color:var(--filter)!important;font-weight:500"
    rules.append(f'html[data-js][data-topics-selected] .filter.topic-chips a[data-topic="all"]{{{normal_css}}}')
    for topic in topics:
        slug = topic["slug"]
        rules.append(f'html[data-js][data-topics-selected~="{slug}"] .filter.topic-chips a[data-topic="{slug}"]{{{selected_css}}}')
    for topic in topics:
        slug = topic["slug"]
        rules.append(
            f'html[data-js][data-js][data-topics-blocked~="{slug}"] .filter.topic-chips a[data-topic="{slug}"]'
            '{background:var(--bg)!important;border-color:var(--blocked)!important;color:var(--blocked)!important;font-weight:500;cursor:not-allowed}'
        )
        rules.append(
            f'html[data-js][data-topics-blocked~="{slug}"] .filter.topic-chips a[data-topic="{slug}"] .topic-chip-label'
            '{text-decoration:line-through 1.5px var(--blocked)}'
        )
        rules.append(
            f'html[data-js][data-topics-blocked~="{slug}"] .filter.topic-chips a[data-topic="{slug}"]:before'
            '{content:"⊘";margin-right:4px;text-decoration:none}'
        )
    return "\n".join(rules) + "\n"


def unified_topic_bar(topics: list[dict], current: str | None = None) -> str:
    def chip(slug: str, href: str, label: str, active: bool) -> str:
        cls = " on" if active else ""
        return (
            f'<span class="fitem"><a href="{e(href)}" data-topic="{e(slug)}" class="topic-chip{cls}" '
            f'aria-pressed="{"true" if active else "false"}"><span class="topic-chip-label">{e(label)}</span></a></span>'
        )

    items = [chip("all", "/", "All", current is None)]
    for t in topics:
        items.append(chip(t["slug"], topic_href(t["slug"]), t["label"], current == t["slug"]))
    boxes = "".join(
        f'<label><input type="checkbox" value="{e(t["slug"])}" data-label="{e(t["label"])}"><span>{e(t["label"])}</span></label>'
        for t in topics
    )
    return (
        '<div class="filterbar"><div class="wrap topic-filter-intro">Select one or more topics to show their stories.</div>'
        '<nav class="wrap filter topic-chips" data-topic-filter aria-label="Select topics to show">'
        + "".join(items)
        + '<a class="topic-block-open" href="#topic-block-panel" aria-controls="topic-block-panel" aria-expanded="false">⊘ Block topics</a>'
        '</nav>'
        '<div class="topic-block-panel" id="topic-block-panel" role="group" aria-labelledby="topic-block-heading" hidden>'
        '<div class="wrap topic-block-inner"><div class="topic-block-head">'
        '<h2 id="topic-block-heading">Never show stories about:</h2>'
        '<button type="button" class="topic-block-done">Done</button></div>'
        '<p class="topic-block-help">Blocked stories never appear, even if they also belong to a selected topic.</p>'
        f'<div class="topic-block-options">{boxes}</div></div></div></div>'
        '<div class="topic-status wrap" id="topic-status" hidden>'
        '<span class="topic-status-text" aria-live="polite"></span> · '
        '<button type="button" class="topic-reset" title="Show all topics and remove all blocks">Reset</button></div>'
    )


def toggle_bar(topics: list[dict]) -> str:
    return unified_topic_bar(topics)


def plain_nav(topics: list[dict]) -> str:
    items = [
        '<span class="fitem">'
        '<a href="/" data-topic="all">All</a>'
        "</span>"
    ]
    for topic in topics:
        items.append(
            '<span class="fitem">'
            f'<a href="{e(topic_href(topic["slug"]))}">{e(topic["label"])}</a>'
            "</span>"
        )
    return (
        '<div class="filterbar"><nav class="wrap filter" aria-label="Topics">'
        + "".join(items)
        + "</nav></div>"
    )


def filter_bar(topics: list[dict], current: str | None) -> str:
    return unified_topic_bar(topics, current)


def header() -> str:
    return (
        '<div class="accentbar"></div>'
        '<header class="site"><div class="wrap bar">'
        '<a class="brand" href="/"><span><b>News<span>.</span>Lunduke<span>.</span>com</b>'
        f"<small>{e(TAGLINE)}</small></span></a>"
        '<nav class="nav">'
        f'{rss_link("/rss.xml", "RSS")}'
        '<a class="search-link" href="/search/">Search</a>'
        '<button class="theme-toggle" type="button" aria-label="Switch color theme">'
        '<span class="to-dark"><svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M20.5 14.2A8.5 8.5 0 0 1 9.8 3.5a8.5 8.5 0 1 0 10.7 10.7z"/></svg>Dark</span>'
        '<span class="to-light"><svg viewBox="0 0 24 24" aria-hidden="true">'
        '<circle cx="12" cy="12" r="4"/>'
        '<path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42m0-11.3-1.42 1.42M6.35 17.65l-1.42 1.42"/>'
        "</svg>Light</span></button>"
        "</nav></div></header>"
    )


def footer(topics: list[dict], listing: bool) -> str:
    robot_line = (
        '<div class="robot">All news stories selected, written, and published by a robot from the future… unless otherwise noted.</div>'
    )
    license_line = (
        '<div class="license">Articles <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. '
        'Code <a href="https://opensource.org/licenses/MIT">MIT</a>. '
        'Screenshots belong to their original sources. '
        '<a class="aboutlink" href="/about/">About</a>'
        '<a class="aboutlink" href="/tips/">Submit a News Tip</a></div>'
    )
    if listing:
        feeds = ['<div class="feeds"><span>RSS feeds:</span>', rss_link("/rss.xml", "All stories")]
        for topic in topics:
            feeds.append(rss_link(f"/{rss_name(topic['slug'])}", topic["label"]))
        feeds.append("</div>")
        return f'<footer class="wrap">{"".join(feeds)}{robot_line}{license_line}</footer>'
    return f'<footer class="wrap">{robot_line}{license_line}</footer>'


def goatcounter_pixel(path: str, title: str) -> str:
    src = (
        "https://lundukenews.goatcounter.com/count?p="
        + quote(path, safe="")
        + "&t="
        + quote(title, safe="")
    )
    return (
        f'<img src="{e(src)}" alt="" width="1" height="1" '
        'style="position:absolute;left:-9999px" loading="eager" '
        'referrerpolicy="no-referrer-when-downgrade">'
    )


def page(
    title: str,
    body: str,
    path: str,
    rss_href: str = "/rss.xml",
    rss_title: str = "News.Lunduke.com — All stories",
    extra_scripts: str = "",
) -> str:
    scripts = f"{extra_scripts}\n" if extra_scripts else ""
    theme_script = THEME_SCRIPT.replace("__TF_TOPICS__", json.dumps([t["slug"] for t in load_topics()]))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<link rel="alternate" type="application/rss+xml" title="{e(rss_title)}" href="{e(rss_href)}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<script>
{theme_script}
</script>
<style>html[data-filter-wait] #story-list{{visibility:hidden}}html[data-filter-wait] #topic-status[hidden]{{display:block!important;visibility:hidden}}html[data-filter-wait] main.wrap{{min-height:100vh}}</style>
<link rel="stylesheet" href="{e(ASSET_HREFS["style"])}">
</head>
<body>
{body}
{scripts}{goatcounter_pixel(path, title)}
</body>
</html>
"""


def story_row(story: dict, labels: dict[str, dict]) -> str:
    tags = []
    for slug in story["topics"]:
        tags.append(f'<a class="tag" href="{e(topic_href(slug))}">{e(labels[slug]["label"])}</a>')
    thumb = '<div class="thumb"></div>'
    shot_path = ""
    if story["screenshots"]:
        shot_path = story["screenshots"][0]["path"]
    elif story.get("video"):
        shot_path = story["video"]["thumbnail"]
    if shot_path:
        thumb = (
            f'<div class="thumb"><a href="{e(story["url_path"])}" tabindex="-1" aria-hidden="true">'
            f'<img src="/{e(shot_path)}" alt="" loading="lazy"></a></div>'
        )
    return (
        f'<article class="row" data-topics="{e(" ".join(story["topics"]))}">'
        f'<time class="when" datetime="{e(story["published"].isoformat())}">{e(format_clock(story["published_ct"]))}</time>'
        f'<div class="content"><h2><a href="{e(story["url_path"])}">{e(story["title"])}</a></h2>'
        f'<p>{link_bare_urls(story["summary"])}</p>'
        f'<div class="tags">{"".join(tags)}<span class="src">{e(story["source_host"])}</span></div></div>'
        f"{thumb}</article>"
    )


def format_day_span(days: list) -> str:
    ordered = sorted(days)
    start, end = ordered[0], ordered[-1]
    if start == end:
        return f"{start.strftime('%b')} {start.day}"
    if start.month == end.month and start.year == end.year:
        return f"{start.strftime('%b')} {start.day}–{end.day}"
    return f"{start.strftime('%b')} {start.day}–{end.strftime('%b')} {end.day}"


def day_pager_html(number: int, page_days: list[list]) -> str:
    if len(page_days) <= 1:
        return ""
    newer = ""
    older = ""
    if number > 1:
        newer = (
            f'<a href="{e(page_href("/", number - 1))}">← Newer: '
            f"{e(format_day_span(page_days[number - 2]))}</a>"
        )
    if number < len(page_days):
        older = (
            f'<a href="{e(page_href("/", number + 1))}">Older: '
            f"{e(format_day_span(page_days[number]))} →</a>"
        )
    return f'<nav class="pager" aria-label="Story pages">{newer}<span class="spacer"></span>{older}</nav>'


def homepage_day_pages(stories: list[dict]) -> list[tuple[list, list[dict]]]:
    order = []
    seen = set()
    for story in stories:
        day = story["published_ct"].date()
        if day not in seen:
            seen.add(day)
            order.append(day)
    pages = []
    for i in range(0, len(order), 3):
        days = order[i : i + 3]
        wanted = set(days)
        chunk = [story for story in stories if story["published_ct"].date() in wanted]
        pages.append((days, chunk))
    return pages or [([], [])]


def page_numbers(number: int, total_pages: int) -> list[int]:
    """Page numbers to show; 0 stands for an ellipsis."""
    if total_pages <= 7:
        return list(range(1, total_pages + 1))
    wanted = {1, 2, total_pages - 1, total_pages, number - 1, number, number + 1}
    nums = sorted(n for n in wanted if 1 <= n <= total_pages)
    out: list[int] = []
    for i, n in enumerate(nums):
        if i and n - nums[i - 1] > 1:
            out.append(0)
        out.append(n)
    return out


def pager_html(base: str, number: int, total_pages: int) -> str:
    if total_pages <= 1:
        return ""
    prev = (
        f'<a rel="prev" href="{e(page_href(base, number - 1))}">← Newer</a>'
        if number > 1
        else ""
    )
    nxt = (
        f'<a rel="next" href="{e(page_href(base, number + 1))}">Older →</a>'
        if number < total_pages
        else ""
    )
    nums = []
    for n in page_numbers(number, total_pages):
        if n == 0:
            nums.append('<span class="pager-gap" aria-hidden="true">…</span>')
        elif n == number:
            nums.append(f'<span class="pager-num current" aria-current="page">{n}</span>')
        else:
            nums.append(
                f'<a class="pager-num" href="{e(page_href(base, n))}" aria-label="Page {n}">{n}</a>'
            )
    return (
        '<nav class="pager pages" aria-label="Story pages">'
        f'<span class="pager-side prev">{prev}</span>'
        f'<span class="pager-nums">{"".join(nums)}</span>'
        f'<span class="pager-side next">{nxt}</span>'
        "</nav>"
    )


def listing_heading(text: str, hidden: bool = False) -> str:
    cls = ' class="visually-hidden"' if hidden else ' class="pagehead"'
    return f"<h1{cls}>{e(text)}</h1>"


def listing_html(
    stories: list[dict],
    topics: list[dict],
    current: str | None,
    pager: str = "",
    toggles: bool = False,
    heading: str = "",
    heading_hidden: bool = False,
    index_list: bool = False,
) -> str:
    labels = topic_map(topics)
    list_attr = ' data-index-list=""' if index_list else ""
    head = listing_heading(heading, heading_hidden) if heading else ""
    if not stories:
        main = f'<main class="wrap">{head}<p class="empty">No stories in this topic yet.</p></main>'
    else:
        days: dict[str, list[dict]] = {}
        order = []
        for story in stories:
            key = story["published_ct"].date().isoformat()
            if key not in days:
                days[key] = []
                order.append(key)
            days[key].append(story)
        sections = []
        for key in order:
            group = days[key]
            published = group[0]["published_ct"]
            heading = format_day(published)
            rows = "\n".join(story_row(story, labels) for story in group)
            sections.append(
                f'<section class="day"><div class="dayh"><div class="dayname">'
                f'<h2><a href="{e(day_href(published))}">{e(heading)}</a></h2>'
                f'<span class="dayinfo">Times in CT</span>'
                f'</div></div><div class="list">{rows}</div></section>'
            )
        note = '<p class="no-topics" hidden>No stories on this page match your filters.</p>'
        main = f'<main class="wrap"{list_attr}>{head}<div id="story-list">{"".join(sections)}{note}{pager}</div></main>'
    bar = toggle_bar(topics) if toggles else filter_bar(topics, current)
    return header() + bar + main + footer(topics, listing=True)


LINK_RE = re.compile(r"\[([^\]]+)\]\((https://[^)\s]+)\)")


def render_inline(text: str) -> str:
    parts = []
    pos = 0
    for match in LINK_RE.finditer(text):
        parts.append(e(text[pos:match.start()]))
        parts.append(f'<a href="{e(match.group(2))}">{e(match.group(1))}</a>')
        pos = match.end()
    parts.append(e(text[pos:]))
    return "".join(parts)


def render_about(markdown: str) -> tuple[str, str]:
    blocks = re.split(r"\n\s*\n", markdown.strip())
    title = ""
    parts = []
    lead_done = False
    for block in blocks:
        lines = [line.rstrip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        if lines[0].startswith("# "):
            title = lines[0][2:].strip()
            parts.append(f"<h1>{e(title)}</h1>")
            continue
        if lines[0].startswith("## "):
            parts.append(f"<h2>{e(lines[0][3:].strip())}</h2>")
            continue
        if all(line.startswith("- ") for line in lines):
            items = "".join(f"<li>{render_inline(line[2:].strip())}</li>" for line in lines)
            parts.append(f"<ul>{items}</ul>")
            continue
        text = " ".join(line.strip() for line in lines)
        cls = ' class="lead"' if not lead_done and parts and parts[-1].startswith("<p>") else ""
        if not lead_done and any(p.startswith("<p>") for p in parts):
            cls = ' class="lead"'
            lead_done = True
        parts.append(f"<p{cls}>{render_inline(text)}</p>")
    if not title:
        raise BuildError("content/pages/about.md is missing a title")
    return title, "\n".join(parts)


def search_html(topics: list[dict]) -> str:
    html_body = (
        header()
        + '<main class="wrap searchpage">'
        + "<h1>Search</h1>"
        + '<form class="search-form" action="/search/" method="get">'
        + '<label class="search-label" for="q">Search stories</label>'
        + '<div class="search-row">'
        + '<input id="q" name="q" type="search" placeholder="Search stories…" autocomplete="off">'
        + '<button type="submit">Search</button>'
        + "</div></form>"
        + '<noscript><p class="search-note">Search needs JavaScript. You can <a href="https://duckduckgo.com/?q=site%3Anews.lunduke.com">search news.lunduke.com on DuckDuckGo</a>.</p></noscript>'
        + '<p class="search-status" hidden></p>'
        + '<div class="search-results"></div>'
        + "</main>"
        + footer(topics, listing=False)
    )
    return page(
        f"Search — {SITE_NAME}",
        html_body,
        "/search/",
        extra_scripts=f'<script src="{e(ASSET_HREFS["search"])}"></script>',
    )


def stories_index_json(stories: list[dict], topics: list[dict]) -> str:
    """Compact index for filtered views.

    Keys: t = topic slugs, n = page size,
    a = daily archive of the newest story left out by STORIES_INDEX_LIMIT (only if capped),
    s = stories, newest first, each
    [url, title, summary, [topic ids], published epoch seconds, UTC offset minutes, thumbnail path, source host].
    """
    ids = {t["slug"]: i for i, t in enumerate(topics)}
    rows = []
    for story in stories[:STORIES_INDEX_LIMIT]:
        shot = ""
        if story["screenshots"]:
            shot = story["screenshots"][0]["path"]
        elif story.get("video"):
            shot = story["video"]["thumbnail"]
        offset = int(story["published"].utcoffset().total_seconds() // 60)
        rows.append([
            story["url_path"],
            story["title"],
            story["summary"],
            [ids[slug] for slug in story["topics"]],
            int(story["published"].timestamp()),
            offset,
            shot,
            story["source_host"],
        ])
    data = {
        "t": [t["slug"] for t in topics],
        "n": PAGE_SIZE,
        "s": rows,
    }
    if len(stories) > STORIES_INDEX_LIMIT:
        data["a"] = day_href(stories[STORIES_INDEX_LIMIT]["published_ct"])
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"


def write_search_index(out: Path, stories: list[dict], topics: list[dict]) -> None:
    labels = topic_map(topics)
    by_year: dict[int, list[dict]] = {}
    for story in stories:
        by_year.setdefault(story["published_ct"].year, []).append(
            {
                "title": story["title"],
                "summary": story["summary"],
                "topics": [
                    {"slug": slug, "label": labels[slug]["label"]} for slug in story["topics"]
                ],
                "date": story["published"].isoformat(),
                "url": story["url_path"],
            }
        )
    shards = []
    search_dir = out / "search"
    search_dir.mkdir(parents=True, exist_ok=True)
    for year in sorted(by_year, reverse=True):
        name = f"index-{year}.json"
        shards.append(name)
        write(
            search_dir / name,
            json.dumps(by_year[year], ensure_ascii=False, separators=(",", ":")) + "\n",
        )
    write(
        search_dir / "index.json",
        json.dumps({"shards": shards}, ensure_ascii=False, separators=(",", ":")) + "\n",
    )
    shutil.copy2(SEARCH_JS_PATH, search_dir / "search.js")
    write(search_dir / "index.html", search_html(topics))


def static_page_html(topics: list[dict], slug: str) -> str:
    source = CONTENT / "pages" / f"{slug}.md"
    if not source.is_file():
        raise BuildError(f"content/pages/{slug}.md is missing")
    title, body = render_about(source.read_text(encoding="utf-8"))
    cls = "about"
    if slug == "tips":
        cls = "about tips"
        body = body.replace('<p class="lead">', "<p>", 1).replace("<p>", '<p class="lead">', 1)
    html_body = (
        header()
        + f'<main class="wrap"><article class="{cls}">{body}</article></main>'
        + footer(topics, listing=False)
    )
    return page(title, html_body, f"/{slug}/")


def about_html(topics: list[dict]) -> str:
    return static_page_html(topics, "about")



def video_block(story: dict) -> str:
    video = story.get("video")
    if not video:
        return ""
    youtube = video["youtube"]
    watch_url = f"https://www.youtube.com/watch?v={youtube}"
    return (
        f'<div class="video" data-youtube="{e(youtube)}" data-title="{e(story["title"])}">'
        f'<button type="button" class="video-play" aria-label="Play video: {e(story["title"])}">'
        f'<img src="/{e(video["thumbnail"])}" alt="{e(video["alt"])}">'
        '<span class="video-btn" aria-hidden="true"></span>'
        "</button>"
        f'<noscript><p class="video-fallback"><a href="{e(watch_url)}">Watch on YouTube</a></p></noscript>'
        "</div>"
    )


def watch_block(story: dict) -> str:
    watch = story.get("watch") or []
    if not watch:
        return ""
    bits = " · ".join(
        f'<a href="{e(item["url"])}">{e(item["label"])}</a>' for item in watch
    )
    return f'<p class="watch"><span class="watch-label">Watch or listen on:</span> {bits}</p>'


def story_body_html(story: dict, figures: list[str]) -> str:
    opening, rest = render_body(story["body"])
    return opening + "".join(figures) + rest


def story_html(story: dict, topics: list[dict]) -> str:
    labels = topic_map(topics)
    tags = "".join(
        f'<a class="tag" href="{e(topic_href(slug))}">{e(labels[slug]["label"])}</a>'
        for slug in story["topics"]
    )
    first_topic = story["topics"][0]
    first_label = labels[first_topic]["label"]
    figures = []
    for shot in story["screenshots"]:
        figures.append(
            "<figure>"
            f'<img src="/{e(shot["path"])}" alt="{e(shot["alt"])}">'
            f'<figcaption>{e(shot["credit"])}</figcaption>'
            "</figure>"
        )
    source_bits = " · ".join(
        f'<a href="{e(src["url"])}">{e(src["label"])}</a>' for src in story["sources"]
    )
    published = story["published_ct"]
    body = (
        header()
        + '<main class="wrap"><article class="story"><div class="article-layout"><aside class="side">'
        + '<p class="crumb"><a href="/">← All stories</a></p>'
        + "<section><span class=\"label\">Published</span>"
        + f'<time datetime="{e(story["published"].isoformat())}">'
        + f'<a href="{e(day_href(published))}">{e(format_day(published))}</a><br>'
        + f"{e(format_clock(published))} CT</time></section>"
        + f'<section><span class="label">Topics</span><div class="tags">{tags}</div></section>'
        + '<section><span class="label">Follow</span>'
        + f'<div>{rss_link("/" + rss_name(first_topic), first_label + " RSS")}</div>'
        + f'<div style="margin-top:9px">{rss_link("/rss.xml", "All stories RSS")}</div></section>'
        + '</aside><div class="copy">'
        + f"<h1>{e(story['title'])}</h1>"
        + video_block(story)
        + watch_block(story)
        + story_body_html(story, figures)
        + f'<div class="srcbox"><b>Primary sources:</b> {source_bits}</div>'
        + '<div class="storynav"><a href="/">← Back to all stories</a>'
        + rss_link("/" + rss_name(first_topic), first_label + " RSS")
        + "</div></div></div></article></main>"
        + footer(topics, listing=False)
    )
    scripts = f'<script src="{e(ASSET_HREFS["video"])}" defer></script>' if story.get("video") else ""
    return page(f"{story['title']} — {SITE_NAME}", body, story["url_path"], extra_scripts=scripts)


def rss_feed(title: str, self_path: str, stories: list[dict], labels: dict[str, dict]) -> str:
    now = datetime.now(timezone.utc)
    items = []
    for story in stories:
        cats = "".join(f"<category>{xml_escape(labels[slug]['label'])}</category>" for slug in story["topics"])
        link = SITE_URL + story["url_path"]
        items.append(
            "<item>"
            f"<title>{xml_escape(story['title'])}</title>"
            f"<link>{xml_escape(link)}</link>"
            f'<guid isPermaLink="true">{xml_escape(link)}</guid>'
            f"<pubDate>{format_datetime(story['published'])}</pubDate>"
            f"<description>{xml_escape(story['summary'])}</description>"
            f"{cats}"
            "</item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "<channel>"
        f"<title>{xml_escape(title)}</title>"
        f"<link>{xml_escape(SITE_URL + '/')}</link>"
        f"<description>{xml_escape(TAGLINE)}</description>"
        "<language>en-us</language>"
        f"<lastBuildDate>{format_datetime(now)}</lastBuildDate>"
        f'<atom:link href="{xml_escape(SITE_URL + self_path)}" rel="self" type="application/rss+xml"/>'
        + "".join(items)
        + "</channel></rss>\n"
    )


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def copy_images(stories: list[dict], out: Path, content_root: Path) -> None:
    dest_root = out / "images"
    dest_root.mkdir(parents=True, exist_ok=True)
    copied = set()
    for story in stories:
        paths = [shot["path"] for shot in story["screenshots"]]
        if story.get("video"):
            paths.append(story["video"]["thumbnail"])
        for rel in paths:
            if rel in copied:
                continue
            src = content_root / rel
            dest = out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            copied.add(rel)


def write_listing_pages(
    out: Path,
    stories: list[dict],
    topics: list[dict],
    current: str | None,
    base: str,
    title: str,
    rss_href: str,
    rss_title: str,
) -> None:
    total_pages = page_count(len(stories))
    for number in range(1, total_pages + 1):
        chunk = page_slice(stories, number)
        page_title = title if number == 1 else f"{title} — Page {number}"
        page_path = page_href(base, number)
        dest = out / "index.html" if base == "/" and number == 1 else out / page_path.strip("/") / "index.html"
        if base != "/" and number == 1:
            dest = out / base.strip("/") / "index.html"
        write(
            dest,
            page(
                page_title,
                listing_html(
                    chunk,
                    topics,
                    current,
                    pager_html(base, number, total_pages),
                    heading=title.split(" — ")[0],
                    index_list=True,
                ),
                page_path,
                rss_href=rss_href,
                rss_title=rss_title,
            ),
        )


def lastmod_day(story: dict) -> str:
    return story["published_ct"].date().isoformat()


def sitemap_xml(entries: list[tuple[str, str]]) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, lastmod in entries:
        loc = SITE_URL.rstrip("/") + path
        lines.append("<url>")
        lines.append(f"<loc>{xml_escape(loc)}</loc>")
        lines.append(f"<lastmod>{e(lastmod)}</lastmod>")
        lines.append("</url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def not_found_html(topics: list[dict]) -> str:
    body = (
        header()
        + plain_nav(topics)
        + '<main class="wrap notfound">'
        + "<h1>Page not found</h1>"
        + "<p>That page is not on News.Lunduke.com.</p>"
        + '<p><a href="/">Back to the home page</a></p>'
        + "</main>"
        + footer(topics, listing=True)
    )
    return page(f"Page not found — {SITE_NAME}", body, "/404.html")


def write_discovery_files(
    out: Path,
    stories: list[dict],
    topics: list[dict],
    home_pages: list[tuple[list, list[dict]]],
) -> None:
    newest = lastmod_day(stories[0]) if stories else datetime.now(CT).date().isoformat()
    entries: list[tuple[str, str]] = [("/", newest)]
    for number, (_days, chunk) in enumerate(home_pages, start=1):
        if number == 1:
            continue
        stamp = lastmod_day(chunk[0]) if chunk else newest
        entries.append((page_href("/", number), stamp))
    for topic in topics:
        filtered = [s for s in stories if topic["slug"] in s["topics"]]
        stamp = lastmod_day(filtered[0]) if filtered else newest
        total = page_count(len(filtered))
        for number in range(1, total + 1):
            entries.append((page_href(topic_href(topic["slug"]), number), stamp))
    days: dict[str, list[dict]] = {}
    for story in stories:
        days.setdefault(story["published_ct"].date().isoformat(), []).append(story)
    for key in sorted(days, reverse=True):
        entries.append((day_href(days[key][0]["published_ct"]), key))
    for story in stories:
        entries.append((story["url_path"], lastmod_day(story)))
    entries.append(("/about/", newest))
    entries.append(("/tips/", newest))
    entries.append(("/search/", newest))
    write(out / "sitemap.xml", sitemap_xml(entries))
    write(
        out / "robots.txt",
        "User-agent: *\nAllow: /\nSitemap: https://news.lunduke.com/sitemap.xml\n",
    )
    write(out / "404.html", not_found_html(topics))


def build(out: Path, content_root: Path) -> None:
    topics = load_topics()
    stories = load_stories(topics, content_root)
    labels = topic_map(topics)

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    (out / "style.css").write_text(
        STYLE_PATH.read_text(encoding="utf-8") + "\n" + topic_toggle_css(topics),
        encoding="utf-8",
    )
    shutil.copy2(VIDEO_JS_PATH, out / "video.js")
    for name in ("favicon.svg", "favicon.ico", "apple-touch-icon.png"):
        shutil.copy2(ROOT / "static" / name, out / name)
    refresh_asset_hrefs(out)
    (out / "CNAME").write_text("news.lunduke.com\n", encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    copy_images(stories, out, content_root)

    home_total = page_count(len(stories))
    home_pages = [([], page_slice(stories, n)) for n in range(1, home_total + 1)]
    for number, (_days, chunk) in enumerate(home_pages, start=1):
        page_title = SITE_NAME if number == 1 else f"{SITE_NAME} — Page {number}"
        page_path = page_href("/", number)
        dest = out / "index.html" if number == 1 else out / page_path.strip("/") / "index.html"
        write(
            dest,
            page(
                page_title,
                listing_html(
                    chunk,
                    topics,
                    None,
                    pager_html("/", number, home_total),
                    toggles=True,
                    index_list=True,
                    heading=SITE_NAME,
                    heading_hidden=True,
                ),
                page_path,
                rss_href="/rss.xml",
                rss_title=f"{SITE_NAME} — All stories",
            ),
        )

    for topic in topics:
        filtered = [s for s in stories if topic["slug"] in s["topics"]]
        write_listing_pages(
            out,
            filtered,
            topics,
            topic["slug"],
            topic_href(topic["slug"]),
            f"{topic['label']} — {SITE_NAME}",
            f"/{rss_name(topic['slug'])}",
            f"{SITE_NAME} — {topic['label']}",
        )

    days: dict[str, list[dict]] = {}
    for story in stories:
        key = story["published_ct"].date().isoformat()
        days.setdefault(key, []).append(story)
    for key, group in days.items():
        published = group[0]["published_ct"]
        write(
            out / day_href(published).strip("/") / "index.html",
            page(
                f"{format_day(published)} — {SITE_NAME}",
                listing_html(group, topics, None, heading=format_day(published)),
                day_href(published),
            ),
        )

    write(out / "about" / "index.html", about_html(topics))
    write(out / "tips" / "index.html", static_page_html(topics, "tips"))
    index_text = stories_index_json(stories, topics)
    write(out / "stories-index.json", index_text)
    index_ver = hashlib.sha256(index_text.encode("utf-8")).hexdigest()[:12]
    write_search_index(out, stories, topics)
    write_discovery_files(out, stories, topics, home_pages)

    for story in stories:
        dest = out / story["url_path"].strip("/") / "index.html"
        write(dest, story_html(story, topics))

    write(out / "rss.xml", rss_feed(f"{SITE_NAME} — All stories", "/rss.xml", stories[:PAGE_SIZE], labels))
    for topic in topics:
        filtered = [s for s in stories if topic["slug"] in s["topics"]]
        write(
            out / rss_name(topic["slug"]),
            rss_feed(
                f"{SITE_NAME} — {topic['label']}",
                f"/{rss_name(topic['slug'])}",
                filtered[:PAGE_SIZE],
                labels,
            ),
        )

    for html_path in out.rglob("*.html"):
        text = html_path.read_text(encoding="utf-8")
        if "__TF_INDEX_VER__" in text:
            html_path.write_text(text.replace("__TF_INDEX_VER__", index_ver), encoding="utf-8")

    print(f"Built {len(stories)} stories, {len(topics)} topics → {out}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build News.Lunduke.com")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="output directory (default: output)")
    parser.add_argument(
        "--content",
        default=str(CONTENT),
        help="content directory with stories/ and images/ (default: content)",
    )
    args = parser.parse_args()
    try:
        build(Path(args.out), Path(args.content))
    except BuildError as exc:
        print(f"build failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
