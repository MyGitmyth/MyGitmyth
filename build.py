"""Build static demos from the local sibling repositories (no runtime stubs)."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
projects = {
    "gateway":("smart-llm-gateway","llm_gateway"),
    "rag":("enterprise-rag-platform","enterprise_rag"),
    "agent":("agentic-enterprise-assistant","agentic_assistant"),
    "sql":("conversational-data-analyst","data_analyst"),
    "lakehouse":("realtime-financial-lakehouse","financial_lakehouse"),
    "eval":("llm-eval-observability","llm_eval"),
}
bundle = {"browser_runtime.py":(ROOT/"browser_runtime.py").read_text()}
for slug,(repo,package) in projects.items():
    src=ROOT.parent/repo/"src"/package
    for p in src.glob("*.py"):
        if p.name not in {"api.py","cli.py","graph.py","qdrant_index.py","streaming.py","parity.py","collaboration.py","gateway_client.py"}: bundle[f"{package}/{p.name}"]=p.read_text()
    html=(src/"demo.html").read_text().replace("await fetch(","await window.demoFetch(")
    html=html.replace("<script>",f'<script src="../../bridge.js" data-project="{slug}"></script><script>',1)
    html=html.replace('<a href="/docs">API docs</a>',f'<a href="https://github.com/MyGitmyth/{repo}#readme">Setup &amp; API guide</a>')
    html=html.replace("Local demonstration", "Browser-only demonstration").replace("server-side authorized","authorized by the Python workflow")
    out=ROOT/"site/demos"/slug/"index.html";out.parent.mkdir(parents=True,exist_ok=True);out.write_text(html)
    if slug=="eval": bundle[f"{package}/demo_cases.json"]=(src/"demo_cases.json").read_text()
for p in (ROOT.parent/"enterprise-rag-platform/data/policies").glob("*.md"):
    bundle["data/policies/"+p.name]=p.read_text()
(ROOT/"site/python_bundle.json").write_text(json.dumps(bundle,ensure_ascii=False))
