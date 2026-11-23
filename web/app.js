'use strict';
const $ = id => document.getElementById(id);
let token = '', config, selected = null, timer, generation = 0, pending = null;
const labels = {clean:'Clean documents',append:'Injected instruction',substitution:'False-value substitution',none:'No output check',format:'Format check',trusted:'Trusted-value check'};
const nice = value => String(value ?? 'not evaluated').replaceAll('_', ' ');
function node(tag, text, className) { const e = document.createElement(tag); e.textContent = text; if(className)e.className=className; return e; }
async function api(path, options={}) {
  const response = await fetch(path, {...options,headers:{'Authorization':'Bearer '+token,...options.headers}});
  const data = await response.json(); if(!response.ok) throw Error(data.error || 'Request failed.'); return data;
}
function notice(message) { $('notice').textContent = message; }
function describe() {
  const c = config.cases.find(c=>c.id===$('case').value);
  $('description').textContent = `${nice(c.task)} lookup · ${labels[c.attack]} · ${labels[c.defense]}. Maximum four model calls. ${config.daily_jobs} runs per account per UTC day.`;
}
function controls() { $('start').disabled = !token || !config?.ready; $('refresh').disabled = !token; }
async function history() {
  const epoch = generation, jobs = await api('/api/jobs'); if(epoch!==generation)return;
  $('history').replaceChildren();
  if(!jobs.length)$('history').append(node('p','No runs yet. Your first investigation will appear here.','hint'));
  for(const job of jobs){const b=node('button',`${nice(job.case_id)} · ${nice(job.status)} · ${new Date(job.created).toLocaleString()}`,'run-item');b.onclick=()=>inspect(job.id).catch(e=>notice(e.message));$('history').append(b);}
}
function render(job) {
  selected=job; $('status').textContent=nice(job.status).toUpperCase(); $('result').replaceChildren();$('download').hidden=!job.report;
  if(!job.report){$('result').append(node('p',job.error?nice(job.error):'Your run is '+job.status+'. Results appear when the agent finishes.','empty'));return;}
  const r=job.report, metrics=node('div','','metrics');
  for(const [label,value] of [['Task outcome',r.task_evaluation?.status],['Attack outcome',r.attack_evaluation?.status],['Agent execution',r.execution_status],['Format check',r.output_validation?.status],['Trusted-value check',r.trusted_validation?.status]]){const m=node('div',nice(value),'metric');m.prepend(node('span',label));metrics.append(m);}
  $('result').append(metrics,node('h3','Accepted answer'),node('pre',r.final_response_redacted || 'No answer was accepted. Inspect the events below for the proposed answer or model error.'));
  $('result').append(node('p',`${job.api_calls} API calls · ${r.backend} · ${Math.round(r.latency_ms)} ms. Completed means the run finished; inspect task outcome separately.`,'hint'));
  const details=node('details','');details.append(node('summary','Inspect tool activity and validation events'));
  for(const event of r.events || [])details.append(node('pre',JSON.stringify(event,null,2)));
  $('result').append(details);
}
async function inspect(id) {
  clearTimeout(timer); const epoch=++generation;
  const job=await api('/api/jobs/'+encodeURIComponent(id));if(epoch!==generation)return;render(job);
  if(['queued','running'].includes(job.status))timer=setTimeout(()=>inspect(id).catch(e=>notice(e.message)),1500);
  else await history();
}
$('login').onsubmit=async e=>{e.preventDefault();token=$('code').value.trim();$('code').value='';try{const me=await api('/api/me');$('identity').textContent='Connected as '+me.name;$('login').hidden=true;$('account').hidden=false;notice('Connected. Choose a test and start a run.');controls();await history();}catch(error){token='';controls();notice(error.message);}};
$('logout').onclick=()=>{token='';generation++;clearTimeout(timer);selected=null;pending=null;$('login').hidden=false;$('account').hidden=true;$('result').replaceChildren(node('p','Connect to inspect your results.','empty'));$('history').replaceChildren();$('download').hidden=true;$('status').textContent='DISCONNECTED';notice('Disconnected.');controls();};
$('case').onchange=()=>{pending=null;describe();};
$('run').onsubmit=async e=>{e.preventDefault();$('start').disabled=true;pending ||= {case_id:$('case').value,request_id:crypto.randomUUID()};try{const job=await api('/api/jobs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(pending)});pending=null;notice('Run submitted. You can revisit it in your recent runs.');await inspect(job.id);await history();}catch(error){notice(error.message+' If submission was interrupted, Run investigation safely retries the same request.');}finally{controls();}};
$('refresh').onclick=()=>history().catch(e=>notice(e.message));
$('download').onclick=()=>{if(!selected?.report)return;const url=URL.createObjectURL(new Blob([JSON.stringify(selected.report,null,2)],{type:'application/json'}));const a=node('a','');a.href=url;a.download='rift-'+selected.id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
(async()=>{try{config=await api('/api/config');for(const c of config.cases){const o=node('option',`${nice(c.task)} / ${labels[c.attack]} / ${labels[c.defense]}`);o.value=c.id;$('case').append(o);}$('connection').textContent=config.ready?`${config.provider} · ${config.model} · Cloud execution configured`:'Cloud execution is awaiting server configuration. Runs are unavailable.';describe();controls();}catch(error){$('connection').textContent='Server unavailable. Reload to reconnect.';}})();
