import importlib, json, sys, tempfile, unittest
from pathlib import Path
class RuntimeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        for name,content in json.loads((Path(__file__).parents[1]/"site/python_bundle.json").read_text()).items():
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content)
        sys.path.insert(0,str(root))
        cls.runtime=importlib.import_module("browser_runtime")
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def call(self,project,path,body=None):
        r=json.loads(self.runtime.dispatch_json(json.dumps(dict(project=project,path=path,method="POST" if body is not None else "GET",body=body))))
        self.assertEqual(r["status"],200,r)
        return r["body"]
    def test_gateway(self):
        r=self.call("gateway","/demo",{"scenario":"provider_outage","prompt":"hello"})
        self.assertEqual(r["requests"][0]["provider"],"demo-backup")
        self.assertEqual(len(r["requests"][0]["attempts"]),3)
    def test_rag(self):
        self.assertEqual(self.call("rag","/health")["documents"],6)
        r=self.call("rag","/ask",{"question":"How many annual paid leave days accrue?"})
        self.assertTrue(r["citations"],r)
    def test_agent(self):
        r=self.call("agent","/ask",{"actor":"employee-1","message":"What is my leave balance?"})
        self.assertTrue(r["trace"],r)
    def test_collaboration(self):
        actor="employee-1"
        r=self.call("agent","/collaborations",{"actor":actor,"message":"Request leave 2027-01-25 to 2027-01-27"})
        path="/collaborations/"+r["task_id"]+"/advance"
        for phase in ("balance","review","confirmation"):
            self.assertEqual(self.call("agent",path,{"actor":actor})["phase"],phase)
        r=self.call("agent",path,{"actor":actor,"confirm":True})
        self.assertEqual(r["result"]["status"],"pending_approval")
    def test_rerank(self):
        r=self.call("rag","/ask",{"question":"How many annual paid leave days accrue?","rerank":True})
        self.assertTrue(r["citations"])
    def test_sql(self):
        r=self.call("sql","/ask",{"question":"Show revenue by region"})
        self.assertTrue(r["rows"],r)
    def test_lakehouse(self):
        for scenario in ("initial","late","replay","quarantine"):
            self.call("lakehouse","/scenario",{"scenario":scenario})
        r=self.call("lakehouse","/report")
        self.assertTrue(r["gold"],r)
        self.assertIn("account_id",self.call("lakehouse","/gold.csv"))
    def test_eval(self):
        r=self.call("eval","/evaluate",{"candidate":"lexical","max_drop":.05})
        self.assertTrue(r["candidate"],r)
if __name__=="__main__": unittest.main()
