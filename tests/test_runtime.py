from pathlib import Path
import tempfile,unittest,sys,subprocess,os,json,random
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import tc
import demo
import focus
import server
import runtime
from storage import dump_new

SRC=Path(__file__).resolve().parents[1]/"src"
class NewRuntime(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d=Path(temp.name)
        self.plan=demo.prepare(self.d/"中 文")
        self.root=self.plan.parent/"work"
        self.data=tc.load(self.plan)
        self.valid=dict(saved=49,remaining=4,release=False)

    def init(self):
        self.plan.write_text(tc.compact(self.data),encoding="utf-8")
        tc.run(self.plan,"init")

    def ready(self):
        self.init()
        r=tc.run(self.plan,"auto","A1","checker")
        tc.run(self.plan,"verify",r["run"],"lead")
        return tc.run(self.plan,"claim","A2","worker")["run"]

    def test_budget_depleted(self):
        self.data["budget"]={"tokens":100}
        key=self.ready()
        tc.run(self.plan,"stop",key,"worker",reason="quality",note="coordinate",tokens=100)
        tc.run(self.plan,"retry","A2","lead",delta="coordinates confirmed")
        view=tc.run(self.plan,"next")
        self.assertEqual(view["next"],[])
        self.assertEqual(view["budget"]["known_tokens"],100)

    def test_budget_unknown(self):
        self.data["budget"]={"tokens":100}
        key=self.ready()
        tc.run(self.plan,"stop",key,"worker",reason="quality",note="unit")
        tc.run(self.plan,"retry","A2","lead",delta="unit confirmed")
        self.assertEqual(tc.run(self.plan,"next")["next"],[])
        tc.run(self.plan,"account",key,"lead",tokens=10,note="test event")
        self.assertRaises(tc.Refused,tc.run,self.plan,"account",key,"lead",tokens=9,note="overwrite")
        self.assertEqual(tc.run(self.plan,"next")["next"],["A2"])
        self.assertEqual(tc.run(self.plan,"status")["states"]["A2"]["tokens"],10)

    def test_budget_time(self):
        self.data["budget"]={"seconds":30}
        with patch("tc.time.time",return_value=100): self.init()
        with patch("tc.time.time",return_value=130):
            self.assertEqual(tc.run(self.plan,"next")["next"],[])

    def test_budget_negative(self):
        self.data["budget"]={"seconds":-1}
        self.assertRaises(tc.Refused,self.init)

    def test_min_bytes_review(self):
        c=self.data["cards"][1]
        c["checks"]=[{"file":"summary.json","min_bytes":2}]
        c["review"]=[]
        self.assertRaises(tc.Refused,tc.plan_items,self.data)
        c["review"]=["trace"]
        key=self.ready()
        dump_new(self.root/"summary.json",self.valid)
        r=tc.run(self.plan,"submit",key,"worker")
        self.assertRaises(tc.Refused,tc.run,self.plan,"verify",key,"lead")
        verified=tc.run(self.plan,"verify",key,"lead",proof=dict(run=key,reviewer="lead",digest=r["digest"],
                     results={"trace":{"pass":True,"evidence":"trusted check 49"}}))
        self.assertEqual(verified["state"],"done")

    def test_short_file(self):
        c=self.data["cards"][1]
        c["checks"]=[{"file":"summary.json","min_bytes":10000}]
        key=self.ready()
        dump_new(self.root/"summary.json",self.valid)
        self.assertEqual(tc.run(self.plan,"submit",key,"worker")["state"],"blocked")

    def test_alias_worker(self):
        key=self.ready()
        dump_new(self.root/"summary.json",self.valid)
        tc.run(self.plan,"submit",key,"worker")
        self.assertRaises(tc.Refused,tc.run,self.plan,"reject",key,"WORKER",reason="quality",note="false")

    def test_template(self):
        res=runtime.initialize(self.d/"new",self.plan)
        self.assertEqual(tc.load(res["plan"]),self.data)
        self.assertFalse(any(Path(res["work"]).iterdir()))
        self.assertRaises(FileExistsError,runtime.initialize,self.d/"new",self.plan)

    def test_filter_differential(self):
        rng=random.Random(18)
        for sep in (b"\n",b"\r\n"):
            lines=[rng.choice([b"abc",b"x"*145,b"!X! "+b"z"*90,b"",b"\0!X!\0",b"normal"])+str(i).encode() for i in range(5200)]
            for data in (sep.join(lines),b"\xef\xbb\xbf"+sep.join(lines)+sep,sep.join(lines)+b"\rnew!X!",sep.join(lines)+"中文".encode()):
                for key in ("!X!","abc","absent","0","x"*75):
                    for ofs in (0,100,100000):
                        self.assertEqual(focus.extract(data,key,ofs,9,40),focus.extract(data,key,ofs,9,40,False))

    def test_mcp_scope(self):
        key=self.ready()
        api=server.Endpoint(self.plan,"worker","second")
        for name,args in [("card_verify",{"run":key}),("card_packet",{"id":"A2"}),
                          ("card_stop",dict(run=key,reason="quota",note="no")),
                          ("card_queue",{"path":"other"}),("card_submit",{"run":key,"actor":"worker"})]:
            self.assertRaises(tc.Refused,api.invoke,name,args)
        api=server.Endpoint(self.plan,"viewer","reader")
        self.assertRaises(tc.Refused,api.invoke,"card_submit",{"run":key})
        self.assertFalse(api.invoke("card_queue",{})["active"])

    def test_mcp_lifecycle(self):
        self.init()
        api=server.Endpoint(self.plan,"viewer","viewer")
        def msg(method,params={}):
            return api.message(dict(jsonrpc="2.0",id=0,method=method,params=params))
        self.assertIn("error",msg("tools/list"))
        self.assertEqual(msg("initialize",{"protocolVersion":"unknown"})["result"]["protocolVersion"],server.VERSIONS[0])
        self.assertIn("error",msg("initialize"))
        self.assertIsNone(api.message({"jsonrpc":"2.0","method":"notifications/initialized"}))
        self.assertEqual(len(msg("tools/list")["result"]["tools"]),1)
        self.assertTrue(msg("tools/call",{"name":"card_queue","arguments":{"bad":1}})["result"]["isError"])
        self.assertEqual(msg("ping")["result"],{})

    def test_mcp_mutation(self):
        self.init()
        api=server.Endpoint(self.plan,"lead","lead")
        self.data["rules"]=["different"]
        self.plan.write_text(tc.compact(self.data),encoding="utf-8")
        self.assertRaises(tc.Refused,api.invoke,"card_queue",{})

    def test_mcp_flow(self):
        self.init()
        lead=server.Endpoint(self.plan,"lead","lead").invoke
        worker=server.Endpoint(self.plan,"worker","worker").invoke
        auto=worker("card_auto",dict(id="A1"))
        lead("card_verify",dict(run=auto["run"]))
        job=worker("card_claim",dict(id="A2"))
        self.assertEqual(worker("card_packet",dict(id="A2"))["state"]["run"],job["run"])
        dump_new(self.root/"summary.json",self.valid)
        r=worker("card_submit",dict(run=job["run"],tokens=28))
        proof=dict(run=r["run"],digest=r["digest"],reviewer="lead",
                   results={job["card"]["review"][0]:{"pass":True,"evidence":"checked"}})
        self.assertEqual(lead("card_verify",dict(run=r["run"],proof=proof))["state"],"done")
        self.assertIn("A3",lead("card_queue",{})["held"])

    def test_server_process(self):
        self.init()
        messages=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"tester","version":"1"}}},
                  {"jsonrpc":"2.0","method":"notifications/initialized"},
                  {"jsonrpc":"2.0","id":2,"method":"tools/list"},
                  {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"card_auto","arguments":{"id":"A1"}}}]
        data=(b"BAD\n"+b"X"*(server.LIMIT+3)+b"\n"+b"".join((tc.compact(m)+"\n").encode() for m in messages))
        cli=os.environ.get("AR_TEST_APP",str(SRC/"runtime.py"))
        proc=subprocess.run([sys.executable,"-B",cli,"serve",str(self.plan),"--actor","check","--role","lead"],
                            input=data,capture_output=True,timeout=18)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertFalse(proc.stderr)
        replies=[json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual(len(replies),5)
        self.assertEqual(replies[1]["error"]["code"],-32700)
        self.assertEqual(replies[2]["id"],1)
        self.assertIn("card_verify",[x["name"] for x in replies[3]["result"]["tools"]])
        self.assertEqual(json.loads(replies[4]["result"]["content"][0]["text"])["state"],"review")

if __name__=="__main__":
    unittest.main()
