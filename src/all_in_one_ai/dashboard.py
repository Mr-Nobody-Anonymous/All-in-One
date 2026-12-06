"""Read-only local dashboard; never exposes execution or private memory APIs."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from typing import Any

from .diagnostics import doctor
from .workbench import project_health

PAGE = b'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>All-in-One | Project dashboard</title>
<style>
:root{font-family:system-ui,sans-serif;color:#e9eff7;background:#0b1220}*{box-sizing:border-box}
body{margin:0}main{max-width:1150px;margin:auto;padding:48px 24px}h1{font-size:clamp(2rem,5vw,3.2rem);margin:0 0 8px;letter-spacing:-.04em}
.label{color:#73e0c0;text-transform:uppercase;font-weight:700;letter-spacing:.15em;font-size:.75rem}p{color:#a9b8ca;line-height:1.6}
.banner,.card,.metrics div{border:1px solid #273950;border-radius:14px;background:#121e30}.banner{padding:16px 20px;margin:25px 0}
.metrics{display:flex;gap:12px;flex-wrap:wrap}.metrics div{padding:16px 20px;flex:1;min-width:140px}.metric{font-size:1.5rem;font-weight:700;display:block}
.controls{display:flex;justify-content:space-between;align-items:center;gap:20px;flex-wrap:wrap;margin-top:35px}
input{background:#101c2d;color:#fff;border:1px solid #3b5069;border-radius:8px;padding:11px 14px;min-width:260px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px;margin-top:16px}.card{padding:19px;min-width:0}.card h3{margin:9px 0;font-size:1.05rem}.card code{color:#93a8c0;overflow-wrap:anywhere;font-size:.8rem}.card p{font-size:.85rem;margin:12px 0 0}.badge{color:#73e0c0;font-size:.75rem;font-weight:700}.muted{color:#ffcb86}.error{color:#ffadad}footer{margin-top:40px;color:#8fa0b7;font-size:.8rem}
</style></head><body><main><div class="label">Workspace overview</div><h1>All-in-One</h1>
<p>Explore the bundled AI projects and check local readiness in one place.</p>
<div class="banner"><strong>Read-only overview</strong><p>Source availability does not mean a project is installed or running. Jobs, approvals, history, and private memory remain in the CLI.</p></div>
<div class="metrics"><div><span class="metric" id="total">&mdash;</span>Projects</div><div><span class="metric" id="present">&mdash;</span>Source trees found</div><div><span class="metric" id="docker">&mdash;</span>Docker CLI</div><div><span class="metric" id="sqlite">&mdash;</span>SQLite FTS5</div></div>
<div class="controls"><div><div class="label">Catalog</div><h2>Included projects</h2></div><input id="filter" aria-label="Filter projects" placeholder="Filter name, tool or category"></div>
<p id="status" role="status">Loading project information...</p><div class="grid" id="projects"></div>
<footer>All-in-One &middot; Local, read-only diagnostics &middot; No network probes are performed.</footer></main>
<script>
let projects=[];const byId=id=>document.getElementById(id);
function render(){const query=byId('filter').value.toLowerCase();const grid=byId('projects');grid.replaceChildren();
const filtered=projects.filter(p=>[p.name,p.tool,p.category].some(v=>v.toLowerCase().includes(query)));
for(const p of filtered){const card=document.createElement('article');card.className='card';
const badge=document.createElement('span');badge.className='badge'+(p.disabled||!p.available?' muted':'');badge.textContent=p.disabled?'DISABLED':p.available?'SOURCE AVAILABLE':'SOURCE MISSING';
const name=document.createElement('h3');name.textContent=p.name;const tool=document.createElement('code');tool.textContent=p.tool;
const desc=document.createElement('p');desc.textContent=p.category.replaceAll('_',' ')+'  |  '+p.verified_modules.length+' verified modules'+(p.caveat?'  |  '+p.caveat:'');
card.append(badge,name,tool,desc);grid.append(card)}byId('status').textContent=filtered.length+' projects shown';}
byId('filter').addEventListener('input',render);
Promise.all([fetch('/api/health'),fetch('/api/doctor')]).then(async responses=>{if(responses.some(r=>!r.ok))throw Error('Request failed');return Promise.all(responses.map(r=>r.json()))}).then(([health,doctor])=>{
projects=health.projects;byId('total').textContent=health.count;byId('present').textContent=projects.filter(p=>p.available).length;byId('docker').textContent=doctor.checks.docker.available?'Found':'Not found';byId('sqlite').textContent=doctor.checks.sqlite_fts5.ok?'Ready':'Unavailable';render()}).catch(()=>{byId('status').textContent='Could not load project information.';byId('status').className='error'});
</script></body></html>'''


def make_handler(runtime: Any) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == '/':
                self.respond(200, PAGE, 'text/html; charset=utf-8')
            elif self.path == '/api/health':
                self.respond(200, json.dumps(project_health(runtime)).encode(), 'application/json; charset=utf-8')
            elif self.path == '/api/doctor':
                self.respond(200, json.dumps(doctor(runtime)).encode(), 'application/json; charset=utf-8')
            else:
                self.respond(404, b'Not found', 'text/plain; charset=utf-8')

        def respond(self, status: int, content: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(content)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, format: str, *args: Any) -> None:
            pass
    return Handler


def serve(runtime: Any, host: str, port: int) -> None:
    server = ThreadingHTTPServer((host, port), make_handler(runtime))
    print(f'Read-only dashboard listening on {host}:{port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
