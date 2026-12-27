"""Build a portable, read-only trace explorer from a benchmark result."""
from pathlib import Path
import json
data=json.loads(Path('results.json').read_text())
html="""<!doctype html><html lang="en"><meta charset="utf-8"><title>SentinelIQ • Decision review</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box}body{background:#0c1720;color:#f4f5ef;max-width:1280px;margin:auto;padding:25px 4%;font:16px/1.45 system-ui}
header,nav,.row{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}
header{font-size:22px;font-weight:700;border-bottom:1px solid #34505a;padding-bottom:18px}
small,label,footer{color:#abc0c7;font-size:14px}strong,.ok{color:#73ebc8}h1{font-size:clamp(26px,3.3vw,44px);letter-spacing:-1.3px;margin:22px 0 10px}
h2{margin:0;font-size:22px}p{margin:7px 0 14px;color:#c4d5dc}
button,select{color:inherit;background:#203443;border:1px solid #45616e;border-radius:7px;font:inherit;padding:9px 13px;cursor:pointer}
button[aria-pressed=true]{background:#92f4d5;color:#0c2424}button:hover{border-color:#fff}
#summary{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:22px 0}
article,section{padding:20px;border-radius:14px;background:#162632;border:1px solid #314856}
.bar{height:8px;background:#334a56;margin:14px 0;border-radius:6px;overflow:hidden}
.bar div{background:#84e7cb;height:100%}article+article .bar div{background:#a9b7ff}
nav{margin:20px 0}section{margin:15px 0}#steps{display:grid;grid-template-columns:repeat(10,1fr);gap:7px;margin:20px 0}
#steps button{padding:10px 2px;font-size:14px}#steps b{display:block;font-size:18px}
.warn{color:#ffd38a}.stop{color:#ffa1a1}#explain{background:#0e1e29;padding:18px;border-radius:9px}
footer{padding:5px 0 18px}a{color:#92f4d5}button:focus-visible,select:focus-visible{outline:3px solid white}
@media(max-width:750px){#summary{grid-template-columns:1fr}#steps{grid-template-columns:repeat(5,1fr)}}
</style>
<header><span><strong>◈</strong> SentinelIQ</span><small id="mode"></small></header>
<h1>When did the warning signs add up?</h1>
<p>Four agents reviewed the same 1,200 synthetic events. A step-up check or block before event 10 counts as detection.</p>
<div id="summary"></div>
<nav><div><button id="ranked">Ranked only</button> <button id="shared">Meko + journal</button> <button id="isolated">Isolated agents</button></div>
<label>Outcome <select id="group"><option>Detected</option><option>Missed</option><option>False alarm</option><option>Correct allow</option></select></label>
<label>Account <select id="account"></select></label></nav>
<section><div class="row"><h2 id="title"></h2><strong id="lead"></strong></div>
<p id="context"></p><div id="steps"></div><div id="explain" aria-live="polite"></div></section>
<footer>Choose any event to inspect its evidence. The final marker is a scoring boundary. All actions are simulated.<br>
The journal checks prior signals for the same account during detection. Mean lead time covers detected cases only. The replay uses recorded results and makes no network calls.</footer>
<script type="application/json" id="records">DATA_HERE</script>
<script>
const el=id=>document.getElementById(id),data=JSON.parse(el('records').textContent),kinds=data.ranked?['ranked','shared','isolated']:['shared','isolated'];
let mode='shared',current;el('ranked').hidden=!data.ranked;
if(data.mode==='Meko + journal replay'){
 el('shared').textContent='Journal replay';
}
el('mode').textContent=data.mode+'  /  Recorded benchmark  •  120 accounts';
const outcome=c=>c.attack?(c.first?'Detected':'Missed'):(c.first?'False alarm':'Correct allow');
for(const k of kinds){
 const a=data[k],hit=a.filter(x=>x.early),fp=a.filter(x=>!x.attack&&x.first).length;
 const card=document.createElement('article');
 card.innerHTML='<div class="row"><h2>'+(k==='ranked'?'Ranked only':k==='shared'?(data.ranked?el('shared').textContent:'Offline shared'):'Isolated agents')+'</h2><strong>'+hit.length+' / 24 detected</strong></div><div class="bar"><div style="width:'+100*hit.length/24+'%"></div></div>'+fp+' false alarms in 96 benign cases · '+(hit.reduce((n,c)=>n+c.early,0)/(hit.length||1)).toFixed(1)+' steps early on average';
 el('summary').append(card);
 el(k).onclick=()=>{mode=k;const c=data[k].find(x=>x.account===current.account);el('group').value=outcome(c);list(c.account)}
}
function list(id){
 for(const k of kinds)el(k).setAttribute('aria-pressed',k===mode);
 el('account').replaceChildren();
 for(const opt of el('group').options)opt.disabled=!data[mode].some(c=>outcome(c)===opt.value);
 for(const c of data[mode].filter(c=>outcome(c)===el('group').value))el('account').add(new Option(c.account,c.account));
 if(id)el('account').value=id;
 show()
}
function show(){
 current=data[mode].find(c=>c.account===el('account').value);
 const c=current;
 el('title').textContent=c.account+'  /  '+outcome(c);
 el('lead').textContent=c.early?c.early+' steps before takeover':c.first?'First alert at event '+c.first:'No alert';
 el('context').textContent=(c.attack?'Planted takeover':'Benign account')+' · '+c.trace.filter(d=>d.signal).map(d=>d.signal).join(' → ');
 el('steps').replaceChildren();
 for(const d of c.trace){
 const b=document.createElement('button');b.className=d.action==='Allow'?(d.signal?'ok':''):d.action==='Block'?'stop':'warn';
 b.innerHTML='<b>'+d.step+'</b>'+d.agent+'<br>'+d.action;
 b.onclick=()=>detail(d);el('steps').append(b)}
 detail(c.trace[(c.first||c.trace.find(d=>d.signal)?.step||1)-1])
}
function detail(d){
 [...el('steps').children].forEach((b,i)=>b.setAttribute('aria-pressed',i+1===d.step));
 const prior=d.prior.map(s=>'#'+s+' '+current.trace[s-1].signal).join(', ')||'none';
 el('explain').textContent='Event '+d.step+' · '+(d.signal||'Routine event')+' · '+d.action+' — '+d.why+'. Prior evidence used: '+prior+'.'+(d.recovered?.length?' Journal restored events '+d.recovered.join(', ')+'.':'')+(d.patterns.length?' Matched '+d.patterns.join(', ')+'.':'')
}
el('account').onchange=show;el('group').onchange=()=>list();list()
</script></html>"""
Path('SentinelIQ.html').write_text(html.replace('DATA_HERE',json.dumps(data).replace('<',r'\u003c')))
