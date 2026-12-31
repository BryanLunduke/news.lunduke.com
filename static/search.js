(function(){
var form=document.querySelector(".search-form");
var input=form&&form.querySelector("input[name=q]");
var status=document.querySelector(".search-status");
var results=document.querySelector(".search-results");
if(!form||!input||!status||!results)return;
function esc(text){return String(text).replace(/[&<>"']/g,function(ch){return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[ch];});}
function parts(date,opts){return new Intl.DateTimeFormat("en-US",Object.assign({timeZone:"America/Chicago"},opts)).formatToParts(date);}
function part(list,type){for(var i=0;i<list.length;i++)if(list[i].type===type)return list[i].value;return "";}
function dayKey(date){var p=parts(date,{year:"numeric",month:"2-digit",day:"2-digit"});return part(p,"year")+"-"+part(p,"month")+"-"+part(p,"day");}
function dayHref(date){var p=parts(date,{year:"numeric",month:"2-digit",day:"2-digit"});return "/"+part(p,"year")+"/"+part(p,"month")+"/"+part(p,"day")+"/";}
function dayLabel(date){var p=parts(date,{weekday:"short",month:"short",day:"numeric",year:"numeric"});return part(p,"weekday")+", "+part(p,"month")+" "+part(p,"day")+", "+part(p,"year");}
function clock(date){var p=parts(date,{hour:"numeric",minute:"2-digit",hour12:true});return part(p,"hour")+":"+part(p,"minute")+" "+part(p,"dayPeriod");}
function tokens(text){return String(text).toLowerCase().match(/[a-z0-9]+/g)||[];}
function storyTokens(story){return tokens(story.title+" "+story.summary+" "+story.topics.map(function(t){return t.label;}).join(" "));}
function matches(story,words){var have={};storyTokens(story).forEach(function(token){have[token]=1;});return words.every(function(word){return have[word];});}
function linkSummary(text){
return esc(text).replace(/https?:\/\/[^\s<]+/g,function(raw){
var url=raw.replace(/[.,;:)!?'"”’]+$/,"");
var trail=raw.slice(url.length);
return url?'<a href="'+url+'">'+url+"</a>"+trail:raw;
});
}
function row(story){
var tags=story.topics.map(function(t){return '<a class="tag" href="/topics/'+esc(t.slug)+'/">'+esc(t.label)+"</a>";}).join("");
var when=new Date(story.date);
return '<article class="row"><time class="when" datetime="'+esc(story.date)+'">'+esc(clock(when))+'</time><div class="content"><h2><a href="'+esc(story.url)+'">'+esc(story.title)+"</a></h2><p>"+linkSummary(story.summary)+'</p><div class="tags">'+tags+"</div></div><div class=\"thumb\"></div></article>";
}
function render(hits){
if(!hits.length){results.innerHTML='<p class="empty">No stories match that search.</p>';return;}
var html="",key="",group=[];
function flush(){
if(!group.length)return;
var when=new Date(group[0].date);
html+='<section class="day"><div class="dayh"><div class="dayname"><h2><a href="'+dayHref(when)+'">'+esc(dayLabel(when))+'</a></h2><span class="dayinfo">Times in CT</span></div></div><div class="list">'+group.map(row).join("")+"</div></section>";
group=[];
}
hits.forEach(function(story){var next=dayKey(new Date(story.date));if(key&&next!==key)flush();key=next;group.push(story);});
flush();
results.innerHTML=html;
}
var q=(new URLSearchParams(location.search).get("q")||"").trim();
input.value=q;
if(!q){status.hidden=false;status.textContent="Type a word or two, then press Enter.";return;}
status.hidden=true;
fetch("/search/index.json").then(function(r){if(!r.ok)throw new Error("manifest");return r.json();}).then(function(manifest){
return Promise.all((manifest.shards||[]).map(function(name){return fetch("/search/"+name).then(function(r){if(!r.ok)throw new Error(name);return r.json();});}));
}).then(function(shards){
var stories=[].concat.apply([],shards);
var words=tokens(q);
var hits=words.length?stories.filter(function(story){return matches(story,words);}):[];
hits.sort(function(a,b){return a.date<b.date?1:a.date>b.date?-1:0;});
status.hidden=false;
status.textContent=hits.length+(hits.length===1?" story matches '":" stories match '")+q+"'.";
render(hits);
}).catch(function(){status.textContent="Search could not load the story index.";results.innerHTML="";});
})();
