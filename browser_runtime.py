"""Browser-only transport adapter; project domain engines run unmodified."""
from dataclasses import asdict
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import tempfile, json, io, csv
from enterprise_rag.retrieval import Index
from enterprise_rag.answer import answer_question
from enterprise_rag.store import CorpusStore
from agentic_assistant.workflow import Workflow
from agentic_assistant.collaboration import Collaboration
from data_analyst.analytics import seed, execute, plan_question, METRICS, DIMENSIONS, REGIONS, PRODUCTS
from financial_lakehouse.pipeline import Pipeline, generate
from llm_eval.harness import load_cases, evaluate, regression, FirstEvidence, LexicalEvidence

BASE = Path(__file__).parent
ROOT = Path(tempfile.mkdtemp())
rag = None

def refresh():
    global rag
    store = CorpusStore(ROOT / "corpus.sqlite3")
    chunks, stats = store.refresh(BASE / "data/policies")
    rag = (Index(chunks), stats.to_dict(), store.documents())
    return rag[1]

def route(project, path, method, body):
    global rag
    u = urlsplit(path)
    path, query = u.path, parse_qs(u.query)
    if path == "/health":
        health = {"status":"ok","model_enabled":False,"model":"not hosted"}
        if project == "rag":
            if rag is None: refresh()
            index, stats, _ = rag
            health.update(chunks=len(index.chunks),documents=stats["documents"],mode="browser-bm25",last_refresh=stats)
        if project == "eval": health["cases"] = len(load_cases(BASE / "llm_eval/demo_cases.json"))
        if project == "lakehouse": health.update(storage="SQLite",mode="synthetic micro-batch")
        return health
    if project == "gateway" and path == "/demo" and method == "POST":
        from llm_gateway.scenarios import scenario
        return scenario(body["scenario"],body["prompt"])
    if project == "rag":
        if rag is None: refresh()
        if path == "/documents": return {"documents":rag[2],"last_refresh":rag[1]}
        if path == "/refresh" and method == "POST": return refresh()
        if path == "/ask" and method == "POST":
            if body.get("mode","extractive") != "extractive": raise ValueError("Hosted demo supports offline extraction only.")
            k = int(body.get("k",5))
            if not 1 <= k <= 20: raise ValueError("k must be 1–20")
            index=rag[0]
            if body.get("rerank"):
                from enterprise_rag.rerank import RerankedIndex
                index=RerankedIndex(index)
            return answer_question(body["question"],index,k=k).to_dict()
    if project == "agent":
        w = Workflow(ROOT / "workflow.sqlite3")
        c=Collaboration(ROOT / "workflow.sqlite3")
        if path == "/collaborations" and method == "POST":
            return c.create(body["actor"],body["message"])
        parts=path.split("/")
        if len(parts)>=3 and parts[1]=="collaborations":
            if method=="GET" and len(parts)==3:return c.status(query["actor"][0],parts[2])
            if method=="POST" and len(parts)==4 and parts[3]=="advance":
                return c.advance(body["actor"],parts[2],confirm=body.get("confirm",False))
        if path == "/ask" and method == "POST":
            if body.pop("mode","rules") != "rules": raise ValueError("Hosted demo supports rules only.")
            return w.run(**body)
        parts = path.split("/")
        if len(parts) == 4 and parts[1] == "requests":
            if parts[3] == "decision" and method == "POST":
                return w.decide(body["manager"],parts[2],body["approve"])
            if parts[3] == "audit": return w.audit(query["actor"][0],parts[2])
    if project == "sql":
        if path == "/catalog": return {"metrics":list(METRICS),"dimensions":list(DIMENSIONS),"regions":sorted(REGIONS),"products":sorted(PRODUCTS)}
        if path == "/ask" and method == "POST":
            if body.get("mode","rules") != "rules": raise ValueError("Hosted demo supports rules only.")
            p = ROOT / "orders.sqlite3"
            seed(p)
            return {**execute(p,plan_question(body["question"])),"mode":"rules"}
    if project == "lakehouse":
        w = Pipeline(ROOT / "warehouse.sqlite3")
        if path == "/scenario" and method == "POST":
            events = generate(2000)
            batches = {"initial":events[100:],"late":events[:100],"replay":events,
                       "quarantine":[{**events[100],"amount_cents":999999},{"event_id":"malformed"}]}
            return asdict(w.ingest(batches[body["scenario"]]))
        if path == "/report":
            result = w.report()
            with w.connect() as db:
                batches = [dict(r) for r in db.execute("SELECT * FROM batches ORDER BY id DESC LIMIT 20")]
                quarantine = [dict(r) for r in db.execute("SELECT id,reason FROM quarantine ORDER BY id DESC LIMIT 20")]
            totals = {}
            for row in result["gold"]:
                d = totals.setdefault(row["day"],{"day":row["day"],"net_cents":0,"event_count":0})
                d["net_cents"] += row["net_cents"]; d["event_count"] += row["event_count"]
            return {**result,"gold":result["gold"][:100],"daily":list(totals.values()),"batches":batches,"quarantine":quarantine}
        if path == "/gold.csv":
            stream = io.StringIO(newline="")
            writer = csv.DictWriter(stream,fieldnames=["day","account_id","net_cents","event_count"])
            writer.writeheader()
            for row in w.report()["gold"]:
                row = dict(row)
                if row["account_id"].lstrip().startswith(("=","+","-","@")) or row["account_id"].startswith(("\t","\r","\n")):
                    row["account_id"] = "'" + row["account_id"]
                writer.writerow(row)
            return stream.getvalue()
    if project == "eval" and path == "/evaluate" and method == "POST":
        adapters = {"lexical":LexicalEvidence,"first":FirstEvidence}
        if body.get("candidate") not in adapters: raise ValueError("Hosted demo supports deterministic adapters only.")
        dataset = load_cases(BASE / "llm_eval/demo_cases.json")
        base = evaluate(dataset,FirstEvidence())
        candidate = evaluate(dataset,adapters[body["candidate"]]())
        return {"baseline":base,"candidate":candidate,"gate":regression(base,candidate,float(body.get("max_drop",.05)))}
    raise LookupError("Unknown demo endpoint")

def dispatch_json(raw):
    request = json.loads(raw)
    try:
        result = route(request["project"],request["path"],request["method"],request.get("body") or {})
        status = 200
    except PermissionError as e: status,result = 403,{"detail":str(e)}
    except (ValueError,KeyError,TypeError) as e: status,result = 400,{"detail":str(e)}
    except LookupError as e: status,result = 404,{"detail":str(e)}
    return json.dumps({"status":status,"body":result})
