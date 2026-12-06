"""Render viewer/index.html: a single self-contained page (data embedded, no server) for judges + demo."""
from __future__ import annotations

import html
import json

from . import config

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Brahmin Task Factory: validation viewer</title>
<style>
:root{--bg:#0f1115;--panel:#171a21;--line:#262b36;--text:#e6e8ee;--mute:#9aa3b2;--ok:#3fb950;--bad:#f85149;--acc:#7aa2f7}
@media (prefers-color-scheme: light){:root{--bg:#f7f8fa;--panel:#fff;--line:#e3e6ec;--text:#14171f;--mute:#5b6475;--ok:#1a7f37;--bad:#cf222e;--acc:#3b5bdb}}
*{box-sizing:border-box}body{margin:0;font:14px/1.5 ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--text)}
header{padding:28px 32px 8px}h1{font-size:22px;margin:0 0 4px}header p{margin:0;color:var(--mute)}
.stats{display:flex;gap:12px;flex-wrap:wrap;padding:16px 32px}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 16px;min-width:150px}
.stat b{display:block;font-size:22px}.stat span{color:var(--mute);font-size:12px}
main{display:grid;grid-template-columns:320px 1fr;gap:16px;padding:8px 32px 40px}
@media(max-width:900px){main{grid-template-columns:1fr}}
.list{display:flex;flex-direction:column;gap:8px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px;cursor:pointer;text-align:left;color:inherit;font:inherit}
.card[aria-selected=true]{border-color:var(--acc);box-shadow:0 0 0 1px var(--acc)}
.card h3{margin:0 0 6px;font-size:14px}.meta{color:var(--mute);font-size:12px}
.badges{display:flex;gap:6px;margin-top:8px;flex-wrap:wrap}
.b{font-size:11px;padding:2px 8px;border-radius:999px;border:1px solid var(--line);font-variant-numeric:tabular-nums}
.b.ok{color:var(--ok);border-color:color-mix(in srgb,var(--ok) 50%,transparent)}.b.bad{color:var(--bad);border-color:color-mix(in srgb,var(--bad) 50%,transparent)}
.detail{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:18px 20px;min-width:0}
.tabs{display:flex;gap:4px;border-bottom:1px solid var(--line);margin:12px 0}
.tabs button{background:none;border:0;color:var(--mute);padding:8px 12px;cursor:pointer;font:inherit;border-bottom:2px solid transparent}
.tabs button[aria-selected=true]{color:var(--text);border-color:var(--acc)}
pre{background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:12px;overflow:auto;font:12px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace;white-space:pre-wrap;word-break:break-word;max-height:70vh}
.add{color:var(--ok)}.del{color:var(--bad)}.hunk{color:var(--acc)}
table{border-collapse:collapse;width:100%;font-size:12px}td,th{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{color:var(--mute);font-weight:500}
</style></head><body>
<header><h1>Brahmin Coding Task Factory</h1>
<p>zod <code>__TAG__</code> @ <code>__COMMIT__</code> · Harbor 0.25.0 · valid = nop 0.0 and oracle 1.0</p></header>
<div class="stats" id="stats"></div>
<main><nav class="list" id="list" aria-label="Tasks"></nav><section class="detail" id="detail"></section></main>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent);
const esc=s=>String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const fmt=v=>v===null||v===undefined?'–':v;
const valid=D.tasks.filter(t=>t.valid).length, mk=D.tasks.reduce((a,t)=>a+(t.killed||0),0), mt=D.tasks.reduce((a,t)=>a+(t.mutants||0),0);
document.getElementById('stats').innerHTML=[[D.tasks.length,'task packages'],[valid+'/'+D.tasks.length,'pass nop 0.0 / oracle 1.0'],[mk+'/'+mt,'mutants killed'],[D.p2p,'regression tests per task']]
 .map(([b,s])=>`<div class="stat"><b>${b}</b><span>${s}</span></div>`).join('');
const list=document.getElementById('list');let cur=0,tab='instruction';
function badges(t){return `<div class="badges"><span class="b ${t.nop===0?'ok':'bad'}">nop ${fmt(t.nop)}</span><span class="b ${t.oracle===1?'ok':'bad'}">oracle ${fmt(t.oracle)}</span>${t.mutants?`<span class="b ${t.killed===t.mutants?'ok':'bad'}">mutants ${t.killed}/${t.mutants}</span>`:''}<span class="b">${t.fail_to_pass} feature tests</span></div>`}
function renderList(){list.innerHTML=D.tasks.map((t,i)=>`<button class="card" role="tab" aria-selected="${i===cur}" data-i="${i}"><h3>${esc(t.title||t.task)}</h3><div class="meta">${esc(t.task)} · ${esc(t.category)}</div>${badges(t)}</button>`).join('');
 list.querySelectorAll('.card').forEach(b=>b.onclick=()=>{cur=+b.dataset.i;renderList();renderDetail()})}
function diff(p){return p.split('\\n').map(l=>{const c=l.startsWith('+')&&!l.startsWith('+++')?'add':l.startsWith('-')&&!l.startsWith('---')?'del':l.startsWith('@@')?'hunk':'';return c?`<span class="${c}">${esc(l)}</span>`:esc(l)}).join('\\n')}
function renderDetail(){const t=D.tasks[cur];const tabs=['instruction','solution.patch','feature tests','mutation','task.toml'];
 let body='';
 if(tab==='instruction')body=`<pre>${esc(t.instruction)}</pre>`;
 if(tab==='solution.patch')body=`<pre>${diff(t.patch)}</pre>`;
 if(tab==='feature tests')body=`<pre>${esc(t.tests)}</pre>`;
 if(tab==='task.toml')body=`<pre>${esc(t.toml)}</pre>`;
 if(tab==='mutation')body=(t.mutation&&t.mutation.length)?`<table><thead><tr><th>Mutant</th><th>Operator</th><th>Original</th><th>Mutated</th><th>Reward</th><th>Killed</th></tr></thead><tbody>${t.mutation.map(m=>`<tr><td>${m.id}</td><td>${esc(m.operator)}</td><td><code>${esc(m.line)}</code></td><td><code>${esc(m.mutated)}</code></td><td>${fmt(m.reward)}</td><td>${m.killed?'✓ '+(m.killed_by||''):'✗'}</td></tr>`).join('')}</tbody></table>`:'<p class="meta">No mutation results yet.</p>';
 document.getElementById('detail').innerHTML=`<h2 style="margin:0;font-size:18px">${esc(t.title||t.task)}</h2><div class="meta">${esc(t.category)} · base ${esc(t.base_commit)}</div>${badges(t)}
 <div class="tabs" role="tablist">${tabs.map(x=>`<button role="tab" aria-selected="${x===tab}" data-t="${x}">${x}</button>`).join('')}</div>${body}`;
 document.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>{tab=b.dataset.t;renderDetail()})}
const hp=new URLSearchParams(location.hash.slice(1));
if(hp.get('task')){const i=D.tasks.findIndex(t=>t.task===hp.get('task'));if(i>=0)cur=i;}
if(hp.get('tab'))tab=hp.get('tab');
renderList();renderDetail();
</script></body></html>"""


def render(report: dict) -> str:
    tasks = []
    for r in report["tasks"]:
        d = config.TASKS_DIR / r["task"]
        tests = "\n\n".join(f"// {p.relative_to(d / 'tests' / 'files')}\n{p.read_text()}"
                            for p in sorted((d / "tests" / "files").rglob("*.test.ts")))
        mu = config.VALIDATION_DIR / "mutation" / f"{r['task']}.json"
        tasks.append({**r, "instruction": (d / "instruction.md").read_text(),
                      "patch": (d / "solution" / "solution.patch").read_text(), "tests": tests,
                      "toml": (d / "task.toml").read_text(),
                      "mutation": json.loads(mu.read_text())["results"] if mu.exists() else []})
    tasks.sort(key=lambda t: (t["task"].startswith("_"), t["task"]))
    data = {"tasks": tasks, "p2p": tasks[0]["pass_to_pass"] if tasks else 0}
    page = (PAGE.replace("__TAG__", html.escape(config.BASE_TAG))
            .replace("__COMMIT__", html.escape(config.BASE_COMMIT))
            .replace("__DATA__", json.dumps(data).replace("</", "<\\/")))
    out = config.ROOT / "viewer" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page)
    return str(out)
